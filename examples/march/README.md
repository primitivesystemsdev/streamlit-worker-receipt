# Check a March report from two shops

Can one Streamlit view switch shops without keeping the first shop’s answer?
[Try the exercise](exercise.py) with [the fragment](view.py) and the same
[reader](../../app_report.py) the app uses. The exercise also works without
Streamlit.

**Saved the request but missed the receipt?** If the app stored the
approval before submitting, [check the original ID](../../README.md#read-a-report-from-a-fastapi-worker)
with [reopen.py](reopen.py). This extra file is in the checkout.
Keep the same queue and approval. Skip the build for a recovery.

## Build from source

Use Python 3.11+ with SQLite, Bash or Zsh and a clean checkout of this
repository. To reproduce the published March ZIP with the earlier status
control, use the [v1 source](https://github.com/primitivesystemsdev/streamlit-worker-receipt/tree/9d150e5a9e7921a7ffe421722851a2bed62a4af2).
Download the [worker wheel](https://github.com/primitivesystemsdev/examples/releases/download/python-worker-fbc17a67/primitive_fastapi_forecast_demo-0.0.5-py3-none-any.whl)
to a private directory. Review [the builder](build.py) and
[the worker](https://github.com/primitivesystemsdev/examples/tree/fbc17a674e4bcd4b91c9e3557eeb8e1e9454e32c/python/first_worker/app_jobs).
The builder checks the wheel and source digests before copying files.
It never installs the wheel. The output directory must be new.

From the checkout root, set `wheel` to the absolute path of the download.

```sh
out=$(mktemp -d) &&
python3 -ISB examples/march/build.py "${wheel:?Set wheel first}" "$out/kit" &&
cd "$out/kit" &&
python3 -ISB -m zipfile -e streamlit-march.zip . &&
cd streamlit-march &&
python3 -EBS exercise.py
```

Expect **Pending**, two invoices for A, one for B and two unavailable
reports. Follow [START.md](START.md) in the extracted folder for the
optional Streamlit test. The kit puts the files at one level beside the
generated `report_jobs/` package. Run them there.

A calculation or component change requires a fresh review of its source
and the file digests in the builder.
