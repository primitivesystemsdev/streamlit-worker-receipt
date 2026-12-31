"""Run in a private Stockroom batch folder, with the original revision."""

import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def weekly_totals(result):
    # Only the six forecast totals may reach the browser. Keep the saved precision.
    fields = {"horizon", "trials", "meanHundredths", "p10", "p50", "p90"}
    if not isinstance(result, dict) or result.keys() != fields:
        raise ValueError
    if any(type(n) is not int for n in result.values()):
        raise ValueError
    limit = result["horizon"] * 1_000_000
    if not (
        1 <= result["horizon"] <= 104 and 100 <= result["trials"] <= 20_000
        and 0 <= result["p10"] <= result["p50"] <= result["p90"] <= limit
        and 0 <= result["meanHundredths"] <= limit * 100
    ):
        raise ValueError
    return result


def read_forecast(revision: str) -> dict | None:
    """Read one private, single-shop batch. Only a verified success has totals."""
    try:
        from forecasts import current
        from inventory_api import Stopped
    except ImportError:
        return None

    database = Path(__file__).resolve().with_name("calculation.sqlite")
    try:
        if database.is_symlink() or not database.is_file():
            raise ValueError
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            # Stockroom's local batch always uses shop 1.
            db.execute("BEGIN")
            receipt = current(db, 1, revision)
            if receipt["state"] == "ready":
                # A stopped prepare can save the revision before creating the queue.
                db.execute("SELECT key, stock, run, answer FROM demo LIMIT 0")
            # The worker can stop between saving its answer and updating the receipt.
            # Check for that answer in the same snapshot without reading its contents.
            saved = receipt["state"] == "pending" and db.execute(
                """SELECT 1 FROM forecasts f JOIN demo d
                   ON d.run=f.run AND d.key=f.request_key AND d.stock=f.units
                   WHERE f.owner=1 AND f.revision=? AND d.answer IS NOT NULL""",
                (revision,),
            ).fetchone() is not None
            if receipt["state"] == "succeeded":
                from first_worker.local import TARGET

                # A partial restore can leave a completed receipt without
                # the original worker answer. Require both before rendering.
                match = db.execute(
                    """SELECT 1 FROM forecasts f JOIN demo d
                       ON d.run=f.run AND d.key=f.request_key AND d.stock=f.units
                       WHERE f.owner=1 AND f.item=1 AND f.revision=? AND f.sent IS NOT NULL
                         AND f.workspace=? AND f.project=? AND f.version=? AND d.answer=f.answer""",
                    (revision, TARGET.workspace, TARGET.project, TARGET.version),
                ).fetchone()
                if not match:
                    raise ValueError
                return {"state": "succeeded", "result": weekly_totals(receipt["result"])}
            if receipt["state"] == "pending":
                return {"state": "pending", "saved": saved}
            if receipt["state"] in ("ready", "unconfirmed", "failed", "cancelled", "timed_out"):
                return {"state": receipt["state"]}
    except (ImportError, OSError, sqlite3.Error, Stopped, ValueError, KeyError, TypeError, RecursionError):
        return None
    return None


if __name__ == "__main__":
    import streamlit as st

    from worker_receipt import worker_receipt

    guide = "https://github.com/primitivesystemsdev/streamlit-worker-receipt"

    st.title("Weekly sales forecast")
    st.caption("One sample shop. Everyone who can reach this app sees the same report.")

    if not all(Path(__file__).with_name(name).is_file() for name in ("forecasts.py", "inventory_api.py")):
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
        receipt = read_forecast(revision)
        if receipt is None:
            st.error("Check the original folder, saved revision and weekly batch.")
            return
        worker_receipt(receipt["state"], key="weekly")
        if receipt["state"] == "ready":
            st.info(
                "This viewer cannot approve work. After approval in the terminal, "
                "select Check now."
            )
        elif receipt.get("saved"):
            st.info(
                "The worker saved an answer. If it has stopped and the receipt is still "
                f"pending, [restore the original revision]({guide}#reopen-in-a-new-terminal) "
                'and run `python3 -EBS run_batch.py status "$revision"` in that folder. '
                "This updates the receipt without repeating the calculation. Select Check now."
            )
        elif receipt["state"] == "unconfirmed":
            st.warning(
                "Stop here. Check the original receipt and BATCH.md before proceeding."
            )
        elif receipt["state"] == "succeeded":
            result = receipt["result"]
            st.metric(f"{result['horizon']}-week demand, p90", result["p90"])
            st.caption("Saved totals. Divide meanHundredths by 100 for average demand.")
            st.code(json.dumps(result, sort_keys=True), language="json")

    show_forecast(sys.argv[1])
