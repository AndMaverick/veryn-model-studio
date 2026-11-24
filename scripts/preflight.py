#!/usr/bin/env python3
"""Plain English readiness check. Exit 0 = ready to continue, 1 = something must be fixed first."""
import json, os, platform, shutil, socket, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path(os.environ.get("STUDIO_HOME", pathlib.Path.home() / "Veryn Model Studio Data"))
PORT = int(os.environ.get("STUDIO_PORT", "8765"))
problems, notes = [], []


def free_gb(p):
    p = pathlib.Path(p)
    while not p.exists():
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


if os.environ.get("STUDIO_ALLOW_NON_APPLE") != "1":
    if sys.platform != "darwin":
        problems.append("Studio runs the model on a Mac with Apple silicon (M1 or newer). This computer is not a Mac, so the model cannot run here.")
    elif platform.machine() != "arm64":
        problems.append("This Mac has an Intel processor. The model needs Apple silicon (M1 or newer).")
    else:
        try:
            ram = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"]).strip()) / 1e9
            notes.append(f"{ram:.0f} GB memory")
            if ram < 8:
                problems.append(f"This Mac has {ram:.0f} GB of memory. The model needs about 4 GB free; 8 GB or more is recommended.")
        except Exception:
            pass
        v = platform.mac_ver()[0]
        if v and int(v.split(".")[0]) < 13:
            problems.append(f"macOS {v} is too old. Update to macOS 13 or newer.")
hf = pathlib.Path(os.environ.get("HF_HOME", pathlib.Path.home() / ".cache" / "huggingface")) / "hub" / "models--mlx-community--Ministral-3-3B-Instruct-2512-4bit"
need_gb = 4 if hf.exists() else 8
g = free_gb(HOME)
if g < need_gb:
    problems.append(f"Only {g:.1f} GB of disk space is free. Studio needs about {need_gb} GB for the first launch. Free some space and start again.")
s = socket.socket()
s.settimeout(0.5)
busy = s.connect_ex(("127.0.0.1", PORT)) == 0
s.close()
if busy:
    try:
        import urllib.request
        h = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=2).read())
        notes.append("Studio is already running")
        print("ALREADY_RUNNING")
    except Exception:
        problems.append(f"Port {PORT} is used by another program. Close it, or start Studio with STUDIO_PORT set to a different number.")
if problems:
    print("Studio cannot start yet:\n- " + "\n- ".join(problems))
    sys.exit(1)
print("Ready. " + "; ".join(notes) + f"; {g:.0f} GB free")
