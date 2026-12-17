#!/usr/bin/env python3
"""Summarize logs/requests.jsonl: which endpoints the client calls, how often,
and whether they're handled yet. Usage: python summarize_log.py"""
import json, collections, sys
c, h = collections.Counter(), {}
try:
    for line in open("logs/requests.jsonl"):
        r = json.loads(line)
        k = f'{r["method"]} {r["path"]}'
        c[k] += 1; h[k] = r["handled"]
except FileNotFoundError:
    sys.exit("No log yet - run server.py and launch the game first.")
for k, n in c.most_common():
    print(f'{n:5d}  {"OK       " if h[k] else "UNHANDLED"}  {k}')
