"""Isolate every test run: private HOME and database, so tests never touch real EZLA data."""
import os, sys, tempfile
from pathlib import Path
_tmp = tempfile.mkdtemp(prefix="ezla_test_")
os.environ["HOME"] = _tmp
os.environ["EZLA_DB"] = os.path.join(_tmp, "test.db")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
