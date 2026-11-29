"""TEST ONLY: start Studio on the scripted stand-in backend (no model). Used for UI smoke tests."""
import os, sys, tempfile
os.environ.setdefault("STUDIO_HOME", tempfile.mkdtemp(prefix="studio-ui-"))
os.environ["STUDIO_PORT"] = sys.argv[1] if len(sys.argv) > 1 else "8799"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import server, engine  # noqa
from scripted_backend import ScriptedBackend, ScriptedInterpBackend  # noqa
from chat_fixtures import READINGS  # noqa
srv = server.make_server(engine.Engine(ScriptedBackend()), "127.0.0.1", int(os.environ["STUDIO_PORT"]), interp_engine=engine.Engine(ScriptedInterpBackend(READINGS)))
print("scripted server on", srv.server_address, flush=True)
srv.serve_forever()
