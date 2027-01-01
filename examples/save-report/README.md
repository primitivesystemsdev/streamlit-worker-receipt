# Save a report from Streamlit

Click **Save report**, close Streamlit and finish the calculation in a separate
process. When you open the page again, it finds the same row in SQLite. The
[page](page.py) only submits on a click. The status fragment only reads.

This is for one person on a private machine with synthetic data. Anyone with
access to the page can submit or see the report. Don't deploy it or share the
folder. A shared app needs [authorization on every read](../../README.md#use-it-in-your-app)
and write.

**Already clicked Save?** [Return to the original report](#check-an-existing-report).
Keep its app, worker and database together.

**Starting with a CSV?** [Save a local sales total](#save-a-sales-csv).

**Want the sample app?** [Download and check the complete example](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/tag/streamlit-save-report-v5).
Follow `START.md` in the ZIP. It includes both pages and the worker.
Skip the source setup below.

## Make a fresh copy

Use Python 3.11+ with SQLite. You can [match invoices](#which-invoices-match)
without installing Streamlit. For the page and AppTest, add Streamlit 1.69.0
and its dependencies.
[Download the app source](https://github.com/primitivesystemsdev/streamlit-worker-receipt/archive/refs/heads/main.zip)
and unzip it, or use an existing checkout. Open a terminal in the folder
containing `examples/save-report`. Use the status control from that source.
The worker comes separately. Download
[streamlit-march.zip](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/download/streamlit-march-v1/streamlit-march.zip)
to Downloads. From the source folder in Bash or Zsh, check both parts first.
Stop on any error.

```sh
archive="$HOME/Downloads/streamlit-march.zip"
python3 -ISB - "$archive" <<'PY'
import hashlib, sys
from pathlib import Path
files = ("page.py", "saved_report.py", "check_save.py")
if not Path("worker_receipt.py").is_file() or not all(
    (Path("examples/save-report") / name).is_file() for name in files
):
    raise SystemExit("Open the app source folder containing examples/save-report.")
with open(sys.argv[1], "rb") as f:
    if hashlib.file_digest(f, "sha256").hexdigest() != "5a3342cd3c95b5c109cc46b6ba22aefc0dbb3fe8b20a05cf7372b0986b3a6754":
        raise SystemExit("Check the March download.")
PY
```

After the checks pass, choose a **new** folder. If you already tried the sample,
keep it intact and change just the first line below to, for example,
`report_dir="$HOME/march-sales"`. Run the block from the source folder.

```sh
report_dir="$HOME/my-report"
kit=$(mktemp -d "${TMPDIR:-/tmp}/report-kit.XXXXXXXX") &&
  python3 -ISB -m zipfile -e "$archive" "$kit" &&
  mkdir -m 700 "${report_dir:?}" &&
  cp -R "$kit"/streamlit-march/{LICENSE,report_jobs} worker_receipt.py \
    examples/save-report/{page.py,saved_report.py,check_save.py} "$report_dir/" &&
  cd "$report_dir" && pwd -P
```

Keep the printed path. In a new terminal, set `report_dir` to that exact
path and skip setup and initialization when reopening an existing report.

Optional, before editing anything, run `python3 -EB check_save.py`. It drops
the save reply and checks recovery in a fresh session using a temporary database.

## Which invoices match?

Before editing the calculation, save this synthetic example as `invoices.json`
in the new folder. Use made-up IDs and amounts only.

```json
{"payment":125,"invoices":{"A":60,"B":60,"C":5,"D":90}}
```

```sh
cd "${report_dir:?}" && python3 -EBS check_save.py --match invoices.json
```

Expect `{"matchedInvoiceIds":["A","B","C"],"minimumInvoices":3}`.
Both 60-cent invoices are needed. The worker saves just the count in a
temporary database and leaves `report.sqlite` alone. The check tries
combinations by size and prints IDs only for a unique minimum that agrees
with the saved count. Change the payment to 65 and it stops because either
60-cent invoice could work with C. No exact match gives an empty list
and a null count.

Try 1–16 distinct IDs (1–32 ASCII letters, digits, underscores or hyphens)
and whole cents from 1 to 250,000 in a UTF-8 JSON file up to 4 KiB.
This checks arithmetic only. It cannot tell which invoices someone paid.

## Save a sales CSV

Have a CSV and no worker yet? Use the complete v5 ZIP to make a new
project with the worker included. Try this synthetic `sales.csv` first.

```csv
item,total_cents
"café, east",5
shop,9
```

On a private Mac or Linux machine with Python 3.11+ and SQLite, save and
review [prepare_sales.py](prepare_sales.py). Put it, the [original ZIP](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/download/streamlit-save-report-v5/streamlit-save-report-v5.zip)
and the CSV together. If you already have the original v4 ZIP, use its
filename below instead. In Bash or Zsh, use a **new** folder.
Stop on any error.

```sh
python3 -ISB prepare_sales.py streamlit-save-report-v5.zip sales.csv my-sales &&
  cd my-sales && report_dir="$(pwd -P)" && pwd -P
```

Keep the printed path. The helper checks the ZIP, copies the app and worker
and puts only the amounts into `saved_report.py`. You can move the CSV now.
The amounts appear on the page and in the saved database. Keep the folder
private and use made-up data. One folder holds one report.

If you already have Streamlit 1.69.0 active, skip this install. Otherwise
run it in the new folder. Installing dependencies uses the network.

```sh
python3 -m venv .venv && . .venv/bin/activate &&
  python3 -m pip install -r requirements.txt
```

For the sample, save `{"sales":14}` as `expected.json` in the new folder.
Check the answer against that file. Stop if the check fails.

```sh
python3 -EB check_save.py --expect expected.json
```

Initialize the new report once.

```sh
python3 -EBS saved_report.py init
```

[Open the report](#open-the-report). Check the two amounts, copy the
`wait-checked` command before clicking **Save report** and keep its final
code. If you close the tab before running a worker, [check the save](#check-an-existing-report)
with `status-checked`. For a pending save with no worker running, use
`work-checked` with that code once. Reopen to download `{"sales":14}`
in cents. In a new terminal, return to the printed folder, activate the same
environment and set `report_dir="$(pwd -P)"`. Skip preparation and initialization.

For a different CSV, use a new folder. If you don't know the answer yet,
skip just the `expected.json` check after trying the sample. Use a UTF-8
comma-separated file up to 1 MiB with distinct headers, one
`total_cents` column and at least one row. Every row needs the same number
of fields and 1–12 ASCII digits in that column. The encoded amounts must fit
in 64 KiB. The helper runs locally and never uploads the file.

## Try your own function

**Using the complete ZIP?** If you already initialized a report, [reopen it](#check-an-existing-report).
Use a fresh copy for a different calculation. Run the first setup block in
`START.md` once with the original sample. Stop after `check_save.py`, before
`init`. In the extracted folder, run

```sh
. .venv/bin/activate && report_dir="$(pwd -P)"
```

Keep this terminal for the check and launch below so `python3` finds Streamlit.

For the sample, keep the files as they are. For your own report, **before
initializing**, put your reviewed, pure `calculate(payload)` in
`report_jobs/calculation.py` and set `INPUT` in [saved_report.py](saved_report.py).
Keep the logic in `calculation.py` and use only the standard library. The worker
checks its source and the saved input before running. Both input and answer
must each be a nonempty JSON object up to 64 KiB **after encoding**. Both
go to the browser. No secrets or side effects. An interrupted calculation
can run again.

For example, `"café,1\n" * 5500` is 44,000 bytes as UTF-8. Wrapping it in
`{"csv": ...}` takes 71,510 bytes with this worker’s JSON encoder because
it escapes the accents and line breaks. If the page shows the 64 KiB error
before **Save report**, try fewer rows. If you already clicked Save and
lost the reply, reopen the same report with the original input first.

To test your calculation without a browser, use synthetic input and save the
expected answer as `expected.json` beside `saved_report.py`. For a sales total,
set `INPUT = {"rows": [5, 9]}`, put `{"sales": 14}` in `expected.json` and
replace the contents of `report_jobs/calculation.py` with

```python
def calculate(payload):
    return {"sales": sum(payload["rows"])}
```

For a CSV close to the limit, start in a separate fresh copy. Set
`INPUT = {"csv": "café,1\n" * 5000}` in `saved_report.py` and put
`{"sales": 5000}` in `expected.json`. This sample has two columns,
no header and a whole number in the second column. Use this calculation
in `report_jobs/calculation.py`.

```python
import csv
import io


def calculate(payload):
    rows = csv.reader(io.StringIO(payload["csv"]), strict=True)
    return {"sales": sum(int(row[1]) for row in rows)}
```

For a fresh v3 or v4 ZIP, review and replace just [check_save.py](check_save.py)
with this source version before using `--expect`. It rejects repeated fields
in `expected.json`. Older copies can accept `{"sales":15,"sales":14}` as 14.

Before initializing either example, run the check with the same Python
you'll use for the worker. It runs the worker separately with `-EBS`
so a missing dependency shows up before you click **Save report**.

```sh
cd "${report_dir:?}" && python3 -EB check_save.py --expect expected.json
```

Streamlit AppTest simulates a lost save reply, runs your function with `INPUT`
and reopens the page. It checks the displayed answer and the download against
your file. Expect **Changed input blocked.** This optional test uses a temporary
SQLite database and leaves your report database alone.

Initialize the new report once.

```sh
python3 -EBS "${report_dir:?}/saved_report.py" init
```

### Put the button in your app

For a new, private, single-user app, [make a fresh copy](#make-a-fresh-copy)
and initialize it once as above. Use the current source for this step.
The original `streamlit-save-report-v1` ZIP only has the standalone page.

Save this as `app.py` beside `page.py`, or add the import and call to a
local app in that folder. Call `render_report()` once per run, outside
forms and other fragments. Keep the app safe to rerun after a save.

```python
import streamlit as st
from page import render_report

st.title("Accounts")
render_report()
```

In [the launch command](#open-the-report), replace `page.py` with `app.py`.
Expect one **Save report** button under **Accounts**. A rerun before the
click leaves the report unsaved. The button saves one fixed input. Run the
worker separately as below. Reopening either app in this folder checks the
same request. Keep the original folder for [recovery](#check-an-existing-report).

### Open the report

Open or reopen that report with

```sh
cd "${report_dir:?}" &&
  python3 -EB -m streamlit run page.py --server.address 127.0.0.1 \
    --server.headless true --browser.gatherUsageStats false --server.enableAgentApi false
```

**Want the calculation to start on one click?** For a fresh report, check
the input and expand **Start the worker before clicking Save report**.
In a second terminal set `report_dir` to the original path and run the
`wait-checked` command shown. Wait for the prompt, then click **Save report**
within 60 seconds. You can close Streamlit after the save. Leave that terminal
open until it prints `succeeded` and exits. Reopen the page to download the answer.

Use one worker at a time. The 60-second window applies only to pickup.
The calculation can take longer. If the wait expires or the tab closes,
[check the original save](#check-an-existing-report) before starting another worker.

**Prefer to start the worker later?** Check the input, click **Save report**
and look for **Pending**. If the reply gets lost, reload the page in the original
folder first. A pending report might already be running. Once you know no
worker is running, copy the `work-checked` command from **Pending** before stopping Streamlit with Ctrl+C.
Set `report_dir` to the exact path you saved, then run the copied command once.
It checks the folder, calculation and input against the open page before
doing work. If you see **Different report**, stop and reopen the original
folder. The check helps catch local mistakes. It grants no access.

**Older page without `work-checked`?** Verify the saved path yourself.
Only for that older copy, use the original worker command.

```sh
python3 -EBS "${report_dir:?}/saved_report.py" work
```

After `succeeded`, run the Streamlit command again. Expect
**Complete** and, for the sample, `{"minimumInvoices": 2}`. Click
**Download report** to keep the saved answer as `my-report.json`. This uses the result
already on screen without rerunning the app or worker.

**Need a future report to finish while your machine is off?**
[Compare a TypeScript port locally](#compare-a-port-before-paying-for-a-run).

### Check an existing report

Return to the same private folder and set `report_dir` to its saved path.
Skip setup, initialization and **Save report**.

**Never saw Pending?** Use the `wait-checked` command you copied before
clicking Save. Replace only `wait-checked` with `status-checked`. If you
copied `work-checked` instead, replace that word. Keep the final code
unchanged. The check works with Streamlit closed and runs no calculation.

For the sample, expect `{"state": "succeeded", "result": {"minimumInvoices": 2}}`.
If it says `pending`, let any waiting or running worker finish. If you know
no worker is running and the report is still pending, use `work-checked`
with the same code. An interrupted calculation can run again. Skip
`wait-checked` here. It picks up new saves and refuses an existing one.

On an error, a missing command or an older copy without `status-checked`,
[open the original page](#open-the-report) and check the saved state.
For a [prepared CSV](#save-a-sales-csv), return to the generated folder
and activate the same environment. For a v4 or v5 ZIP, return to
the original extracted folder and use the launch command in `START.md`.
It uses the existing `.venv`.

For a missing database or changed input or calculation, restore the original
files. Keep the folder intact. Use a fresh directory for a different report.

### Check a downloaded copy

If you have both `my-report.json` and `my-report (1).json`, which one
matches this report? From the original trusted folder, set `report_code`
to the final code from the original `wait-checked` or `work-checked`
command. Set `download` to the full path of the file you want to use,
for example `download="$HOME/Downloads/my-report (1).json"`.

With the v4 or v5 ZIP or this checkout, you can check with Streamlit closed.

```sh
python3 -EBS - "${report_code:?}" "${download:?}" <<'PY'
import sys
from pathlib import Path
from saved_report import status
from report_jobs.jobs import encode

saved = status(sys.argv[1])
if saved["state"] != "succeeded":
    raise SystemExit("No completed result. Check the original report.")
expected = encode(saved["result"]).encode("utf-8")
copy = Path(sys.argv[2])
if copy.is_symlink() or not copy.is_file():
    raise SystemExit("Choose a regular file.")
with copy.open("rb") as f:
    if f.read(len(expected) + 1) != expected:
        raise SystemExit("Different download. Keep both files.")
print("Matches the saved answer byte for byte.")
PY
```

Even an extra newline changes the bytes. Two reports can have the same
answer. A match checks the contents only. On a mismatch, reopen the
original report and download again without submitting or running it again.

## Compare a port before paying for a run

Primitive hosts the TypeScript port. If the calculation needs Python, keep
your Python worker. Already tried a hosted run? [Read its records](https://github.com/primitivesystemsdev/examples/blob/3fa4a231cd584f6094301d0f1dc57cd74a5f02e3/examples/bring-a-job/TERMINAL.md#read-the-original-records)
instead of starting again.

For the [5 + 9 sales report](#try-your-own-function), wait for **Complete**.
`my-report.json` has the answer alone. The [comparison](https://github.com/primitivesystemsdev/examples/blob/3fa4a231cd584f6094301d0f1dc57cd74a5f02e3/examples/fastapi-match/check_port.py)
also checks the ID, source revision and input. Read the original receipt
without rerunning Python’s calculation. Use only trusted files and synthetic data.

Use Bash or Zsh on macOS or Linux, Python 3.11+ and Node 24.24+ on 24.x.
Start at the root of [this examples checkout](https://github.com/primitivesystemsdev/examples/tree/3fa4a231cd584f6094301d0f1dc57cd74a5f02e3) with `report_dir` set
to the original absolute path. Keep both folders private. Stop on any error.

```sh
umask 077
ex="$PWD/examples"
bring="$ex/bring-a-job"
cd "${report_dir:?}" &&
calc="$PWD/report_jobs/calculation.py" &&
scratch=$(mktemp -d "$HOME/report-port.XXXXXXXX") &&
python3 -EBS - "$scratch" <<'PY'
import json, sys
from pathlib import Path
import saved_report as report

saved = report.read()
if not saved or saved["state"] != "succeeded":
    raise SystemExit("Check the original report first.")
app = Path(sys.argv[1]) / "app"
app.mkdir()
(app / "receipt.json").write_text(json.dumps(saved))
(app / "sample.json").write_text(report.encode(report.INPUT))
print(app)
PY
```

Save the port as `total.mts` in the printed folder. For 5 + 9, the file is

```ts
export function total({ rows }: { rows: number[] }) {
  return { sales: rows.reduce((sum, n) => sum + n, 0) }
}
```

For your own report, use a reviewed, standalone port with integer totals.
Check the [input limits](https://github.com/primitivesystemsdev/examples/blob/3fa4a231cd584f6094301d0f1dc57cd74a5f02e3/examples/bring-a-job/README.md#input-and-result-limits) first.
The long CSV string above won't fit. Stay in the same shell. These commands
create one local request and run the port twice, allowing 120 seconds each
time for a 90-second report. They send nothing.

```sh
cd "${scratch:?}/app" &&
stage="$scratch/review" &&
node "$ex/first-worker.mjs" --init --from './total.mts#total' &&
node first-job/worker.mjs request report-1 < sample.json &&
node first-job/worker.mjs work-checked report-1 --timeout-ms 120000 < sample.json &&
node "$bring/stage.mjs" report-1 measure "$stage" --timeout-seconds 120 < sample.json &&
node "$bring/replay.mjs" "$stage" --timeout-seconds 120 < sample.json &&
(
  set -o pipefail
  node first-job/worker.mjs result-checked report-1 < sample.json |
    python3 -ISB "$ex/fastapi-match/check_port.py" my-report "$calc" receipt.json sample.json "$stage"
)
```

For 5 + 9, expect `matchesSavedResult` and `matchesPythonResult` both true
for 14. Stop on any difference or `hostedTrialIssue`.
After interruption, check `node first-job/worker.mjs confirm report-1 < sample.json`
in that app before doing more. Keep small sums local.

For a longer job, keep this stage and [review the estimate](https://github.com/primitivesystemsdev/examples/blob/3fa4a231cd584f6094301d0f1dc57cd74a5f02e3/examples/bring-a-job/TERMINAL.md#start-with-the-local-match).
Check the project, price and reservation for one 120-second attempt.
Approve uploading code separately from sending the input and spending
credit. Project readers can see run details. A different answer can still
cost credit.
