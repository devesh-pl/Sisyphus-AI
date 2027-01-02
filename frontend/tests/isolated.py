"""Launch disposable browser regression services without touching the evaluator's live session."""

import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen


def main():
    root = Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory() as temp, socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        base = f"http://127.0.0.1:{port}"
        env = os.environ | {
            "SISYPHUS_PORT": str(port),
            "SISYPHUS_DB": temp + "/db",
            "SISYPHUS_LAB_OUTPUT": temp + "/episodes",
            "LAB_URL": base,
            "LAB_CAPTURE": "0",
        }
        server = subprocess.Popen(
            [sys.executable, "-m", "backend.app"], cwd=root, env=env
        )
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Temporary backend exited")
                try:
                    with urlopen(base + "/api/health", timeout=0.5) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Temporary backend unavailable")
            subprocess.run([sys.executable,"-m","research.dataset","import"],cwd=root,env=env,check=True)
            subprocess.run([sys.executable,"-m","diagnosis.store"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/phase10e.mjs"],cwd=root,env=env,check=True)
            if os.environ.get("PHASE11_BROWSER") == "1":
                subprocess.run(["node","frontend/tests/phase11.mjs"],cwd=root,env=env,check=True)
            if os.environ.get("PHASE10E_COMPLETION_BROWSER") == "1":
                subprocess.run(["node","frontend/tests/phase10e_completion.mjs"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/phase10d.mjs"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/phase10c.mjs"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/timing.mjs"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/pilot.mjs"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/diagnosis.mjs"],cwd=root,env=env,check=True)
            subprocess.run(["node","frontend/tests/dataset.mjs"],cwd=root,env=env,check=True)
            subprocess.run(
                ["node", "frontend/tests/browser.mjs"], cwd=root, env=env, check=True
            )
        finally:
            server.terminate()
            server.wait(timeout=30)


if __name__ == "__main__":
    main()
