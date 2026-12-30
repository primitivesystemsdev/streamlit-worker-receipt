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
        st.info(
            "If a worker is waiting or running, let it finish. Otherwise set `report_dir` "
            "to the original folder in Bash or Zsh and run this once."
        )
        st.code(
            'python3 -EBS "${report_dir:?}/saved_report.py" work-checked '
            + report.report_check(saved),
            language="bash",
        )
        st.caption(
            "Lost the worker reply? Replace `work-checked` with `status-checked` "
            "in the same command to check the saved answer without starting work."
        )
    elif data is not None:
        st.json(saved["result"])
        st.download_button(
            "Download report", data, file_name="my-report.json",
            mime="application/json", on_click="ignore",
        )


def render_report():
    """Show one private report in the calling app. Only the button submits."""
    try:
        if report.read() is None:
            # No saved request here. Check the same encoding the worker uses
            # before showing the input or offering a pickup command.
            try:
                digest = report.input_digest()
            except (TypeError, ValueError, RecursionError):
                st.error(
                    "Use a nonempty JSON object up to 64 KiB after encoding. "
                    "Nothing was saved. Try fewer rows in this new report."
                )
                return
            st.json(report.INPUT)
            with st.expander("Start the worker before clicking Save report"):
                st.caption(
                    "In a second Bash or Zsh terminal set `report_dir` to this report's folder. "
                    "Run once, wait for the prompt, then click Save report within 60 seconds."
                )
                st.code(
                    'python3 -EBS "${report_dir:?}/saved_report.py" wait-checked '
                    + report.report_check(),
                    language="bash",
                )
            # Ignore an old click if the intended calculation or input changed.
            key = f"save-{report.jobs.revision}-{digest}"
            if not st.button("Save report", key=key):
                return
            report.jobs.submit(report.OWNER, report.REPORT, report.INPUT)
            st.rerun()
    except ERRORS:
        st.error(UNAVAILABLE)
        return
    status()


def page():
    st.title("My saved report")
    render_report()


if __name__ == "__main__":
    page()
