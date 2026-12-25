"""Production entry point; use one worker with threads."""
import os
os.environ["OLT_PRODUCTION"] = "1"
from app import app
