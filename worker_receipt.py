"""A Streamlit v2 status control for a job the server already knows about."""

import time

import streamlit as st

_ACTIVE = {
    "pending": "Pending",
    "queued": "In the queue",
    "starting": "Starting",
    "running": "Running",
    "retry_wait": "Waiting to retry",
    "cancel_requested": "Cancellation requested",
}
_LABELS = {
    **_ACTIVE,
    "ready": "Waiting for approval",
    "unconfirmed": "Approval unconfirmed",
    "succeeded": "Complete",
    "failed": "Failed",
    "cancelled": "Cancelled",
    "timed_out": "Timed out",
}

_HTML = """
<div class="receipt">
  <div><strong role="status"></strong><br><small></small></div>
  <button type="button" hidden>Check now</button>
</div>
"""
_CSS = """
.receipt { display: flex; align-items: center; justify-content: space-between;
  gap: .8rem; flex-wrap: wrap; padding: .8rem; border-radius: .6rem;
  border: 1px solid color-mix(in srgb, currentColor 25%, transparent); }
button { color: inherit; background: transparent; font: inherit;
  cursor: pointer; border: 1px solid; border-radius: .45rem; padding: .5rem .9rem; }
button:disabled { opacity: .6; cursor: wait; }
"""

_JS = """
export default function ({parentElement: root, data, setTriggerValue}) {
  // Streamlit can update data several times before the unmount cleanup.
  const dispose = Symbol.for("primitive_worker_receipt.cleanup");
  root[dispose]?.();
  const doc = root.ownerDocument;
  const button = root.querySelector("button");
  const detail = root.querySelector("small");
  const stamp = "Checked " + new Date(data.checked).toLocaleTimeString();
  root.querySelector("strong").textContent = data.label;
  detail.textContent = stamp +
    (data.delay ? " · Every " + data.delay + "s while visible" : "");
  button.hidden = !data.manual;
  button.disabled = false;
  if (!data.manual) return;

  let timer;
  let sent = false;
  function refresh() {
    if (sent || doc.hidden) return;
    // Only a new render can restart polling. Allow a manual check if it never arrives.
    sent = true;
    clearTimeout(timer);
    doc.removeEventListener("visibilitychange", visibility);
    button.disabled = true;
    detail.textContent = stamp + " · Checking…";
    timer = setTimeout(() => {
      sent = false;
      button.disabled = false;
      detail.textContent = stamp + " · No update yet. Check again.";
    }, 30_000);
    setTriggerValue("check", true);
  }
  function visibility() {
    clearTimeout(timer);
    if (!doc.hidden) refresh();
  }
  button.addEventListener("click", refresh);
  if (data.delay) {
    doc.addEventListener("visibilitychange", visibility);
    if (!doc.hidden) timer = setTimeout(refresh, data.delay * 1000);
  }
  function cleanup() {
    sent = true;
    clearTimeout(timer);
    button.removeEventListener("click", refresh);
    doc.removeEventListener("visibilitychange", visibility);
    if (root[dispose] === cleanup) delete root[dispose];
  }
  root[dispose] = cleanup;
  return cleanup;
}
"""

_render = st.components.v2.component(
    "primitive_worker_receipt", html=_HTML, css=_CSS, js=_JS
)


def worker_receipt(state: str, *, key: str, poll_seconds: int | None = 10) -> None:
    """Render after an authorized status read inside a read-only @st.fragment.

    Keep it outside forms. Use a stable, non-sensitive widget key.
    Pass None for manual checks only.
    A check reruns the enclosing fragment, or the entire script outside one.
    """
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Choose a stable, nonempty widget key")
    if not isinstance(state, str) or state not in _LABELS:
        raise ValueError("Unknown worker state")
    if poll_seconds is not None and (
        type(poll_seconds) is not int or not 1 <= poll_seconds <= 3600
    ):
        raise ValueError("Use 1 to 3600 whole seconds or None")
    active = state in _ACTIVE
    _render(
        data={
            "label": _LABELS[state],
            "checked": time.time_ns() // 1_000_000,
            "manual": active or state in {"ready", "unconfirmed"},
            "delay": poll_seconds if active else None,
        },
        key=key,
        on_check_change=lambda: None,
    )
