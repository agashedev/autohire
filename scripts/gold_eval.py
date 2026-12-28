#!/usr/bin/env python3
"""Measure AutoHire's accuracy against YOUR labels (v7.5.56).

1. Copy data/gold/gold_labels_template.csv -> data/gold/gold_labels.csv and label 60-100 real jobs:
   url,label   where label is one of: apply | maybe | skip   (your own honest decision)
2. Run a normal search/evaluation so jobs are stored, or pass an evaluations JSON export:
       python scripts/gold_eval.py --labels data/gold/gold_labels.csv --evals data/evaluations.json
3. Read the report: precision@K, recall of your 'apply' jobs in the top K, agreement matrix between
   AutoHire's recommendation and your label, and the false-skip list (jobs you wanted that were scored low).
Re-run after EVERY prompt/model/ranking change. If these numbers don't improve, the change didn't help.
"""
import argparse, csv, json, sys
from collections import Counter
from pathlib import Path

def _bucket(rec: str, score) -> str:
    r = (rec or "").lower()
    if "strong" in r or r == "apply": return "apply"
    if "consider" in r or "check" in r: return "maybe"
    return "skip"

def load_evals(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("evaluations") or data.get("items") or list(data.values())
    out = {}
    for e in rows:
        if not isinstance(e, dict): continue
        url = e.get("url") or (e.get("job") or {}).get("url") or ""
        if url:
            out[url.split("#")[0].rstrip("/")] = e
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default="data/gold/gold_labels.csv")
    ap.add_argument("--evals", default="data/evaluations.json")
    ap.add_argument("-k", type=int, default=10)
    a = ap.parse_args()
    lp, ep = Path(a.labels), Path(a.evals)
    if not lp.exists() or not ep.exists():
        sys.exit(f"Missing file: {lp if not lp.exists() else ep}. See the docstring at the top of this script.")
    labels = {}
    with lp.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            u = (r.get("url") or "").split("#")[0].rstrip("/"); l = (r.get("label") or "").strip().lower()
            if u and l in ("apply", "maybe", "skip"): labels[u] = l
    evals = load_evals(ep)
    rows = []
    for u, lab in labels.items():
        e = evals.get(u)
        if not e: continue
        score = e.get("matchScore") if e.get("matchScore") is not None else (e.get("suitability") or {}).get("weightedScore")
        if e.get("evaluation_status") == "failed" or score is None:
            continue
        rows.append((u, lab, _bucket(e.get("recommendation"), score), float(score), e.get("title") or (e.get("job") or {}).get("title", "")))
    if not rows:
        sys.exit("No labelled jobs matched stored evaluations (compare URLs).")
    rows.sort(key=lambda r: -r[3])
    top = rows[:a.k]
    want = [r for r in rows if r[1] == "apply"]
    p_at_k = sum(1 for r in top if r[1] == "apply") / max(1, len(top))
    rec_k = sum(1 for r in top if r[1] == "apply") / max(1, len(want))
    agree = sum(1 for r in rows if r[1] == r[2]) / len(rows)
    print(f"Labelled jobs matched: {len(rows)}   (apply={len(want)}, maybe={sum(r[1]=='maybe' for r in rows)}, skip={sum(r[1]=='skip' for r in rows)})")
    print(f"precision@{a.k}: {p_at_k:.0%}   recall of your 'apply' jobs in top {a.k}: {rec_k:.0%}   overall agreement: {agree:.0%}\n")
    print("Confusion (rows = your label, cols = AutoHire):")
    c = Counter((r[1], r[2]) for r in rows)
    print("            " + "".join(f"{x:>8}" for x in ("apply", "maybe", "skip")))
    for lab in ("apply", "maybe", "skip"):
        print(f"  {lab:<9} " + "".join(f"{c[(lab, x)]:>8}" for x in ("apply", "maybe", "skip")))
    misses = [r for r in rows if r[1] == "apply" and r[2] == "skip"]
    if misses:
        print("\nFALSE SKIPS (you wanted these, AutoHire scored them low) - inspect these first:")
        for r in misses[:15]: print(f"  {r[3]:>5.0f}  {r[4][:70]}  {r[0][:80]}")
    fps = [r for r in rows if r[1] == "skip" and r[2] == "apply"]
    if fps:
        print("\nFALSE APPLIES (AutoHire recommended, you'd skip):")
        for r in fps[:15]: print(f"  {r[3]:>5.0f}  {r[4][:70]}  {r[0][:80]}")

if __name__ == "__main__":
    main()
