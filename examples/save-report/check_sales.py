"""Run with Python, Streamlit 1.69.0 and an original v4 or v5 ZIP."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def check(archive, folder):
    script = Path(__file__).with_name("prepare_sales.py")
    source = folder / "sales data.csv"
    report = folder / "my report"

    def prepare(target=report, kit=archive, *, reject=False):
        run = subprocess.run(
            [sys.executable, "-ISB", script, kit, source, target],
            capture_output=True, timeout=15,
        )
        assert (run.returncode != 0) == reject, run.stderr
        assert b"private-label" not in run.stdout + run.stderr

    valid = '\ufeffitem,total_cents\r\n"private-label, café",005\r\n"two\nlines",9\r\n'.encode()
    for bad in (
        b"", b"total_cents\n", b"price\n5\n", b"total_cents,total_cents\n1,2\n",
        b"total_cents\n5,6\n", b'total_cents\n"5\n', b"total_cents\n-1\n",
        b"total_cents\n=private-label\n", b"total_cents\n1.5\n", b"\xff",
        b"x" * (2**20 + 1), b"total_cents\n50\n" + b"0\n" * 32762,
    ):
        source.write_bytes(bad)
        prepare(reject=True)
        assert not report.exists()

    # Exact 64 KiB payload. Adding one digit above must fail.
    source.write_bytes(b"total_cents\n5\n" + b"0\n" * 32762)
    prepare(folder / "boundary")
    source.write_bytes(valid)
    prepare(kit=source, reject=True)
    assert not report.exists()
    prepare()
    assert source.read_bytes() == valid
    assert not (report / "report.sqlite").exists()
    snapshot = {p: p.read_bytes() for p in report.rglob("*") if p.is_file()}
    assert all(b"private-label" not in data for data in snapshot.values())
    source.write_bytes(b"total_cents\n7\n")
    prepare(reject=True)
    assert all(p.read_bytes() == data for p, data in snapshot.items())
    source.unlink()
    (report / "expected.json").write_bytes(b'{"sales":14}')
    subprocess.run(
        [sys.executable, "-EB", "check_save.py", "--expect", "expected.json"],
        cwd=report, timeout=60, check=True,
    )
    assert not (report / "report.sqlite").exists()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Run python3 -ISB check_sales.py REPORT_ZIP")
    with TemporaryDirectory() as temp:
        check(Path(sys.argv[1]), Path(temp))
    print("Sales CSV checked with the original file removed.")
