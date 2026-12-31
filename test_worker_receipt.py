"""Run with python -m unittest -v test_worker_receipt in a Streamlit environment."""

import json
import runpy
import shutil
import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import ANY, Mock, patch

from streamlit.testing.v1 import AppTest

from worker_receipt import worker_receipt


class ReceiptTest(unittest.TestCase):
    def test_viewer_in_fresh_checkout(self):
        demo = AppTest.from_file("stockroom.py").run()
        self.assertFalse(demo.exception)
        self.assertIn("#reopen-in-a-new-terminal", demo.info[0].value)
        self.assertIn("#run-the-local-example", demo.info[0].value)
        self.assertFalse(demo.get("bidi_component"))

    def test_ready_requires_a_queue(self):
        stubs = {
            "forecasts": SimpleNamespace(current=Mock(return_value={"state": "ready"})),
            "inventory_api": SimpleNamespace(Stopped=type("Stopped", (Exception,), {})),
        }
        with TemporaryDirectory() as folder, patch.dict(sys.modules, stubs):
            script = Path(folder, "stockroom.py")
            shutil.copy(Path(__file__).with_name("stockroom.py"), script)
            read = runpy.run_path(str(script))["read_forecast"]
            database = script.with_name("calculation.sqlite")
            with closing(sqlite3.connect(database)) as db:
                db.execute("CREATE TABLE stock (revision)")
                db.execute("INSERT INTO stock VALUES (?)", ("rev-1",))
                db.commit()
                before = database.read_bytes()
                self.assertIsNone(read("rev-1"))
                self.assertEqual(database.read_bytes(), before)
                db.execute("CREATE TABLE demo (key, stock, run, answer)")
                self.assertEqual(read("rev-1"), {"state": "ready"})

    def test_pending_saved_answer_hint(self):
        current = Mock(return_value={"state": "pending"})
        stubs = {
            "forecasts": SimpleNamespace(current=current),
            "inventory_api": SimpleNamespace(Stopped=type("Stopped", (Exception,), {})),
        }
        for name, revision, answer, hinted in (
            ("no answer", "rev-1", None, False),
            ("saved answer", "rev-1", "42", True),
            ("other revision", "rev-2", "42", False),
        ):
            with self.subTest(name), TemporaryDirectory() as folder:
                script = Path(folder, "stockroom.py")
                shutil.copy(Path(__file__).with_name("stockroom.py"), script)
                for module in stubs:
                    script.with_name(f"{module}.py").touch()
                database = script.with_name("calculation.sqlite")
                with closing(sqlite3.connect(database)) as db, db:
                    db.execute("CREATE TABLE forecasts (owner, revision, run, request_key, units)")
                    db.execute("CREATE TABLE demo (run, key, stock, answer)")
                    db.execute("INSERT INTO forecasts VALUES (1, ?, 'run-1', 'key-1', 12)", (revision,))
                    db.execute("INSERT INTO demo VALUES ('run-1', 'key-1', 12, ?)", (answer,))
                before = database.read_bytes()

                with (
                    patch.dict(sys.modules, stubs),
                    patch.object(sys, "argv", ["stockroom.py", "rev-1"]),
                ):
                    demo = AppTest.from_file(str(script)).run()
                    current.assert_called_with(ANY, 1, "rev-1")
                    current.reset_mock()
                    with patch.dict(sys.modules, {"streamlit": None, "worker_receipt": None}):
                        saved = runpy.run_path(str(script))["read_forecast"]("rev-1")

                self.assertFalse(demo.exception)
                self.assertFalse(demo.error)
                current.assert_called_with(ANY, 1, "rev-1")
                self.assertEqual(saved, {"state": "pending", "saved": hinted})
                self.assertEqual(len(demo.info), int(hinted))
                if hinted:
                    self.assertIn("The worker saved an answer", demo.info[0].value)
                    self.assertIn("run_batch.py status", demo.info[0].value)
                self.assertEqual(database.read_bytes(), before)

    def test_succeeded_requires_matching_worker_answer(self):
        result = {
            "horizon": 10, "trials": 5000, "meanHundredths": 46294,
            "p10": 442, "p50": 463, "p90": 484,
        }
        answer = json.dumps(result)
        current = Mock(return_value={"state": "succeeded", "result": result})
        target = SimpleNamespace(workspace="workspace-1", project="project-1", version="version-1")
        local = SimpleNamespace(TARGET=target)
        stubs = {
            "forecasts": SimpleNamespace(current=current),
            "inventory_api": SimpleNamespace(Stopped=type("Stopped", (Exception,), {})),
            "first_worker": SimpleNamespace(local=local),
            "first_worker.local": local,
        }
        for name, worker_answer, complete in (
            ("matching row", answer, True),
            ("missing row", None, False),
            ("different answer", json.dumps({**result, "p90": 485}), False),
        ):
            with self.subTest(name), TemporaryDirectory() as folder:
                script = Path(folder, "stockroom.py")
                shutil.copy(Path(__file__).with_name("stockroom.py"), script)
                for module in ("forecasts", "inventory_api"):
                    script.with_name(f"{module}.py").touch()
                database = script.with_name("calculation.sqlite")
                with closing(sqlite3.connect(database)) as db, db:
                    db.execute("""CREATE TABLE forecasts (owner, item, revision, run,
                        request_key, units, sent, workspace, project, version, answer)""")
                    db.execute("CREATE TABLE demo (run, key, stock, answer)")
                    db.execute(
                        "INSERT INTO forecasts VALUES (1, 1, 'rev-1', 'run-1', 'key-1', 12, 1, ?, ?, ?, ?)",
                        (target.workspace, target.project, target.version, answer),
                    )
                    if worker_answer is not None:
                        db.execute("INSERT INTO demo VALUES ('run-1', 'key-1', 12, ?)", (worker_answer,))
                before = database.read_bytes()

                with (
                    patch.dict(sys.modules, stubs),
                    patch.object(sys, "argv", ["stockroom.py", "rev-1"]),
                ):
                    demo = AppTest.from_file(str(script)).run()
                    current.assert_called_with(ANY, 1, "rev-1")
                    current.reset_mock()
                    with patch.dict(sys.modules, {"streamlit": None, "worker_receipt": None}):
                        saved = runpy.run_path(str(script))["read_forecast"]("rev-1")

                self.assertEqual(database.read_bytes(), before)
                self.assertFalse(demo.exception)
                current.assert_called_with(ANY, 1, "rev-1")
                labels = [json.loads(item.proto.json)["label"] for item in demo.get("bidi_component")]
                expected = {"state": "succeeded", "result": result} if complete else None
                self.assertEqual(saved, expected)
                self.assertEqual("Complete" in labels, complete)
                self.assertEqual([metric.value for metric in demo.metric], ["484"] if complete else [])
                self.assertEqual([json.loads(code.value) for code in demo.code], [result] if complete else [])
                self.assertEqual(bool(demo.error), not complete)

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
