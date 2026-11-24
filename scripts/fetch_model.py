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
try:
    from huggingface_hub import snapshot_download
    path = pathlib.Path(snapshot_download(config.BASE_REPO, revision=config.BASE_REVISION))
except Exception as e:
    print(f"The base model could not be downloaded ({type(e).__name__}). Check the internet connection. Studio will resume where it stopped next time you start it.")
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
if bad:
    print("Some model files do not match the expected checksums: " + ", ".join(bad) + ". Delete the model cache folder and start Studio again to re-download.")
    sys.exit(3)
print(f"Base model verified ({len(want)} files, {sum(sizes.values())/1e9:.2f} GB, {time.time()-t0:.0f}s).")
