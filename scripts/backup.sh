#!/bin/sh
set -u
marker=/backups/.last-success
while true; do
    now=$(date +%s)
    last=0
    if [ -f "$marker" ]; then
        read -r last < "$marker" || last=0
    fi
    if [ $((now - last)) -ge 604800 ]; then
        stamp=$(date -u +%Y%m%dT%H%M%SZ)
        target="/backups/shop-${stamp}.dump"
        if pg_dump --format=custom --file="${target}.tmp"; then
            mv "${target}.tmp" "$target"
            printf '%s\n' "$now" > "$marker"
            echo "Backup completed: $target"
        else
            rm -f "${target}.tmp"
            echo "Backup failed; retrying in one hour" >&2
        fi
    fi
    sleep 3600
done
