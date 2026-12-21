"""Count start-rate fields in historical league snapshots without exposing rosters."""

import collections
import re
import subprocess
import sys

START = re.compile(
    rb'"(?:percent_?start(?:ed|ing)?|start(?:ed|ing)?_?(?:pct|percent)|pct_?start(?:ed|ing)?)"\s*:\s*\d',
    re.I,
)


def main(ref):
    raw = subprocess.check_output(
        [
            "git",
            "log",
            ref,
            "--format=",
            "--raw",
            "--no-abbrev",
            "--no-renames",
            "--diff-filter=AM",
            "--",
            "data/leagues/*/week_*.json",
        ],
        text=True,
    )
    versions = collections.defaultdict(set)
    for line in raw.splitlines():
        if line:
            _, _, _, blob, _, path = line.split()
            versions[path.split("/")[2]].add(blob)
    with subprocess.Popen(
        ["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        for platform, blobs in sorted(versions.items()):
            starts = owned = 0
            for blob in blobs:
                proc.stdin.write((blob + "\n").encode())
                proc.stdin.flush()
                size = int(proc.stdout.readline().split()[2])
                data = proc.stdout.read(size + 1)
                starts += bool(START.search(data))
                owned += bool(re.search(rb'"percent_owned"\s*:\s*\d', data))
            print(platform, "versions", len(blobs), "with ownership", owned, "with starts", starts)
        proc.stdin.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "HEAD")
