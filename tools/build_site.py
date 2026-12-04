"""Builds the static Commons Explorer website and /api/v0.1/ JSON bundles from the repository's files.

Needs Python 3 and nothing else:
  python3 tools/build_site.py --out _site
"""
import argparse
import csv
import datetime
import glob
import html
import json
import math
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as check_mod  # noqa: E402
from commons import ROOT, feature_acres, fmt, path, read_csv  # noqa: E402

CSS = """:root {
  color-scheme: light;
  --bg: #f8feff;
  --card: #ffffff;
  --line: #d8f9ff;
  --line-soft: #effbfe;
  --rule: #bfeaf2;
  --ink: #00434d;
  --ink-soft: #1c5963;
  --ink-mute: #526373;
  --brand: #014751;
  --brand-11: #007687;
  --brand-tint: #effbfe;
  --border-brand: #8de0ef;
  --yellow: #e8cf73;
  --yellow-bg: #fff5ba;
  --gray-bg: #f1f3f5;
  --gray-fg: #334155;
  --gray-border: #cbd5e1;
  --success: #16a34a;
  --success-bg: #dcfce7;
  --success-fg: #14532d;
  --warning: #d97706;
  --warning-bg: #fef3c7;
  --warning-fg: #78350f;
  --danger: #dc2626;
  --danger-bg: #fee2e2;
  --danger-fg: #7f1d1d;
  --info: #007687;
  --info-bg: #effbfe;
  --info-fg: #00434d;
  --radius: 12px;
  --shadow: 0 1px 3px rgba(0,0,0,.08), 0 1px 2px -1px rgba(0,0,0,.06);
  --f-display: "Plus Jakarta Sans", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  --f-body: "Instrument Sans", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  --f-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--f-body);
  font-size: 15px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--brand-11); text-underline-offset: 2px; }
a:hover { color: var(--brand); }
h1, h2, h3, h4 { font-family: var(--f-display); color: var(--ink); margin: 0; line-height: 1.22; }
p { margin: 0; }
code {
  font-family: var(--f-mono);
  font-size: 0.86em;
  background: var(--brand-tint);
  color: var(--ink);
  border: 1px solid var(--line);
  border-radius: 5px;
  padding: 1px 5px;
  overflow-wrap: anywhere;
}
.topbar {
  background: var(--brand);
  color: var(--card);
  padding: 12px 20px;
}
.topbar-in {
  max-width: 1120px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px 18px;
}
.topbar a { color: var(--card); text-decoration: none; font-weight: 600; font-size: 14px; }
.topbar a:hover { text-decoration: underline; }
.topbar .brand-mark { font-family: var(--f-display); font-weight: 800; font-size: 16px; letter-spacing: -0.01em; }
.topbar-nav { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; }

.wrap { max-width: 1120px; margin: 0 auto; padding: 28px 20px 72px; }
.hero {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.eyebrow {
  font-family: var(--f-mono);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  color: var(--brand-11);
}
.hero h1 { font-size: clamp(24px, 3.6vw, 34px); font-weight: 800; letter-spacing: -0.02em; }
.lede { font-size: 16.5px; color: var(--ink-soft); max-width: 850px; }

.pills, .toc { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.toc a, .btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  text-decoration: none;
  font-family: var(--f-body);
  font-size: 13px;
  font-weight: 700;
  border-radius: 8px;
  padding: 6px 12px;
  cursor: pointer;
  border: 1px solid var(--border-brand);
  background: var(--brand-tint);
  color: var(--ink);
}
.btn.primary { background: var(--brand); border-color: var(--brand); color: var(--card); }
.btn.primary:hover, .toc a:hover { background: var(--brand); border-color: var(--brand); color: var(--card); }
.btn.accent { background: var(--yellow-bg); border-color: var(--yellow); color: var(--ink); }

.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  font-weight: 700;
  border-radius: 999px;
  padding: 2px 10px;
  white-space: nowrap;
}
.badge.proposed { background: var(--yellow-bg); color: var(--ink); border: 1px solid var(--yellow); }
.badge.agreed, .badge.underway { background: var(--info-bg); color: var(--info-fg); border: 1px solid var(--border-brand); }
.badge.built, .badge.verified, .badge.ok { background: var(--success-bg); color: var(--success-fg); }
.badge.warn { background: var(--warning-bg); color: var(--warning-fg); }
.badge.gray, .badge.dropped { background: var(--gray-bg); color: var(--gray-fg); }

.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }
.kpi {
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.kpi b { font-family: var(--f-display); font-size: 22px; font-weight: 800; color: var(--ink); font-variant-numeric: tabular-nums; }
.kpi span { font-size: 12.5px; color: var(--ink-soft); line-height: 1.35; }
.kpi small { font-family: var(--f-mono); font-size: 11px; color: var(--ink-mute); }

section { margin-top: 34px; display: flex; flex-direction: column; gap: 14px; }
.sec-head { display: flex; flex-direction: column; gap: 4px; }
.sec-head h2 { font-size: 22px; font-weight: 800; letter-spacing: -0.01em; }
.sec-head p { color: var(--ink-soft); font-size: 14.5px; max-width: 840px; }

.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
@media (max-width: 860px) { .grid-2, .grid-3 { grid-template-columns: 1fr; } }

.card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.card h3 { font-size: 18px; }

.state-track { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 12px; }
.state-step {
  font-family: var(--f-mono);
  padding: 3px 10px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--bg);
  color: var(--ink-mute);
}
.state-step.current {
  background: var(--yellow-bg);
  border-color: var(--yellow);
  color: var(--ink);
  font-weight: 700;
}
.state-step.done {
  background: var(--brand-tint);
  border-color: var(--border-brand);
  color: var(--ink);
}

.map-card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  overflow: hidden;
}
.map-svg { width: 100%; height: auto; display: block; background: #e6f6f9; }
.map-foot {
  padding: 10px 14px;
  border-top: 1px solid var(--line);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  font-size: 13px;
  color: var(--ink-soft);
}

/* Before / After Aerial Slider */
.compare-wrap {
  position: relative;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--line);
  user-select: none;
  max-width: 760px;
}
.compare-wrap img { display: block; width: 100%; height: auto; }
.compare-overlay {
  position: absolute;
  inset: 0;
  width: 50%;
  overflow: hidden;
  border-right: 2px solid var(--yellow);
}
.compare-overlay img {
  width: var(--full-w, 100%);
  max-width: none;
  height: 100%;
  object-fit: cover;
}
.compare-label {
  position: absolute;
  top: 10px;
  background: var(--brand);
  color: var(--card);
  font-family: var(--f-mono);
  font-size: 11.5px;
  font-weight: 600;
  padding: 3px 9px;
  border-radius: 6px;
}
.compare-label.left { left: 10px; }
.compare-label.right { right: 10px; }

/* Tables */
.tw {
  overflow-x: auto;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}
table { width: 100%; border-collapse: collapse; font-size: 13.5px; min-width: 640px; }
th, td { text-align: left; vertical-align: top; padding: 10px 13px; border-bottom: 1px solid var(--line-soft); }
th {
  font-family: var(--f-display);
  font-size: 12.5px;
  font-weight: 700;
  color: var(--ink);
  background: var(--brand-tint);
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}
tr:last-child td { border-bottom: 0; }
tr.num-row { cursor: pointer; }
tr.num-row:hover td { background: var(--line-soft); }
tr.trace-row td { background: var(--yellow-bg); color: var(--ink); padding: 12px 16px; }

/* Forms & Drop Box */
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
@media (max-width: 640px) { .form-grid { grid-template-columns: 1fr; } }
label.fld { display: flex; flex-direction: column; gap: 4px; font-size: 12.5px; font-weight: 600; color: var(--ink); }
label.fld input, label.fld select, label.fld textarea {
  font-family: var(--f-body);
  font-size: 14px;
  padding: 8px 10px;
  border: 1px solid var(--border-brand);
  border-radius: 8px;
  background: var(--card);
  color: var(--ink);
}
.dropzone {
  border: 2px dashed var(--border-brand);
  background: var(--brand-tint);
  border-radius: 10px;
  padding: 18px;
  text-align: center;
  cursor: pointer;
  color: var(--ink);
}
.dropzone:hover { border-color: var(--brand); }
.capture-img { width: 100%; height: 200px; object-fit: cover; border-radius: 8px; border: 1px solid var(--line); }
.svg-frame { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 12px; overflow-x: auto; }
.svg-frame svg, .svg-frame img { max-width: 100%; height: auto; display: block; }
footer {
  margin-top: 52px;
  padding-top: 20px;
  border-top: 1px solid var(--rule);
  font-size: 13px;
  color: var(--ink-mute);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 10px;
}
"""

