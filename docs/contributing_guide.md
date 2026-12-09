# Contributing

Thanks for helping out. Things that are most useful right now:

- Working stream links for channels that have gone dead
- New free-to-air UK channels
- Channel logos (white only, PNG, transparent background) for `tvg-ico/`
- Guide data for radio stations, which goes to [dp247/Freeview-EPG](https://github.com/dp247/Freeview-EPG) rather than here

If you're not sure how to do a PR, just open an issue with the link and I'll add it.

## Where channels go

Use the Freeview number if the channel is on Freeview. If not:

**Radio**
- On Freeview: use its Freeview number
- Not on Freeview: 740-798

**TV**
- Not on Freeview: 800-849

**Alternative streams**
If the channel is already in the list and you've got a different link for it, put it in 850-899. Always, even if it's a better link. It can get swapped in later once it's been checked.

**Local / regional channels**
If the channel's Freeview number is only used in its own region (TV Warehouse, TG4 etc.) just use that. Otherwise:

- Wales: 900-909
- Scotland: 910-919
- Northern Ireland: 920-929
- Everywhere else: 930-949 or 970-999

## How to add or fix a channel

1. Edit `channels.yaml` (what each field means is at the top of the file). To fix a broken channel, add the new link to its `streams` list. Only keep the old one underneath as a backup if it might come back.
2. Set `id` to the matching channel id from the [Freeview EPG](https://github.com/dp247/Freeview-EPG), otherwise the guide won't show for it.
3. Run `python3 tools/build.py` and commit `channels.yaml` along with the rebuilt files. The Validate check fails if they don't match.

## Rules

- Free-to-air only. No paid channels (Sky Max etc.), that's the quickest way to get the repo taken down.
- Use the best quality stream you can find, and put the resolution in the issue/PR if you know it (e.g. 1080p25).
- No proxies or restreams of links that are already in the list.
- No unofficial restreams (bare IP addresses, or someone else's server re-broadcasting a channel). Only streams put out by the broadcaster or an official free platform like BBC, Samsung TV Plus or Pluto TV.
- Test the link in VLC from a UK connection before submitting.
- Adult channels have to be clearly labelled and kept in their own section, the same way Freeview does it.

## Logos

Logos go in `tvg-ico/` as white PNGs so they look right on dark app backgrounds. Point `tvg-logo` at:

```
https://jmb988.github.io/UKFreeviewIPTV/tvg-ico/<file>.png
```
