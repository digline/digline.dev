#!/usr/bin/env -S uv run python
"""Every advisory digline's SECURITY.md names, named on /product/security/ too.

The page is written here, in pages/product/security.md, and its list of
advisories is a copy kept by hand. SECURITY.md is in digline/digline, and it is
where an advisory is written down when it is published. Between 2026-09-24 and
2026-12-21 eleven were published and the page named none of them, because
nothing compared the two.

This reads both and fails when SECURITY.md names an advisory of digline's that
the page does not. It says which, and what to do.

**Which advisories are digline's.** SECURITY.md also names advisories against
packages digline depends on, and links those to osv.dev. An id whose every link
leads somewhere other than digline's own advisories is somebody else's, and is
left alone. An id with no link at all is taken as digline's: a page asked to
name one advisory too many is a red somebody reads, and one left out is not.

**What it does not say.** It holds the page to SECURITY.md, not to the
advisories published on GitHub: one that SECURITY.md misses is missed here too.
digline/digline compares SECURITY.md with what is published, every week. The
severities and the versions beside each id are not read either.

    usage: tools/check-advisories.py <digline checkout> [pages/product/security.md]
           tools/check-advisories.py --selftest

--selftest needs no checkout and no network.
"""

from __future__ import annotations

import os
import re
import sys

ID = r"GHSA(?:-[23456789cfghjmpqrvwx]{4}){3}"
GHSA = re.compile(ID)
OURS = "https://github.com/digline/digline/security/advisories/"
# A Markdown link to an advisory: the address it leads to, up to the id.
LINK = re.compile(r"\]\(\s*(?P<to>[^)\s]*?)(?P<id>" + ID + r")\s*\)")
# What a reader of the page does not see.
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def of_digline(security: str) -> list[str]:
    """The ids SECURITY.md names that are digline's own, in the order it names them."""
    links: dict[str, set[str]] = {}
    for match in LINK.finditer(security):
        links.setdefault(match.group("id"), set()).add(match.group("to"))
    found = dict.fromkeys(GHSA.findall(security))
    return [i for i in found if i not in links or OURS in links[i]]


def problems(security: str, page: str) -> tuple[list[str], int]:
    """(problems, advisories of digline's read out of SECURITY.md)"""
    ours = of_digline(security)
    if not ours:
        # Nothing read is not nothing missing: a moved file or a changed form
        # would otherwise pass for good.
        return ["digline's SECURITY.md names no advisory of digline's, so there was nothing to hold the "
                "page to. It named sixteen on 2026-12-28: read the file, and this check's pattern"], 0
    named = set(GHSA.findall(COMMENT.sub("", page)))
    return [f"{i} is in digline's SECURITY.md and not on the page. Add it to the list in "
            f"pages/product/security.md, with its severity and versions as {OURS}{i} gives them"
            for i in ours if i not in named], len(ours)


def selftest() -> int:
    one, two, theirs = "GHSA-g25g-q7j3-jcgp", "GHSA-cf5q-xj23-cr2q", "GHSA-8mgp-746c-j5xp"

    def ours(i: str) -> str:
        return f"[{i}]({OURS}{i})"

    dependency = f"nltk, [{theirs}](https://osv.dev/{theirs})"
    cases: list[tuple[str, str, str, list[str]]] = [
        ("both named", f"{ours(one)} and {ours(two)}", f"{ours(two)}, {ours(one)}", []),
        ("a dependency's advisory, not on the page", f"{ours(one)}; {dependency}", ours(one), []),
        ("the page names one more", ours(one), f"{ours(one)} {ours(two)}", []),
        ("one missing", f"{ours(one)} and {ours(two)}", ours(one), [two]),
        ("two missing, in SECURITY.md's order", f"{ours(two)} {ours(one)}", "none", [two, one]),
        ("one named with no link", f"{ours(one)} and {two}", ours(one), [two]),
        ("one linked here and at osv.dev", f"{ours(one)} [{one}](https://osv.dev/{one})", "none", [one]),
        ("one the page only holds in a comment", ours(one), f"<!-- {ours(one)}\n -->", [one]),
        ("a SECURITY.md with none of digline's", dependency, ours(one), ["names no advisory"]),
    ]
    failures: list[str] = []
    for label, security, page, wanted in cases:
        found, _ = problems(security, page)
        if len(found) != len(wanted) or any(w not in f for w, f in zip(wanted, found)):
            failures.append(f"{label}: wanted {wanted}, found {found}")
        else:
            print(f"advisories selftest: {'refused' if wanted else 'passes'}, as it must — {label}")
    for failure in failures:
        print(f"advisories selftest: {failure}", file=sys.stderr)
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) not in (1, 2):
        print("usage: tools/check-advisories.py <digline checkout> [pages/product/security.md]\n"
              "       tools/check-advisories.py --selftest", file=sys.stderr)
        return 2
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    source = os.path.join(argv[0], "SECURITY.md")
    page = argv[1] if len(argv) == 2 else os.path.join(here, "pages", "product", "security.md")
    texts: list[str] = []
    for path in (source, page):
        try:
            with open(path, encoding="utf-8") as fh:
                texts.append(fh.read())
        except OSError as exc:
            print(f"advisories: cannot read {path}: {exc.strerror}", file=sys.stderr)
            return 1
    found, read = problems(*texts)
    for problem in found:
        print(f"advisories: {problem}", file=sys.stderr)
    if found:
        return 1
    print(f"advisories: every advisory of digline's in SECURITY.md is on the page ({read} read)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
