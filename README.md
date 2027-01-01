# Background job status for Streamlit

Show the last check time and a **Check now** button for an existing job.
While the job is active, the component asks the server for a fresh reading
every ten seconds. It pauses when the tab is hidden, checks once when you
return and stops on a final state. The worker can finish with Streamlit closed.

## Use it in your app

Have a Python function that takes 90 seconds? [Save a report from a button](examples/save-report/)
and reopen the answer after a rerun. The function runs in a separate process.
You can also [put the button in your own local app](examples/save-report/README.md#put-the-button-in-your-app).

**Closed the tab after Save report?** In the original terminal command,
replace only `wait-checked` or `work-checked` with `status-checked`.
Keep the folder and final code unchanged. [Read the saved answer](examples/save-report/README.md#check-an-existing-report)
without starting Streamlit or another worker. Keep existing v4 reports in
their original folder. No upgrade needed.

**Trying it for the first time?** [Download the example](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/download/streamlit-save-report-v5/streamlit-save-report-v5.zip)
and [check the ZIP](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/tag/streamlit-save-report-v5).
Open `START.md`. Choose the Accounts app or the standalone page. Both use
the same local worker and saved answer.

**Starting with a CSV and no worker?** [Total one column and reopen the answer](examples/save-report/README.md#save-a-sales-csv).
Use the original ZIP and a local file to make a new report. After setup you
can move the CSV and close the tab. Keep the report folder.

Working from the terminal? [Match one sample payment against up to 16 invoices](examples/save-report/README.md#which-invoices-match) with Python and SQLite. This uses a temporary database and stops if two different sets tie for the fewest invoices.

No job to check yet? [Run a sales forecast locally](#run-the-local-example).
You can close Streamlit while it runs, [reopen the result](#reopen-in-a-new-terminal)
and [use it from Python](#use-the-forecast-in-your-own-code).

Copy [worker_receipt.py](worker_receipt.py) and [LICENSE](LICENSE) into
your app. Use Python 3.11+ with Streamlit `1.69.0` and its normal dependencies.
There is no JavaScript build, external service or component package to install.

Put the read and the control in the **same read-only fragment**. Have
`read_my_report` check the signed-in user's access and fetch the saved job
on every call. Return `None` if the job is missing or access has changed.
For SQLite, use [your own table](#read-a-saved-report-from-sqlite) or
[the FastAPI worker’s saved receipt](#read-a-report-from-a-fastapi-worker).

```python
import streamlit as st
from worker_receipt import worker_receipt

@st.fragment
def report():
    receipt = read_my_report()
    if receipt is None:
        st.info("This report is unavailable.")
        return
    worker_receipt(receipt["state"], key="monthly-report")
    if receipt["state"] == "succeeded":
        st.write(receipt["result"])

report()
```

If a check gets no update for 30 seconds, **Check now** becomes available
again. Reconnect if needed, then check the same report. Automatic checks
resume only when a fresh reading arrives. A delayed check says nothing
about whether the worker finished.

Keep the control outside `st.form`, where Streamlit ignores trigger events.
A check reruns the fragment. Outside a fragment, it reruns the entire app.
Keep job submission and approval out of that path. The component receives
your widget key, a fixed label, timing and control settings. Anything you
display separately, including the result, also goes to the browser.
Authorize every read.

- `pending`, `queued`, `starting`, `running`, `retry_wait` and `cancel_requested`
  allow automatic and manual checks. Set `poll_seconds` to 1–3600 whole seconds,
  or `None` for manual checks only. Each tab checks separately.
- `ready` and `unconfirmed` allow manual checks only. Checking cannot approve a job.
- `succeeded`, `failed`, `cancelled` and `timed_out` stop the checks.
  Map any other states before calling the component.

Import the module once. It registers `primitive_worker_receipt` with Streamlit v2.
Give each instance a distinct, stable, non-sensitive key. Keep the job ID and
owner on the server. When updating the copied file, restart Streamlit.

### Read a saved report from SQLite

Two shops can both have a report called `march`. When someone opens a fresh
tab, use the signed-in shop and the original report ID to find the same row.
Keep the mapping on the server so it survives a new session. The widget
key identifies the control.

Put this above `@st.fragment`. It assumes a table named `reports` with one
row per `(owner_id, report_id)` and columns `state` and `result`. Replace
the path and report ID with your own server-side values. Supply
`authorized_shop_id(report_id)` from your app. It must check access on each
call and return a unique, stable shop ID or `None`. Never take the shop ID
from a query parameter.

```python
import sqlite3
from contextlib import closing
from pathlib import Path

database = Path("/path/to/reports.sqlite")

def read_my_report():
    report_id = "march"
    owner = authorized_shop_id(report_id)
    if owner is None:
        return None
    uri = database.as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            return db.execute(
                "SELECT state, result FROM reports WHERE owner_id = ? AND report_id = ?",
                (owner, report_id),
            ).fetchone()
    except sqlite3.Error:
        # Log database errors privately in your app.
        return None
```

Try two shops with the same report ID and different answers. Close the tab
while one report is pending. Let your worker finish, then reopen the app
as that shop. You should see **Complete** and its answer without submitting
another job.

Revoke access and reload. The fragment should show **This report is
unavailable.** A missing row or unreadable database gives the same
message. Check the original path, ID and access before trying another read.
Revoking access can’t erase a result already sent to a browser.

### Read a report from a FastAPI worker

Already using Primitive’s `report_jobs` SQLite worker on the same machine?
Use [app_report.py](app_report.py) instead of the SQL above. It calls
`Jobs.read` and checks the calculation revision and input digest before
showing only the invoice count from the sample calculation. Refreshing the
fragment never submits a request or runs the calculation.

**Try all five checks with Python and SQLite.** Download
`streamlit-march.zip` and `SHA256SUMS` from the [March example](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/tag/streamlit-march-v1)
to a new private folder. Verify the checksum, extract the ZIP and run
`python3 -EBS exercise.py` inside `streamlit-march/` with Python 3.11+
and SQLite. Expect pending, two invoices, one invoice and two unavailable
reports. See `START.md` to check the display in Streamlit or
[rebuild from source](examples/march/).

For the reader alone, use the [wheel instructions](https://github.com/primitivesystemsdev/examples/blob/f2934035c4ac6e4c08ad9d0e071a54219b618c8d/python/first_worker/README.md#add-a-worker-to-an-existing-fastapi-app)
under **With the wheel** to generate `report_jobs/` in a private folder.
Stop before the router tests. Put `app_report.py` beside that directory
and run `python3 -EBS app_report.py` with Python 3.11+ and SQLite.
No FastAPI or Streamlit install is needed. Two shops use the ID `march`.
The temporary worker finds that the first payment needs two invoices and
the second needs one.

In your app, keep the original package and queue. Replace
`read_my_report` in [the fragment](#use-it-in-your-app) with this reader.
Supply `authorized_report` from your app. On every call, check the signed-in
user’s access and return that shop’s original owner ID and saved receipt
(`id`, `revision`, `inputSha256`), or `None`. Keep both on the server.
Set `database` to the server’s original absolute SQLite path.

```python
from app_report import read_report

def read_my_report():
    approved = authorized_report("march")
    if approved is None:
        return None
    owner, receipt = approved
    return read_report(database, owner, "march", receipt)
```

**Lost the Save reply before you could keep the receipt?** If your app
saved the original approval first, copy [reopen.py](examples/march/reopen.py)
beside `app_report.py` in your app or the extracted March example.
Run `python3 -EBS reopen.py` there for a temporary test. Expect
**Pending, then two invoices**.

In your app, have `lookup(key)` recheck the signed-in shop on every call
and return its original `(owner, request_id, revision, payload)` or `None`.
Use the frozen calculation revision and input, never today's invoices or a
browser value. Keep `read_my_report` above and [the status fragment](#use-it-in-your-app).
Define `authorized_report` this way before calling `report()`.

```python
from reopen import from_approval

authorized_report = from_approval(lookup)
```

If the approval or row is missing, check the original records before
doing anything else.

### Keep the report visible between pages

If your app already uses [`st.navigation`](https://docs.streamlit.io/develop/api-reference/navigation/st.navigation),
put the fragment in your entrypoint. Move the single `report()` call into
the sidebar before running the selected page. Keep your existing page list
(`nav`) and access check.

```python
pg = st.navigation(nav)
with st.sidebar:
    report()
pg.run()
```

Switch pages while the report is pending. A status check should update
only the fragment. Reload the tab to check that your app can find the
original report without relying on Session State.

## Run the local example

[stockroom.py](stockroom.py) reads a saved ten-week forecast. It opens SQLite
read-only with the saved revision. Everyone who can reach this app sees the
same shop. Use the synthetic sample on a private machine with persistent disk.
The setup creates the worker files beside the viewer in `$HOME/weekly-watch`.
Deploying this repository alone won't create a worker or a saved forecast.

Clone this repository or choose **Code → Download ZIP** and extract it.
Open a terminal in the folder with `stockroom.py` and `requirements.txt`.

On macOS or Linux, use Bash or Zsh and Python 3.11+ with SQLite. In an active
virtual environment, run `python3 -m pip install -r requirements.txt` if
needed. Download [Stockroom weekly v0.2.0](https://github.com/primitivesystemsdev/examples/releases/tag/stockroom-weekly-v0.2.0)
and put `stockroom-weekly.zip` beside these files. Start only if `sample`
and `$HOME/weekly-watch` are unused. For an existing forecast,
[reopen it instead](#reopen-in-a-new-terminal).

```sh
python3 -ISB -c 'import hashlib
expected = "b80ab5a22ad02eed1131368e1a1abcff8fcfd72f7488e3c1f6ce0684b9872430"
with open("stockroom-weekly.zip", "rb") as archive:
    actual = hashlib.file_digest(archive, "sha256").hexdigest()
if actual != expected:
    raise SystemExit("Check the Stockroom v0.2.0 download")' &&
  mkdir -m 700 sample &&
  python3 -ISB -m zipfile -e stockroom-weekly.zip sample &&
  (cd sample/stockroom-weekly &&
    python3 -EBS -m stockroom stockroom/weeks.csv --horizon 10 --batch "$HOME/weekly-watch") &&
  cp worker_receipt.py stockroom.py "$HOME/weekly-watch/" &&
  cd "$HOME/weekly-watch" &&
  revision=$(python3 -EBS run_batch.py prepare) &&
  echo "$revision"
```

Save the printed revision and folder. Stop on any error. Review the synthetic
input and calculation in `first_worker/model.py`.

### View the forecast

Run this from `$HOME/weekly-watch`. In a new terminal,
[restore the revision first](#reopen-in-a-new-terminal).

```sh
python3 -m streamlit run stockroom.py --server.address 127.0.0.1 \
  --server.headless true --browser.gatherUsageStats false \
  --server.enableAgentApi false -- "$revision"
```

Open the printed loopback URL on this machine. On the first visit, expect
**Waiting for approval**. Stop Streamlit with Ctrl+C to use the same terminal
for approval and work. When you return after the worker finishes, **Complete**
shows a ten-week p90 of **484** units of simulated demand.

### Approve a new request

**Waiting for approval** means the request is `ready` and nothing is queued.
Only in this state, if you approve that exact input and code, run this once.

```sh
python3 -EBS run_batch.py approve "$revision"
```

### Run the worker

After approval returns `pending`, run one worker in the foreground.

```sh
python3 -EBS run_batch.py work "$revision"
```

After `succeeded`, [view the forecast](#view-the-forecast) again.

For a live update instead, leave the viewer open and
[restore the revision](#reopen-in-a-new-terminal) in another terminal
before approval. Select **Check now** in the app after approval to start
automatic checks. Reload the viewer if the check time stalls.

### Check the saved totals against the CSV

After **Complete**, you can copy six numbers as JSON for a web app. The
viewer checks the receipt against the worker’s saved answer before showing
them. Keep the revision and database private. A result alone cannot tell
you which input produced it.

To check the sample independently, return to the directory where you
extracted the ZIP. This runs the model on the CSV without creating a job.

```sh
(cd sample/stockroom-weekly &&
  python3 -EBS -m stockroom stockroom/weeks.csv --horizon 10)
```

Compare all six fields. The viewer’s `meanHundredths` of 46294 is `mean`
462.94 in the terminal. Changing the first week from 42 to 43 units
also gives a p90 of 484, but the mean becomes 463.78. If anything differs,
check the original CSV, settings and revision before using the result.

### Use the forecast in your own code

How far would 430 units on hand fall short of the sample’s p90?
From `$HOME/weekly-watch` with the [original revision](#reopen-in-a-new-terminal),
run this after **Complete**. It reads the same saved answer without starting
Streamlit or running another simulation. If an earlier copy of `stockroom.py`
lacks `read_forecast`, review and update just that viewer file. Keep the
original batch and database.

```sh
python3 -EBS - "$revision" <<'PYTHON'
import sys
from stockroom import read_forecast

report = read_forecast(sys.argv[1])
if report is None or report["state"] != "succeeded":
    raise SystemExit("Check the original receipt before using this forecast.")
print(max(0, report["result"]["p90"] - 430))
PYTHON
```

Expect **54**. To use this in a private Streamlit script in the same folder,
replace `read_my_report()` in [the fragment above](#use-it-in-your-app) with
`read_forecast(revision)` and import it as shown. Keep the original revision
on the server. A pending report with `saved=True` still needs the
[status check](#reopen-in-a-new-terminal). This reader is for the single
sample shop. A shared app needs its own access check and per-user reader.

### Reopen in a new terminal

Reactivate the same virtual environment and wait for the previous command
to stop. Set `revision` to the value you saved during setup, for example
`revision=YOUR_SAVED_REVISION`. Keep it if it’s already set. This check
reads the receipt without replacing your revision.

```sh
cd "$HOME/weekly-watch" &&
  receipt=$(python3 -EBS -m first_worker receipt) &&
  printf '%s\n' "$receipt" | python3 -ISB -c '
import json, sqlite3, sys
from contextlib import closing
saved = json.load(sys.stdin)
if not sys.argv[1] or saved["revision"] != sys.argv[1]:
    raise SystemExit("Stop. Check the original folder and saved revision.")
if saved["state"] == "ready":
    try:
        with closing(sqlite3.connect("file:calculation.sqlite?mode=ro", uri=True)) as db:
            db.execute("SELECT key, stock, run, answer FROM demo LIMIT 0")
    except sqlite3.Error:
        raise SystemExit("Stop. Check the original batch queue before approval.")
print(saved["state"])' "${revision:-}"
```

If the check fails, stop. Two different forecasts can both show 484.
For `succeeded`, just [view the forecast](#view-the-forecast). For `ready`,
review the input and code before deciding whether to [approve](#approve-a-new-request).

**Lost the output of prepare?** If you haven’t tried to approve yet,
verify the original folder and input first. Run `python3 -EBS -m first_worker receipt`
there. The v0.2.0 worker can report `ready` if setup stopped after saving
the revision but before creating the queue. For `ready`, set `revision` to
the printed value and run the check above before approval. If it fails,
keep the folder and database together. Don’t repeat setup or approve.

**Still pending after the worker stopped?** Streamlit tells you if the worker
saved an answer before updating the receipt. The viewer stays read-only.
This command can record that answer without repeating the calculation.

```sh
python3 -EBS run_batch.py status "$revision"
```

For `succeeded`, reopen the viewer or select **Check now**. If still
`pending` and no worker is running, [run one worker](#run-the-worker).

For `unconfirmed`, a failed command or an unclear state, stop and
follow [the recovery steps](https://github.com/primitivesystemsdev/examples/blob/618c84e42421a7e0a8815bfcdedcc31ec0c1b388/python/first_worker/BATCH.md#if-a-reply-is-lost-or-a-command-fails)
in `BATCH.md`. Never prepare a replacement or approve again to recover a result.

Run `python3 -m unittest -v test_worker_receipt` in the component source directory
to check the rendering rules. Tested with CPython 3.14.5 and Streamlit 1.69.0.
