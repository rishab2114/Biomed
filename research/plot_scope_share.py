"""Generate Figure 1 with the standard library. Run with --check to verify the committed SVG."""
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
FIGURE = ROOT / "manuscript/scope_share.svg"


def primary():
    def load(name):
        return json.loads((ROOT / f"benchmarks/aggregate/{name}.json").read_text())
    first, many = load("reference_version_uncertainty"), load("many_callers")["rounds"]
    rows = {"HG002 DRAGEN": first["hg002_v332_v421"]["classes"],
            "HG003 DeepVariant": first["second_caller"]["HG003"]["classes"]}
    for sample in ("HG003", "HG005", "HG007"):
        rows[sample + " DRAGEN"] = first["samples"][sample]["classes"]
    for k in "AB":
        for key, row in many[k]["callsets"].items():
            rows[many[k]["sample"] + " " + key] = row
    if len(rows) != 41:
        raise ValueError("unexpected primary comparison count")

    def fraction(data):
        r = data["recall_pp"]
        scope = abs(r["old_scope_restriction"] + r["new_scope_expansion"])
        return scope / (scope + abs(r["truth_change_on_shared"]))
    return {v: {name: fraction(row[v]) for name, row in rows.items()} for v in ("snp", "indel")}


def render():
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 282" font-family="sans-serif" font-size="14" fill="#183346">',
           '<title>Net scope shares in the 41 primary comparisons per variant class</title>',
           '<rect width="720" height="282" fill="#f1f6f6"/>',
           '<text x="104" y="21">Larger label effect</text><text x="692" y="21" text-anchor="end">Larger scope effect</text>']
    for p in [0, 25, 50, 75, 100]:
        x = 104 + p * 5.88
        colour = "#456576" if p == 50 else "#cedcdd"
        svg += [f'<path d="M{x} 31V251" stroke="{colour}" stroke-dasharray="4 3"/>',
                f'<text x="{x}" y="271" text-anchor="middle">{p}%</text>']
    for (k, rows), label, y in zip(primary().items(), ("SNVs", "Indels"), (86, 196)):
        svg += [f'<text x="14" y="{y-4}" font-weight="bold">{label}</text>',
                f'<text x="14" y="{y+14}">{median(rows.values()):.1%} med.</text>']
        placed = []
        for name, share in sorted(rows.items(), key=lambda q: q[1]):
            x = 104 + 588 * share
            dy = next(d for i in range(42) for d in (i*6, -i*6)
                      if all((x-a)**2 + (d-b)**2 >= 35 for a, b in placed))
            if abs(dy) > 51:
                raise ValueError("markers exceed row")
            placed.append((x, dy))
            color = "#006e69" if share > 0.5 else "#af481a"
            svg.append(f'<circle cx="{x:.3f}" cy="{y+dy}" r="2.85" fill="{color}"><title>{name} {k} {share:.2%}</title></circle>')
            if share <= 0.5:
                svg.append(f'<text x="{x-8:.2f}" y="{y+dy+5}" text-anchor="end" fill="{color}">{name.split()[-1]}</text>')
    return "\n".join([*svg, "</svg>", ""])


if __name__ == "__main__":
    if "--check" in sys.argv:
        if FIGURE.read_text() != render():
            raise SystemExit("Figure 1 differs from the primary data")
    else:
        FIGURE.write_text(render())
