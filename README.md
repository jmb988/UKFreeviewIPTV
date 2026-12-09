![UKFreeviewIPTV](.github/assets/banner.svg)

# UKFreeviewIPTV

An M3U playlist of free-to-air UK TV and radio channels, numbered the same way as Freeview (BBC One on 1, ITV1 on 3, Radio 4 on 704 and so on). Stick the link in your IPTV app and you've got a normal looking channel list with a TV guide.

I'm keeping this going since the original project was archived (see credits at the bottom). Links break all the time so if something stops working, open an issue.

## How to use it

Add this as an M3U playlist in your IPTV app:

```
https://jmb988.github.io/UKFreeviewIPTV/config.m3u
```

Most apps will grab the guide on their own. If yours doesn't, add this as the EPG / XMLTV source (it's dp247's 48 hour guide):

```
https://raw.githubusercontent.com/dp247/Freeview-EPG/master/epg.xml
```

There are also a couple of smaller lists if you only want some of it:

- Radio only: `https://jmb988.github.io/UKFreeviewIPTV/specialised-lists/radio.m3u`
- Kids channels only: `https://jmb988.github.io/UKFreeviewIPTV/specialised-lists/children.m3u`

Most of these streams only work from inside the UK, and a lot of them don't like VPNs either. Not much I can do about that.

## What's in it

Around 140 TV channels (BBC, ITV, Channel 4, Channel 5 and plenty of the smaller ones), all the BBC radio stations including the local ones, and some commercial radio. Logos are in `tvg-ico/`. The full list is in [docs/channels.md](docs/channels.md), and [status/report.md](status/report.md) shows which streams were working at the last daily check.

Should work in pretty much anything that takes an M3U, e.g. TiviMate, IPTVnator, Kodi (PVR IPTV Simple Client), Jellyfin or VLC. Some apps have trouble with the .mpd (DASH) streams. If a channel doesn't play, try it in VLC first before reporting it.

## Channel numbers

Freeview numbers are used where the channel is on Freeview. Otherwise:

- 740-798: radio stations not on Freeview
- 800-849: TV channels not on Freeview
- 850-899: backup / alternative streams for a channel that's already in the list
- 900-909 Wales, 910-919 Scotland, 920-929 Northern Ireland
- 930-949 and 970-999: other regional/local stuff

More detail in the [contributing guide](docs/contributing_guide.md).

## Keeping the list up to date

`channels.yaml` is where the channels live. The `.m3u` playlists and `docs/channels.md` are built from it, so don't edit those by hand.

```
pip install pyyaml
python3 tools/build.py            # rebuild the playlists
python3 tools/check_streams.py    # test every stream and write status/report.md
```

Each channel can have a few `streams`, best one first. They all get checked every morning and rebuilds the playlists, so if a channel's main link dies it switches to a backup that still works. BBC radio uses `bbc_radio: <service id>`, which goes through a resolver that keeps up with wherever the BBC moves its streams.

The check runs from a server in the UK, because most UK streams (all the BBC ones, for a start) block anything outside the UK. The setup for that is in `tools/uk-checker/`. There's also a manual Check streams action on GitHub, but expect most UK channels to fail on that one.

## Broken channels, requests, etc.

Open an issue, there are forms for broken streams, new channel suggestions and alternative streams. Guide/EPG problems should go to [dp247/Freeview-EPG](https://github.com/dp247/Freeview-EPG/issues) instead since that's where the guide comes from.

PRs are welcome too, just have a read of the [contributing guide](docs/contributing_guide.md) first.

## Copyright / takedowns

Nothing is hosted here apart from the little info videos in `staticch/`. It's just a list of links to streams that are already freely available, and only free-to-air channels go in. If you own the rights to something and want it removed, use the takedown issue form and it'll be taken out. Please do that rather than going to GitHub and getting the whole repo pulled.

This isn't affiliated with Freeview, Freely or any of the broadcasters. Channel names and logos belong to their owners.

## Kids

There's no parental control in the playlist. If kids are using it, set up the lock in your app or just give them the kids list.

## Credits

This started as a fork of [tvsetup](https://github.com/ExperiencersInternational/tvsetup) by [ExperiencersInternational](https://github.com/ExperiencersInternational), who built the original playlist, the numbering scheme, the logos and the issue forms (2022 to 2025) before archiving it in October 2025. Most of the groundwork here is theirs, so big thanks to them.

Also thanks to [dp247](https://github.com/dp247) for the [Freeview EPG](https://github.com/dp247/Freeview-EPG) and for finding a lot of the stream links in the first place, and to everyone who reported broken streams on the old repo.