CLIENT_JS = """
function filterNumbers(input) {
  var q = input.value.toLowerCase().trim();
  var rows = document.querySelectorAll('tr.num-row');
  rows.forEach(function(r) {
    var id = r.getAttribute('data-num-id');
    var trace = document.getElementById('trace-' + id);
    var show = !q || r.textContent.toLowerCase().indexOf(q) !== -1;
    r.style.display = show ? '' : 'none';
    if (!show && trace) trace.style.display = 'none';
  });
}

function toggleTrace(id) {
  var row = document.getElementById('trace-' + id);
  if (!row) return;
  row.style.display = (row.style.display === 'none' || !row.style.display) ? 'table-row' : 'none';
}

function updateCompare(slider) {
  var wrap = slider.closest('.compare-sec').querySelector('.compare-wrap');
  var over = wrap.querySelector('.compare-overlay');
  var fullImg = wrap.querySelector('.base-img');
  over.style.setProperty('--full-w', fullImg.clientWidth + 'px');
  over.style.width = slider.value + '%';
}

window.addEventListener('resize', function() {
  document.querySelectorAll('.compare-slider').forEach(updateCompare);
});
window.addEventListener('load', function() {
  document.querySelectorAll('.compare-slider').forEach(updateCompare);
});

// Lossless client-side JPEG EXIF date/GPS reader, camera metadata stripper & SHA-256 calculator
function parseExifAndStripJpeg(buf) {
  var bytes = new Uint8Array(buf);
  var dv = new DataView(buf);
  var meta = {};
  if (bytes.length < 4 || bytes[0] !== 0xFF || bytes[1] !== 0xD8) {
    return { meta: meta, cleaned: bytes };
  }
  var chunks = [new Uint8Array([0xFF, 0xD8])];
  var i = 2;
  while (i < bytes.length) {
    if (bytes[i] !== 0xFF) { chunks.push(bytes.subarray(i)); break; }
    while (i < bytes.length && bytes[i] === 0xFF) i++;
    if (i >= bytes.length) break;
    var marker = bytes[i++];
    if (marker === 0xD9) { chunks.push(new Uint8Array([0xFF, 0xD9])); break; }
    if (marker === 0xDA) { chunks.push(new Uint8Array([0xFF, 0xDA])); chunks.push(bytes.subarray(i)); break; }
    if (marker === 0x01 || (marker >= 0xD0 && marker <= 0xD7)) {
      chunks.push(new Uint8Array([0xFF, marker])); continue;
    }
    if (i + 2 > bytes.length) break;
    var segLen = dv.getUint16(i, false);
    if (marker === 0xE1 && i + 8 < bytes.length &&
        bytes[i+2] === 0x45 && bytes[i+3] === 0x78 && bytes[i+4] === 0x69 && bytes[i+5] === 0x66) {
      try { Object.assign(meta, readTiffMeta(buf, i + 8, segLen - 8)); } catch (e) {}
    }
    var isIcc = (marker === 0xE2 && i + 14 < bytes.length && bytes[i+2] === 0x49 && bytes[i+3] === 0x43 && bytes[i+4] === 0x43);
    var drop = (marker >= 0xE1 && marker <= 0xEF) && !isIcc;
    if (!drop) {
      chunks.push(new Uint8Array([0xFF, marker]));
      chunks.push(bytes.subarray(i, i + segLen));
    }
    i += segLen;
  }
  var total = chunks.reduce(function(s, c) { return s + c.length; }, 0);
  var out = new Uint8Array(total);
  var off = 0;
  chunks.forEach(function(c) { out.set(c, off); off += c.length; });
  return { meta: meta, cleaned: out };
}

function readTiffMeta(buf, start, len) {
  var dv = new DataView(buf, start, len);
  var le = (dv.getUint8(0) === 0x49 && dv.getUint8(1) === 0x49);
  if (!le && !(dv.getUint8(0) === 0x4D && dv.getUint8(1) === 0x4D)) return {};
  var sizes = {1:1, 2:1, 3:2, 4:4, 5:8, 7:1, 9:4, 10:8};
  function readIfd(off) {
    var tags = {};
    if (off + 2 > len) return tags;
    var count = dv.getUint16(off, le);
    var p = off + 2;
    for (var k = 0; k < count; k++) {
      if (p + 12 > len) break;
      var tag = dv.getUint16(p, le);
      var typ = dv.getUint16(p + 2, le);
      var num = dv.getUint32(p + 4, le);
      var sz = (sizes[typ] || 0) * num;
      var vOff = (sz <= 4) ? (p + 8) : dv.getUint32(p + 8, le);
      if (sz > 0 && vOff + sz <= len) tags[tag] = { typ: typ, num: num, off: vOff };
      p += 12;
    }
    return tags;
  }
  function asStr(t) {
    var s = '';
    for (var j = 0; j < t.num; j++) {
      var c = dv.getUint8(t.off + j);
      if (c === 0) break;
      s += String.fromCharCode(c);
    }
    return s.trim();
  }
  function asRats(t) {
    var arr = [];
    for (var j = 0; j < t.num; j++) {
      var n = dv.getUint32(t.off + j * 8, le);
      var d = dv.getUint32(t.off + j * 8 + 4, le);
      arr.push(d ? n / d : 0);
    }
    return arr;
  }
  var res = {};
  var ifd0 = readIfd(dv.getUint32(4, le));
  var dt = ifd0[0x0132] ? asStr(ifd0[0x0132]) : '';
  if (ifd0[0x8769]) {
    var exif = readIfd(dv.getUint32(ifd0[0x8769].off, le));
    if (exif[0x9003]) dt = asStr(exif[0x9003]) || dt;
  }
  if (/^\\d{4}:\\d{2}:\\d{2}/.test(dt)) res.taken = dt.slice(0, 10).replace(/:/g, '-');
  if (ifd0[0x8825]) {
    var gps = readIfd(dv.getUint32(ifd0[0x8825].off, le));
    if (gps[1] && gps[2] && gps[3] && gps[4]) {
      var la = asRats(gps[2]), ln = asRats(gps[4]);
      var lat = la[0] + la[1]/60 + la[2]/3600;
      var lng = ln[0] + ln[1]/60 + ln[2]/3600;
      if (asStr(gps[1]).toUpperCase() === 'S') lat = -lat;
      if (asStr(gps[3]).toUpperCase() === 'W') lng = -lng;
      if (lat || lng) { res.lat = lat.toFixed(6); res.lng = lng.toFixed(6); }
    }
  }
  return res;
}

var preparedBlobUrl = null;
async function handleCaptureFile(input) {
  var file = input.files && input.files[0];
  if (!file) return;
  var buf = await file.arrayBuffer();
  var res = parseExifAndStripJpeg(buf);
  var hashBuf = await crypto.subtle.digest('SHA-256', res.cleaned);
  var sha = Array.from(new Uint8Array(hashBuf)).map(function(b) { return b.toString(16).padStart(2, '0'); }).join('');

  document.getElementById('cap-filename').value = file.name.replace(/[^a-zA-Z0-9._-]/g, '-');
  document.getElementById('cap-sha256').value = sha;
  document.getElementById('cap-bytes').value = String(res.cleaned.byteLength);
  if (res.meta.taken) document.getElementById('cap-taken').value = res.meta.taken;
  if (res.meta.lat && res.meta.lng) document.getElementById('cap-loc').value = res.meta.lat + ', ' + res.meta.lng;

  if (preparedBlobUrl) URL.revokeObjectURL(preparedBlobUrl);
  preparedBlobUrl = URL.createObjectURL(new Blob([res.cleaned], { type: file.type || 'application/octet-stream' }));
  var dl = document.getElementById('cap-download');
  dl.href = preparedBlobUrl;
  dl.download = document.getElementById('cap-filename').value;
  dl.style.display = 'inline-flex';

  var status = document.getElementById('cap-status');
  status.style.display = 'block';
  status.innerHTML = '<strong>Prepared privacy-cleaned file:</strong> ' + res.cleaned.byteLength.toLocaleString() +
    ' bytes · <code>sha256: ' + sha.slice(0, 16) + '…</code>' +
    (res.meta.taken ? ' · Date: ' + res.meta.taken : ' · Enter date below') +
    (res.meta.lat ? ' · GPS: ' + res.meta.lat + ', ' + res.meta.lng : ' · Enter lat, lng below');
  updateCaptureLinks();
}

function updateCaptureLinks() {
  var repo = document.body.getAttribute('data-repo') || 'ajchatham/commons';
  var place = document.getElementById('cap-place').value;
  var fname = document.getElementById('cap-filename').value;
  var taken = document.getElementById('cap-taken').value;
  var loc = document.getElementById('cap-loc').value;
  var by = document.getElementById('cap-by').value;
  var lic = document.getElementById('cap-license').value;
  var sha = document.getElementById('cap-sha256').value;
  var bytes = document.getElementById('cap-bytes').value;
  var note = document.getElementById('cap-note').value;

  var ghParams = new URLSearchParams({
    template: 'capture.yml',
    title: '[Capture] ' + place + ': ' + (fname || 'new capture'),
    place: place,
    filename: fname,
    taken: taken,
    location: loc,
    by: by,
    license: lic,
    sha256: sha,
    bytes: bytes,
    note: note
  });
  document.getElementById('cap-gh-btn').href = 'https://github.com/' + repo + '/issues/new?' + ghParams.toString();

  var mailBody = [
    'Please add this capture to ' + place + ' in Commons (attach the downloaded privacy-cleaned file to this email):',
    '',
    'Place: ' + place,
    'Filename: ' + fname,
    'Taken: ' + taken,
    'Location: ' + loc,
    'Credit (by): ' + by,
    'License: ' + lic,
    'SHA-256: ' + sha,
    'Bytes: ' + bytes,
    'Note: ' + note
  ].join('\\n');
  document.getElementById('cap-mail-btn').href = 'mailto:andy@articulate.network?subject=' +
    encodeURIComponent('Commons capture for ' + place + ': ' + fname) + '&body=' + encodeURIComponent(mailBody);
}
"""


