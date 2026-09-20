import os
import sys

# Ensure monitoring-agent root directory is first on sys.path for test discovery
agent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if agent_dir in sys.path:
    sys.path.remove(agent_dir)
sys.path.insert(0, agent_dir)

# Clear any cached top-level modules from other packages (e.g. backend/app/models)
for mod_name in list(sys.modules.keys()):
    if mod_name in ("models", "core", "monitors", "logger") or any(mod_name.startswith(p + ".") for p in ("models", "core", "monitors", "logger")):
        del sys.modules[mod_name]

