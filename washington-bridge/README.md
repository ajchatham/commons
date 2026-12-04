# Washington Bridge westbound replacement (I-195)

Interactive explorer: [ajchatham.github.io/commons/washington-bridge/](https://ajchatham.github.io/commons/washington-bridge/) · Commons Atlas tracker: [ajchatham.com/commons/atlas/washington-bridge-westbound](https://ajchatham.com/commons/atlas/washington-bridge-westbound).

**What stands now.** RIDOT closed the westbound Washington Bridge on December 11, 2023 after finding a critical failure of its components, and decided in March 2024 to demolish and replace it. Aetna Bridge Company finished demolishing the old span and piers in December 2025. Walsh Construction Company II is building the new span (`state: underway`), scheduled to open to traffic on November 3, 2028.

This folder follows the [Reality Context Protocol](../protocol/README.md) for an **underway** public project: every public estimate, contract award, change order, monthly payment total, and promised opening date is recorded in `data/` with its primary source in [`../shared/sources.csv`](../shared/sources.csv). Nothing is projected or adjusted for inflation.

## Files

| File | What it is |
| --- | --- |
| [`place.json`](place.json) | The place: the westbound I-195 span across the Seekonk River between Providence and East Providence |
| [`captures/`](captures) | The September 2023 USDA NAIP aerial over the Seekonk River, three months before the December 2023 closure |
| [`maps/bridge.geojson`](maps/bridge.geojson) | The westbound bridge span outline across the Seekonk River (ODbL, OpenStreetMap + RIDOT Bridge GIS) |
| [`data/funding.csv`](data/funding.csv) | RIDOT budgets ($97.86M demolition + $427.88M new bridge), paid totals ($198.09M), federal grants ($220.98M) and traffic |
| [`data/contracts.csv`](data/contracts.csv) | Aetna ($45.8M reported award) and Walsh ($339M announced hard cost) design-build awards |
| [`data/change-orders.csv`](data/change-orders.csv) | Three Aetna amendments and contingency reallocations totaling $42.9M; Walsh sits at $0 through Q3 2026 |
| [`data/estimates.csv`](data/estimates.csv) | Every public cost figure from March 2024 ($250M–$300M) to November 2026 ($525.74M) |
| [`data/payments.csv`](data/payments.csv) | Cumulative expenses paid from RIDOT's monthly snapshot reports to the General Assembly |
| [`data/schedule.csv`](data/schedule.csv) | Every promised opening date, from August 2026 in the first RFP to November 3, 2028 (27 months later) |
| [`models/tracker.py`](models/tracker.py) | Sums, shares and schedule slip from the CSVs, plus `charts/cost-history.svg` |
| [`proposal/proposal.json`](proposal/proposal.json) | Lifecycle state (`underway`), official approval history, public-record asks and known gaps |
| [`proposal/budget/rebuild.csv`](proposal/budget/rebuild.csv) | Demolition and new-bridge budgeted lines ($525.74M total) |
| [`numbers.csv`](numbers.csv) | The 20 headline tracker numbers checked on every pull request |
| [`CHANGES.md`](CHANGES.md) | Dated log of additions and updates |

## Public records still missing

- **Walsh's signed contract and exact price.** $339M is the "hard cost" announced by the Governor's office.
- **Aetna's contract price and pier-removal amendment from RIDOT directly.** Both the $45.8M award and the $38.4M substructure change come from press reporting.
- **Payments broken down by contractor.** RIDOT reports combined project expenses, and the state transparency portal has no project column.
- **Actual GARVEE bond borrowing.** The FY2025 budget law authorized up to $334.58M; how much was borrowed for this bridge isn't published.
