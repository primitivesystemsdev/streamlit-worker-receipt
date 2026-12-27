"""Two shops, one report ID. All writes go to a disposable SQLite queue."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from app_report import read_report
from report_jobs.jobs import Jobs


def app_test(path):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    if st.__version__ != "1.69.0":
        raise SystemExit("For --streamlit use the version in requirements.txt.")
    st.config.set_option("browser.gatherUsageStats", False)
    # Only this test supplies synthetic grants. No session value authorizes real data.
    app = AppTest.from_string("""
import streamlit as st
from view import march_report

def synthetic_grant(key):
    assert key == "march"
    return st.session_state.fixture

march_report(st.session_state.database, synthetic_grant)
""")
    app.session_state.database = path
    return app


def check(path, app, step, grant, expected):
    before = path.read_bytes()
    saved = read_report(path, grant[0], "march", grant[1]) if grant else None
    assert saved == expected, step
    if app is not None:
        app.session_state.fixture = grant
        app.run(timeout=10)
        assert not app.exception and not app.error and not app.warning, step
        controls = [json.loads(c.proto.json) for c in app.get("bidi_component")]
        if expected is None:
            assert not controls and not app.markdown, step
            assert [i.value for i in app.info] == ["This report is unavailable."], step
        else:
            assert not app.info and len(controls) == 1, step
            pending = expected["state"] == "pending"
            control = controls[0]
            assert control["label"] == ("Pending" if pending else "Complete"), step
            assert control["delay"] == (10 if pending else None), step
            assert [m.value for m in app.markdown] == ([] if pending else [expected["result"]]), step
    assert path.read_bytes() == before, step
    print(step, "->", expected.get("result", "Pending") if expected else "Unavailable")


def exercise(path, render):
    jobs = Jobs(path)
    jobs.init()
    a, b = 1, UUID(int=1)
    first = jobs.submit(a, "march", {"payment": 125, "invoices": [50, 75]})
    second = jobs.submit(b, "march", {"payment": 125, "invoices": [125]})
    app = app_test(path) if render else None
    check(path, app, "Shop A", (a, first), {"state": "pending"})

    worker = Jobs(path)
    worker.work_request(a, "march")
    check(path, app, "Shop A", (a, first), {"state": "succeeded", "result": "Minimum invoices: 2"})
    worker.work_request(b, "march")
    check(path, app, "Shop B", (b, second), {"state": "succeeded", "result": "Minimum invoices: 1"})
    check(path, app, "Shop A with the wrong receipt", (a, second), None)
    check(path, app, "Access revoked", None, None)
    if render:
        print("Five Streamlit views checked.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--streamlit", action="store_true", help="Also check the Streamlit fragment with AppTest.")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="march-reports-") as temp:
        exercise(Path(temp).resolve() / "reports.sqlite", args.streamlit)
