"""python3 -ISB examples/march/build.py WORKER_WHEEL NEW_OUTPUT_DIRECTORY"""

import hashlib
import io
import os
from pathlib import Path
import stat
import sys
import zipfile

ROOT = "streamlit-march"
LIMIT = 100 * 1024
COMPONENT = {
    "LICENSE": "6c6840c754b5c4761f075ec47b8578668fd07f85833f5f655e8849c0b0fcb984",
    "app_report.py": "bb5fd6f48ac43a0c73dfb7a2a7780245198b6a79d7f7fddedd6eb714d5236f69",
    "requirements.txt": "e76194ac650dfd27cb7d7a8b7919a0328af157dc8816a39e50c842a5a65336a0",
    "worker_receipt.py": "250f3fd91055d7d1bb25651dbcb0cef750f0f19b2fb53c4df2527947115c47d9",
}
KIT = {
    "START.md": "ac4fe2e35b1decbb0d67de9e13835be7094f882c4322c8ee89f9e10779d1c06f",
    "exercise.py": "296976c7d609edb2bd391a4b03e9bd96fbb60d7d4b2f9c5bf2c6ce6e4d72e960",
    "view.py": "4d7758fccc5da3edd6bce323c8e2550b05fe32e20ab7edb455ffe5ab00693e3e",
}
WHEEL = "b98ca667c48d3000dc0000b0ea98b3fd9a1c6f4d82e5fd43765f811a21327ea4"


def read(path, sha):
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f"Refuse symlink: {path}")
    meta = path.stat()
    if not stat.S_ISREG(meta.st_mode) or not 0 < meta.st_size < LIMIT:
        raise ValueError(f"Expected a small file: {path}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"Unreviewed input: {path}")
    return data


def sums(files):
    return "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                   for name, data in sorted(files.items())).encode()


def build(wheel, output):
    kit = Path(__file__).absolute().parent
    source = kit.parents[1]
    files = {name: read(source / name, sha) for name, sha in COMPONENT.items()}
    files.update({name: read(kit / name, sha) for name, sha in KIT.items()})
    # The kit puts the reader, component and license beside START.md.
    files["START.md"] = files["START.md"].replace(b"](../../", b"](")
    with zipfile.ZipFile(io.BytesIO(read(wheel, WHEEL))) as archive:
        for name in ("__init__.py", "jobs.py", "calculation.py"):
            files[f"report_jobs/{name}"] = archive.read("first_worker/app_jobs/" + name)
        files["report_jobs/LICENSE"] = archive.read(
            "primitive_fastapi_forecast_demo-0.0.5.dist-info/licenses/LICENSE"
        )
    files["SHA256SUMS"] = sums(files)
    if sum(map(len, files.values())) >= LIMIT:
        raise ValueError("Kit exceeds size limit")
    output.mkdir(mode=0o700)
    target = output / f"{ROOT}.zip"
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_STORED, allowZip64=False) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(f"{ROOT}/{name}", date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data)
    with zipfile.ZipFile(target) as z:
        if z.namelist() != [f"{ROOT}/{name}" for name in sorted(files)]:
            raise ValueError("Unexpected inventory")
        for name, data in files.items():
            if z.read(f"{ROOT}/{name}") != data:
                raise ValueError(f"Changed bytes: {name}")
    packed = target.read_bytes()
    if len(packed) >= LIMIT:
        raise ValueError("Archive exceeds size limit")
    digest = sums({target.name: packed})
    with (output / "SHA256SUMS").open("xb") as handle:
        handle.write(digest)
    print(len(files), "regular files,", len(packed), "bytes")
    print(digest.decode(), end="")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    os.umask(0o077)
    build(*map(Path, sys.argv[1:]))
