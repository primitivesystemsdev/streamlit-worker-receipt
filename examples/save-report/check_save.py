"""Exercise the unmodified example with AppTest and a disposable database."""

import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

import saved_report as report
from report_jobs.jobs import Jobs


def session():
    return AppTest.from_file(str(Path(__file__).with_name("page.py"))).run(timeout=10)


def check(app, label):
    assert not app.exception and not app.error and not app.button
    assert len(app.download_button) == (1 if label == "Complete" else 0)
    control, = app.get("bidi_component")
    assert json.loads(control.proto.json)["label"] == label


def exercise(folder):
    jobs = Jobs(folder / "test.sqlite")
    jobs.init()

    def lost_reply(*args):
        Jobs.submit(jobs, *args)
        raise sqlite3.OperationalError("Simulate a lost reply after committing")

    with (
        patch.object(report, "jobs", jobs),
        patch.object(jobs, "submit", side_effect=lost_reply) as save,
    ):
        app = session()
        app.button[0].click().run(timeout=10)
        assert app.error and not app.exception and not app.get("bidi_component")
        assert not app.download_button
        before = jobs.path.read_bytes()
        check(app.run(timeout=10), "Pending")
        check(session(), "Pending")
        assert jobs.path.read_bytes() == before

        report.work()
        before = jobs.path.read_bytes()
        with patch.object(st, "download_button", wraps=st.download_button) as download:
            reopened = session()
        download.assert_called_once_with(
            "Download report", b'{"minimumInvoices":2}', file_name="my-report.json",
            mime="application/json", on_click="ignore",
        )
        check(reopened, "Complete")
        assert json.loads(reopened.json[0].value) == {"minimumInvoices": 2}
        with patch.object(report, "INPUT", {"payment": 125, "invoices": [125]}):
            changed = session()
            assert changed.error and not changed.exception and not changed.json
            assert not changed.button and not changed.download_button
        assert jobs.path.read_bytes() == before
        save.assert_called_once()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    st.config.set_option("browser.gatherUsageStats", False)
    with TemporaryDirectory() as temp:
        exercise(Path(temp).resolve())
    print("One save, lost reply, recovered pending and complete. Changed input blocked.")
