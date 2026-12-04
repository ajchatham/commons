"""Helper commands to add captures, budget quotes, facts or a new place without hand-editing CSVs or hashes.

Needs Python 3 and nothing else. Examples:
  python3 tools/add.py capture cap-i-95 ~/Photos/broadway.jpg --by "Alex Rossi" --license CC-BY-4.0 --note "Broadway bridge sidewalk"
  python3 tools/add.py quote cap-i-95 tunnel-systems --low 28000000 --high 36000000 --source-id massdot-tunnel-2025 --source-title "MassDOT tunnel bid tab" --source-url "https://..."
  python3 tools/add.py place india-point-park --name "India Point Park" --owner "City of Providence" --lat 41.8176 --lng -71.3895
"""
import argparse
import csv
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commons import ROOT, path, read_csv  # noqa: E402

EXT_KIND_FORMAT = {
    ".jpg": ("photo", "jpeg"),
    ".jpeg": ("photo", "jpeg"),
    ".png": ("photo", "png"),
    ".webp": ("photo", "webp"),
    ".heic": ("photo", "heic"),
    ".tif": ("aerial-photo", "geotiff"),
    ".tiff": ("aerial-photo", "geotiff"),
    ".mp4": ("video", "mp4"),
    ".mov": ("video", "mov"),
    ".e57": ("scan", "e57"),
    ".laz": ("scan", "laz"),
    ".las": ("scan", "laz"),
    ".ply": ("scan", "ply"),
    ".glb": ("mesh", "glb"),
    ".gltf": ("mesh", "glb"),
    ".usdz": ("mesh", "usdz"),
    ".pdf": ("document", "pdf"),
    ".svg": ("drawing", "svg"),
    ".geojson": ("map", "geojson"),
}


def _read_exif_from_tiff(tiff):
    """Extract {'taken': 'YYYY-MM-DD', 'lat': float, 'lng': float} from a raw TIFF/EXIF header."""
    if len(tiff) < 8:
        return {}
    endian = "<" if tiff[:2] == b"II" else (">" if tiff[:2] == b"MM" else None)
    if not endian:
        return {}
    magic, ifd0 = struct.unpack(endian + "HI", tiff[2:8])
    if magic != 42:
        return {}

    TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}

    def read_ifd(offset):
        tags = {}
        if offset + 2 > len(tiff):
            return tags
        count = struct.unpack(endian + "H", tiff[offset:offset + 2])[0]
        pos = offset + 2
        for _ in range(count):
            if pos + 12 > len(tiff):
                break
            tag, typ, num, val_off = struct.unpack(endian + "HHII", tiff[pos:pos + 12])
            pos += 12
            sz = TYPE_SIZES.get(typ, 0) * num
            if sz == 0:
                continue
            if sz <= 4:
                raw = tiff[pos - 4:pos - 4 + sz]
            else:
                if val_off + sz > len(tiff):
                    continue
                raw = tiff[val_off:val_off + sz]
            tags[tag] = (typ, num, raw)
        return tags

    def as_str(entry):
        return entry[2].split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip()

    def as_rationals(entry):
        typ, num, raw = entry
        fmt_ch = "II" if typ == 5 else "ii"
        out = []
        for i in range(num):
            n, d = struct.unpack(endian + fmt_ch, raw[i * 8:(i + 1) * 8])
            out.append(n / d if d else 0.0)
        return out

    out = {}
    ifd = read_ifd(ifd0)
    date_str = as_str(ifd[0x0132]) if 0x0132 in ifd else ""
    if 0x8769 in ifd:
        exif_off = struct.unpack(endian + "I", ifd[0x8769][2][:4])[0]
        exif_ifd = read_ifd(exif_off)
        if 0x9003 in exif_ifd:
            date_str = as_str(exif_ifd[0x9003]) or date_str
    if len(date_str) >= 10 and re.match(r"^\d{4}:\d{2}:\d{2}", date_str):
        out["taken"] = date_str[:10].replace(":", "-")

    if 0x8825 in ifd:
        gps_off = struct.unpack(endian + "I", ifd[0x8825][2][:4])[0]
        gps = read_ifd(gps_off)
        if 1 in gps and 2 in gps and 3 in gps and 4 in gps:
            lat_ref = as_str(gps[1]).upper()
            lng_ref = as_str(gps[3]).upper()
            lats = as_rationals(gps[2])
            lngs = as_rationals(gps[4])
            if len(lats) == 3 and len(lngs) == 3:
                lat = lats[0] + lats[1] / 60.0 + lats[2] / 3600.0
                lng = lngs[0] + lngs[1] / 60.0 + lngs[2] / 3600.0
                if lat_ref == "S":
                    lat = -lat
                if lng_ref == "W":
                    lng = -lng
                if -90 <= lat <= 90 and -180 <= lng <= 180 and (lat != 0 or lng != 0):
                    out["lat"] = round(lat, 6)
                    out["lng"] = round(lng, 6)
    return out


