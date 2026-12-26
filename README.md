# Background job status for Streamlit

Show the last check time and a **Check now** button for an existing job.
While the job is active, the component asks the server for a fresh reading
every ten seconds. It pauses when the tab is hidden, checks once when you
return and stops on a final state. The worker can finish with Streamlit closed.

## Use it in your app

Copy [worker_receipt.py](worker_receipt.py) and [LICENSE](LICENSE) into
your app. Use Python 3.11+ with Streamlit `1.69.0` and its normal dependencies.
There is no JavaScript build, external service or component package to install.

Put the read and the control in the **same read-only fragment**. Supply your
own `read_my_report` that checks the signed-in user's access and looks up a
saved job on the server every time.

```python
import streamlit as st
from worker_receipt import worker_receipt

@st.fragment
def report():
    receipt = read_my_report()
    worker_receipt(receipt["state"], key="monthly-report")
    if receipt["state"] == "succeeded":
        st.write(receipt["result"])

report()
```

Keep the control outside `st.form`, where Streamlit ignores trigger events.
A check reruns the fragment. Outside a fragment, it reruns the entire app.
Keep job submission and approval out of that path. The component receives
a fixed label, timing and control settings. Anything you display separately,
including the result, also goes to the browser. Authorize every read.

- `pending`, `queued`, `starting`, `running`, `retry_wait` and `cancel_requested`
  allow automatic and manual checks. Set `poll_seconds` to 1–3600 whole seconds,
  or `None` for manual checks only. Each tab checks separately.
- `ready` and `unconfirmed` allow manual checks only. Checking cannot approve a job.
- `succeeded`, `failed`, `cancelled` and `timed_out` stop the checks.
  Map any other states before calling the component.

Import the module once. It registers `primitive_worker_receipt` with Streamlit v2.
Give each instance a distinct, stable, non-sensitive key. Keep the job ID and
owner on the server. When updating the copied file, restart Streamlit.

## Run the local example

[stockroom.py](stockroom.py) reads a saved ten-week forecast. It opens SQLite
read-only with the saved revision. Everyone who can reach this app sees the
same shop. Use the synthetic sample on a private machine with persistent disk.

On macOS or Linux, use Bash or Zsh and Python 3.11+ with SQLite. In an active
virtual environment, run `python3 -m pip install -r requirements.txt` if
needed. Download [Stockroom weekly v0.2.0](https://github.com/primitivesystemsdev/examples/releases/tag/stockroom-weekly-v0.2.0)
and put `stockroom-weekly.zip` beside these files. From this folder, start
with two unused folder names.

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
input and calculation in `first_worker/model.py`. Start the viewer in this shell.

```sh
show_weekly_receipt() {
  python3 -m streamlit run stockroom.py --server.address 127.0.0.1 \
    --server.headless true --browser.gatherUsageStats false \
    --server.enableAgentApi false -- "$revision"
}
show_weekly_receipt
```

Open the printed loopback URL on this machine. **Waiting for approval**
means nothing is queued. Stop Streamlit with Ctrl+C. Only if you approve
that exact input and code, run this once.

```sh
python3 -EBS run_batch.py approve "$revision"
```

Expect `pending`. Run the worker in the foreground, then reopen the viewer.

```sh
python3 -EBS run_batch.py work "$revision" && show_weekly_receipt
```

Expect **Complete** and a p90 of **484** units of simulated demand.

To see a live update instead, keep the viewer open. In another terminal,
return to the saved folder and set `revision` to the exact value printed by
`prepare`. Select **Check now** in the app after approval to start automatic
checks. If the check time stalls while pending, reload the viewer.

If a reply gets lost, wait for the process to stop. Return to the saved
folder and run `python3 -EBS -m first_worker receipt`. Check the revision,
then follow [the recovery steps](https://github.com/primitivesystemsdev/examples/blob/618c84e42421a7e0a8815bfcdedcc31ec0c1b388/python/first_worker/BATCH.md#if-a-reply-is-lost-or-a-command-fails)
in `BATCH.md`. Never prepare a replacement or approve again to recover a result.

Run `python3 -m unittest -v test_worker_receipt` in the component source directory
to check the rendering rules. Tested with CPython 3.14.5 and Streamlit 1.69.0.
