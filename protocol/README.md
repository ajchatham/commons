# Reality Context Protocol, draft 0.1

The Reality Context Protocol is a plain way to write down a place: what's there now, what someone wants to change, who agreed to it and what got built, with a source for every fact. People and software read and write the same files. A pull request is a proposed change to a place, and a reviewed merge is its approval.

It's the format behind Proposals for the Commons, and the public tier of the Record that Articulate's products work on: the shared, versioned record of places, people and work behind ZenHome and ZenLink. The same files describe a private home, a rental unit or a job. There, only the place's members can read them.

## Five things

| Thing | What it is | In a place folder | Schema | Articulate's word | Lines up with |
| --- | --- | --- | --- | --- | --- |
| **Place** | Where: a park, a highway trench, a bridge, a building, a home, a room | `place.json` and a GeoJSON outline | [`place.schema.json`](schema/place.schema.json) | Jurisdiction, Parcel, Building, Property, Unit, Area | GeoJSON, OpenStreetMap and Overture, IFC Site and Space |
| **Capture** | What exists, recorded: a photo, a scan, a video, an aerial | the file, or a link to it, and a row in `captures/captures.csv` | [`tables.schema.json`](schema/tables.schema.json) | Capture | STAC Item, EXIF, E57, glTF |
| **Fact** | Something known about a place, with its source | a row in `data/*.csv` with `source_ids` that point into `shared/sources.csv` | [`tables.schema.json`](schema/tables.schema.json) | Fact | W3C PROV |
| **Proposal** | A change someone wants or is building, from a park bench to a bridge replacement | `proposal/proposal.json` with its budget, drawings, models and renders | [`proposal.schema.json`](schema/proposal.schema.json) | Project, Design model, Option | IFC Project, OpenUSD variants |
| **Approval** | Someone agreeing to an exact version | a reviewed merge, and each official decision in the proposal's `history` | [`proposal.schema.json`](schema/proposal.schema.json) | Revision, Approval | git commits, ISO 19650, PROV |

## The life of a change

A proposal's `state` is one of these, in order. Each change of state goes in its `history` with the date, who decided it and, for an official decision, its source.

| State | Means | Budget line statuses used | The Record's word |
| --- | --- | --- | --- |
| `proposed` | Written down, with what it would cost and who decides (e.g. [`cap-i-95`](../cap-i-95)) | `needs a quote`, `quoted`, `range` | Proposed |
| `agreed` | The people who decide approved an exact version, like a council vote, budget law or signed grant | `quoted`, `budgeted`, `awarded` | Agreed |
| `underway` | Being built, tracked against promised cost and opening date (e.g. [`washington-bridge`](../washington-bridge)) | `budgeted`, `awarded`, `range` | Do |
| `built` | Finished | `budgeted`, `awarded` | Finish |
| `verified` | Checked against what was proposed, with captures of the result | `awarded` | Verified |
| `dropped` | Nobody is pursuing it. It stays in the record, so the next person can see why | any | |

What exists now never changes state. A capture is what someone saw on a date; a newer capture sits beside it.

## A pull request for reality

1. **Propose.** Anyone opens a pull request (directly in git, with `python3 tools/add.py`, or via the guided browser forms) that adds a capture, fixes a fact, or updates a proposal.
2. **Check.** `python3 tools/check.py` runs. It fails when a fact has no source, a capture's SHA-256 or license is missing, or a file path or schema is broken, and it comments on the pull request with every number on the study's page that would move.
3. **Review.** The place's maintainers, named in `.github/CODEOWNERS`, read it.
4. **Merge & publish.** The merge is the place's next revision. `tools/build_site.py` rebuilds the interactive web explorer and `/api/v0.1/<place>.json` bundle.

## A place folder

```
cap-i-95/
  place.json              the place: name, level, tier, outline, owner, external links
  captures/               what exists: photos, scans, aerials
    captures.csv          one row per file: where, when, who, sha256, bytes, license
  data/                   facts, each row with source_ids
  maps/                   closed polygon outlines as GeoJSON
  models/                 the math, as standard-library Python anyone can rerun
  proposal/
    proposal.json         the change: summary, state, phases, asks, gaps, who decides, history
    budget/               the budget, line by line (needs a quote, quoted, budgeted, awarded, range)
    drawings/  renders/   what it would look like, with the prompts for any AI image
  numbers.csv             every number the study's page shows, and which model or CSV gives it
  CHANGES.md
```

A place with no proposal yet is just `place.json`, `maps/` and `captures/`. Run `python3 tools/add.py place <id> ...` to create one.

## Shared identifiers (`place.json` `links`)

`place.json`'s optional `links` object connects a folder to external registries:

- `atlas`: URL on Commons Atlas (`https://ajchatham.com/commons/atlas/...`)
- `osm`: OpenStreetMap identifier, like `way/193419893` or `relation/12345`
- `overture`: Overture Maps GERS ID
- `wikidata`: Wikidata item, like `Q7971698`
- `ridot_bridges` / `parcel_ids`: state bridge numbers or municipal assessor parcel IDs

## JSON read feed (`/api/v0.1/`)

`python3 tools/build_site.py --out _site` compiles every place into a single self-contained JSON bundle (`/api/v0.1/<place>.json` and `/api/v0.1/index.json`) containing `place.json`, inline GeoJSON geometries, `proposal.json`, `captures`, `budgets`, `facts`, resolved `numbers` (both raw float and formatted text), and resolved `sources` — so web pages, notebooks and AI assistants can read a place in one HTTPS request without fetching twenty files.

## Still open for future drafts

- **A scan's local coordinate frame.** A LiDAR scan or splat measures in meters from where it started; storing the 4×4 transform that pins that frame to WGS84 map coordinates + elevation is open for 0.2.
- **Authenticated large-file upload.** Files over 25 MB currently link to external HTTPS storage verified by `sha256` and `bytes`; a hosted upload endpoint for ZenHome and ZenLink members is next.

Changes to the protocol itself go through pull requests too.