def esc(v):
    return html.escape(str(v if v is not None else ""))


def repo_slug():
    return os.environ.get("GITHUB_REPOSITORY", "ajchatham/commons")


def trace_model_files(study, mod_name):
    """Find data CSVs referenced inside a model file so number traces link straight to data & sources."""
    mfile = path(study, "models", f"{mod_name}.py")
    if not os.path.exists(mfile):
        return []
    txt = open(mfile).read()
    found = []
    if '"caps.csv"' in txt or "'caps.csv'" in txt:
        found.append("shared/caps.csv")
    for m in re.finditer(r'["\']([a-z0-9_-]+\.csv)["\']', txt):
        cand = f"{study}/data/{m.group(1)}"
        if os.path.exists(path(cand)) and cand not in found:
            found.append(cand)
    return found


def sources_in_csv(rel_csv, all_sources):
    if not os.path.exists(path(rel_csv)):
        return []
    sids = []
    for r in read_csv(rel_csv):
        for s in (r.get("source_ids") or "").split(";"):
            s = s.strip()
            if s and s in all_sources and s not in sids:
                sids.append(s)
    return sids


def render_geojson_svg(feature_collections, width=720, height=340):
    """Render one or more (label, color, geojson_dict) layers into a clean self-contained SVG map."""
    all_pts = []
    polys_out = []
    for layer_label, fill, stroke, gj in feature_collections:
        for feat in gj.get("features", []):
            geom = feat.get("geometry") or {}
            props = feat.get("properties") or {}
            coords = [geom["coordinates"]] if geom.get("type") == "Polygon" else geom.get("coordinates", [])
            acres = feature_acres(feat)
            title = props.get("name") or props.get("label") or (f"Block {props['block']}" if "block" in props else (f"Phase {props['phase']}" if "phase" in props else layer_label))
            for poly in coords:
                ring = poly[0]
                all_pts.extend(ring)
                polys_out.append((title, acres, fill, stroke, ring))
    if not all_pts:
        return ""
    lat0 = math.radians(sum(p[1] for p in all_pts) / len(all_pts))
    cos_lat = math.cos(lat0)
    xs = [p[0] * cos_lat for p in all_pts]
    ys = [p[1] for p in all_pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    pad = 32
    span_x = max(max_x - min_x, 1e-5)
    span_y = max(max_y - min_y, 1e-5)
    scale = min((width - 2 * pad) / span_x, (height - 2 * pad) / span_y)
    off_x = (width - span_x * scale) / 2
    off_y = (height - span_y * scale) / 2

    def proj(pt):
        px = off_x + (pt[0] * cos_lat - min_x) * scale
        py = height - (off_y + (pt[1] - min_y) * scale)
        return f"{px:.1f},{py:.1f}"

    # Scale bar in feet
    deg_per_ft = 1.0 / (364000.0)
    bar_ft = 1000 if span_y / deg_per_ft > 1800 else 500
    bar_px = bar_ft * deg_per_ft * scale

    svg = [f'<svg class="map-svg" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Outline map of the place">']
    # subtle grid
    for gx in range(0, width, 60):
        svg.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{height}" stroke="#d2edf3" stroke-width="1"/>')
    for gy in range(0, height, 60):
        svg.append(f'<line x1="0" y1="{gy}" x2="{width}" y2="{gy}" stroke="#d2edf3" stroke-width="1"/>')

    for title, acres, fill, stroke, ring in polys_out:
        pts_s = " ".join(proj(p) for p in ring)
        cx = sum(float(proj(p).split(",")[0]) for p in ring[:-1]) / max(len(ring) - 1, 1)
        cy = sum(float(proj(p).split(",")[1]) for p in ring[:-1]) / max(len(ring) - 1, 1)
        tip = f"{title} ({acres:.1f} acres)"
        svg.append(f'<g><title>{esc(tip)}</title><polygon points="{pts_s}" fill="{fill}" fill-opacity="0.35" stroke="{stroke}" stroke-width="2.2"/></g>')
        if len(polys_out) <= 6:
            svg.append(f'<text x="{cx:.1f}" y="{cy:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#00434d" stroke="#ffffff" stroke-width="3" paint-order="stroke">{esc(title)}</text>')

    # North badge + scale bar
    svg.append(f'<text x="{width - 18}" y="24" text-anchor="end" font-family="monospace" font-size="12" font-weight="700" fill="#00434d">↑ N</text>')
    bx0, by0 = 18, height - 16
    svg.append(f'<line x1="{bx0}" y1="{by0}" x2="{bx0 + bar_px:.1f}" y2="{by0}" stroke="#00434d" stroke-width="2.5"/>')
    svg.append(f'<text x="{bx0}" y="{by0 - 6}" font-family="monospace" font-size="11.5" font-weight="700" fill="#00434d">{bar_ft:,} ft</text>')
    svg.append("</svg>")
    return "\n".join(svg)


def load_place_bundle(place_id, all_sources, repo):
    place = json.load(open(path(place_id, "place.json")))
    geom = json.load(open(path(place_id, place["geometry"])))
    prop_path = path(place_id, "proposal", "proposal.json")
    proposal = json.load(open(prop_path)) if os.path.exists(prop_path) else None

    phase_geoms = {}
    if proposal:
        for ph in proposal.get("phases", []):
            if "geometry" in ph and ph["geometry"] != place["geometry"]:
                gp = path(place_id, ph["geometry"])
                if os.path.exists(gp):
                    phase_geoms[ph["id"]] = json.load(open(gp))

    captures = read_csv(place_id, "captures", "captures.csv") if os.path.exists(path(place_id, "captures", "captures.csv")) else []

    rep = check_mod.Report()
    model_vals, _ = check_mod.run_models(place_id, rep)

    numbers = []
    cited_sids = set()
    if os.path.exists(path(place_id, "numbers.csv")):
        for r in read_csv(place_id, "numbers.csv"):
            raw = check_mod.resolve(place_id, r["from"], model_vals)
            kind, _, ref = r["from"].partition(":")
            if kind == "model":
                mod_name = ref.split(".")[0]
                origin_file = f"{place_id}/models/{mod_name}.py"
                data_deps = trace_model_files(place_id, mod_name)
                sids = []
                for df in data_deps:
                    for s in sources_in_csv(df, all_sources):
                        if s not in sids:
                            sids.append(s)
            else:
                fname = ref.partition(":")[0]
                origin_file = f"{place_id}/data/{fname}"
                data_deps = [origin_file]
                sids = sources_in_csv(origin_file, all_sources)
            cited_sids.update(sids)
            numbers.append({
                "id": r["id"],
                "shown": r["shown"],
                "raw": raw,
                "format": r["format"],
                "from": r["from"],
                "where": r["where"],
                "origin_file": origin_file,
                "data_files": data_deps,
                "source_ids": sids,
            })

    budgets = {}
    for bf in sorted(glob.glob(path(place_id, "proposal", "budget", "*.csv"))):
        bname = os.path.basename(bf)
        brows = read_csv(place_id, "proposal", "budget", bname)
        for br in brows:
            for s in (br.get("source_ids") or "").split(";"):
                if s.strip() in all_sources:
                    cited_sids.add(s.strip())
        budgets[bname] = brows

    facts = {}
    for df in sorted(glob.glob(path(place_id, "data", "*.csv"))):
        dname = os.path.basename(df)
        drows = read_csv(place_id, "data", dname)
        for dr in drows:
            for s in (dr.get("source_ids") or "").split(";"):
                if s.strip() in all_sources:
                    cited_sids.add(s.strip())
        facts[dname] = drows

    for c in captures:
        for s in (c.get("source_ids") or "").split(";"):
            if s.strip() in all_sources:
                cited_sids.add(s.strip())
    if proposal:
        for s in (proposal.get("next_decision") or {}).get("source_ids", []):
            if s in all_sources:
                cited_sids.add(s)
        for h in proposal.get("history", []):
            for s in h.get("source_ids", []):
                if s in all_sources:
                    cited_sids.add(s)

    sources_resolved = {sid: all_sources[sid] for sid in sorted(cited_sids) if sid in all_sources}
    return {
        "rcp": "0.1",
        "repository": f"https://github.com/{repo}",
        "place": place,
        "geometry": geom,
        "proposal": proposal,
        "phase_geometries": phase_geoms,
        "captures": captures,
        "budgets": budgets,
        "numbers": numbers,
        "facts": facts,
        "sources": sources_resolved,
    }


def render_source_links(sids_list, all_sources):
    out = []
    for sid in sids_list:
        sid = sid.strip()
        if not sid or sid not in all_sources:
            continue
        s = all_sources[sid]
        out.append(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener" title="{esc(s["title"])} (read {esc(s["read"])})"><code>{esc(sid)}</code></a>')
    return " ".join(out) if out else '<span style="color:var(--ink-mute);">—</span>'


def build_place_page(bundle, all_sources, out_dir, repo):
    pid = bundle["place"]["id"]
    pdest = os.path.join(out_dir, pid)
    os.makedirs(pdest, exist_ok=True)

    # Copy visual assets so relative URLs work natively
    for sub in (("captures",), ("charts",), ("maps",), ("proposal", "drawings"), ("proposal", "renders")):
        src_d = path(pid, *sub)
        if os.path.isdir(src_d):
            dst_d = os.path.join(pdest, *sub)
            os.makedirs(dst_d, exist_ok=True)
            for fn in os.listdir(src_d):
                sf = os.path.join(src_d, fn)
                if os.path.isfile(sf) and not fn.endswith(".py"):
                    shutil.copy2(sf, os.path.join(dst_d, fn))

    place = bundle["place"]
    prop = bundle["proposal"] or {}
    state = prop.get("state", "recorded")

    # State lifecycle pills
    order = ["proposed", "agreed", "underway", "built", "verified"]
    cur_idx = order.index(state) if state in order else -1
    track_html = []
    for idx, st in enumerate(order):
        cls = "current" if st == state else ("done" if cur_idx > idx else "")
        track_html.append(f'<span class="state-step {cls}">{st}</span>')
    if state == "dropped":
        track_html.append('<span class="state-step current">dropped</span>')

    # Map layers
    layers = [(place["name"], "#007687", "#014751", bundle["geometry"])]
    for ph_id, ph_geom in bundle["phase_geometries"].items():
        layers.append((ph_id, "#e8cf73", "#00434d", ph_geom))
    map_svg = render_geojson_svg(layers)
    total_acres = sum(feature_acres(f) for f in bundle["geometry"].get("features", []))

    # Captures + optional 1951/2023 comparison slider
    cap_files = {c["file"]: c for c in bundle["captures"] if c.get("file")}
    compare_html = ""
    if "aerial-1951-crop.jpg" in cap_files and "aerial-2023-crop.jpg" in cap_files:
        compare_html = """
        <div class="card compare-sec">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
            <div>
              <span class="eyebrow">Before &amp; After Highway Construction</span>
              <h3>1951–52 neighborhood grid vs. 2023 I-95 trench (same bounding box)</h3>
            </div>
            <label style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:700;">
              1951
              <input class="compare-slider" type="range" min="5" max="95" value="50" oninput="updateCompare(this)">
              2023
            </label>
          </div>
          <div class="compare-wrap">
            <img class="base-img" src="./captures/aerial-2023-crop.jpg" alt="2023 aerial photograph">
            <div class="compare-overlay">
              <img src="./captures/aerial-1951-crop.jpg" alt="1951–52 aerial photograph">
            </div>
            <span class="compare-label left">1951–52 (RIGIS)</span>
            <span class="compare-label right">2023 (USDA NAIP)</span>
          </div>
        </div>
        """

    cap_cards = []
    for c in bundle["captures"]:
        img_src = f"./captures/{c['file']}" if c.get("file") else c.get("url", "")
        img_tag = f'<img class="capture-img" src="{esc(img_src)}" alt="{esc(c.get("note") or c.get("file"))}">' if c.get("format") in ("jpeg", "png", "webp") else ""
        slinks = render_source_links((c.get("source_ids") or "").split(";"), all_sources)
        cap_cards.append(f"""
        <div class="card">
          {img_tag}
          <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:center;">
            <strong><code>{esc(c.get('file') or c.get('url'))}</code></strong>
            <span class="badge ok">{esc(c['license'])}</span>
          </div>
          <p style="font-size:13.5px;color:var(--ink-soft);">{esc(c.get('note') or '')}</p>
          <div style="font-size:12px;color:var(--ink-mute);margin-top:auto;">
            Taken: <strong>{esc(c['taken'])}</strong> · By: {esc(c['by'])}<br>
            Bytes: {int(c['bytes']):,} · <code>sha256: {esc(c['sha256'][:16])}…</code> · Sources: {slinks}
          </div>
        </div>
        """)

    # Charts, Section Drawings, and Concept Renders
    visuals_html = []
    for ch in sorted(glob.glob(os.path.join(pdest, "charts", "*.svg"))):
        fn = os.path.basename(ch)
        visuals_html.append(f'<div class="svg-frame"><div class="eyebrow" style="margin-bottom:8px;">Model Chart · charts/{esc(fn)}</div><img src="./charts/{esc(fn)}" alt="{esc(fn)}"></div>')
    for dr in sorted(glob.glob(os.path.join(pdest, "proposal", "drawings", "*.svg"))):
        fn = os.path.basename(dr)
        visuals_html.append(f'<div class="svg-frame"><div class="eyebrow" style="margin-bottom:8px;">Parametric Drawing · proposal/drawings/{esc(fn)}</div><img src="./proposal/drawings/{esc(fn)}" alt="{esc(fn)}"></div>')
    renders = [fn for fn in sorted(os.listdir(os.path.join(pdest, "proposal", "renders"))) if fn.endswith((".jpg", ".png")) and fn != "share-card.jpg"] if os.path.isdir(os.path.join(pdest, "proposal", "renders")) else []
    if renders:
        rcards = "".join(
            f'<div class="card"><img class="capture-img" src="./proposal/renders/{esc(fn)}" alt="{esc(fn)}">'
            f'<div><strong><code>{esc(fn)}</code></strong><p style="font-size:12.5px;color:var(--ink-mute);">Concept illustration — exact prompt in <a href="https://github.com/{esc(repo)}/tree/main/{esc(pid)}/proposal/prompts" target="_blank" rel="noopener"><code>proposal/prompts/</code></a></p></div></div>'
            for fn in renders
        )
        visuals_html.append(f'<div class="grid-2">{rcards}</div>')

    # Numbers table with clickable math & source lineage
    num_rows = []
    for n in bundle["numbers"]:
        nid = n["id"]
        slinks = render_source_links(n["source_ids"], all_sources)
        dfiles = ", ".join(f'<a href="https://github.com/{esc(repo)}/blob/main/{esc(df)}" target="_blank" rel="noopener"><code>{esc(df)}</code></a>' for df in n["data_files"])
        raw_str = f"{n['raw']:,.4f}".rstrip("0").rstrip(".") if isinstance(n["raw"], float) else str(n["raw"])
        num_rows.append(f"""
        <tr class="num-row" data-num-id="{esc(nid)}" onclick="toggleTrace('{esc(nid)}')">
          <td><strong>{esc(n['shown'])}</strong></td>
          <td><code>{esc(nid)}</code></td>
          <td>{esc(n['where'])}</td>
          <td><code>{esc(n['from'])}</code></td>
          <td><span class="btn" style="padding:2px 8px;font-size:11.5px;">Trace ↓</span></td>
        </tr>
        <tr class="trace-row" id="trace-{esc(nid)}" style="display:none;">
          <td colspan="5">
            <strong>Lineage for <code>{esc(nid)}</code>:</strong>
            Raw value <code>{esc(raw_str)}</code> formatted with <code>{esc(n['format'])}</code> → <strong>{esc(n['shown'])}</strong>.<br>
            Computed in <a href="https://github.com/{esc(repo)}/blob/main/{esc(n['origin_file'])}" target="_blank" rel="noopener"><code>{esc(n['origin_file'])}</code></a>
            from {dfiles or 'model inputs'} · Cited sources: {slinks}
          </td>
        </tr>
        """)

    # Budget tables with 1-click Quote buttons
    budget_tables = []
    for bname, brows in bundle["budgets"].items():
        b_trs = []
        for br in brows:
            st = br.get("status", "")
            lo, hi = br.get("amount_usd_low", ""), br.get("amount_usd_high", "")
            if lo and hi and lo != hi:
                amt = f"${float(lo)/1e6:,.1f}M – ${float(hi)/1e6:,.1f}M"
            elif lo or hi:
                amt = f"${float(lo or hi)/1e6:,.2f}M"
            else:
                amt = "—"
            slinks = render_source_links((br.get("source_ids") or "").split(";"), all_sources)
            if st == "needs a quote":
                qurl = f"https://github.com/{repo}/issues/new?template=budget-quote.yml&title=" + html.escape(f"[Quote] {pid}: {br['line']}", quote=True) + f"&place={pid}&line={br['line']}"
                murl = f"mailto:andy@articulate.network?subject=Commons%20quote%20for%20{pid}%20({br['line']})"
                act = f'<a class="btn primary" href="{qurl}" target="_blank" rel="noopener">Send a quote</a> <a class="btn" href="{murl}">Email</a>'
                st_badge = '<span class="badge warn">needs a quote</span>'
            else:
                act = slinks
                st_badge = f'<span class="badge ok">{esc(st)}</span>'
            b_trs.append(f"""
            <tr>
              <td><code>{esc(br.get('line'))}</code></td>
              <td>{esc(br.get('covers'))}<div style="font-size:12px;color:var(--ink-mute);">{esc(br.get('basis_today') or '')}</div></td>
              <td>{st_badge}</td>
              <td style="font-family:var(--f-mono);white-space:nowrap;">{esc(amt)}</td>
              <td>{act}</td>
            </tr>
            """)
        budget_tables.append(f"""
        <div class="tw">
          <table>
            <thead><tr><th>Line</th><th>Covers &amp; basis</th><th>Status</th><th>Amount</th><th>Source / Contribute</th></tr></thead>
            <tbody>{''.join(b_trs)}</tbody>
          </table>
        </div>
        """)

    # Asks & Gaps
    asks_gaps = ""
    if prop.get("asks") or prop.get("gaps"):
        asks_li = "".join(f"<li>{esc(x)}</li>" for x in prop.get("asks", []))
        gaps_li = "".join(f"<li>{esc(x)}</li>" for x in prop.get("gaps", []))
        asks_gaps = f"""
        <div class="grid-2">
          <div class="card">
            <span class="eyebrow">How You Can Help</span>
            <h3>Public records &amp; quotes needed</h3>
            <ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;font-size:14px;">{asks_li or '<li>Price any unquoted line in the budget table above, or add a ground-level capture.</li>'}</ul>
          </div>
          <div class="card">
            <span class="eyebrow">Stated Plainly</span>
            <h3>Known gaps in the record</h3>
            <ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;font-size:14px;color:var(--ink-soft);">{gaps_li}</ul>
          </div>
        </div>
        """

    # Fact tables
    fact_blocks = []
    for dname, drows in bundle["facts"].items():
        if not drows:
            continue
        cols = [c for c in drows[0].keys() if c != "source_ids"]
        ths = "".join(f"<th>{esc(c)}</th>" for c in cols) + "<th>Sources</th>"
        trs = []
        for dr in drows:
            tds = "".join(f"<td>{esc(dr.get(c, ''))}</td>" for c in cols)
            tds += f"<td>{render_source_links((dr.get('source_ids') or '').split(';'), all_sources)}</td>"
            trs.append(f"<tr>{tds}</tr>")
        fact_blocks.append(f"""
        <details class="card" style="padding:14px 18px;">
          <summary style="cursor:pointer;font-family:var(--f-display);font-weight:700;font-size:15px;">
            <code>data/{esc(dname)}</code> ({len(drows)} sourced rows)
          </summary>
          <div class="tw" style="margin-top:12px;box-shadow:none;">
            <table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>
          </div>
        </details>
        """)

    nd = prop.get("next_decision") or {}
    nd_str = f"{nd.get('what', '—')} ({nd.get('when', '')})" if nd else "—"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(prop.get('title') or place['name'])} — Commons &amp; Reality Context Protocol</title>
<style>{CSS}</style>
</head>
<body data-repo="{esc(repo)}">
<div class="topbar">
  <div class="topbar-in">
    <a class="brand-mark" href="../">← Proposals for the Commons</a>
    <div class="topbar-nav">
      <a href="../#contribute">Add photo or quote</a>
      <a href="../api/v0.1/{esc(pid)}.json">JSON bundle</a>
      <a href="https://github.com/{esc(repo)}/tree/main/{esc(pid)}" target="_blank" rel="noopener">Files on GitHub ↗</a>
    </div>
  </div>
</div>
<div class="wrap">
  <header class="hero">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
      <span class="eyebrow">{esc(' · '.join(place.get('jurisdictions', [])))} · Owned by {esc(place.get('owner', 'Public'))}</span>
      <span class="badge {esc(state)}">State: {esc(state)}</span>
    </div>
    <h1>{esc(prop.get('title') or place['name'])}</h1>
    <p class="lede">{esc(prop.get('summary') or place['name'])}</p>
    <div class="state-track" aria-label="Proposal lifecycle">
      <strong style="margin-right:4px;">Lifecycle:</strong> {' → '.join(track_html)}
    </div>
    <div style="font-size:13.5px;color:var(--ink-soft);display:flex;flex-wrap:wrap;gap:8px 20px;">
      <span><strong>Who decides:</strong> {esc(', '.join(prop.get('decides', [])) or place.get('owner', '—'))}</span>
      <span><strong>Next milestone:</strong> {esc(nd_str)}</span>
    </div>
    <div class="toc">
      <a href="#map">Map &amp; visuals</a>
      <a href="#budget">Budget &amp; quotes ({sum(len(v) for v in bundle['budgets'].values())})</a>
      <a href="#numbers">Checked numbers ({len(bundle['numbers'])})</a>
      <a href="#captures">Captures ({len(bundle['captures'])})</a>
      <a href="#facts">Fact tables ({len(bundle['facts'])})</a>
      <a class="btn accent" href="../?place={esc(pid)}#contribute">+ Add photo or quote</a>
    </div>
  </header>

  <section id="map">
    <div class="sec-head">
      <div class="eyebrow">Place Outline &amp; Drawings</div>
      <h2>{esc(place['name'])}</h2>
    </div>
    <div class="map-card">
      {map_svg}
      <div class="map-foot">
        <span>Measured polygon area: <strong>{total_acres:.1f} acres</strong> · Source geometry: <code>{esc(pid)}/{esc(place['geometry'])}</code></span>
        <a href="./{esc(place['geometry'])}">Download GeoJSON</a>
      </div>
    </div>
    {compare_html}
    {''.join(visuals_html)}
  </section>

  <section id="budget">
    <div class="sec-head">
      <div class="eyebrow">Proposal Budget &amp; Commitments</div>
      <h2>Line-by-line costs and open quotes</h2>
      <p>Every quoted, budgeted or awarded line cites a primary document. Any engineer, estimator or resident with a public bid tab can price an open line in two clicks.</p>
    </div>
    {''.join(budget_tables)}
    {asks_gaps}
  </section>

  <section id="numbers">
    <div class="sec-head">
      <div class="eyebrow">Deterministic Number Check</div>
      <h2>Every number on the page — click any row to trace its math and source</h2>
    </div>
    <div>
      <input type="search" placeholder="Filter {len(bundle['numbers'])} numbers (for example: tax, bridge, million, paid)…" oninput="filterNumbers(this)" style="width:100%;max-width:440px;padding:8px 12px;border:1px solid var(--border-brand);border-radius:8px;font-size:14px;">
    </div>
    <div class="tw">
      <table>
        <thead><tr><th>Shown</th><th>ID</th><th>Where used</th><th>Origin</th><th>Lineage</th></tr></thead>
        <tbody>{''.join(num_rows)}</tbody>
      </table>
    </div>
  </section>

  <section id="captures">
    <div class="sec-head">
      <div class="eyebrow">Immutable Evidence · Append-Only</div>
      <h2>Captures of what exists</h2>
      <p>Every capture is locked by its 64-character SHA-256 fingerprint and byte count so evidence never changes silently.</p>
    </div>
    <div class="grid-2">{''.join(cap_cards)}</div>
  </section>

  <section id="facts">
    <div class="sec-head">
      <div class="eyebrow">Underlying CSV Tables</div>
      <h2>Sourced facts in <code>{esc(pid)}/data/</code></h2>
    </div>
    {''.join(fact_blocks)}
  </section>

  <footer>
    <span>Reality Context Protocol 0.1 · Text &amp; data CC BY 4.0 · OSM maps ODbL 1.0 · Code MIT</span>
    <span><a href="../api/v0.1/{esc(pid)}.json"><code>/api/v0.1/{esc(pid)}.json</code></a> · <a href="https://github.com/{esc(repo)}" target="_blank" rel="noopener">GitHub</a></span>
  </footer>
</div>
<script>{CLIENT_JS}</script>
</body>
</html>
"""
    with open(os.path.join(pdest, "index.html"), "w") as fh:
        fh.write(page)


def build_index_page(bundles, all_sources, out_dir, repo):
    layers = []
    palette = [("#007687", "#014751"), ("#e8cf73", "#00434d"), ("#16a34a", "#14532d")]
    place_cards = []
    place_opts = []

    total_numbers = sum(len(b["numbers"]) for b in bundles)
    total_captures = sum(len(b["captures"]) for b in bundles)
    unquoted = sum(
        1 for b in bundles for rows in b["budgets"].values() for r in rows if r.get("status") == "needs a quote"
    )

    for idx, b in enumerate(bundles):
        fill, stroke = palette[idx % len(palette)]
        pl = b["place"]
        pr = b["proposal"] or {}
        pid = pl["id"]
        st = pr.get("state", "recorded")
        layers.append((pl["name"], fill, stroke, b["geometry"]))
        place_opts.append(f'<option value="{esc(pid)}">{esc(pid)} — {esc(pl["name"])}</option>')

        top_nums = b["numbers"][:3]
        num_chips = "".join(
            f'<div class="kpi" style="padding:8px 10px;"><b style="font-size:17px;">{esc(n["shown"])}</b><span>{esc(n["id"].replace("_", " "))}</span></div>'
            for n in top_nums
        )
        open_q = sum(1 for rows in b["budgets"].values() for r in rows if r.get("status") == "needs a quote")
        q_note = f'<span class="badge warn">{open_q} budget lines need quotes</span>' if open_q else '<span class="badge ok">Active contract tracker</span>'

        place_cards.append(f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="badge {esc(st)}">{esc(st)}</span>
            {q_note}
          </div>
          <h3><a href="./{esc(pid)}/" style="text-decoration:none;color:var(--ink);">{esc(pr.get('title') or pl['name'])} →</a></h3>
          <p style="font-size:14px;color:var(--ink-soft);">{esc(pr.get('summary') or pl['name'])}</p>
          <div class="kpis" style="grid-template-columns:repeat(3,minmax(0,1fr));margin-top:auto;">{num_chips}</div>
          <div style="display:flex;justify-content:space-between;align-items:center;padding-top:8px;border-top:1px solid var(--line-soft);font-size:13px;">
            <a class="btn primary" href="./{esc(pid)}/">Open explorer</a>
            <a href="./api/v0.1/{esc(pid)}.json"><code>{esc(pid)}.json</code></a>
          </div>
        </div>
        """)

    overview_map = render_geojson_svg(layers, width=960, height=340)

    # Shared highway caps table
    caps = read_csv("shared", "caps.csv")
    cap_trs = []
    for c in caps:
        usd, yr, ac = float(c["cost_usd"]), int(c["cost_year"]), float(c["acres"])
        per_ac_2026 = usd * (1.04 ** (2026 - yr)) / ac
        slinks = render_source_links((c.get("source_ids") or "").split(";"), all_sources)
        badge_cls = "ok" if c["set"] == "built" else "gray"
        cap_trs.append(f"""
        <tr>
          <td><strong>{esc(c['short_name'])}</strong><div style="font-size:12px;color:var(--ink-mute);">{esc(c['place'])}</div></td>
          <td><span class="badge {badge_cls}">{esc(c['set'])}</span></td>
          <td>{ac:g} ac</td>
          <td style="font-family:var(--f-mono);">${usd/1e6:,.1f}M ({yr})</td>
          <td style="font-family:var(--f-mono);font-weight:700;">${per_ac_2026/1e6:,.1f}M/ac</td>
          <td>{slinks}</td>
        </tr>
        """)

    today_iso = datetime.date.today().isoformat()
    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Proposals for the Commons — Reality Context Protocol Explorer</title>
