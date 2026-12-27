"""Local, single-user Streamlit example. Keep submission outside the fragment."""

import sqlite3

import streamlit as st

import saved_report as report
from report_jobs.jobs import Conflict, encode
from worker_receipt import worker_receipt

UNAVAILABLE = (
    "Reload to check for a saved report. If that fails, check the original folder, "
    "database, calculation and input."
)
ERRORS = (OSError, RuntimeError, SyntaxError, ValueError, sqlite3.Error, Conflict)


@st.fragment
def status():
    data = None
    try:
        saved = report.read()
        if saved is not None and saved["state"] == "succeeded":
            data = encode(saved["result"]).encode("utf-8")
    except ERRORS:
        saved = None
    if saved is None:
        st.error(UNAVAILABLE)
        return
    worker_receipt(saved["state"], key="my-status")
    if saved["state"] == "pending":
        st.info("If no worker is running, run `python3 -EBS saved_report.py work` once.")
    elif data is not None:
        st.json(saved["result"])
        st.download_button(
            "Download report", data, file_name="my-report.json",
            mime="application/json", on_click="ignore",
        )


def page():
    st.title("My saved report")
    try:
        if report.read() is None:
            st.json(report.INPUT)
            # Ignore an old click if the intended calculation or input changed.
            key = f"save-{report.jobs.revision}-{report.input_digest()}"
            if not st.button("Save report", key=key):
                return
            report.jobs.submit(report.OWNER, report.REPORT, report.INPUT)
            st.rerun()
    except ERRORS:
        st.error(UNAVAILABLE)
        return
    status()


page()
