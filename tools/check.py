"""The number check. Runs on every pull request, and anyone can run it: `python3 tools/check.py`.

It does five things:
1. Every row of data (shared/caps.csv, each place's data/ and proposal/budget/) names its sources,
   and every source it names has a row in shared/sources.csv with a link, the date it was read,
   and existing target paths in used_for. A missing or unknown source fails the check.
2. Every place's place.json, proposal.json and CSV tables follow the protocol's schemas in
   protocol/schema/, and every capture in captures.csv has its file (or a link), a matching SHA-256,
   a date, a location, who made it and an open license.
3. It reruns each study's models in isolation and lists every number on the page that would move.
   Moving numbers don't fail the check; they're what a reviewer needs to see.
4. It redraws the charts from the data and says which ones would change.
5. It checks that the files read cleanly: CSVs parse, maps are closed polygons, dates are dates.

Options:
  --against <git ref>  compare with the numbers on that branch, e.g. origin/main (what the page shows now)
  --update             write the new values into numbers.csv and redraw the charts (for the maintainer)
  --charts-out <dir>   also write redrawn charts that changed to this folder
  --markdown-out <f>   also write the Markdown report to this file (for pull request comments)
  --page <file>        also confirm each number appears in a built page (the study's HTML)
"""
import argparse
import csv
import datetime
import glob
import html
import importlib
import io
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commons import ROOT, fmt, path, read_csv  # noqa: E402

PLACES = sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, "place.json")))
STUDIES = [d for d in PLACES if os.path.isfile(os.path.join(ROOT, d, "numbers.csv"))]
TABLE_SCHEMAS = json.load(open(path("protocol", "schema", "tables.schema.json")))["tables"]
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TAKEN = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?(/\d{4}(-\d{2}(-\d{2})?)?)?$")
LICENSES = set(TABLE_SCHEMAS["captures"]["licenses"])
BUDGET_STATUSES = set(TABLE_SCHEMAS["budget"]["statuses"])
GIT_LIMIT = 25 * 1024 * 1024


def valid_taken(v):
    """2026-11-16, 2026-11, 2026, or a range of those like 1951/1952. Every part must be a real date."""
    if not TAKEN.match(v):
        return False
    for part in v.split("/"):
        y, m, d = (part.split("-") + ["01", "01"])[:3]
        try:
            datetime.date(int(y), int(m), int(d))
        except ValueError:
            return False
    return True


class Report:
    def __init__(self):
        self.failures, self.moves, self.notes, self.charts = [], [], [], []

    def fail(self, where, msg):
        self.failures.append((where, msg))


def rel(p):
    return os.path.relpath(p, ROOT)


def check_columns(rep, file_rel, fieldnames, table_kind):
    want = TABLE_SCHEMAS[table_kind]["required_columns"]
    have = set(fieldnames or [])
    missing = [c for c in want if c not in have]
    if missing:
        rep.fail(file_rel, f"missing required column{'s' if len(missing) != 1 else ''}: {', '.join(f'`{c}`' for c in missing)}")
        return False
    return True


def check_sources(rep):
    f = path("shared", "sources.csv")
    with open(f, newline="") as fh:
        reader = csv.DictReader(fh)
        check_columns(rep, "shared/sources.csv", reader.fieldnames, "sources")
        rows = list(reader)
    ids = {}
    for i, r in enumerate(rows, 2):
        where = f"shared/sources.csv line {i}"
        sid = (r.get("id") or "").strip()
        if not sid:
            rep.fail(where, "a source with no id")
            continue
        if sid in ids:
            rep.fail(where, f"source id `{sid}` is used twice")
        ids[sid] = r
        if not (r.get("url") or "").startswith(("http://", "https://")):
            rep.fail(where, f"source `{sid}` needs a link")
        read = (r.get("read") or "").strip()
        if not DATE.match(read):
            rep.fail(where, f"source `{sid}` needs the date it was read, as YYYY-MM-DD")
        else:
            try:
                if datetime.date.fromisoformat(read) > datetime.date.today() + datetime.timedelta(days=1):
                    rep.fail(where, f"source `{sid}` was read on a future date")
            except ValueError:
                rep.fail(where, f"source `{sid}` has an impossible date, {read}")
        targets = [t.strip() for t in (r.get("used_for") or "").split(";") if t.strip()]
        if not targets:
            rep.fail(where, f"source `{sid}` needs `used_for` naming the file or folder that cites it")
        for target in targets:
            if not os.path.exists(path(target)):
                rep.fail(where, f"source `{sid}` `used_for` points at `{target}`, which isn't there")
    if len(ids) < 10:
        rep.fail("shared/sources.csv", f"only {len(ids)} sources read; the file is probably broken")
    return ids


