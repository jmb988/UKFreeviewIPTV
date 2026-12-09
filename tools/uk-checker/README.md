# Daily check from a UK server

Most UK streams refuse connections from outside the UK, so checking from GitHub's servers marks them as broken when they're fine. This runs the same check from a box in the UK (I use my Unraid server) and pushes the results to the repo every morning.

## Setup

1. Make a folder for it, e.g. `/mnt/user/appdata/ukfreeview-checker`, and copy `run.sh` into it.
2. Make a deploy key in that folder and add the `.pub` half to the repo under Settings → Deploy keys, with write access ticked:

   ```
   ssh-keygen -t ed25519 -N '' -f /mnt/user/appdata/ukfreeview-checker/deploy_key
   ```

3. Start the container:

   ```
   docker run -d --name ukfreeview-checker --restart unless-stopped \
     --dns 9.9.9.9 --dns 1.1.1.1 \
     -e TZ=Europe/London -e CHECK_HOUR=05 \
     -v /mnt/user/appdata/ukfreeview-checker:/data \
     python:3.12-alpine sh /data/run.sh
   ```

To run a check straight away: `docker exec ukfreeview-checker sh /data/run.sh once`

The `--dns` lines matter. With the router as DNS, lots of lookups failed under load and channels showed as broken when they weren't.
