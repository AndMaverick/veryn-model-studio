"""Plain JSON file storage under the data folder. Everything is readable and portable."""
import json, os, pathlib, threading, time, uuid
from . import config

_lock = threading.Lock()


def new_id(prefix):
    return f"{prefix}-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"


def write(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with _lock:
        tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False))
        os.replace(tmp, path)


def read(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except Exception:
        return default


def list_dir(d, newest_first=True):
    d = pathlib.Path(d)
    items = []
    for p in sorted(d.glob("*.json"), reverse=newest_first):
        o = read(p)
        if o is not None:
            items.append(o)
    return items


def collection(name):
    return config.HOME / name
