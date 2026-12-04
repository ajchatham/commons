"""Contract and schedule tracker for the Washington Bridge westbound replacement.

Nothing here is projected or adjusted for inflation: sums, shares and month counts on the public
records in ../data/, matching the Commons Atlas tracker rule. Running this file also redraws
../charts/cost-history.svg.
"""
import _setup  # noqa: F401
from commons import fmt, metrics, path, read_csv

STUDY = "washington-bridge"


def _ym(s):
    parts = [int(p) for p in s.split("-")[:2]]
    return parts[0] * 12 + parts[1]


def numbers():
    f = metrics(STUDY, "funding.csv")
    ests = [r for r in read_csv(STUDY, "data", "estimates.csv") if r["scope"] == "all"]
    cos = read_csv(STUDY, "data", "change-orders.csv")
    contracts = {r["id"]: float(r["award_usd"]) for r in read_csv(STUDY, "data", "contracts.csv")}
    sched = read_csv(STUDY, "data", "schedule.csv")

    first_low = float(ests[0]["low_usd"])
    first_high = float(ests[0]["high_usd"])
    current_budget = f["demolition_budget"] + f["new_bridge_budget"]
    total_with_emergency = current_budget + f["emergency_repairs_budget"]
    paid = f["paid_demolition"] + f["paid_new_bridge"]
    federal_grants = f["mega_grant"] + f["infra_grant"]
    aetna_co = sum(float(r["amount_usd"]) for r in cos if r["contractor_id"] == "aetna")
    slip_months = _ym(sched[-1]["promised"]) - _ym(sched[0]["promised"])

    return {
        "first_estimate_low": first_low,
        "first_estimate_high": first_high,
        "current_budget": current_budget,
        "total_with_emergency": total_with_emergency,
        "budget_growth_from_high": current_budget - first_high,
        "budget_growth_share": (current_budget - first_high) / first_high,
        "paid_to_date": paid,
        "paid_share": paid / current_budget,
        "federal_grants": federal_grants,
        "federal_share": federal_grants / current_budget,
        "aetna_award": contracts["aetna"],
        "aetna_change_orders": aetna_co,
        "aetna_revised": contracts["aetna"] + aetna_co,
        "walsh_award": contracts["walsh"],
        "schedule_slip_months": slip_months,
    }


def chart():
    """Public estimates for demolition + new bridge over time, against money paid so far."""
    ests = [r for r in read_csv(STUDY, "data", "estimates.csv") if r["scope"] == "all"]
    n = numbers()
    seen_dates = set()
    bars = []
    for r in ests:
        if r["date"] in seen_dates and r["date"] != ests[-1]["date"]:
            continue
        seen_dates.add(r["date"])
        lo, hi = float(r["low_usd"]), float(r["high_usd"])
        val_txt = f"{fmt(lo, 'usd_m')}–{fmt(hi, 'usd_m')}" if lo != hi else fmt(hi, "usd_m1")
        bars.append((f"{r['date']} · {r['by']}", hi, val_txt, "#3f6b33"))
    bars.append(("Paid through 2026-11-01 (snapshot report)", n["paid_to_date"], fmt(n["paid_to_date"], "usd_m1"), "#007687"))

    top = max(v for _, v, _, _ in bars)
    w, label_w, bar_w, row_h = 720, 310, 300, 34
    h = row_h * len(bars) + 16
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Washington Bridge westbound replacement public cost estimates and money paid to date">',
        '<style>text{font:14px "Source Serif 4",Georgia,serif;fill:#1a2321}.v{font:600 13px "IBM Plex Mono",Menlo,monospace}</style>',
    ]
    for i, (label, v, val_txt, color) in enumerate(bars):
        y = 8 + i * row_h
        bw = bar_w * v / top
        out.append(f'<text x="0" y="{y + 18}">{label}</text>')
        out.append(f'<rect x="{label_w}" y="{y + 6}" width="{bw:.1f}" height="16" rx="2" fill="{color}"/>')
        out.append(f'<text class="v" x="{label_w + bw + 8:.1f}" y="{y + 19}">{val_txt}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


CHARTS = {"washington-bridge/charts/cost-history.svg": chart}

if __name__ == "__main__":
    for k, v in numbers().items():
        print(f"{k:28} {v:,.2f}")
    with open(path(STUDY, "charts", "cost-history.svg"), "w") as fh:
        fh.write(chart())
