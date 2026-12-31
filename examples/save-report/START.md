# Save and download your first Streamlit report

Can a payment of 125 cents cover invoices of 50 and 75 cents? Click once
to save the question, let a separate Python worker calculate the answer,
then reopen the app and download the same result.

Use this synthetic sample on one private Mac or Linux machine with persistent
disk, Python 3.11+ and SQLite. Anyone who can reach this app can save or
see its report. Do not deploy it. Keep the folder and its database together.

## Check the example

Open a terminal in this extracted folder. Review the files first.
If you need Streamlit 1.69.0, these setup commands use the network.

```sh
python3 -m venv .venv &&
  . .venv/bin/activate &&
  python3 -m pip install -r requirements.txt
```

Run `python3 -EB check_save.py` before editing. It checks that the command
shown before the click uses `wait-checked`, then simulates losing the save
reply and recovering the same download. It uses a temporary database
and runs the worker in a separate Python process without installed packages.
Expect **One save, lost reply, recovered pending and complete. Changed input blocked.**

## Start one worker

Initialize the report **once**, in this new folder only.

```sh
python3 -EBS saved_report.py init
```

Open or reopen the app here.

```sh
python3 -EB -m streamlit run page.py --server.address 127.0.0.1 \
  --server.headless true --browser.gatherUsageStats false --server.enableAgentApi false
```

1. Open the local address shown. Check the input and expand **Start the worker before clicking Save report**.
2. Open a second terminal in this same folder with Python 3.11+. Run `report_dir="$(pwd -P)"`, then run the displayed `wait-checked` command once.
3. Wait for the prompt. Click **Save report** within 60 seconds. Leave the worker terminal open until it prints `succeeded`. You can close the tab after saving.
4. Reopen the page. Expect **Complete** and `{"minimumInvoices": 2}`. Click **Download report** to keep `my-report.json`.

If you lose a reply, reload the original page. A saved report can show
**Pending** while work runs or after it stops. Let the worker exit first.
To check without starting work, replace `work-checked` with `status-checked`
in the command shown under **Pending**. Resolve errors before running
`work-checked` once. An interrupted calculation can run again.

For a different calculation, use a fresh folder and follow
[Try your own function](https://github.com/primitivesystemsdev/streamlit-worker-receipt/tree/main/examples/save-report#try-your-own-function)
before initializing.
