"""Run after installing Streamlit. Does not modify baseline audit."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest
from pipeline import ROOT
class StreamlitTests(unittest.TestCase):
 def test_all_pages(self):
  app=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
  self.assertFalse(app.exception)
  for page in app.sidebar.radio[0].options:
   app.sidebar.radio[0].set_value(page).run();self.assertFalse(app.exception, f'{page}: {app.exception}')
if __name__=='__main__':unittest.main()
