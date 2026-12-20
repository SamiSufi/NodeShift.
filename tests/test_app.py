"""Server-side Streamlit smoke test (does not substitute for browser checks)."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

class AppSmokeTests(unittest.TestCase):
    def test_all_workspaces(self):
        app=Path(__file__).resolve().parents[1]/"app.py"
        at=AppTest.from_file(str(app),default_timeout=30).run()
        self.assertFalse(at.exception)
        for workspace in ("Presentation replay","Field-data diagnostics","Scenario lab","Method & validation","Matched-loss demo"):
            at.radio[0].set_value(workspace).run()
            self.assertFalse(at.exception,workspace)
        at.radio[1].set_value("B · Outflow restriction").run()
        self.assertFalse(at.exception)