<style>{CSS}</style>
</head>
<body data-repo="{esc(repo)}">
<div class="topbar">
  <div class="topbar-in">
    <span class="brand-mark">Proposals for the Commons · Reality Context Protocol 0.1</span>
    <div class="topbar-nav">
      <a href="#places">Places ({len(bundles)})</a>
      <a href="#contribute">Add photo or quote</a>
      <a href="#caps">17 Highway Caps</a>
      <a href="./api/v0.1/index.json">JSON API</a>
      <a href="https://github.com/{esc(repo)}" target="_blank" rel="noopener">GitHub ↗</a>
    </div>
  </div>
</div>

<div class="wrap">
  <header class="hero">
    <span class="eyebrow">Open Civic Data · Every Fact Linked to Its Source</span>
    <h1>What is there now, what is proposed, who decides, and what it costs</h1>
    <p class="lede">
      Every place here follows the <strong>Reality Context Protocol</strong>: photos and aerials locked by SHA-256 fingerprint, sourced CSV facts, reproducible Python math, and proposals or contract trackers where a reviewed pull request is the next revision. Anyone can check a number or contribute a photo, quote, or source — no terminal required.
    </p>
    <div class="kpis">
      <div class="kpi"><b>{len(bundles)}</b><span>Places in this repo</span><small>Proposed &amp; underway</small></div>
      <div class="kpi"><b>{total_numbers}</b><span>Checked page numbers</span><small>Click any figure to trace</small></div>
      <div class="kpi"><b>{len(all_sources)}</b><span>Cited primary &amp; news sources</span><small>Shared registry</small></div>
      <div class="kpi"><b>{total_captures}</b><span>Fingerprint-locked captures</span><small>SHA-256 verified</small></div>
      <div class="kpi"><b>{unquoted}</b><span>Budget lines needing quotes</span><small>Open for engineers &amp; bids</small></div>
    </div>
  </header>

  <section id="places">
    <div class="sec-head">
      <div class="eyebrow">Places &amp; Trackers</div>
      <h2>Explore places in the Commons</h2>
    </div>
    <div class="map-card">
      {overview_map}
      <div class="map-foot">
        <span>Providence &amp; East Providence, Rhode Island · Hover a polygon for acreage</span>
        <span>Also see the 77-project <a href="https://ajchatham.com/commons/atlas" target="_blank" rel="noopener">Commons Atlas ↗</a></span>
      </div>
    </div>
    <div class="grid-2">{''.join(place_cards)}</div>
  </section>

  <section id="contribute">
    <div class="sec-head">
      <div class="eyebrow">Contribute Without Terminal Commands</div>
      <h2>Add a photo, scan, or budget quote in your browser</h2>
      <p>Drop a photo below: your browser strips private camera tags, extracts the capture date and GPS coordinates, and computes the exact 64-character SHA-256 fingerprint automatically. Submit via GitHub (auto-opens a checked pull request) or 1-click email.</p>
    </div>

    <div class="grid-2">
      <div class="card">
        <span class="eyebrow">Option 1 · Photo or Scan Preparer</span>
        <h3>Prepare a capture (browser privacy stripper + SHA-256)</h3>
        <label class="dropzone">
          <strong>Click or drop a JPEG, PNG, or 3D scan here</strong><br>
          <span style="font-size:12.5px;color:var(--ink-soft);">Runs 100% in your browser — nothing is uploaded until you submit</span>
          <input type="file" accept="image/*,.e57,.laz,.ply,.glb,.usdz" style="display:none;" onchange="handleCaptureFile(this)">
        </label>
        <div id="cap-status" style="display:none;background:var(--yellow-bg);border:1px solid var(--yellow);border-radius:8px;padding:10px 12px;font-size:12.5px;"></div>
        <div class="form-grid">
          <label class="fld">Place
            <select id="cap-place" onchange="updateCaptureLinks()">{''.join(place_opts)}</select>
          </label>
          <label class="fld">Date taken
            <input id="cap-taken" type="text" value="{today_iso}" oninput="updateCaptureLinks()">
          </label>
          <label class="fld">Latitude, Longitude (or bbox)
            <input id="cap-loc" type="text" placeholder="41.8194, -71.4178" oninput="updateCaptureLinks()">
          </label>
          <label class="fld">Your name (credit)
            <input id="cap-by" type="text" placeholder="Alex Rossi" oninput="updateCaptureLinks()">
          </label>
          <label class="fld">License
            <select id="cap-license" onchange="updateCaptureLinks()">
              <option value="CC-BY-4.0">CC-BY-4.0 (attribution)</option>
              <option value="CC0-1.0">CC0-1.0 (public domain)</option>
              <option value="CC-BY-SA-4.0">CC-BY-SA-4.0</option>
            </select>
          </label>
          <label class="fld">What it shows
            <input id="cap-note" type="text" placeholder="Broadway bridge south sidewalk" oninput="updateCaptureLinks()">
          </label>
        </div>
        <input id="cap-filename" type="hidden" value="">
        <input id="cap-sha256" type="hidden" value="">
        <input id="cap-bytes" type="hidden" value="">
        <div class="pills" style="margin-top:auto;padding-top:6px;">
          <a id="cap-download" class="btn accent" href="#" style="display:none;">1. Download cleaned file</a>
          <a id="cap-gh-btn" class="btn primary" href="https://github.com/{esc(repo)}/issues/new?template=capture.yml" target="_blank" rel="noopener">2. Open pre-filled GitHub form ↗</a>
          <a id="cap-mail-btn" class="btn" href="mailto:andy@articulate.network?subject=Commons%20capture">No GitHub? 1-click email</a>
        </div>
      </div>

      <div class="card">
        <span class="eyebrow">Option 2 · Budget Quote or Public Record</span>
        <h3>Price an open line or share a contract source</h3>
        <p style="font-size:14px;color:var(--ink-soft);">
          All 6 phase-one lines on <strong>Cap I-95</strong> (<code>deck-homes</code>, <code>deck-park</code>, <code>tunnel-systems</code>, <code>staging</code>, <code>park</code>, <code>design</code>) need engineering quotes, and <strong>Washington Bridge</strong> tracks missing signed contract records.
        </p>
        <div style="background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:12px;font-size:13px;display:flex;flex-direction:column;gap:8px;">
          <div><strong>Guided GitHub form (auto-creates pull request):</strong> Fill in the amount + source URL; an Action updates <code>sources.csv</code> and <code>budget/*.csv</code> and runs <code>check.py</code>.</div>
          <div><strong>Command line (Python 3 only):</strong><br><code>python3 tools/add.py capture cap-i-95 photo.jpg --by "Your Name"</code></div>
        </div>
        <div class="pills" style="margin-top:auto;">
          <a class="btn primary" href="https://github.com/{esc(repo)}/issues/new?template=budget-quote.yml&place=cap-i-95" target="_blank" rel="noopener">Submit a budget quote ↗</a>
          <a class="btn" href="mailto:andy@articulate.network?subject=Commons%20quote%20or%20source">Email a source without GitHub</a>
        </div>
      </div>
    </div>
  </section>

  <section id="caps">
    <div class="sec-head">
      <div class="eyebrow">Shared Benchmark Dataset · shared/caps.csv</div>
      <h2>17 US highway caps (5 built, 12 post-2020 estimates)</h2>
      <p>Escalated at 4% a year to 2026 dollars so proposals can price decks per acre against built peers.</p>
    </div>
    <div class="tw">
      <table>
        <thead><tr><th>Cap</th><th>Set</th><th>Acres</th><th>Reported Cost</th><th>2026 USD / Acre</th><th>Sources</th></tr></thead>
        <tbody>{''.join(cap_trs)}</tbody>
      </table>
    </div>
  </section>

  <section id="api">
    <div class="sec-head">
      <div class="eyebrow">For AI Assistants, Notebooks &amp; Civic Tools</div>
      <h2>Single-fetch JSON bundles &amp; schemas</h2>
      <p>Every push rebuilds static JSON bundles with resolved numbers, GeoJSON outlines, captures, and linked sources so tools read a place in one HTTPS request.</p>
    </div>
    <div class="grid-3">
      <div class="card">
        <h4>Index &amp; Place Bundles</h4>
        <p style="font-size:13.5px;color:var(--ink-soft);">All places, resolved model outputs, and sources in one JSON file per place.</p>
        <div style="margin-top:auto;display:flex;flex-direction:column;gap:4px;font-size:13px;">
          <a href="./api/v0.1/index.json"><code>/api/v0.1/index.json</code></a>
          {''.join(f'<a href="./api/v0.1/{esc(b["place"]["id"])}.json"><code>/api/v0.1/{esc(b["place"]["id"])}.json</code></a>' for b in bundles)}
        </div>
      </div>
      <div class="card">
        <h4>Protocol Schemas (0.1)</h4>
        <p style="font-size:13.5px;color:var(--ink-soft);">JSON Schemas for manifests and required CSV table columns.</p>
        <div style="margin-top:auto;display:flex;flex-direction:column;gap:4px;font-size:13px;">
          <a href="./protocol/schema/place.schema.json"><code>place.schema.json</code></a>
          <a href="./protocol/schema/proposal.schema.json"><code>proposal.schema.json</code></a>
          <a href="./protocol/schema/tables.schema.json"><code>tables.schema.json</code></a>
        </div>
      </div>
      <div class="card">
        <h4>Verify Locally</h4>
        <p style="font-size:13.5px;color:var(--ink-soft);">Zero external packages — runs on standard Python 3 anywhere.</p>
        <div style="margin-top:auto;font-size:12.5px;">
          <code>python3 tools/check.py</code><br>
          <code>python3 tools/build_site.py --out _site</code>
        </div>
      </div>
    </div>
  </section>

  <footer>
    <span>By Andy Chatham · Proposals for the Commons · Reality Context Protocol 0.1</span>
    <span>Text &amp; data <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · OSM maps ODbL 1.0 · Code MIT</span>
  </footer>
</div>
<script>
{CLIENT_JS}
(function() {{
  var params = new URLSearchParams(window.location.search);
  var pl = params.get('place');
  if (pl && document.getElementById('cap-place')) {{
    document.getElementById('cap-place').value = pl;
  }}
  updateCaptureLinks();
}})();
</script>
</body>
</html>
"""
    with open(os.path.join(out_dir, "index.html"), "w") as fh:
        fh.write(index_html)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="_site", help="Output folder for static site and /api/v0.1/ JSON bundles")
    a = ap.parse_args()
    out_dir = os.path.abspath(a.out)
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, ".nojekyll"), "w").close()

    repo = repo_slug()
    all_sources = {r["id"]: r for r in read_csv("shared", "sources.csv")}
    places = sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, "place.json")))

    api_dir = os.path.join(out_dir, "api", "v0.1")
    os.makedirs(os.path.join(api_dir, "places"), exist_ok=True)
    schema_dst = os.path.join(out_dir, "protocol", "schema")
    os.makedirs(schema_dst, exist_ok=True)
    for sf in glob.glob(path("protocol", "schema", "*.json")):
        shutil.copy2(sf, os.path.join(schema_dst, os.path.basename(sf)))

    bundles = []
    for pid in places:
        b = load_place_bundle(pid, all_sources, repo)
        bundles.append(b)
        for dest in (os.path.join(api_dir, f"{pid}.json"), os.path.join(api_dir, "places", f"{pid}.json")):
            with open(dest, "w") as fh:
                json.dump(b, fh, indent=2)
                fh.write("\n")
        build_place_page(b, all_sources, out_dir, repo)

    index_payload = {
        "rcp": "0.1",
        "repository": f"https://github.com/{repo}",
        "schemas": [
            "protocol/schema/place.schema.json",
            "protocol/schema/proposal.schema.json",
            "protocol/schema/tables.schema.json",
        ],
        "shared": {
            "caps_count": len(read_csv("shared", "caps.csv")),
            "sources_count": len(all_sources),
        },
        "places": [
            {
                "id": b["place"]["id"],
                "name": b["place"]["name"],
                "kind": b["place"]["kind"],
                "tier": b["place"]["tier"],
                "jurisdictions": b["place"].get("jurisdictions", []),
                "state": (b["proposal"] or {}).get("state", "recorded"),
                "title": (b["proposal"] or {}).get("title"),
                "numbers_count": len(b["numbers"]),
                "captures_count": len(b["captures"]),
                "bundle": f"api/v0.1/{b['place']['id']}.json",
            }
            for b in bundles
        ],
    }
    with open(os.path.join(api_dir, "index.json"), "w") as fh:
        json.dump(index_payload, fh, indent=2)
        fh.write("\n")

    build_index_page(bundles, all_sources, out_dir, repo)
    print(f"Built Commons Explorer and JSON API for {len(bundles)} places in {out_dir}")


if __name__ == "__main__":
    main()
