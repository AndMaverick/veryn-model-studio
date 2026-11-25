#!/usr/bin/env python3
"""Download the pinned base model (resumable) and verify every file against data/model_manifest.json.
--write-manifest records hashes from a fresh, complete download (used once when preparing a release)."""
import hashlib, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import config  # noqa

man_path = ROOT / "data" / "model_manifest.json"
man = json.loads(man_path.read_text())
t0 = time.time()
import os, subprocess


def cache_bytes():
    hub = pathlib.Path(os.environ.get("HF_HOME", pathlib.Path.home() / ".cache" / "huggingface")) / "hub"
    n = 0
    for root, _d, fs in os.walk(hub):
        for f in fs:
            try:
                n += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    xet = pathlib.Path(os.environ.get("HF_HOME", pathlib.Path.home() / ".cache" / "huggingface")) / "xet"
    for root, _d, fs in os.walk(xet):
        for f in fs:
            try:
                n += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return n


CODE = "from huggingface_hub import snapshot_download as s; print(s(%r, revision=%r))" % (config.BASE_REPO, config.BASE_REVISION)
path = None
for attempt in range(1, 5):
    env = dict(os.environ)
    if attempt % 2 == 0:
        env["HF_HUB_DISABLE_XET"] = "1"  # fall back to plain HTTP if the fast transfer path stalls
    pr = subprocess.Popen([sys.executable, "-c", CODE], env=env, stdout=subprocess.PIPE, text=True)
    last, last_t = cache_bytes(), time.time()
    while pr.poll() is None:
        time.sleep(5)
        now = cache_bytes()
        if now != last:
            last, last_t = now, time.time()
        elif time.time() - last_t > 240:
            print(f"The download stopped making progress; restarting it (attempt {attempt} of 4).", flush=True)
            pr.kill()
            break
    out = (pr.stdout.read() if pr.stdout else "").strip().splitlines()
    if pr.returncode == 0 and out:
        path = pathlib.Path(out[-1])
        break
if path is None:
    print("The base model could not be downloaded. Check the internet connection. Studio will resume where it stopped next time you start it.")
    sys.exit(2)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


files = {p.name: sha(p.resolve()) for p in sorted(path.iterdir()) if p.is_file() or p.is_symlink()}
sizes = {p.name: p.resolve().stat().st_size for p in path.iterdir()}
if "--write-manifest" in sys.argv:
    man["base"]["files"] = files
    man["base"]["bytes"] = sum(sizes.values())
    man["base"]["note"] = f"hashes recorded from a complete download of revision {config.BASE_REVISION}"
    man_path.write_text(json.dumps(man, indent=1))
    print(f"manifest written: {len(files)} files, {sum(sizes.values())/1e9:.2f} GB")
    sys.exit(0)
want = man["base"].get("files") or {}
if not want:
    print("Model downloaded. No hash list is recorded yet, so file integrity was not checked.")
    sys.exit(0)
bad = [k for k, v in want.items() if files.get(k) != v]
if bad and not os.environ.get("STUDIO_HEALED"):
    # self repair: remove only the damaged files and download them again, with no action needed from the person
    print("Some model files are damaged (" + ", ".join(bad) + "). Repairing them automatically.", flush=True)
    for k in bad:
        f = path / k
        try:
            real = f.resolve()
            f.unlink()
            real.unlink()
        except OSError:
            pass
    os.environ["STUDIO_HEALED"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)
if bad:
    print("Some model files do not match the expected checksums: " + ", ".join(bad) + ". Delete the model cache folder and start Studio again to re-download.")
    sys.exit(3)
print(f"Base model verified ({len(want)} files, {sum(sizes.values())/1e9:.2f} GB, {time.time()-t0:.0f}s).")
