#!/usr/bin/env python3
"""Turns the raw results.json of scripts/assurance_12.py into markdown tables for the assurance report, without editing any value.
Usage: assurance_tables.py results.json [--public]   (--public hides the names and wording of confidential prompts)"""
import json, sys

R = json.load(open(sys.argv[1]))
S = R["sections"]
PUBLIC = "--public" in sys.argv


def cell(x):
    return "" if x is None else str(x)


def rows_table(name, cols):
    rows = (S.get(name) or {}).get("rows", [])
    if not rows:
        return f"_No rows recorded for {name}._\n"
    out = ["| " + " | ".join(c[0] for c in cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(cell(c[1](r)) for c in cols) + " |")
    return "\n".join(out) + "\n"


def tm(r, k):
    return ((r.get("timings") or {}).get(k))


COMMON = [("Case", lambda r: r.get("name")), ("State", lambda r: r.get("state") or ("error" if r.get("error") else "")), ("Valid", lambda r: r.get("valid")),
          ("Seconds", lambda r: r.get("seconds")), ("Attempts", lambda r: r.get("attempts")), ("Items lost", lambda r: len(r.get("lost") or [])),
          ("Invented items", lambda r: len(r.get("leaked") or [])), ("Applied by Studio", lambda r: len(r.get("applied_by_studio") or [])), ("Repaired by Studio", lambda r: len(r.get("repaired_by_studio") or []))]
print("### Stress and edge cases\n")
print(rows_table("stress", COMMON))
print("### Conversation memory across revisions\n")
print(rows_table("memory", COMMON + [("Scope", lambda r: r.get("scope"))]))
print("### The seven requests, in order, on one email\n")
print(rows_table("mandate", COMMON + [("Scope", lambda r: r.get("scope"))]))
print("### Supplied campaign prompts\n")
print(rows_table("veryn", [("Prompt", lambda r: ("prompt " + str(r.get("name"))[-1]) if PUBLIC else r.get("name"))] + COMMON[1:] + [("Words", lambda r: r.get("words")), ("Reading s", lambda r: r.get("interpretation_seconds"))]))
print("### Performance\n")
print(rows_table("perf", [("Run", lambda r: r.get("run")), ("Wall s", lambda r: r.get("wall")), ("Reading s", lambda r: (r.get("timings") or {}).get("interpret_s")), ("Design s", lambda r: (r.get("timings") or {}).get("model_inference_s")),
                         ("Validation and other s", lambda r: (r.get("timings") or {}).get("validation_and_other_s")), ("Render s", lambda r: (r.get("timings") or {}).get("render_s"))]))
