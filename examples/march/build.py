"""python3 -ISB examples/march/build.py WORKER_WHEEL NEW_OUTPUT_DIRECTORY [--save-report]"""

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
    "worker_receipt.py": "749f5cf5dd1dc87d404fc0c471d40a544399a3e2533927944917e6174784862a",
}
KIT = {
    "START.md": "ac4fe2e35b1decbb0d67de9e13835be7094f882c4322c8ee89f9e10779d1c06f",
    "exercise.py": "296976c7d609edb2bd391a4b03e9bd96fbb60d7d4b2f9c5bf2c6ce6e4d72e960",
    "view.py": "4d7758fccc5da3edd6bce323c8e2550b05fe32e20ab7edb455ffe5ab00693e3e",
}
SAVE_REPORT = {
    "START.md": "4c1351b47e298fbe8952b7ae332b643de1eae1d13037de2a9e3c0fb113aacd19",
    "check_save.py": "d358bd6bbdfd31b755afa002b0d972c2b1104b3029aafd1a134341f6ece1b924",
    "page.py": "428fd6159aa727c5ca2a3c939f90c2558bbf4fa75561b49901ea4e955d19d31d",
    "saved_report.py": "1cac8fd10a1239713eab807430b84d7b3dcd76e222e561e7af6528cab7eb8477",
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


def source_files(save_report):
    kit = Path(__file__).absolute().parent
    source = kit.parents[1]
    if save_report:
        files = {name: read(source / name, COMPONENT[name])
                 for name in ("LICENSE", "requirements.txt", "worker_receipt.py")}
        report = source / "examples" / "save-report"
        files.update({name: read(report / name, sha) for name, sha in SAVE_REPORT.items()})
        return files
    files = {name: read(source / name, sha) for name, sha in COMPONENT.items()}
    files.update({name: read(kit / name, sha) for name, sha in KIT.items()})
    # The kit puts the reader, component and license beside START.md.
    files["START.md"] = files["START.md"].replace(b"](../../", b"](")
    return files


def build(wheel, output, *, save_report=False):
    files = source_files(save_report)
    with zipfile.ZipFile(io.BytesIO(read(wheel, WHEEL))) as archive:
        for name in ("__init__.py", "jobs.py", "calculation.py"):
            files[f"report_jobs/{name}"] = archive.read("first_worker/app_jobs/" + name)
        files["report_jobs/LICENSE"] = archive.read(
            "primitive_fastapi_forecast_demo-0.0.5.dist-info/licenses/LICENSE"
        )
    pack(files, output, "streamlit-save-report" if save_report else ROOT)


def pack(files, output, root):
    files["SHA256SUMS"] = sums(files)
    if sum(map(len, files.values())) >= LIMIT:
        raise ValueError("Kit exceeds size limit")
    output.mkdir(mode=0o700)
    target = output / f"{root}.zip"
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_STORED, allowZip64=False) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(f"{root}/{name}", date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data)
    with zipfile.ZipFile(target) as z:
        if z.namelist() != [f"{root}/{name}" for name in sorted(files)]:
            raise ValueError("Unexpected inventory")
        for name, data in files.items():
            if z.read(f"{root}/{name}") != data:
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
    if len(sys.argv) < 3 or sys.argv[3:] not in ([], ["--save-report"]):
        raise SystemExit(__doc__)
    os.umask(0o077)
    build(Path(sys.argv[1]), Path(sys.argv[2]), save_report=len(sys.argv) == 4)
