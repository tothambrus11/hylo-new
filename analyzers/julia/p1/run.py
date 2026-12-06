#!/usr/bin/env python3
"""Entry point for level P1: the shared command line (analyzers/README.md) with --level P1.
    p1/run.py --repo <checkout> --out <records.jsonl> --run-meta <run.json> [options of ../analyze]"""
import os
import runpy
import sys

sys.argv = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analyze"), "--level", "P1"] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
