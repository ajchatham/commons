# How to add to the commons

Anything that makes a public place better understood is welcome, from one photo to a public bid tab or a whole study. Pick the size and path that fits what you have.

| You have | Example | Easiest way | Where it lands |
| --- | --- | --- | --- |
| **A photo** | A cracked bridge sidewalk, a new bench in a park | Drop it on [ajchatham.github.io/commons/#contribute](https://ajchatham.github.io/commons/#contribute) (strips phone metadata and computes `sha256` automatically) | `<place>/captures/` and one row in `captures/captures.csv` |
| **A scan or video** | A phone LiDAR scan, a walk across the Atwells Ave bridge | Same preparer; if over 25 MB, paste its `https://` link with the computed `sha256` and byte count | `<place>/captures/captures.csv` |
| **A budget quote or contract record** | A tunnel ventilation bid tab, a signed change order | Click **Send a quote** next to the budget line on the explorer (or open the [quote form](https://github.com/ajchatham/commons/issues/new?template=budget-quote.yml)) | `<place>/proposal/budget/*.csv` and [`shared/sources.csv`](shared/sources.csv) |
| **A fact** | A cap's real cost, a bridge's condition rating, a traffic count | Edit the CSV on GitHub or open an issue with the number and link | A row in `<place>/data/*.csv` and [`shared/sources.csv`](shared/sources.csv) |
| **A fix to a map** | An outline that's off by a lane | Edit or upload the corrected GeoJSON | `<place>/maps/` |
| **A new place or proposal** | Shade trees on a plaza, a transit corridor | Run `python3 tools/add.py place <id> ...` (or email Andy) | A new folder at the top of the repo |

The [Reality Context Protocol](protocol/README.md) explains each file, and [`protocol/formats.csv`](protocol/formats.csv) lists the formats we can show.

## Three ways to send a change

### 1. Guided browser form (no CSV editing or terminal needed)

1. For a **quote**, click **Send a quote** next to any open line on [ajchatham.github.io/commons](https://ajchatham.github.io/commons/), or open the [Budget Quote form](https://github.com/ajchatham/commons/issues/new?template=budget-quote.yml).
2. For a **photo or scan**, drop your file into the preparer at [ajchatham.github.io/commons/#contribute](https://ajchatham.github.io/commons/#contribute): your browser strips private camera metadata, reads the date and GPS coordinates, and fills in the 64-character `sha256` fingerprint and byte size.
3. Submit the pre-filled GitHub form. A workflow creates the branch, updates the CSVs, runs `python3 tools/check.py`, and opens the pull request for review.

### 2. No GitHub account? Email in one click

Use the **No GitHub? 1-click email** button on the explorer (or email andy@articulate.network directly with the file or number, where and when it's from, and how you'd like to be credited). Andy will open the pull request with your name in `CHANGES.md`.

### 3. Command line (Python 3 only)

```sh
# Add a photo (strips private JPEG camera tags, reads EXIF date & GPS, writes sha256 + bytes)
python3 tools/add.py capture cap-i-95 ~/Photos/broadway.jpg --by "Your Name" --license CC-BY-4.0 --note "Broadway bridge south sidewalk"

# Price an open budget line and register its source
python3 tools/add.py quote cap-i-95 tunnel-systems --low 28000000 --high 36000000 \
  --source-id massdot-tunnel-2025 --source-title "MassDOT Tunnel Bid Summary" --source-url "https://..."

# Start a new place folder
python3 tools/add.py place india-point-park --name "India Point Park" --owner "City of Providence" --lat 41.8176 --lng -71.3895

# Verify everything locally
python3 tools/check.py
```

## What you agree to

- You made the file or found the number yourself, or you're allowed to share it.
- What you add is licensed CC BY 4.0, unless its row names another open license.
- Maps traced from OpenStreetMap stay under the ODbL, in their own file.

## Please leave out

- Faces you can recognize and license plates. Blur them or crop them out.
- The inside of anyone's home, or anything else private. This repo is only for public places.
- Anything you couldn't show the people in it.
