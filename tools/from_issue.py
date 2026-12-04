"""Turns a structured GitHub Issue Form (`commons-quote` or `commons-capture`) into protocol CSV edits.

Reads ISSUE_BODY, ISSUE_LABELS and ISSUE_NUMBER from the environment so untrusted text never touches a shell.
"""
import datetime
import hashlib
import os
import re
import types
import urllib.request
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add as add_tool  # noqa: E402
from commons import path  # noqa: E402


def parse_issue_form(body):
    """Parse GitHub Issue Form `### Label` sections into {normalized_label: value}."""
    sections = {}
    cur = None
    buf = []
    for line in (body or "").splitlines():
        if line.startswith("### "):
            if cur is not None:
                sections[cur] = "\n".join(buf).strip()
            cur = re.sub(r"[^a-z0-9]+", "_", line[4:].strip().lower()).strip("_")
            buf = []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        sections[cur] = "\n".join(buf).strip()
    return {k: ("" if v == "_No response_" else v) for k, v in sections.items()}


def clean_money(s):
    v = re.sub(r"[$,_\s]", "", s or "")
    return float(v)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:48]


def extract_https_url(s):
    m = re.search(r"https://[^\s)\"'>]+", s or "")
    return m.group(0) if m else ""


def append_change(place, credit, text):
    cpath = path(place, "CHANGES.md")
    today = datetime.date.today().strftime("%B %-d, %Y")
    entry = f"- {text} (contributed by {credit}).\n"
    if os.path.exists(cpath):
        cur = open(cpath).read()
        if f"## {today}" in cur:
            cur = cur.rstrip() + "\n" + entry
        else:
            lines = cur.splitlines(True)
            head = lines[:2] if len(lines) >= 2 else lines
            rest = lines[2:] if len(lines) >= 2 else []
            cur = "".join(head) + f"\n## {today}\n\n{entry}" + "".join(rest)
    else:
        cur = f"# Changes to {place}\n\n## {today}\n\n{entry}"
    with open(cpath, "w") as fh:
        fh.write(cur)


def handle_quote(fields, issue_num):
    place = fields.get("place_id", "").strip()
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", place) or not os.path.isfile(path(place, "place.json")):
        raise SystemExit(f"Unknown place `{place}`.")
    line = fields.get("budget_line_id", "").strip()
    low = clean_money(fields.get("low_or_exact_amount_usd", ""))
    high_raw = fields.get("high_amount_usd_optional", "").strip()
    high = clean_money(high_raw) if high_raw else low
    basis = fields.get("what_this_amount_covers", "").strip()
    url = extract_https_url(fields.get("source_url_https", ""))
    title = fields.get("source_title", "").strip()
    credit = fields.get("how_to_credit_you_in_changes_md", "").strip() or "Contributor"
    if not url:
        raise SystemExit("Source URL must start with https://.")
    sid = f"{place}-{slugify(line)}-issue-{issue_num}"

    ns = types.SimpleNamespace(
        place=place,
        line=line,
        budget_file=None,
        status="quoted",
        low=low,
        high=high,
        basis=basis,
        source_id=sid,
        source_title=title,
        source_url=url,
    )
    add_tool.cmd_quote(ns)
    append_change(place, credit, f"Added quote for `{line}` (${low:,.0f}" + (f"–${high:,.0f}" if high != low else "") + f") from {title}")
    return f"Quote `{line}` on `{place}`"


def handle_capture(fields, issue_num):
    place = fields.get("place_id", "").strip()
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", place) or not os.path.isfile(path(place, "place.json")):
        raise SystemExit(f"Unknown place `{place}`.")
    kind = fields.get("capture_kind", "photo").strip()
    fmt_val = fields.get("file_format", "jpeg").strip()
    url = extract_https_url(fields.get("upload_or_paste_file_link_https", ""))
    if not url:
        raise SystemExit("No https:// file URL found in the issue.")
    fname = re.sub(r"[^a-zA-Z0-9._-]", "-", os.path.basename(fields.get("filename_to_save_in_captures_leave_blank_for_external_25_mb_links", "").strip()))
    taken = fields.get("date_captured", "").strip()
    loc = fields.get("coordinates_lat_lng_or_bounding_box_west_south_east_north", "").strip()
    lic = fields.get("open_license", "CC-BY-4.0").strip()
    by = fields.get("captured_by_credit_name", "").strip() or "Contributor"
    sha = fields.get("sha_256_fingerprint_optional_if_uploading_25_mb_image_above_required_for_25_mb_external_links", "").strip().lower()
    size_s = fields.get("file_size_in_bytes_optional_if_uploading_25_mb_image_above_required_for_25_mb_external_links", "").strip()
    note = fields.get("what_it_shows_and_which_way_it_faces", "").strip()

    parts = [float(x.strip()) for x in loc.split(",") if x.strip()]
    lat = lng = bbox = None
    if len(parts) == 2:
        lat, lng = parts[0], parts[1]
    elif len(parts) == 4:
        bbox = ",".join(str(p) for p in parts)
    else:
        raise SystemExit("Location must be `lat, lng` or `west,south,east,north`.")

    if fname:
        req = urllib.request.Request(url, headers={"User-Agent": "commons-rcp-bot/0.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read(26 * 1024 * 1024)
        if len(raw) > 25 * 1024 * 1024:
            raise SystemExit("Uploaded file exceeds 25 MB; leave filename blank to link externally with sha256 and bytes.")
        tmp = path(place, "captures", f".tmp-{issue_num}-{fname}")
        with open(tmp, "wb") as fh:
            fh.write(raw)
        try:
            ns = types.SimpleNamespace(
                place=place, source=tmp, name=fname, by=by, license=lic, kind=kind, format=fmt_val,
                taken=taken, lat=lat, lng=lng, bbox=bbox, sha256=None, bytes=None,
                source_id=None, source_title=None, source_url=None, note=note, keep_exif=False,
            )
            add_tool.cmd_capture(ns)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    else:
        if not re.match(r"^[0-9a-f]{64}$", sha) or not size_s.isdigit():
            raise SystemExit("External >25 MB links require both a 64-char sha256 and integer bytes.")
        ns = types.SimpleNamespace(
            place=place, source=url, name="", by=by, license=lic, kind=kind, format=fmt_val,
            taken=taken, lat=lat, lng=lng, bbox=bbox, sha256=sha, bytes=int(size_s),
            source_id=None, source_title=None, source_url=None, note=note, keep_exif=True,
        )
        add_tool.cmd_capture(ns)

    append_change(place, by, f"Added {kind} capture `{fname or url}` ({taken})")
    return f"Add capture to `{place}`"


def main():
    body = os.environ.get("ISSUE_BODY", "")
    labels = os.environ.get("ISSUE_LABELS", "")
    issue_num = os.environ.get("ISSUE_NUMBER", "0")
    fields = parse_issue_form(body)
    if "commons-quote" in labels:
        title = handle_quote(fields, issue_num)
    elif "commons-capture" in labels:
        title = handle_capture(fields, issue_num)
    else:
        raise SystemExit("Issue does not carry commons-quote or commons-capture label.")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"pr_title={title}\n")
    print(title)


if __name__ == "__main__":
    main()
