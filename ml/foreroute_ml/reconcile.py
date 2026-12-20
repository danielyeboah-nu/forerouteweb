"""Reconcile per-state row counts: PR #1 README claim vs validation_report.json vs the Parquet files."""
import argparse
import json

from . import loaders
from .config import AUDIT_DIR, PR1_CLAIMED_ROWS, PR1_CLAIMED_TOTAL, PR1_COMMIT, STATES

ID_COLS = {"ME": "CRASH_ID", "MA": "CRASH_NUMB", "CT": "CrashID", "VT": "REPORTNUMBER", "RI": "CrashReportID_Text"}


def _alignment(state: str) -> dict:
    raw = loaders.load_raw(state, [ID_COLS[state], "OBJECTID"])
    norm = loaders.load_normalized(state, ["crash_id"])
    rid = raw[ID_COLS[state]].astype(str).where(raw[ID_COLS[state]].notna(), raw["OBJECTID"].astype(str))
    same = int((rid.values == norm["crash_id"].astype(str).values).sum())
    return {"id_col": ID_COLS[state], "row_aligned_ids": same, "duplicate_crash_ids": int(norm["crash_id"].duplicated().sum())}


def reconcile() -> dict:
    report = loaders.validation_report()
    rows = {}
    for s in STATES:
        v = report[s]
        raw_n, norm_n = loaders.row_count("raw", s), loaders.row_count("normalized", s)
        rows[s] = {
            "readme_claim": PR1_CLAIMED_ROWS[s],
            "validation_service_count": v["service_count_sum"],
            "validation_raw_rows": v["raw_rows"],
            "validation_normalized_rows": v["normalized_rows"],
            "parquet_raw_rows": raw_n,
            "parquet_normalized_rows": norm_n,
            "match": len({PR1_CLAIMED_ROWS[s], v["service_count_sum"], v["raw_rows"], v["normalized_rows"], raw_n, norm_n}) == 1,
            **_alignment(s),
        }
    total = sum(r["parquet_normalized_rows"] for r in rows.values())
    return {
        "commit": PR1_COMMIT,
        "states": rows,
        "total_parquet_rows": total,
        "readme_claim_total": PR1_CLAIMED_TOTAL,
        "all_match": all(r["match"] for r in rows.values()) and total == PR1_CLAIMED_TOTAL,
    }


def to_markdown(r: dict) -> str:
    lines = [
        "| State | README claim | Service count | Raw parquet | Normalized parquet | Match | Raw/normalized ids aligned | Duplicate crash_id |",
        "|---|---:|---:|---:|---:|---|---:|---:|",
    ]
    for s, x in r["states"].items():
        lines.append(
            f"| {s} | {x['readme_claim']:,} | {x['validation_service_count']:,} | {x['parquet_raw_rows']:,} | "
            f"{x['parquet_normalized_rows']:,} | {'yes' if x['match'] else 'NO'} | {x['row_aligned_ids']:,} | {x['duplicate_crash_ids']:,} |"
        )
    lines.append(f"| **Total** | **{r['readme_claim_total']:,}** | | | **{r['total_parquet_rows']:,}** | {'yes' if r['all_match'] else 'NO'} | | |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(AUDIT_DIR / "reconciliation.json"))
    args = ap.parse_args()
    r = reconcile()
    AUDIT_DIR.mkdir(exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(r, f, indent=2)
    print(to_markdown(r))
    raise SystemExit(0 if r["all_match"] else 1)


if __name__ == "__main__":
    main()
