"""Build both bundled engines for the target architecture, outside the data volume."""

import hashlib
import subprocess
import tarfile
import tempfile
from pathlib import Path

from app.utils.nginx_source import configure_command, hide_server_signature


def build(archive: Path, destination: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(archive, "r:gz") as package:
            package.extractall(tmp, filter="data")
        source, = (p for p in Path(tmp).iterdir() if p.is_dir())
        hide_server_signature(source)
        subprocess.run(configure_command(destination), cwd=source, check=True)
        subprocess.run(["make", "-j4"], cwd=source, check=True)
        subprocess.run(["make", "install"], cwd=source, check=True)
    binary = destination / "sbin/nginx"
    subprocess.run(["strip", "--strip-unneeded", binary], check=True)
    subprocess.run([binary, "-t", "-p", f"{destination}/"], check=True)
    for log in (destination / "logs").glob("*.log"):
        log.unlink()
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    destination.with_suffix(destination.suffix + ".sha256").write_text(digest)


if __name__ == "__main__":
    for engine in ("nginx", "tengine"):
        archive, = Path("default-nginx").glob(f"{engine}-*.tar.gz")
        version = archive.name.removesuffix(".tar.gz").removeprefix("nginx-")
        build(archive, Path("/opt/engines") / version)
