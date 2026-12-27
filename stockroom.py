"""Run in a private Stockroom batch folder, with the original revision."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import streamlit as st

from worker_receipt import worker_receipt

st.title("Weekly sales forecast")
st.caption("One sample shop. Everyone who can reach this app sees the same report.")

if not all(Path(__file__).with_name(name).is_file() for name in ("forecasts.py", "inventory_api.py")):
    guide = "https://github.com/primitivesystemsdev/streamlit-worker-receipt"
    st.info(
        "Open the viewer from the Stockroom folder on your private machine. "
        f"[Reopen a saved forecast]({guide}#reopen-in-a-new-terminal) or "
        f"[run the local example]({guide}#run-the-local-example)."
    )
    st.stop()

if len(sys.argv) != 2:
    st.error("Start this app with the revision from run_batch.py prepare.")
    st.stop()


@st.fragment
def show_forecast(revision: str) -> None:
    from forecasts import current
    from inventory_api import Stopped

    database = Path(__file__).resolve().with_name("calculation.sqlite")
    try:
        if database.is_symlink() or not database.is_file():
            raise ValueError
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            # Stockroom's local batch always uses shop 1.
            receipt = current(db, 1, revision)
        worker_receipt(receipt["state"], key="weekly")
        if receipt["state"] == "ready":
            st.info(
                "This viewer cannot approve work. After approval in the terminal, "
                "select Check now."
            )
        elif receipt["state"] == "unconfirmed":
            st.warning(
                "Stop here. Check the original receipt and BATCH.md before proceeding."
            )
        elif receipt["state"] == "succeeded":
            result = receipt["result"]
            st.metric(f"{result['horizon']}-week demand, p90", result["p90"])
    except (OSError, sqlite3.Error, Stopped, ValueError, KeyError, TypeError):
        st.error("Check the original folder, saved revision and weekly batch.")


show_forecast(sys.argv[1])
