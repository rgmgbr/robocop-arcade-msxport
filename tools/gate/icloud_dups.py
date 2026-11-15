#!/usr/bin/env python3
"""iCloud Drive's conflict copies in lab folders: list them, or delete the stale ones.

The repository lives in iCloud Drive. When a run rewrites thousands of files (the gate's OUT and TRACE
folders), iCloud sometimes keeps an older version beside the new one as "<name> 2<.ext>" (or " 3", ...).
The tools only read the plain names, but globs pick the copies up: report.py's texts gate stopped on
"e_ch_rdy1 2" (round 2's b2 step, 2026-11-15), and 2,962 such copies were left in its lab folder.

A copy is stale when its original exists and is at least as new (its mtime): those are the ones deleted
with --delete. A copy newer than its original, or one without an original, is only listed: check it by
hand. Only names and metadata are read, never the files' contents, so files iCloud has evicted from the
disk are not downloaded.

    python3 tools/gate/icloud_dups.py FOLDER [FOLDER ...] [--delete]

report.py runs the same check on its run and trace folders before it judges them.
"""
import os
import re
import sys

COPY = re.compile(r"^(?P<stem>.*) (?P<n>[2-9])(?P<ext>\.[^./ ]*)?$")


def scan(folder):
    stale, newer, orphan = [], [], []
    for dp, _dns, fns in os.walk(folder):
        for name in fns:
            m = COPY.match(name)
            if not m:
                continue
            copy = os.path.join(dp, name)
            orig = os.path.join(dp, m.group("stem") + (m.group("ext") or ""))
            if not os.path.isfile(orig):
                orphan.append(copy)
            elif os.lstat(orig).st_mtime >= os.lstat(copy).st_mtime:
                stale.append(copy)
            else:
                newer.append(copy)
    return stale, newer, orphan


def main(argv):
    delete = "--delete" in argv
    folders = [a for a in argv if a != "--delete"]
    if not folders:
        print(__doc__.strip().splitlines()[-1].strip())
        return 2
    total = 0
    for folder in folders:
        if not os.path.isdir(folder):
            print(f"{folder}: not a folder")
            return 2
        stale, newer, orphan = scan(folder)
        total += len(newer) + len(orphan)
        print(f"{folder}: {len(stale)} stale copies{' deleted' if delete else ''}, "
              f"{len(newer)} newer than their original, {len(orphan)} without an original")
        for path in newer[:20]:
            print(f"  newer: {path}")
        for path in orphan[:20]:
            print(f"  no original: {path}")
        if delete:
            for path in stale:
                os.remove(path)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
