#!/bin/sh
# Runs inside the checker container on a UK server. Every day at CHECK_HOUR
# (UK time) it pulls the repo, checks every stream, rebuilds the playlists
# and pushes the results.
set -eu

REPO_URL="${REPO_URL:-git@github.com:jmb988/UKFreeviewIPTV.git}"
WORKDIR=/data/repo
CHECK_HOUR="${CHECK_HOUR:-05}"
export CHECK_LOCATION="${CHECK_LOCATION:-a home server in the UK}"
export GIT_SSH_COMMAND="ssh -i /data/deploy_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/data/known_hosts"

apk add --no-cache git openssh-client tzdata >/dev/null
pip install --quiet --root-user-action=ignore pyyaml

run_check() {
    if [ ! -d "$WORKDIR/.git" ]; then
        git clone --quiet "$REPO_URL" "$WORKDIR"
    fi
    cd "$WORKDIR"
    git config user.name "John"
    git config user.email "244146174+jmb988@users.noreply.github.com"
    git fetch --quiet origin main
    git reset --quiet --hard origin/main

    python3 tools/check_streams.py --workers 8
    python3 tools/build.py --status status/streams.json

    git add status/ config.m3u specialised-lists/ docs/channels.md
    if git diff --cached --quiet; then
        echo "Nothing changed."
    else
        git commit --quiet -m "Update stream status and playlists"
        git push --quiet origin HEAD:main
    fi
}

if [ "${1:-}" = "once" ]; then
    run_check
    exit 0
fi

while true; do
    now=$(date +%s)
    next=$(date -d "$(date +%Y-%m-%d) ${CHECK_HOUR}:00" +%s 2>/dev/null || date -D "%Y-%m-%d %H:%M" -d "$(date +%Y-%m-%d) ${CHECK_HOUR}:00" +%s)
    [ "$next" -le "$now" ] && next=$((next + 86400))
    echo "Next check at $(date -d "@$next" 2>/dev/null || date -r "$next")"
    sleep $((next - now))
    run_check || echo "Check failed, will try again tomorrow."
done
