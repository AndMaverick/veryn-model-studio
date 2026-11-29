import json, os, pathlib, sys, tempfile, threading, urllib.request
import pytest
HOME = tempfile.mkdtemp(prefix="studio-test-")
os.environ["STUDIO_HOME"] = HOME
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from studio import server, engine  # noqa
from scripted_backend import ScriptedBackend, ScriptedInterpBackend  # noqa
from chat_fixtures import READINGS  # noqa


@pytest.fixture(scope="session")
def base():
    be = ScriptedBackend()
    srv = server.make_server(engine.Engine(be), "127.0.0.1", 0, interp_engine=engine.Engine(ScriptedInterpBackend(READINGS)))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}"
    srv.shutdown()


def call(base, path, body=None, headers=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, headers=headers or {})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