def data_files():
    files = [path("shared", "caps.csv")]
    for s in PLACES:
        files += sorted(glob.glob(path(s, "data", "*.csv")))
    return files


def check_data(rep, sources):
    """Every data row names at least one source, and every source it names exists."""
    n = 0
    for f in data_files():
        with open(f, newline="") as fh:
            reader = csv.DictReader(fh)
            if not check_columns(rep, rel(f), reader.fieldnames, "facts"):
                continue
            rows = list(reader)
        if not rows:
            rep.fail(rel(f), "no rows")
            continue
        for i, r in enumerate(rows, 2):
            n += 1
            label = r.get("id") or r.get("metric") or r.get("address") or r.get("bridge_no") or r.get("date") or f"row {i}"
            check_row_sources(rep, f"{rel(f)} line {i} ({label})", r.get("source_ids", ""), sources, required=True)
            if "value" in r and (r["value"] or "").strip() != "":
                try:
                    float(r["value"])
                except ValueError:
                    rep.fail(f"{rel(f)} line {i}", f"`{r['value']}` isn't a number")
    if n < 20:
        rep.fail("data", f"only {n} data rows read; the files are probably broken")


def check_row_sources(rep, where, cell, sources, required):
    ids = [s.strip() for s in (cell or "").split(";") if s.strip()]
    if required and not ids:
        rep.fail(where, "a number with no source: add its source to shared/sources.csv and its id here")
    for s in ids:
        if s not in sources:
            rep.fail(where, f"source `{s}` has no row in shared/sources.csv")


