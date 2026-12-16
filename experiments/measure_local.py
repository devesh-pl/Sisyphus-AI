"""Own one native llama.cpp process, verify weights and record cold-start and memory metrics."""
import hashlib
import json
import os
import platform
import socket
import subprocess
from http.client import HTTPConnection
from time import monotonic, sleep

from backend.config import ROOT
from experiments.navigation import main as navigate

WEIGHTS = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
DIGEST = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"


def swap():
    """Return the macOS system-wide swap snapshot, including units."""
    return subprocess.check_output(["sysctl", "-n", "vm.swapusage"], text=True).strip()


def main():
    """Start a single model and reap it with wait4 so peak RSS belongs to that process."""
    model = ROOT / "data/models" / WEIGHTS
    with model.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != DIGEST:
            raise ValueError("Weights do not match the selected release")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 8766))
    args = ["llama-server", "-m", str(model), "--host", "127.0.0.1", "--port", "8766",
            "--alias", "qwen-navigation", "-c", "1024", "-np", "1"]
    report = {"model": WEIGHTS, "sha256": DIGEST, "size_bytes": model.stat().st_size,
              "platform": platform.platform(), "swap_before": swap(), "server_args": args[3:],
              "runtime": subprocess.check_output(["brew", "list", "--versions", "llama.cpp"], text=True).strip()}
    started = monotonic()
    server = subprocess.Popen(args)
    try:
        while monotonic() - started < 90:
            if server.poll() is not None:
                raise RuntimeError("llama-server exited during startup")
            connection = HTTPConnection("127.0.0.1", 8766, timeout=2)
            try:
                connection.request("GET", "/health")
                if connection.getresponse().status == 200:
                    break
            except OSError:
                pass
            finally:
                connection.close()
            sleep(.2)
        else:
            raise TimeoutError("Model did not become ready")
        report["startup_seconds"] = round(monotonic() - started, 4)
        run = navigate()
        report["swap_before_shutdown"] = swap()
    finally:
        if server.returncode is None:
            server.terminate()
            _, status, usage = os.wait4(server.pid, 0)
            server.returncode = os.waitstatus_to_exitcode(status)
            report["peak_server_rss_bytes_macos"] = usage.ru_maxrss
    (run / "resources.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
