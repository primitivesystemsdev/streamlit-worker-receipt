"""The host supplies the original queue and an authorization check."""

import streamlit as st

from app_report import read_report
from worker_receipt import worker_receipt


@st.fragment
def march_report(database, authorized_report):
    # Check access on every refresh, including a fragment-only rerun.
    approved = authorized_report("march")
    if approved is not None:
        owner, receipt = approved
        saved = read_report(database, owner, "march", receipt)
        if saved is not None:
            worker_receipt(saved["state"], key="monthly-report")
            if saved["state"] == "succeeded":
                st.write(saved["result"])
            return
    st.info("This report is unavailable.")
