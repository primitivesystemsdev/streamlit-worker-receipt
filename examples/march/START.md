# Two shops, one March report ID

From this folder with Python 3.11+ and SQLite, run

```sh
python3 -EBS exercise.py
```

The [exercise](exercise.py) saves two synthetic payments of 125 cents, then
runs the worker for each shop. Shop A can match 50 + 75 cents. Shop B has
one invoice for 125 cents. Each read checks that the queue stays unchanged.
The temporary directory is removed at the end. No install or account needed.

```text
Shop A -> Pending
Shop A -> Minimum invoices: 2
Shop B -> Minimum invoices: 1
Shop A with the wrong receipt -> Unavailable
Access revoked -> Unavailable
```

## Check the Streamlit display

In an environment with [Streamlit 1.69.0](https://pypi.org/project/streamlit/1.69.0/)
and its dependencies, run this from the same folder.

```sh
python3 -EB exercise.py --streamlit
```

To set up a fresh environment first, use `python3 -m venv .venv`, activate
it, then run `python3 -m pip install -r requirements.txt`. Setup uses the
network. The exercise needs no server, browser or API. AppTest reuses the
same view for all five reads. Expect `Five Streamlit views checked.`

## Use the reader

Keep your original generated `report_jobs` package and private SQLite file on
one machine. Copy [view.py](view.py), [app_report.py](../../app_report.py),
[worker_receipt.py](../../worker_receipt.py) and [LICENSE](../../LICENSE) alongside the
package. For this invoice calculation, call
`march_report(database, authorized_report)` from `view` outside a form.

Supply the original absolute database path on the server. On each call,
`authorized_report("march")` must check the signed-in user's current access
and return the original owner ID and saved receipt, or `None`. The receipt
must include `id`, `revision` and `inputSha256`. Never use the synthetic
test grant or a browser value as authorization. Checking a report cannot
approve, submit or finish it.

The [component](https://github.com/primitivesystemsdev/streamlit-worker-receipt)
and the [worker files](https://github.com/primitivesystemsdev/examples/tree/fbc17a674e4bcd4b91c9e3557eeb8e1e9454e32c/python/first_worker/app_jobs)
retain their own licenses. The kit includes only the worker files used here
from the [0.0.5 release](https://github.com/primitivesystemsdev/examples/releases/tag/python-worker-fbc17a67).
