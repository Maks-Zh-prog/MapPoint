"""Compatibility with the MapPoint 2.5.1 import path."""
import sys
from MapPointCore import pipeline

sys.modules[__name__] = pipeline
