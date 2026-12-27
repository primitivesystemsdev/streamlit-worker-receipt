"""Run with python -m unittest -v test_worker_receipt in a Streamlit environment."""

import json
import unittest

from streamlit.testing.v1 import AppTest

from worker_receipt import worker_receipt


class ReceiptTest(unittest.TestCase):
    def test_viewer_in_fresh_checkout(self):
        demo = AppTest.from_file("stockroom.py").run()
        self.assertFalse(demo.exception)
        self.assertIn("#reopen-in-a-new-terminal", demo.info[0].value)
        self.assertIn("#run-the-local-example", demo.info[0].value)
        self.assertFalse(demo.get("bidi_component"))

    def test_render_policy(self):
        demo = AppTest.from_string("""
from worker_receipt import worker_receipt
worker_receipt("pending", key="a", poll_seconds=30)
worker_receipt("running", key="b", poll_seconds=None)
worker_receipt("unconfirmed", key="c")
worker_receipt("succeeded", key="d")
worker_receipt("failed", key="e")
worker_receipt("ready", key="f")
""").run()
        self.assertFalse(demo.exception)
        states = [json.loads(item.proto.json) for item in demo.get("bidi_component")]
        self.assertEqual([s["delay"] for s in states], [30, None, None, None, None, None])
        self.assertEqual(
            [s["manual"] for s in states], [True, True, True, False, False, True]
        )
        self.assertEqual(states[-1]["label"], "Waiting for approval")
        for state in states:
            self.assertEqual(set(state), {"label", "checked", "manual", "delay"})

    def test_bad_inputs(self):
        for key in (None, "", "   "):
            with self.assertRaises(ValueError):
                worker_receipt("pending", key=key)
        for seconds in (False, 0, 3601, 2.5, "5"):
            with self.assertRaises(ValueError):
                worker_receipt("pending", key="a", poll_seconds=seconds)
        with self.assertRaisesRegex(ValueError, "^Unknown worker state$"):
            worker_receipt("internal details", key="a")


if __name__ == "__main__":
    unittest.main()
