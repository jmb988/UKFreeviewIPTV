#!/usr/bin/env python3
"""Generate the playlists and channel list from channels.yaml.

Usage:
    python3 tools/build.py                 # write all outputs
    python3 tools/build.py --check         # exit 1 if outputs are out of date
    python3 tools/build.py --status status/streams.json
                                           # prefer streams the last check found working

Outputs:
    config.m3u                      every channel
    specialised-lists/radio.m3u     group "Radio"
    specialised-lists/children.m3u  group "Children"
    docs/channels.md                human-readable channel list

Requires PyYAML (pip install pyyaml).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "channels.yaml")

PAGES_BASE = "https://jmb988.github.io/UKFreeviewIPTV/"
EPG_URLS = [
    "https://raw.githubusercontent.com/dp247/Freeview-EPG/master/epg.xml",
    PAGES_BASE + "epg.xml",
]
HEADER = '#EXTM3U x-tvg-url="{}"'.format(",".join(EPG_URLS))

# BBC radio resolvers: each redirects to the BBC's current stream for a service
# id, so a BBC CDN change doesn't require editing the list.
BBC_RADIO_RESOLVERS = [
    "https://lsn.lv/bbcradio.m3u8?station={id}&bitrate=320000",
]

GROUPS = {"General", "News", "Shopping", "Children", "Music", "Radio", "Data"}
OUTPUTS = {
    "config.m3u": lambda c: True,
    "specialised-lists/radio.m3u": lambda c: c["group"] == "Radio",
    "specialised-lists/children.m3u": lambda c: c["group"] == "Children",
}


def load_channels(path: str = DATA) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        channels = yaml.safe_load(fh)["channels"]
    errors = []
    seen = set()
    for i, c in enumerate(channels):
        where = f"channel #{i + 1} ({c.get('name', '?')})"
        for field in ("number", "name", "id", "group"):
            if not c.get(field):
                errors.append(f"{where}: missing '{field}'")
        if c.get("group") and c["group"] not in GROUPS:
            errors.append(f"{where}: unknown group '{c['group']}' (use one of {sorted(GROUPS)})")
        if not c.get("streams") and not c.get("bbc_radio"):
            errors.append(f"{where}: needs 'streams' or 'bbc_radio'")
        key = (str(c.get("number")), c.get("name"))
        if key in seen:
            errors.append(f"{where}: duplicate number and name {key}")
        seen.add(key)
        c["number"] = str(c.get("number"))
    if errors:
        raise SystemExit("channels.yaml is invalid:\n  " + "\n  ".join(errors))
    return channels


def candidate_streams(c: dict) -> list[str]:
    """All stream URLs for a channel, best first."""
    urls = list(c.get("streams") or [])
    if c.get("bbc_radio"):
        urls += [r.format(id=urllib.parse.quote(c["bbc_radio"])) for r in BBC_RADIO_RESOLVERS]
    return urls


def pick_stream(c: dict, status: dict | None) -> str:
    """First candidate the last check found working; otherwise the first candidate.

    Falling back to the first candidate when nothing works keeps UK-only streams
    (which fail from GitHub's non-UK runners) in the list.
    """
    urls = candidate_streams(c)
    if status:
        for url in urls:
            if status.get(url, {}).get("ok"):
                return url
    return urls[0]


def sort_key(c: dict):
    main, _, sub = c["number"].partition("-")
    try:
        return (int(main), int(sub or 0), c["name"])
    except ValueError:
        return (10**6, 0, c["name"])


def logo_url(logo: str | None) -> str | None:
    if not logo:
        return None
    return logo if "://" in logo else PAGES_BASE + logo


def render_m3u(channels: list[dict], status: dict | None) -> str:
    lines = [HEADER, ""]
    for c in channels:
        attrs = [f'tvg-chno="{c["number"]}"', f'tvg-id="{c["id"]}"', f'tvg-name="{c["name"]}"']
        logo = logo_url(c.get("logo"))
        if logo:
            attrs.append(f'tvg-logo="{logo}"')
        attrs.append(f'group-title="{c["group"]}"')
        lines.append(f'#EXTINF:-1 {" ".join(attrs)},{c["name"]}')
        lines.append(pick_stream(c, status))
    return "\n".join(lines) + "\n"


def render_docs(channels: list[dict]) -> str:
    lines = [
        "# Channel list",
        "",
        "Generated from `channels.yaml` by `tools/build.py`. Do not edit by hand.",
        "See [status/report.md](../status/report.md) for which streams currently work.",
        "",
        "| No. | Channel | Group | Notes |",
        "|-|-|-|-|",
    ]
    for c in channels:
        notes = (c.get("notes") or "").replace("|", "\\|")
        lines.append(f'| {c["number"]} | {c["name"]} | {c["group"]} | {notes} |')
    return "\n".join(lines) + "\n"


def render_all(status: dict | None) -> dict[str, str]:
    channels = sorted(load_channels(), key=sort_key)
    out = {path: render_m3u([c for c in channels if keep(c)], status) for path, keep in OUTPUTS.items()}
    out["docs/channels.md"] = render_docs(channels)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if generated files are out of date")
    ap.add_argument("--status", help="status/streams.json from tools/check_streams.py")
    args = ap.parse_args(argv)

    status = None
    if args.status and os.path.exists(args.status):
        with open(args.status, encoding="utf-8") as fh:
            status = json.load(fh)["streams"]
    elif args.status:
        print(f"{args.status} not found; using first stream for each channel.", file=sys.stderr)

    if args.check:
        # The committed playlists may use fallbacks picked by the daily check, so
        # compare against a build that uses the committed status report.
        default_status = os.path.join(ROOT, "status", "streams.json")
        if status is None and os.path.exists(default_status):
            with open(default_status, encoding="utf-8") as fh:
                status = json.load(fh)["streams"]

    outputs = render_all(status)
    stale = []
    for rel, text in outputs.items():
        path = os.path.join(ROOT, rel)
        current = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if current == text:
            continue
        if args.check:
            stale.append(rel)
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"wrote {rel}", file=sys.stderr)
    if stale:
        print("Out of date (run python3 tools/build.py): " + ", ".join(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
