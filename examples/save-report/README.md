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

**Want the sample app?** [Download and check the complete example](https://github.com/primitivesystemsdev/streamlit-worker-receipt/releases/tag/streamlit-save-report-v3).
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

## Try your own function

**Using the v3 ZIP?** If you already initialized a report, [reopen it](#check-an-existing-report).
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

For either example, run the check before initializing the report.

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
The calculation can take longer. If the wait expires or you lose a reply, reload
the original page first. If it still shows **Pending**, wait until the worker
has stopped before using the command shown there. An interrupted task can run again.

**Prefer to start the worker later?** Check the input, click **Save report**
and look for **Pending**. If the reply gets lost, reload the page in the original
folder first. A pending report might already be running. Once you know no
worker is running, copy the
`work-checked` command from **Pending** before stopping Streamlit with Ctrl+C.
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

### Check an existing report

Return to the same private folder and set `report_dir` to its saved path.
Skip setup, initialization and **Save report**. If you didn't keep the
command from **Pending**, [open the original page](#open-the-report).
Do the same for older copies that lack `status-checked`.

**Lost the worker reply?** In the command you copied, replace only
`work-checked` with `status-checked`. Keep the final code unchanged.
This checks the original request without running the calculation or
starting Streamlit. For the sample, expect
`{"state": "succeeded", "result": {"minimumInvoices": 2}}`.
For `pending`, check that the previous worker has stopped before using the
original command again. On any error, stop and check the original page.

For a missing database or changed input or calculation, restore the original
files. Keep the folder intact. Use a fresh directory for a different report.