def inspect_and_strip_jpeg(data, strip_metadata=True):
    """Read EXIF date/GPS from JPEG bytes and optionally strip APP1..APP15 camera metadata losslessly."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return {}, data
    meta = {}
    out = bytearray(b"\xff\xd8")
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            out.extend(data[i:])
            break
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker == 0xD9:  # EOI
            out.extend(b"\xff\xd9")
            break
        if marker == 0xDA:  # SOS: compressed scan data runs to end of file
            out.extend(b"\xff\xda")
            out.extend(data[i:])
            break
        if marker in (0x01,) or (0xD0 <= marker <= 0xD7):
            out.extend(bytes([0xFF, marker]))
            continue
        if i + 2 > len(data):
            break
        seg_len = struct.unpack(">H", data[i:i + 2])[0]
        seg_payload = data[i + 2:i + seg_len]
        if marker == 0xE1 and seg_payload.startswith(b"Exif\x00\x00"):
            try:
                meta.update(_read_exif_from_tiff(seg_payload[6:]))
            except Exception:
                pass
        # Strip APP1..APP15 except APP0 (JFIF) and APP2 ICC_PROFILE so color stays accurate
        drop = strip_metadata and (0xE1 <= marker <= 0xEF) and not (marker == 0xE2 and seg_payload.startswith(b"ICC_PROFILE\x00"))
        if not drop:
            out.extend(bytes([0xFF, marker]))
            out.extend(data[i:i + seg_len])
        i += seg_len
    return meta, (bytes(out) if strip_metadata else data)


def ensure_source(source_id, title, url, used_for, read_date=None):
    """Add or update used_for on a row in shared/sources.csv."""
    f = path("shared", "sources.csv")
    rows = read_csv("shared", "sources.csv")
    fieldnames = ["id", "title", "url", "read", "used_for"]
    read_date = read_date or datetime.date.today().isoformat()
    found = False
    for r in rows:
        if r["id"] == source_id:
            found = True
            existing = [t.strip() for t in (r.get("used_for") or "").split(";") if t.strip()]
            if used_for not in existing:
                existing.append(used_for)
                r["used_for"] = "; ".join(existing)
            break
    if not found:
        if not title or not url:
            raise SystemExit(f"Source `{source_id}` isn't in shared/sources.csv yet; pass --source-title and --source-url.")
        rows.append({"id": source_id, "title": title, "url": url, "read": read_date, "used_for": used_for})
    with open(f, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def cmd_capture(a):
    pdir = path(a.place)
    if not os.path.isfile(os.path.join(pdir, "place.json")):
        raise SystemExit(f"No place folder `{a.place}` with a place.json.")
    cdir = os.path.join(pdir, "captures")
    os.makedirs(cdir, exist_ok=True)
    csv_path = os.path.join(cdir, "captures.csv")
    fieldnames = ["file", "url", "sha256", "bytes", "kind", "format", "taken", "lat", "lng", "bbox", "by", "license", "source_ids", "note"]
    rows = list(csv.DictReader(open(csv_path, newline=""))) if os.path.exists(csv_path) else []

    is_url = a.source.startswith("https://")
    if is_url:
        if not a.sha256 or not a.bytes:
            raise SystemExit("A linked capture (https://...) needs --sha256 and --bytes.")
        fname, url_val = "", a.source
        ext = os.path.splitext(a.source.split("?")[0])[1].lower()
        meta = {}
        sha, size = a.sha256.lower(), str(a.bytes)
    else:
        if not os.path.isfile(a.source):
            raise SystemExit(f"File not found: {a.source}")
        raw = open(a.source, "rb").read()
        ext = os.path.splitext(a.source)[1].lower()
        meta, cleaned = inspect_and_strip_jpeg(raw, strip_metadata=not a.keep_exif)
        fname = a.name or os.path.basename(a.source)
        dest = os.path.join(cdir, fname)
        if len(cleaned) > 25 * 1024 * 1024:
            raise SystemExit("Files over 25 MB stay out of git. Host the file at an https:// link and pass that URL with --sha256 and --bytes.")
        with open(dest, "wb") as fh:
            fh.write(cleaned)
        url_val = ""
        sha = hashlib.sha256(cleaned).hexdigest()
        size = str(len(cleaned))

    default_kind, default_fmt = EXT_KIND_FORMAT.get(ext, ("other", "any"))
    kind = a.kind or default_kind
    fmt_val = a.format or default_fmt
    taken = a.taken or meta.get("taken")
    lat = a.lat if a.lat is not None else meta.get("lat")
    lng = a.lng if a.lng is not None else meta.get("lng")

    if not taken:
        raise SystemExit("Couldn't read a capture date from the file; pass --taken YYYY-MM-DD.")
    if not a.bbox and (lat is None or lng is None):
        raise SystemExit("Couldn't read GPS coordinates from the file; pass --lat and --lng (or --bbox west,south,east,north).")

    if a.source_id:
        ensure_source(a.source_id, a.source_title, a.source_url, f"{a.place}/captures/captures.csv")

    row = {
        "file": fname,
        "url": url_val,
        "sha256": sha,
        "bytes": size,
        "kind": kind,
        "format": fmt_val,
        "taken": taken,
        "lat": "" if lat is None else str(lat),
        "lng": "" if lng is None else str(lng),
        "bbox": a.bbox or "",
        "by": a.by,
        "license": a.license,
        "source_ids": a.source_id or "",
        "note": a.note or "",
    }
    rows = [r for r in rows if not (fname and r.get("file") == fname) and not (url_val and r.get("url") == url_val)]
    rows.append(row)
    with open(csv_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Added capture `{fname or url_val}` to {a.place}/captures/captures.csv")
    print(f"  sha256: {sha}")
    print(f"  bytes:  {size}")
    print(f"  taken:  {taken} · location: {a.bbox or f'{lat}, {lng}'}")


def cmd_quote(a):
    budgets = sorted(glob.glob(path(a.place, "proposal", "budget", "*.csv")))
    if not budgets:
        raise SystemExit(f"No budget CSV found in `{a.place}/proposal/budget/`.")
    target_file = path(a.place, "proposal", "budget", a.budget_file) if a.budget_file else budgets[0]
    rel_budget = os.path.relpath(target_file, ROOT)
    ensure_source(a.source_id, a.source_title, a.source_url, rel_budget)

    with open(target_file, newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames)
        rows = list(reader)

    matched = False
    for r in rows:
        if r.get("line") == a.line:
            matched = True
            r["status"] = a.status
            r["amount_usd_low"] = str(int(round(a.low)))
            r["amount_usd_high"] = str(int(round(a.high if a.high is not None else a.low)))
            if a.basis and "basis_today" in fieldnames:
                r["basis_today"] = a.basis
            sids = [s.strip() for s in (r.get("source_ids") or "").split(";") if s.strip()]
            if a.source_id not in sids:
                sids.append(a.source_id)
            r["source_ids"] = ";".join(sids)
            break
    if not matched:
        raise SystemExit(f"No line `{a.line}` found in {rel_budget}.")

    with open(target_file, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Updated `{a.line}` in {rel_budget} ({a.status}: ${a.low:,.0f}–${(a.high or a.low):,.0f}, source `{a.source_id}`).")


def cmd_place(a):
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", a.id):
        raise SystemExit("Place id must be lowercase letters, digits and hyphens, like `india-point-park`.")
    pdir = path(a.id)
    if os.path.exists(pdir):
        raise SystemExit(f"Folder `{a.id}` already exists.")
    os.makedirs(os.path.join(pdir, "captures"), exist_ok=True)
    os.makedirs(os.path.join(pdir, "maps"), exist_ok=True)
    os.makedirs(os.path.join(pdir, "data"), exist_ok=True)

    d = 0.0012
    ring = [
        [round(a.lng - d, 6), round(a.lat - d, 6)],
        [round(a.lng + d, 6), round(a.lat - d, 6)],
        [round(a.lng + d, 6), round(a.lat + d, 6)],
        [round(a.lng - d, 6), round(a.lat + d, 6)],
        [round(a.lng - d, 6), round(a.lat - d, 6)],
    ]
    geojson_obj = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "properties": {"id": a.id, "name": a.name}, "geometry": {"type": "Polygon", "coordinates": [ring]}}],
    }
    with open(os.path.join(pdir, "maps", "outline.geojson"), "w") as fh:
        json.dump(geojson_obj, fh, indent=2)
        fh.write("\n")

    with open(os.path.join(pdir, "captures", "captures.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["file", "url", "sha256", "bytes", "kind", "format", "taken", "lat", "lng", "bbox", "by", "license", "source_ids", "note"])

    place_obj = {
        "rcp": "0.1",
        "id": a.id,
        "name": a.name,
        "level": "map",
        "kind": a.kind,
        "tier": "commons",
        "jurisdictions": [a.jurisdiction] if a.jurisdiction else [],
        "owner": a.owner,
        "geometry": "maps/outline.geojson",
        "captures": "captures/captures.csv",
        "license": "CC-BY-4.0",
    }
    with open(os.path.join(pdir, "place.json"), "w") as fh:
        json.dump(place_obj, fh, indent=2)
        fh.write("\n")

    today = datetime.date.today().strftime("%B %-d, %Y")
    with open(os.path.join(pdir, "README.md"), "w") as fh:
        fh.write(f"# {a.name}\n\nA place in the [Reality Context Protocol](../protocol/README.md). Replace `maps/outline.geojson` with the measured outline and add captures with `python3 tools/add.py capture {a.id} <file> ...`.\n")
    with open(os.path.join(pdir, "CHANGES.md"), "w") as fh:
        fh.write(f"# Changes to {a.name}\n\n## {today}\n\n- Started the place folder.\n")
    print(f"Created `{a.id}/` with place.json, maps/outline.geojson and captures/captures.csv.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    c_cap = sub.add_parser("capture", help="Add a photo, scan or linked capture and compute its sha256 and bytes")
    c_cap.add_argument("place")
    c_cap.add_argument("source", help="Path to a local file, or an https:// URL for files over 25 MB")
    c_cap.add_argument("--name", help="Destination filename in captures/")
    c_cap.add_argument("--by", required=True, help="Who captured it")
    c_cap.add_argument("--license", default="CC-BY-4.0", help="Open license, e.g. CC-BY-4.0, CC0-1.0, public-domain")
    c_cap.add_argument("--kind", help="Capture kind from protocol/formats.csv (auto-detected from extension)")
    c_cap.add_argument("--format", help="Capture format from protocol/formats.csv (auto-detected from extension)")
    c_cap.add_argument("--taken", help="YYYY-MM-DD, YYYY-MM, YYYY or range (auto-read from JPEG EXIF if present)")
    c_cap.add_argument("--lat", type=float)
    c_cap.add_argument("--lng", type=float)
    c_cap.add_argument("--bbox", help="west,south,east,north for aerials")
    c_cap.add_argument("--sha256", help="Required only when source is an https:// URL")
    c_cap.add_argument("--bytes", type=int, help="Required only when source is an https:// URL")
    c_cap.add_argument("--source-id")
    c_cap.add_argument("--source-title")
    c_cap.add_argument("--source-url")
    c_cap.add_argument("--note")
    c_cap.add_argument("--keep-exif", action="store_true", help="Keep original JPEG camera metadata instead of stripping it")
    c_cap.set_defaults(func=cmd_capture)

    c_q = sub.add_parser("quote", help="Record a sourced quote or budget figure for a line in proposal/budget/")
    c_q.add_argument("place")
    c_q.add_argument("line")
    c_q.add_argument("--budget-file", help="CSV filename inside proposal/budget/ (defaults to first CSV)")
    c_q.add_argument("--status", default="quoted", choices=["quoted", "budgeted", "awarded"])
    c_q.add_argument("--low", type=float, required=True)
    c_q.add_argument("--high", type=float)
    c_q.add_argument("--basis")
    c_q.add_argument("--source-id", required=True)
    c_q.add_argument("--source-title")
    c_q.add_argument("--source-url")
    c_q.set_defaults(func=cmd_quote)

    c_pl = sub.add_parser("place", help="Scaffold a new place folder with place.json, maps/ and captures/")
    c_pl.add_argument("id")
    c_pl.add_argument("--name", required=True)
    c_pl.add_argument("--owner", required=True)
    c_pl.add_argument("--kind", default="public-space", choices=["public-space", "corridor", "network", "jurisdiction", "parcel", "building"])
    c_pl.add_argument("--jurisdiction", default="Providence, Rhode Island")
    c_pl.add_argument("--lat", type=float, required=True)
    c_pl.add_argument("--lng", type=float, required=True)
    c_pl.set_defaults(func=cmd_place)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