def check_budgets(rep, sources, values, update=False):
    for s in PLACES:
        for f in sorted(glob.glob(path(s, "proposal", "budget", "*.csv"))):
            with open(f, newline="") as fh:
                reader = csv.DictReader(fh)
                if not check_columns(rep, rel(f), reader.fieldnames, "budget"):
                    continue
                fieldnames = list(reader.fieldnames)
                rows = list(reader)
            quoted, committed, waiting, changed = 0.0, 0.0, 0, False
            for i, r in enumerate(rows, 2):
                where = f"{rel(f)} line {i} ({r.get('line')})"
                status = (r.get("status") or "").strip()
                if status not in BUDGET_STATUSES:
                    rep.fail(where, f"status must be one of {', '.join(f'`{st}`' for st in sorted(BUDGET_STATUSES))}")
                    continue
                if status == "needs a quote":
                    waiting += 1
                    check_row_sources(rep, where, r.get("source_ids"), sources, required=False)
                elif status in ("quoted", "budgeted", "awarded"):
                    check_row_sources(rep, where, r.get("source_ids"), sources, required=True)
                    try:
                        amt = float(r["amount_usd_low"] or r["amount_usd_high"])
                        if r.get("line") != "total":
                            if status == "quoted":
                                quoted += amt
                            else:
                                committed += amt
                    except ValueError:
                        rep.fail(where, f"a `{status}` line needs an amount")
                elif status == "range":
                    check_row_sources(rep, where, r.get("source_ids"), sources, required=False)
                    for col, ref_col in (("amount_usd_low", "from_low"), ("amount_usd_high", "from_high")):
                        ref = (r.get(ref_col) or "").strip()
                        if not ref:
                            if not (r.get(col) or "").strip():
                                rep.fail(where, f"a `range` line needs `{col}` (or `{ref_col}`)")
                            continue
                        try:
                            want = resolve(s, ref, values.get(s, {}))
                        except (KeyError, FileNotFoundError) as e:
                            rep.fail(where, f"can't resolve `{ref_col}` `{ref}` ({e})")
                            continue
                        if want is None:
                            rep.fail(where, f"no value for `{ref}`")
                            continue
                        target = round(want / 1e7) * 10_000_000 if ref.startswith("model:") else round(want)
                        try:
                            cur = float(r[col])
                        except ValueError:
                            rep.fail(where, f"`{col}` isn't a number")
                            continue
                        if abs(cur - target) > 1:
                            fmt_kind = "usd_m10" if ref.startswith("model:") else "usd_m"
                            rep.moves.append((s, f"budget {r.get('line')} {col}", fmt(cur, "usd_m"), fmt(want, fmt_kind), rel(f)))
                            r[col], changed = str(int(target)), True
            if update and changed:
                with open(f, "w", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
                    w.writeheader()
                    w.writerows(rows)
            parts = []
            if waiting:
                parts.append(f"{waiting} line{'s' if waiting != 1 else ''} still need a quote")
            if quoted:
                parts.append(f"quoted so far {fmt(quoted, 'usd_m1')}")
            if committed:
                parts.append(f"budgeted or awarded {fmt(committed, 'usd_m1')}")
            if parts:
                rep.notes.append(f"{rel(f)}: {'; '.join(parts)}")


def check_maps(rep):
    files = glob.glob(path("shared", "maps", "*.geojson")) + [f for s in PLACES for f in glob.glob(path(s, "maps", "*.geojson"))]
    if not files:
        rep.fail("maps", "no maps found")
    for f in files:
        try:
            with open(f) as fh:
                g = json.load(fh)
        except ValueError as e:
            rep.fail(rel(f), f"doesn't read as JSON: {e}")
            continue
        feats = g.get("features", [])
        if not feats:
            rep.fail(rel(f), "has no features")
        for k, feat in enumerate(feats):
            geom = feat.get("geometry") or {}
            gtype = geom.get("type")
            if gtype == "Polygon":
                polys = [geom.get("coordinates", [])]
            elif gtype == "MultiPolygon":
                polys = geom.get("coordinates", [])
            else:
                rep.fail(rel(f), f"feature {k} should be a Polygon or MultiPolygon, not `{gtype}`")
                continue
            for poly in polys:
                for ring in poly:
                    if len(ring) < 4 or ring[0] != ring[-1]:
                        rep.fail(rel(f), f"feature {k} ({feat.get('properties', {}).get('name')}) has a ring that isn't closed")
                    if any(not (-180 <= p[0] <= 180 and -90 <= p[1] <= 90) for p in ring):
                        rep.fail(rel(f), f"feature {k} has a point that isn't [longitude, latitude]")


def schema_errors(obj, schema, where=""):
    """The parts of JSON Schema the protocol uses: required, type, enum, pattern, items."""
    errs = []
    types = {"object": dict, "array": list, "string": str, "number": (int, float), "integer": int, "boolean": bool}
    t = schema.get("type")
    if t and not isinstance(obj, types[t]):
        return [f"{where or 'the file'} should be a {t}"]
    if "enum" in schema and obj not in schema["enum"]:
        errs.append(f"{where} is `{obj}`; it must be one of {', '.join(map(str, schema['enum']))}")
    if "pattern" in schema and isinstance(obj, str) and not re.match(schema["pattern"], obj):
        errs.append(f"{where} `{obj}` doesn't match {schema['pattern']}")
    if isinstance(obj, dict):
        for k in schema.get("required", []):
            if k not in obj:
                errs.append(f"missing `{(where + '.' if where else '') + k}`")
        for k, sub in schema.get("properties", {}).items():
            if k in obj:
                errs += schema_errors(obj[k], sub, (where + "." if where else "") + k)
    if isinstance(obj, list) and "items" in schema:
        for i, item in enumerate(obj):
            errs += schema_errors(item, schema["items"], f"{where}[{i}]")
    return errs


def check_manifests(rep, sources):
    schemas = {n: json.load(open(path("protocol", "schema", f"{n}.schema.json"))) for n in ("place", "proposal")}
    if not PLACES:
        rep.fail("repo", "no place folder with a place.json was found")
    for s in PLACES:
        for name, file in (("place", path(s, "place.json")), ("proposal", path(s, "proposal", "proposal.json"))):
            if not os.path.exists(file):
                continue
            try:
                with open(file) as fh:
                    obj = json.load(fh)
            except ValueError as e:
                rep.fail(rel(file), f"doesn't read as JSON: {e}")
                continue
            for e in schema_errors(obj, schemas[name]):
                rep.fail(rel(file), e)
            for key in ("geometry", "captures", "facts", "budget", "numbers", "images"):
                v = obj.get(key)
                if isinstance(v, str) and not v.startswith("http") and not os.path.exists(os.path.join(ROOT, s, v)):
                    rep.fail(rel(file), f"`{key}` points at {v}, which isn't there")
            for ph in obj.get("phases", []):
                for key in ("geometry", "budget"):
                    if key in ph and not os.path.exists(os.path.join(ROOT, s, ph[key])):
                        rep.fail(rel(file), f"phase `{ph.get('id')}` {key} points at {ph[key]}, which isn't there")
            if name == "place" and obj.get("id") != s:
                rep.fail(rel(file), f"`id` is `{obj.get('id')}` but the folder is `{s}`")
            if name == "proposal":
                if obj.get("place") != s:
                    rep.fail(rel(file), f"`place` is `{obj.get('place')}` but the folder is `{s}`")
                nd = obj.get("next_decision") or {}
                check_row_sources(rep, rel(file) + " next_decision", ";".join(nd.get("source_ids", [])), sources, required=False)
                for h in obj.get("history", []):
                    if not valid_taken(str(h.get("date", ""))):
                        rep.fail(rel(file), f"a history entry has the date `{h.get('date')}`; use YYYY-MM-DD")
                    check_row_sources(rep, rel(file) + " history", ";".join(h.get("source_ids", [])), sources, required=False)


def check_captures(rep, sources):
    import hashlib
    n = 0
    for s in PLACES:
        f = path(s, "captures", "captures.csv")
        if not os.path.exists(f):
            continue
        with open(f, newline="") as fh:
            reader = csv.DictReader(fh)
            if not check_columns(rep, rel(f), reader.fieldnames, "captures"):
                continue
            rows = list(reader)
        listed = set()
        for i, r in enumerate(rows, 2):
            n += 1
            where = f"{rel(f)} line {i} ({r.get('file') or r.get('url')})"
            name, url = (r.get("file") or "").strip(), (r.get("url") or "").strip()
            if not name and not url:
                rep.fail(where, "needs a `file` in this folder or a `url`")
                continue
            if name:
                listed.add(name)
                fp = os.path.join(os.path.dirname(f), name)
                if not os.path.exists(fp):
                    rep.fail(where, f"{name} isn't in the captures folder")
                else:
                    with open(fp, "rb") as fh:
                        b = fh.read()
                    if hashlib.sha256(b).hexdigest() != r.get("sha256", "").strip():
                        rep.fail(where, f"the sha256 doesn't match the file; it should be {hashlib.sha256(b).hexdigest()}")
                    if str(len(b)) != r.get("bytes", "").strip():
                        rep.fail(where, f"`bytes` should be {len(b)}")
                    if len(b) > GIT_LIMIT:
                        rep.fail(where, "files over 25 MB stay out of git: give a `url`, `sha256` and `bytes` instead")
            elif not re.match(r"^[0-9a-f]{64}$", r.get("sha256", "").strip()) or not r.get("bytes", "").strip().isdigit():
                rep.fail(where, "a linked capture needs its `sha256` and `bytes`, so anyone can confirm the file")
            if url and not url.startswith("https://"):
                rep.fail(where, "a `url` must start with https://")
            for col in ("kind", "format", "by"):
                if not (r.get(col) or "").strip():
                    rep.fail(where, f"needs `{col}`")
            if not valid_taken((r.get("taken") or "").strip()):
                rep.fail(where, "`taken` needs a date: 2026-11-16, 2026-11, 2026 or a range like 1951/1952")
            try:
                if r.get("bbox", "").strip():
                    w, so, e, no = map(float, r["bbox"].split(","))
                    ok = -180 <= w < e <= 180 and -90 <= so < no <= 90
                else:
                    ok = -90 <= float(r["lat"]) <= 90 and -180 <= float(r["lng"]) <= 180
            except (ValueError, KeyError):
                ok = False
            if not ok:
                rep.fail(where, "needs where it was taken: `lat` and `lng`, or a `bbox` of west,south,east,north")
            lic = (r.get("license") or "").strip()
            if lic not in LICENSES and not lic.startswith("credit:"):
                rep.fail(where, f"license `{lic}` isn't an open license this repo takes: {', '.join(sorted(LICENSES))}, or credit:<who>")
            check_row_sources(rep, where, r.get("source_ids", ""), sources, required=False)
        for extra in sorted(os.listdir(os.path.dirname(f))):
            if extra not in listed and extra != "captures.csv" and not extra.startswith("."):
                rep.fail(rel(os.path.join(os.path.dirname(f), extra)), "add a row for this file to captures.csv")
    rep.notes.append(f"{n} captures checked across {len(PLACES)} place{'s' if len(PLACES) != 1 else ''}")


def run_models(study, rep):
    """{"model.number": value} for every model in the study, isolated per place."""
    mdir = path(study, "models")
    if not os.path.isdir(mdir):
        return {}, {}
    sys.path.insert(0, mdir)
    before = set(sys.modules.keys())
    out, charts = {}, {}
    try:
        for f in sorted(glob.glob(os.path.join(mdir, "*.py"))):
            name = os.path.splitext(os.path.basename(f))[0]
            if name.startswith("_"):
                continue
            try:
                mod = importlib.import_module(name)
                for k, v in mod.numbers().items():
                    out[f"{name}.{k}"] = v
                charts.update(getattr(mod, "CHARTS", {}))
            except Exception as e:  # a broken model is a failure, not a crash
                rep.fail(rel(f), f"the model didn't run: {type(e).__name__}: {e}")
    finally:
        for mod_name in list(sys.modules.keys()):
            if mod_name not in before:
                mod_file = getattr(sys.modules[mod_name], "__file__", "") or ""
                if os.path.abspath(mod_file).startswith(os.path.abspath(mdir)):
                    del sys.modules[mod_name]
        sys.path.remove(mdir)
    return out, charts


def resolve(study, src, values):
    kind, _, ref = src.partition(":")
    if kind == "model":
        return values.get(ref)
    if kind == "data":
        fname, _, metrics = ref.partition(":")
        rows = {r["metric"]: float(r["value"]) for r in read_csv(study, "data", fname)}
        return sum(rows[m] for m in metrics.split("+"))
    raise KeyError(src)


def numbers_at(ref, study):
    """numbers.csv as it is on a git ref, or None if it isn't there."""
    try:
        text = subprocess.run(["git", "show", f"{ref}:{study}/numbers.csv"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return {r["id"]: r for r in csv.DictReader(io.StringIO(text))}


def page_text(file):
    with open(file) as fh:
        t = fh.read()
    t = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def check_numbers(rep, study, values, against, update, page):
    f = path(study, "numbers.csv")
    with open(f, newline="") as fh:
        reader = csv.DictReader(fh)
        if not check_columns(rep, rel(f), reader.fieldnames, "numbers"):
            return
        fieldnames = list(reader.fieldnames)
        rows = list(reader)
    base = numbers_at(against, study) if against else None
    text = page_text(page) if page else None
    seen = set()
    for i, r in enumerate(rows, 2):
        where = f"{study}/numbers.csv line {i} ({r['id']})"
        if r["id"] in seen:
            rep.fail(where, f"number id `{r['id']}` is used twice")
        seen.add(r["id"])
        try:
            v = resolve(study, r["from"], values)
        except (KeyError, FileNotFoundError) as e:
            rep.fail(where, f"can't find `{r['from']}` ({e})")
            continue
        if v is None:
            rep.fail(where, f"no model gives `{r['from']}`")
            continue
        try:
            now = fmt(v, r["format"])
        except KeyError:
            rep.fail(where, f"unknown format `{r['format']}`")
            continue
        was = (base or {}).get(r["id"], r)["shown"] if base is not None else r["shown"]
        if base is not None and r["id"] not in base:
            rep.moves.append((study, r["id"], "(new)", now, r["where"]))
        elif now != was:
            rep.moves.append((study, r["id"], was, now, r["where"]))
        r["shown"] = now
        if text is not None and now not in text and now.replace("$", "") not in text:
            rep.notes.append(f"{study}: `{now}` ({r['id']}) isn't on the page you passed")
    if update:
        with open(f, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def check_charts(rep, charts, update, out_dir):
    for target, draw in charts.items():
        new = draw()
        try:
            with open(path(target)) as fh:
                old = fh.read()
        except FileNotFoundError:
            old = None
        if new != old:
            rep.charts.append(target)
            if update:
                os.makedirs(os.path.dirname(path(target)), exist_ok=True)
                with open(path(target), "w") as fh:
                    fh.write(new)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
                with open(os.path.join(out_dir, os.path.basename(target)), "w") as fh:
                    fh.write(new)


def markdown(rep):
    out = ["## Number check", ""]
    if rep.failures:
        out += [f"**{len(rep.failures)} problem{'s' if len(rep.failures) != 1 else ''} to fix before this can merge:**", ""]
        out += [f"- `{w}`: {m}" for w, m in rep.failures] + [""]
    else:
        out += ["Every number has a source, and every file reads cleanly.", ""]
    if rep.moves:
        out += ["**Numbers on the page that would move:**", "", "| Study | Number | Now | Would be | Where on the page |", "| --- | --- | --- | --- | --- |"]
        out += [f"| {s} | `{i}` | {a} | {b} | {w} |" for s, i, a, b, w in rep.moves] + [""]
    else:
        out += ["No number on the page would move.", ""]
    out += [f"**Charts that would change:** {', '.join(f'`{c}`' for c in rep.charts)}" if rep.charts else "No chart would change.", ""]
    out += [f"- {n}" for n in rep.notes]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--against")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--charts-out")
    ap.add_argument("--markdown-out")
    ap.add_argument("--page")
    a = ap.parse_args()
    rep = Report()
    sources = check_sources(rep)
    check_manifests(rep, sources)
    check_captures(rep, sources)
    check_data(rep, sources)
    check_maps(rep)
    values = {}
    for s in STUDIES:
        values[s], charts = run_models(s, rep)
        check_numbers(rep, s, values[s], a.against, a.update, a.page)
        check_charts(rep, charts, a.update, a.charts_out)
    check_budgets(rep, sources, values, a.update)
    md = markdown(rep)
    print(md)
    if a.markdown_out:
        with open(a.markdown_out, "w") as fh:
            fh.write(md)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(md)
    sys.exit(1 if rep.failures else 0)


if __name__ == "__main__":
    main()
