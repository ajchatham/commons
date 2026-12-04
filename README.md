# Proposals for the Commons: the data

Proposals for the Commons are long studies and public trackers of how a place works or could be used better, written by me, Andy Chatham. Each one says what the idea or project costs, who pays and who decides. This repo holds everything behind them: photos and aerials of how places are now, the data, maps and models, and the budgets, contracts and drawings. Anyone can check a number, and anyone can add to it, from one photo of a bridge to a bid quote or a new proposal.

**Browse it visually:** [ajchatham.github.io/commons](https://ajchatham.github.io/commons/) shows every place on a map, compares historical and current aerials, lets you click any published number to trace its math and source, and prepares photos or quotes in your browser. Also see the 77-project [Commons Atlas](https://ajchatham.com/commons/atlas).

Every place here follows the [Reality Context Protocol](protocol/README.md): one way to write down what's there, what's proposed, who agreed and what got built, with a source for every fact. A pull request is a proposed change to a place.

## What's here

| Folder | What it holds |
| --- | --- |
| [`protocol/`](protocol) | The Reality Context Protocol: what each file means, the formats we accept, and schemas (`place.schema.json`, `proposal.schema.json`, `tables.schema.json`). |
| [`shared/`](shared) | [`caps.csv`](shared/caps.csv): 17 highway caps with a reported cost or a recent estimate. [`sources.csv`](shared/sources.csv): every source, its link and the date it was read. [`maps/`](shared/maps): outlines of caps that exist, from OpenStreetMap. |
| [`cap-i-95/`](cap-i-95) | **Proposed:** a deck over I-95 between Federal Hill and Downcity in Providence (8.6 acres in phase one, ~150 homes and a park). Aerials, traffic, tax and bridge data, cost and tax models, section drawings and renders. |
| [`washington-bridge/`](washington-bridge) | **Underway:** contract and schedule tracker for replacing the westbound I-195 Washington Bridge over the Seekonk River ($525.7M current budget vs. $250M–$300M first estimate; November 3, 2028 target opening vs. August 2026 in the first RFP). |
| [`tools/`](tools) | [`check.py`](tools/check.py) (the number check), [`add.py`](tools/add.py) (helper to add captures, quotes or places without manual hashing), and [`build_site.py`](tools/build_site.py) (builds the web explorer and `/api/v0.1/` JSON bundles). |

More studies move in as they're published.

## Add to it

[`CONTRIBUTING.md`](CONTRIBUTING.md) shows how, for every size of contribution:

- **In your browser (easiest):** Open [ajchatham.github.io/commons/#contribute](https://ajchatham.github.io/commons/#contribute) to strip private phone metadata, compute the file's SHA-256 fingerprint automatically, and open a pre-filled [budget quote form](https://github.com/ajchatham/commons/issues/new?template=budget-quote.yml) or [capture form](https://github.com/ajchatham/commons/issues/new?template=capture.yml) — a workflow turns it into a pull request for you.
- **No GitHub account?** Email andy@articulate.network (or click the 1-click email button on the explorer) and I'll open the pull request with your credit.
- **From a terminal:** Run `python3 tools/add.py capture ...` or `python3 tools/add.py quote ...`.

The number check runs on every pull request and comments any page numbers your change would move. When a change merges, it goes in the place's `CHANGES.md` with your name.

The changes I'd most like:

- A quote or public bid tab for any of the 6 open lines in [`cap-i-95/proposal/budget/phase-one.csv`](cap-i-95/proposal/budget/phase-one.csv).
- Primary RIDOT contract documents for the open gaps in [`washington-bridge/`](washington-bridge) (Walsh's signed contract and contractor-level payment breakdowns).
- A primary source for Freeway Park's 1976 cost in [`shared/caps.csv`](shared/caps.csv) (currently Wikipedia only), or caps not in `caps.csv` yet.
- Ground-level photos and 3D scans of the I-95 trench bridges and Seekonk River crossing.

## Check or build it yourself

You need Python 3 and nothing else.

```sh
python3 tools/check.py
python3 tools/build_site.py --out _site
```

Each model also runs on its own and prints its numbers, for example `python3 cap-i-95/models/cost.py` or `python3 washington-bridge/models/tracker.py`.

## Read it from software or AI tools

Every push publishes static single-fetch JSON bundles with resolved numbers, GeoJSON outlines, captures and sources:

- Index: [`https://ajchatham.github.io/commons/api/v0.1/index.json`](https://ajchatham.github.io/commons/api/v0.1/index.json)
- Cap I-95: [`https://ajchatham.github.io/commons/api/v0.1/cap-i-95.json`](https://ajchatham.github.io/commons/api/v0.1/cap-i-95.json)
- Washington Bridge: [`https://ajchatham.github.io/commons/api/v0.1/washington-bridge.json`](https://ajchatham.github.io/commons/api/v0.1/washington-bridge.json)

## Licenses

- **Text and data:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Andy Chatham, Proposals for the Commons".
- **Maps made from OpenStreetMap** ([`shared/maps/cap-footprints.geojson`](shared/maps/cap-footprints.geojson) and [`washington-bridge/maps/bridge.geojson`](washington-bridge/maps/bridge.geojson)): [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), © OpenStreetMap contributors.
- **Code** (`tools/`, each place's `models/` and the scripts in `proposal/`): [MIT](LICENSE).
- **Photos, scans and renders:** each place's `captures/captures.csv` gives every capture's license, and `proposal/IMAGES.md` says how each render was made.

[`LICENSE.md`](LICENSE.md) has the details.
