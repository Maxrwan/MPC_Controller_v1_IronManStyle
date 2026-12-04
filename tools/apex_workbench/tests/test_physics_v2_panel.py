"""Headless tests in the existing Workbench environment; no APEX imports allowed."""

import importlib.abc
import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[3]


class DenyNumericalImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "apex" or fullname.startswith("apex."):
            raise AssertionError("GUI preparation must not load the numerical APEX stack")


class PhysicsV2PanelTests(unittest.TestCase):
    def test_distinct_preset_and_all_cases_remain_gated(self):
        guard = DenyNumericalImports()
        sys.meta_path.insert(0, guard)
        try:
            app = AppTest.from_file(str(ROOT / "tools/apex_workbench/physics_v2_app.py"))
            app.run()
            self.assertEqual(len(app.exception), 0, list(app.exception))
            self.assertEqual(app.title[0].value, "Physics Refinement V2")
            self.assertEqual(
                app.selectbox(key="physics_v2_preset").value, "Physics Refinement V2 · Experimental"
            )
            for case in ("G5", "E5", "G10", "D5", "M5"):
                app.selectbox(key="physics_v2_case").set_value(case).run()
                self.assertEqual(len(app.exception), 0, list(app.exception))
                self.assertTrue(app.button(key="physics_v2_run").disabled)
                self.assertIn("Independent Engineering Review", app.warning[0].value)
            self.assertTrue(all(not key.startswith("apex.") for key in sys.modules))
        finally:
            sys.meta_path.remove(guard)


if __name__ == "__main__":
    unittest.main()
