#!/usr/bin/env python3
"""Check every stream URL in the playlists and write a status report.

Usage:
    python3 tools/check_streams.py              # every stream in channels.yaml
    python3 tools/check_streams.py list.m3u ... # the streams in given playlists

With no arguments it checks every candidate stream (fallbacks included) for
each channel in channels.yaml, so tools/build.py --status can switch a
channel to a working fallback.
Writes status/streams.json (machine readable, keyed by URL) and
status/report.md (human readable). Uses only the Python standard library.

A stream counts as working when:
  * the server answers 2xx (after redirects), and
  * for HLS playlists, the body starts with #EXTM3U, and if it is a master
    playlist, its first variant playlist also answers 2xx.
Icecast/Shoutcast servers that answer "ICY 200 OK" count as working.

Note: GitHub's runners are outside the UK, so UK-only streams (most BBC TV,
some radio) will show as failing there even when they work in the UK.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# Where the check ran, shown at the top of the report. The daily run on a UK
# home server sets this; GitHub runs leave the default.
CHECK_LOCATION = os.environ.get(
    "CHECK_LOCATION",
    "a GitHub-hosted runner (outside the UK, so UK-only streams may show as failing)",
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
TIMEOUT = 15
MAX_BYTES = 64 * 1024


def parse_m3u(path: str) -> list[dict]:
    """Return [{number, name, url, playlist}] for each entry in an M3U file."""
    entries = []
    current = None
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if line.startswith("#EXTINF"):
                chno = re.search(r'tvg-chno="([^"]*)"', line)
                name = line.rsplit(",", 1)[-1].strip() if "," in line else ""
                current = {"number": chno.group(1) if chno else "", "name": name}
            elif line and not line.startswith("#") and current is not None:
                current["url"] = line
                current["playlist"] = os.path.relpath(path, ROOT)
                entries.append(current)
                current = None
    return entries


def fetch(url: str) -> tuple[int | None, str, bytes]:
    """GET up to MAX_BYTES of url. Returns (status, content_type, body)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read(MAX_BYTES)
    except urllib.error.HTTPError as exc:
        return exc.code, "", b""
    except http.client.BadStatusLine as exc:
        # Icecast/Shoutcast answer "ICY 200 OK" instead of an HTTP status line.
        if "ICY 200" in str(exc):
            return 200, "audio/icy", b"ICY"
        raise


def check(url: str) -> dict:
    result = {"ok": False, "code": None, "error": None}
    try:
        code, ctype, body = fetch(url)
        result["code"] = code
        if code is None or not 200 <= code < 300:
            result["error"] = f"HTTP {code}"
            return result
        text = body[:4096].decode("utf-8", "replace").lstrip("﻿").lstrip()
        is_hls = ".m3u8" in url.lower() or "mpegurl" in ctype.lower() or text.startswith("#EXTM3U")
        if is_hls:
            if not text.startswith("#EXTM3U"):
                result["error"] = "not an HLS playlist"
                return result
            variant = next(
                (l.strip() for l in body.decode("utf-8", "replace").splitlines()
                 if l.strip() and not l.startswith("#")),
                None,
            )
            if "#EXT-X-STREAM-INF" in text and variant:
                vcode, _, vbody = fetch(urllib.parse.urljoin(url, variant))
                if vcode is None or not 200 <= vcode < 300:
                    result["error"] = f"variant HTTP {vcode}"
                    return result
                if not vbody.lstrip().startswith(b"#EXTM3U"):
                    result["error"] = "variant is not an HLS playlist"
                    return result
        elif not body:
            result["error"] = "empty response"
            return result
        result["ok"] = True
    except Exception as exc:  # network errors, timeouts, TLS, bad status lines
        result["error"] = f"{type(exc).__name__}: {exc}"[:200]
    return result


def collect(paths: list[str]) -> list[dict]:
    entries = []
    for p in paths:
        entries.extend(parse_m3u(p))
    return entries


def collect_yaml() -> list[dict]:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.dont_write_bytecode = True
    import build  # noqa: E402  (tools/build.py)

    entries = []
    for c in sorted(build.load_channels(), key=build.sort_key):
        for i, url in enumerate(build.candidate_streams(c)):
            entries.append({
                "number": c["number"],
                "name": c["name"],
                "url": url,
                "playlist": "primary" if i == 0 else f"fallback {i}",
            })
    return entries


def write_report(entries: list[dict], results: dict, out_dir: str, checked_at: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "streams.json"), "w", encoding="utf-8") as fh:
        json.dump({"checked_at": checked_at, "streams": results}, fh, indent=2, sort_keys=True)
        fh.write("\n")

    seen = set()
    rows = []
    for e in entries:
        key = (e["number"], e["name"], e["url"])
        if key in seen:
            continue
        seen.add(key)
        r = results[e["url"]]
        rows.append((e, r))
    ok = sum(1 for _, r in rows if r["ok"])
    lines = [
        "# Stream status",
        "",
        f"Checked {checked_at} from {CHECK_LOCATION}.",
        "",
        f"**{ok} of {len(rows)} streams working.**",
        "",
        "| No. | Channel | Status | Detail | Source |",
        "|-|-|-|-|-|",
    ]
    for e, r in sorted(rows, key=lambda x: not x[1]["ok"]):
        status = "ok" if r["ok"] else "broken"
        detail = (r["error"] or "").replace("|", "\\|")
        lines.append(f"| {e['number']} | {e['name']} | {status} | {detail} | {e['playlist']} |")
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("playlists", nargs="*")
    ap.add_argument("--out", default=os.path.join(ROOT, "status"))
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args(argv)

    entries = collect(args.playlists) if args.playlists else collect_yaml()
    urls = sorted({e["url"] for e in entries})
    print(f"Checking {len(urls)} unique URLs...", file=sys.stderr)

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(zip(urls, pool.map(check, urls)))

    checked_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    write_report(entries, results, args.out, checked_at)
    ok = sum(1 for r in results.values() if r["ok"])
    print(f"{ok}/{len(urls)} URLs working. Report written to {args.out}/report.md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
