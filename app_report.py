"""Show only the invoice count from an authorized report_jobs receipt."""

import sqlite3

from report_jobs.jobs import Jobs


def read_report(database, owner, request_id, receipt):
    """Pass the current owner's original server-side receipt on every check."""
    if owner is None or receipt is None:
        return None
    try:
        if not request_id or receipt["id"] != request_id:
            return None
        saved = Jobs(database).read(owner, request_id)
        if saved is None or any(
            saved[field] != receipt[field] for field in ("revision", "inputSha256")
        ):
            return None
    except (KeyError, TypeError, ValueError, sqlite3.Error):
        return None
    if saved["state"] == "pending":
        return {"state": "pending"}
    result = saved.get("result")
    if saved["state"] != "succeeded" or not isinstance(result, dict):
        return None
    if result.keys() != {"minimumInvoices"}:
        return None
    count = result["minimumInvoices"]
    if count is None:
        message = "No matching invoices."
    elif type(count) is int and 1 <= count <= 100:
        message = f"Minimum invoices: {count}"
    else:
        return None
    return {"state": "succeeded", "result": message}


def _demo():
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from uuid import UUID

    with TemporaryDirectory() as folder:
        path = Path(folder).resolve() / "reports.sqlite"
        jobs = Jobs(path)
        jobs.init()
        first, second = 1, UUID(int=1)
        a = jobs.submit(first, "march", {"payment": 125, "invoices": [50, 75]})
        b = jobs.submit(second, "march", {"payment": 125, "invoices": [125]})
        assert read_report(path, first, "march", a) == {"state": "pending"}
        assert read_report(path, None, "march", a) is None

        worker = Jobs(path)
        worker.work_request(first, "march")
        assert read_report(path, second, "march", b) == {"state": "pending"}
        worker.work_request(second, "march")
        before = path.read_bytes()
        assert read_report(path, first, "march", b) is None
        assert read_report(path, first, "april", a) is None
        assert read_report(path, first, "march", {**a, "revision": "different"}) is None
        for owner, receipt, expected in [(first, a, 2), (second, b, 1)]:
            report = read_report(path, owner, "march", receipt)
            assert report == {"state": "succeeded", "result": f"Minimum invoices: {expected}"}
        assert path.read_bytes() == before
        print("Two March reports. First shop: 2 invoices. Second shop: 1 invoice.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    _demo()
