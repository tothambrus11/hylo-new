#!/usr/bin/env python3
"""Context of the audit's log flags (manual review step of main-study/labels/_audit/manual-review.md).

  python3 -I main-study/review_flags.py LOG TERM [TERM ...]

For every occurrence of a term in the session log, prints where it occurs: in a tool call the
labeller made (its command or path is printed: that is the evidence that matters), in the
output of a Read of a named file, or in the labeller's own text. Occurrences inside the output
of reads of allowed files (spec/, the guide, the brief, analyzers/common/validate.py) are
counted as benign; everything else is printed for review.
"""
import json
import re
import sys

ALLOWED = ("/home/user/research/spec/", "labelling-guide.md", "labeller-brief.md",
           "analyzers/common/validate.py")
log, terms = sys.argv[1], sys.argv[2:]
pat = re.compile("|".join(re.escape(t) for t in terms))
calls = {}
benign, other = 0, []
for line in open(log):
    try:
        d = json.loads(line)
    except json.JSONDecodeError:
        continue
    msg = d.get("message") or {}
    content = msg.get("content")
    if not isinstance(content, list):
        continue
    for c in content:
        if c.get("type") == "tool_use":
            inp = json.dumps(c.get("input"))
            calls[c.get("id")] = inp
            if pat.search(inp):
                other.append(("TOOL CALL", inp[:400]))
        elif c.get("type") == "tool_result":
            text = json.dumps(c.get("content"))
            if pat.search(text):
                src = calls.get(c.get("tool_use_id"), "?")
                if any(a in src for a in ALLOWED) and '"file_path"' in src:
                    benign += len(pat.findall(text))
                else:
                    for m in pat.finditer(text):
                        other.append(("RESULT of " + src[:200], text[max(0, m.start() - 200):m.end() + 100]))
        elif c.get("type") == "text" and pat.search(c.get("text", "")):
            t = c["text"]
            for m in pat.finditer(t):
                other.append(("OWN TEXT", t[max(0, m.start() - 200):m.end() + 100]))
print(f"benign occurrences (reads of allowed files): {benign}")
for kind, ctx in other:
    print(f"--- {kind}\n{ctx}")
