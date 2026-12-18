"""Run the built demo with a disposable database and clean up on every exit."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen


def main():
    frontend = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as directory:
        env = dict(os.environ, WARMREACH_DB=str(Path(directory) / "test.sqlite3"), DEMO_PORT="8766")
        server = subprocess.Popen([sys.executable, "-m", "backend.demo"], cwd=frontend.parent, env=env)
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError("Test server exited")
                try:
                    with urlopen("http://127.0.0.1:8766/api/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError("Test server did not start")
            return subprocess.call(["node", "node_modules/@playwright/test/cli.js", "test",
                                    "--reporter=list"], cwd=frontend)
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    sys.exit(main())
