#!/usr/bin/env python3
"""Draw the bricks again and say whether the committed SVGs are what the scenes draw.

The SVGs in docs/assets/bricks/ are committed, so the MkDocs build never needs
Node. That makes them a copy, and a copy goes stale the day someone changes a
scene in tools/bricks/scene/ — or bricks.js, or build.mjs — and forgets to run
the build. This runs it into a scratch folder and compares, file by file.

Three questions, and a non-zero exit on the first no:

  * does every scene's SVG exist in docs/assets/bricks/, byte for byte what
    `node tools/bricks/build.mjs` writes today?
  * is there an SVG in docs/assets/bricks/ that no scene writes any more?
  * did the build itself run? (No Node, or a scene that throws, is a failure,
    not a pass.)

The fix is always the same: `make bricks`, then commit docs/assets/bricks/.

    usage: tools/check-bricks.py [repo-dir]
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile


def main(repo: str) -> int:
    build = os.path.join(repo, "tools", "bricks", "build.mjs")
    committed = os.path.join(repo, "docs", "assets", "bricks")
    with tempfile.TemporaryDirectory() as fresh:
        run = subprocess.run(["node", build, fresh], capture_output=True, text=True)
        if run.returncode != 0:
            print(f"check-bricks: node {os.path.relpath(build, repo)} failed:\n{run.stderr}", file=sys.stderr)
            return 1
        drawn = sorted(n for n in os.listdir(fresh) if n.endswith(".svg"))
        if not drawn:
            print("check-bricks: the build wrote no SVG, and there are scenes to draw", file=sys.stderr)
            return 1
        have = sorted(n for n in os.listdir(committed) if n.endswith(".svg")) if os.path.isdir(committed) else []
        problems = []
        for name in drawn:
            path = os.path.join(committed, name)
            if not os.path.isfile(path):
                problems.append(f"docs/assets/bricks/{name} is missing: its scene draws it")
                continue
            with open(path, "rb") as a, open(os.path.join(fresh, name), "rb") as b:
                if a.read() != b.read():
                    problems.append(f"docs/assets/bricks/{name} is not what its scene draws today")
        for name in sorted(set(have) - set(drawn)):
            problems.append(f"docs/assets/bricks/{name} is written by no scene in tools/bricks/scene/")
    if problems:
        print("check-bricks: the committed bricks are stale — run `make bricks` and commit "
              "docs/assets/bricks/:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    print(f"check-bricks: {len(drawn)} SVG(s), each what its scene draws: {', '.join(drawn)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
