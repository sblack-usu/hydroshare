"""One ingress per instance. All other listeners are local to the Cloud Run instance."""

import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.parse import quote

role = sys.argv[1]
env = os.environ
if env.get("STORAGE_EMULATOR_HOST") and (
    env.get("K_SERVICE") or env.get("CLOUD_RUN_WORKER_POOL")
):
    raise RuntimeError("Local emulator only")
if len(sys.argv) == 2 and role in ("web", "worker"):
    password = quote(env.pop("REDIS_PASSWORD"), safe="")
    env["CELERY_BROKER_URL"] = (
        f"redis://:{password}@{env['REDIS_HOST']}:{env['REDIS_PORT']}/0"
    )
if role == "worker":
    env["SIGN_KEY"] = secrets.token_hex(32)
    os.execvp(
        "celery",
        [
            "celery",
            "-A",
            "repository_api.replay:app",
            "worker",
            "-Q",
            "s3_events,extract",
            "--pool=solo",
            "--concurrency=1",
            "--beat",
            "--schedule=/tmp/beat",
            "--loglevel=WARNING",
        ],
    )
if role not in ("web", "s3"):
    raise ValueError("Invalid service")
if len(sys.argv) == 4:
    from importlib import import_module
    import uvicorn
    from anyio import to_thread

    app = import_module("repository_api." + sys.argv[2]).app

    async def limit_threads():
        to_thread.current_default_thread_limiter().total_tokens = 4

    app.add_event_handler("startup", limit_threads)
    uvicorn.run(app, port=int(sys.argv[3]), access_log=False, log_level="warning")
    sys.exit(0)

children = []
ports = {"auth": 8001, "gateway": 9000}
if role == "web":
    ports["main"] = 8000
for name, port in ports.items():
    child = dict(
        env, PYTHONPATH="/repo:" + ("/app" if name == "gateway" else "/repo/hs_s3_auth")
    )
    children.append(
        subprocess.Popen(
            [sys.executable, "start.py", role, name, str(port)],
            env=child,
        )
    )
waiting = set(ports.values())
if role == "web":
    waiting.add(8081)
deadline = time.monotonic() + 200
while waiting:
    if any(p.poll() is not None for p in children) or time.monotonic() > deadline:
        sys.exit("Startup failed")
    for port in list(waiting):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                waiting.remove(port)
        except OSError:
            pass
    time.sleep(0.2)
command = (
    ["sh", "s3-edge.sh"]
    if role == "s3"
    else ["nginx", "-c", str(Path("router.conf").absolute()), "-g", "daemon off;"]
)
children.append(subprocess.Popen(command))
while all(p.poll() is None for p in children):
    time.sleep(0.5)
sys.exit("Listener exited")
