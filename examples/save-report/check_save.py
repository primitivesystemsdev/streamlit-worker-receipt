"""Check a local report with Streamlit AppTest or match invoices with Python alone."""

import argparse
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from report_jobs.jobs import Jobs, encode

# March kit's original report_jobs/calculation.py. Skip edited app code.
MARCH = "c30f883cd0d825adebbfa73f635be3e89ac3d5fa3bfb42c727e70d6f8bd30407"


def unique_keys(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise SystemExit("Use each field and invoice ID only once.")
    return value


def read_fixture(path):
    try:
        if not path.is_file():
            raise ValueError
        with path.open("rb") as file:
            data = file.read(4097)
        if len(data) > 4096:
            raise ValueError
        fixture = json.loads(data.decode(), object_pairs_hook=unique_keys)
    except (OSError, ValueError, RecursionError):
        raise SystemExit("Use a UTF-8 JSON file up to 4 KiB.") from None
    if type(fixture) is not dict or fixture.keys() != {"payment", "invoices"}:
        raise SystemExit("Supply only payment and invoices.")
    payment, invoices = fixture["payment"], fixture["invoices"]
    if type(invoices) is not dict or not 1 <= len(invoices) <= 16:
        raise SystemExit("Supply an object with 1 to 16 synthetic invoice IDs.")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", key) for key in invoices):
        raise SystemExit("Use short synthetic IDs with letters, digits, _ or -.")
    if any(type(n) is not int or not 1 <= n <= 250_000 for n in [payment, *invoices.values()]):
        raise SystemExit("Use whole cents from 1 to 250000.")
    return payment, invoices


def minimum_ids(payment, invoices):
    # Check the count independently, keeping invoices with equal amounts distinct.
    for size in range(1, len(invoices) + 1):
        matches = (
            group for group in combinations(invoices, size)
            if sum(invoices[key] for key in group) == payment
        )
        ids = next(matches, None)
        if ids is not None:
            if next(matches, None) is not None:
                raise SystemExit("Multiple minimum matches. No IDs selected.")
            return list(ids)
    return []


def match(path):
    payment, invoices = read_fixture(path)
    with TemporaryDirectory() as temp:
        jobs = Jobs(Path(temp).resolve() / "test.sqlite")
        if jobs.revision != MARCH:
            raise SystemExit("Use a fresh copy of the March invoice calculation.")
        jobs.init()
        batch = {"payment": payment, "invoices": list(invoices.values())}
        pending = jobs.submit(1, "match", batch)
        jobs.work_request(1, "match")
        saved = jobs.read(1, "match")

    ids = minimum_ids(payment, invoices)
    count = len(ids) or None
    expected = {**pending, "state": "succeeded", "result": {"minimumInvoices": count}}
    if saved is None or encode(saved) != encode(expected):
        raise SystemExit("Saved answer did not match the fixture.")
    return {"minimumInvoices": count, "matchedInvoiceIds": ids}


def session(*, embedded=False):
    from streamlit.testing.v1 import AppTest

    if embedded:
        return AppTest.from_string(
            'import streamlit as st\n'
            'from page import render_report\n'
            'st.title("Accounts")\n'
            'render_report()\n'
        ).run(timeout=10)
    return AppTest.from_file(str(Path(__file__).with_name("page.py"))).run(timeout=10)


def check(app, label):
    assert not app.exception and not app.error and not app.button
    assert len(app.download_button) == (1 if label == "Complete" else 0)
    control, = app.get("bidi_component")
    assert json.loads(control.proto.json)["label"] == label


def exercise(folder, expected):
    import streamlit as st

    import saved_report as report

    st.config.set_option("browser.gatherUsageStats", False)
    # Rehearse the button's exact command without the app's site-packages.
    # Give the worker only its source and a fresh queue beside it.
    source = Path(__file__).resolve().parent
    worker = folder / "worker"
    worker.mkdir()
    (worker / "report_jobs").mkdir()
    shutil.copyfile(source / "saved_report.py", worker / "saved_report.py")
    for name in ("__init__.py", "jobs.py", "calculation.py"):
        shutil.copyfile(source / "report_jobs" / name, worker / "report_jobs" / name)
    jobs = Jobs(worker / "report.sqlite")
    jobs.init()

    def lost_reply(*args):
        Jobs.submit(jobs, *args)
        raise sqlite3.OperationalError("Simulate a lost reply after committing")

    with (
        patch.object(report, "jobs", jobs),
        patch.object(jobs, "submit", side_effect=lost_reply) as save,
    ):
        # The CSV fits in 64 KiB until JSON escapes the accents and newlines.
        with patch.object(report, "INPUT", {"csv": "café,1\n" * 5500}):
            oversized = session(embedded=True)
            assert not oversized.exception and len(oversized.error) == 1
            assert "64 KiB" in oversized.error[0].value
            assert not oversized.button and not oversized.code and not oversized.json
            save.assert_not_called()
            assert report.read() is None

        standalone = session()
        before_click = standalone.code[0].value
        app = session(embedded=True)
        assert not app.exception and not app.error and len(app.button) == 1
        assert [title.value for title in app.title] == ["Accounts"]
        app.run(timeout=10)
        assert not app.exception and not app.error and len(app.button) == 1
        assert app.code[0].value == before_click
        save.assert_not_called()
        assert report.read() is None
        app.button[0].click().run(timeout=10)
        assert app.error and not app.exception and not app.get("bidi_component")
        assert not app.download_button
        # The tab closed before Pending appeared. Only the pre-click command survived.
        prefix, token = before_click.rsplit(" ", 1)
        assert prefix == 'python3 -EBS "${report_dir:?}/saved_report.py" wait-checked'

        def terminal_status():
            reply = subprocess.run(
                [sys.executable, "-EBS", "saved_report.py", "status-checked", token],
                cwd=worker, stdin=subprocess.DEVNULL, capture_output=True, timeout=10,
            )
            assert reply.returncode == 0, "Could not check the saved report from the terminal."
            return json.loads(reply.stdout)

        before = jobs.path.read_bytes()
        assert terminal_status() == {"state": "pending"}
        assert jobs.path.read_bytes() == before
        check(app.run(timeout=10), "Pending")
        reopened = session()
        check(reopened, "Pending")
        command = reopened.code[0].value
        prefix = 'python3 -EBS "${report_dir:?}/saved_report.py" work-checked '
        assert command == app.code[0].value
        assert command == prefix + report.report_check(report.read())
        assert before_click == command.replace(" work-checked ", " wait-checked ")
        check_value = command.removeprefix(prefix)
        assert report.status(check_value) == {"state": "pending"}
        assert jobs.path.read_bytes() == before

        # Another exercise can have the same ID, input and calculation.
        other_jobs = Jobs(folder / "other.sqlite")
        other_jobs.init()
        other_jobs.submit(report.OWNER, report.REPORT, report.INPUT)
        other_before = other_jobs.path.read_bytes()
        with patch.object(report, "jobs", other_jobs):
            for action in (report.status, report.work, report.wait_for_save):
                try:
                    action(check_value)
                except SystemExit as error:
                    assert "Different report" in str(error)
                else:
                    raise AssertionError("Accepted the other report.")
        assert other_jobs.path.read_bytes() == other_before

        pickup = subprocess.run(
            [sys.executable, "-EBS", "saved_report.py", "work-checked", check_value],
            cwd=worker, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if pickup.returncode:
            raise SystemExit(
                "The separate worker failed on the temporary report. Check the calculation "
                "and input. Use only the standard library in calculation.py. "
                "The worker runs with -S, without installed packages."
            )
        before = jobs.path.read_bytes()
        with patch.object(st, "download_button", wraps=st.download_button) as download:
            reopened = session()
        check(reopened, "Complete")
        check(session(embedded=True), "Complete")
        assert not reopened.code
        shown = json.loads(reopened.json[0].value)
        assert encode(shown) == expected, "Unexpected saved answer."
        assert terminal_status() == report.status(check_value) == {"state": "succeeded", "result": shown}
        download.assert_called_once_with(
            "Download report", expected.encode("utf-8"), file_name="my-report.json",
            mime="application/json", on_click="ignore",
        )
        other = {"changed": True}
        if report.INPUT == other:
            other["changed"] = False
        with patch.object(report, "INPUT", other):
            changed = session()
            assert changed.error and not changed.exception and not changed.json
            assert not changed.button and not changed.download_button
        assert jobs.path.read_bytes() == before
        save.assert_called_once()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--match", type=Path, help="Check a synthetic invoice fixture without Streamlit"
    )
    mode.add_argument(
        "--expect", type=Path, help="Expected result as a JSON file (default: sample invoices)"
    )
    args = parser.parse_args()
    if args.match is not None:
        print(encode(match(args.match)))
        raise SystemExit
    expected = '{"minimumInvoices":2}'
    if args.expect is not None:
        try:
            answer = args.expect.read_text(encoding="utf-8")
            expected = encode(json.loads(answer, object_pairs_hook=unique_keys))
        except (OSError, ValueError, RecursionError):
            parser.error("Expected a file with a nonempty JSON object up to 64 KiB.")
    with TemporaryDirectory() as temp:
        exercise(Path(temp).resolve(), expected)
    print("One save, lost reply, recovered pending and complete. Changed input blocked.")
