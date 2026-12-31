"""Recover a March invoice report from the app's original approval."""

from hashlib import sha256

from report_jobs.jobs import encode


def from_approval(lookup):
    """Adapt a server-side access check to view.march_report's receipt callback."""
    def authorized_report(key):
        # Look up the current shop inside the fragment, even on a timer refresh.
        if key != "march":
            return None
        approved = lookup(key)
        if approved is None:
            return None
        try:
            owner, request_id, revision, payload = approved
            if request_id != key:
                return None
            digest = sha256(encode(payload).encode("utf-8")).hexdigest()
        except (TypeError, ValueError, RecursionError):
            return None
        # The existing reader checks this expectation against the saved row.
        return owner, {"id": request_id, "revision": revision, "inputSha256": digest}

    return authorized_report


def _demo():
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from app_report import read_report
    from report_jobs.jobs import Jobs

    with TemporaryDirectory() as folder:
        path = Path(folder).resolve() / "reports.sqlite"
        jobs = Jobs(path)
        jobs.init()
        payload = {"payment": 125, "invoices": [50, 75]}
        current = (1, "march", jobs.revision, payload)

        # Only this exercise uses a synthetic access check.
        authorize = from_approval(lambda key: current)

        def check(expected):
            before = path.read_bytes()
            grant = authorize("march")
            saved = None if grant is None else read_report(path, grant[0], "march", grant[1])
            assert saved == expected
            assert path.read_bytes() == before

        check(None)  # The approval alone does not prove that the job was saved.
        jobs.submit(1, "march", payload)  # Lose the reply.
        jobs.submit(2, "march", {"payment": 125, "invoices": [125]})
        check({"state": "pending"})
        Jobs(path).work_request(1, "march")
        check({"state": "succeeded", "result": "Minimum invoices: 2"})
        for current in (
            (2, "march", jobs.revision, payload),
            (1, "april", jobs.revision, payload),
            (1, "march", "different", payload),
            (1, "march", jobs.revision, {"payment": 125, "invoices": [125]}),
            None,
        ):
            check(None)
        print("Lost reply. Pending, then two invoices. Mismatches and revocation blocked.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    _demo()
