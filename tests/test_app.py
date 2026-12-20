"""Server-side Streamlit smoke test (does not substitute for browser checks)."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

class AppSmokeTests(unittest.TestCase):
    def test_all_workspaces(self):
        app=Path(__file__).resolve().parents[1]/"app.py"
        at=AppTest.from_file(str(app),default_timeout=30).run()
        self.assertFalse(at.exception)
        for workspace in ("Pressure traverse","Well tests","Scenario lab","Methods","Overview"):
            at.radio[0].set_value(workspace).run()
            self.assertFalse(at.exception,workspace)
        from nodeshift.studio import frames
        from nodeshift.engine import State, head
        data=frames(State(320,18,30,1.3,head(2000,850)))
        self.assertEqual(len(data),121)
        for i,(q,a,b,j,k) in enumerate(data):
            self.assertAlmostEqual(q,data[0][0]*(1-i/200))
            self.assertAlmostEqual(a,320-q/j)
            self.assertAlmostEqual(b,30+head(2000,850)+k*(q/1000)**2)
