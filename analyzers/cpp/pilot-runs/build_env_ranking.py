"""Ranking behind build-env.md section 2: dependents per package in the C++ registry frames (boost-* merged).

  python3 -I build_env_ranking.py [/home/user/research-work/sampling-cpp/dependents.tsv]
"""
import csv
import sys
from collections import defaultdict

path = sys.argv[1] if len(sys.argv) > 1 else "/home/user/research-work/sampling-cpp/dependents.tsv"
d = defaultdict(int)
for r in csv.DictReader(open(path), delimiter="\t"):
    n = r["package"].lower()
    if n.startswith("boost-"):
        n = "boost"
    d[n] += int(r["dependents"])
for k, v in sorted(d.items(), key=lambda x: (-x[1], x[0])):
    if v >= 19:
        print(f"{v}\t{k}")
