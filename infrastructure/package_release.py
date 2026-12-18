"""Package the current production build and Linux CPython 3.12 dependencies."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def package(deps):
    dist = ROOT / "frontend" / "dist"
    if not (dist / "sw.js").is_file() or not (dist / "index.html").is_file():
        raise SystemExit("Run npm ci and npm run build in frontend first.")
    if not (deps / "mangum").is_dir():
        raise SystemExit("Lambda dependencies missing.")
    output = ROOT / "build" / "warmreach.zip"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for path in sorted(deps.rglob("*")):
            parts = path.relative_to(deps).parts
            if not path.is_file() or "__pycache__" in parts or parts[0] in {"Scripts", "bin"}:
                continue
            if path.suffix.lower() in {".dll", ".exe", ".pyd"}:
                raise ValueError("Non-Linux dependency in bundle")
            archive.write(path, path.relative_to(deps))
        for path in (ROOT / "backend/app").glob("*.py"):
            archive.write(path, "app/" + path.name)
        archive.write(ROOT / "backend/lambda_handler.py", "lambda_handler.py")
        for path in sorted(dist.rglob("*")):
            if path.is_file() and path.suffix in {".html", ".webmanifest", ".svg", ".css", ".js"}:
                archive.write(path, "public/" + path.relative_to(dist).as_posix())
    with ZipFile(output) as archive:
        if archive.testzip() or sum(f.file_size for f in archive.infolist()) > 250 * 1024**2:
            raise ValueError("Corrupt or oversized Lambda archive")
    print(output.name, output.stat().st_size, sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--linux-deps", type=Path)
    args = parser.parse_args()
    if args.linux_deps:
        package(args.linux_deps)
    else:
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable, "-m", "pip", "install", "--target", directory,
                            "--only-binary=:all:", "--platform", "manylinux2014_x86_64",
                            "--platform", "manylinux_2_28_x86_64", "--implementation", "cp",
                            "--python-version", "3.12", "--abi", "cp312", "--no-compile",
                            "-r", str(ROOT / "backend/requirements.txt")], check=True)
            package(Path(directory))
