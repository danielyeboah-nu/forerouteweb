"""Render markdown tables from audit/audit_results.json."""
import json
import sys

from .config import AUDIT_DIR, STATES

LV = ["K", "A", "B", "C", "I", "O", "U"]


def tables(r: dict) -> str:
    out = []
    out.append("### Q7 offset: PR #1 crash_ts hour minus source local hour\n")
    out.append("| State | Local field | Rows compared | Offset | Rows in DST | Rows in standard time |\n|---|---|---:|---:|---:|---:|")
    for s, v in r["q7"]["offsets"].items():
        for off, d in v["offset_hours_by_dst"].items():
            out.append(f"| {s} | `{v['local_field']}` | {v['compared_rows']:,} | {off} | {d.get('dst', 0):,} | {d.get('standard', 0):,} |")
    out.append("\n### Hour-of-day after correction (America/New_York)\n")
    out.append("| State | Basis | Peak local hour | Quietest local hour | Rows at exactly 00:00:00 local |\n|---|---|---:|---:|---:|")
    for s in STATES:
        h = r["q7"]["hour_profiles"][s]
        out.append(f"| {s} | {r['q7']['basis'][s].get('detected', r['q7']['basis'][s].get('ts_basis'))} | {h['corrected_local_peak_hour']} | {h['corrected_local_min_hour']} | {h['exact_local_midnight_rows']:,} |")
    out.append("\n### Filter funnel (rows after each step)\n")
    steps = [x["step"] for x in r["funnel"]["ME"]]
    out.append("| Step | " + " | ".join(STATES) + " | Total |\n|---|" + "---:|" * (len(STATES) + 1))
    for i, st in enumerate(steps):
        vals = [r["funnel"][s][i]["rows"] for s in STATES]
        out.append(f"| {st} | " + " | ".join(f"{v:,}" for v in vals) + f" | {sum(vals):,} |")
    out.append("\n### Q6 severity in the training window (after coords, bbox, dedup and time_known; animal crashes are kept)\n")
    out.append("| State | Rows | " + " | ".join(LV) + " | Injury+ (KABC+I) | KAB |\n|---|---:|" + "---:|" * (len(LV) + 2))
    for s in STATES:
        v = r["q6"][s]
        c = v["severity_counts"]
        kab = f"{v['label_KAB']:,}" if v["label_KAB"] is not None else "n/a"
        out.append(f"| {s} | {v['rows']:,} | " + " | ".join(f"{c.get(l, 0):,}" for l in LV)
                   + f" | {v['label_injury_plus_KABC']:,} ({v['label_injury_plus_KABC'] / v['rows']:.1%}) | {kab} |")
    out.append("\n### Q6 injury+ rows by year\n")
    out.append("| State | 2021 | 2022 | 2023 | 2024 | 2025 |\n|---|---:|---:|---:|---:|---:|")
    for s in STATES:
        by = r["q6"][s]["by_year"]
        row = []
        for y in ["2021", "2022", "2023", "2024", "2025"]:
            c = by.get(y, {})
            inj, tot = sum(c.get(l, 0) for l in "KABCI"), sum(c.values())
            row.append(f"{inj:,} / {tot:,}")
        out.append(f"| {s} | " + " | ".join(row) + " |")
    out.append("\n### Q5 animal crashes in the training window\n")
    out.append("| State | Field | Rows | deer | moose | other_wild | animal_other | domestic | Animal total | Share | PR #1 `wildlife` flag | Flag but not first-harmful |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in STATES:
        v = r["q5"][s]
        c = v["animal_class_counts"]
        f = ", ".join(f"`{x}`" for x in v["source_fields"]) if v["source_fields"] else "none (not recorded)"
        out.append(f"| {s} | {f} | {v['rows']:,} | " + " | ".join(f"{c.get(k, 0):,}" for k in ["deer", "moose", "other_wild", "animal_other", "domestic"])
                   + f" | {v['animal_primary_rows']:,} | {v['animal_primary_share']:.1%} | {v['pr1_wildlife_flag_rows']:,} | {v['flag_not_primary']:,} |")
    return "\n".join(out)


if __name__ == "__main__":
    r = json.loads((AUDIT_DIR / "audit_results.json").read_text())
    sys.stdout.write(tables(r) + "\n")
