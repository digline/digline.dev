"""What search engines are given, for every page of the site.

Three things, in one place because they answer the same question — what is this
page, and when did it last change:

  * ``seo_title``   the whole of ``<title>``, built as "<topic> — digline"
  * ``description`` the ``<meta name="description">`` and the OG/Twitter one
  * ``page.update_date``  the ``<lastmod>`` mkdocs writes into sitemap.xml

The templates that consume them are ``overrides/partials/seo.html`` (Open Graph
and Twitter, included from both sides of the site) and the two title blocks in
``overrides/main.html`` and ``overrides/_shell.html``.

Where the copy comes from, first match wins:

  1. the page's own front matter — ``seo_title:`` and ``description:``. This is
     the normal place for the pages written in this repository.
  2. the ``PRODUCT`` table below, for the pages under ``product/``. Those files
     are copied out of digline/digline by tools/sync-docs.sh before every build
     and are never edited here, so their copy has to live somewhere that
     survives the copy. This is that somewhere.
  3. the first paragraph of the page, trimmed to a sentence boundary. Nothing
     is invented: a page digline/digline adds tomorrow still reaches the site
     with a description of its own, and it is the page's own opening line.

── the gate ─────────────────────────────────────────────────────────────────
Every page in the nav needs one of the first two, and the build fails naming
the ones that do not have it. The mirror of the one in ``llms.py``, and for the
same reason: (3) is a *net*, not a decision. A first paragraph is written to
open a page, not to be read on a search result by somebody deciding whether to
click, and the two differ most on exactly the pages that matter — the four
whose lead sentence is a console block or a definition. Without a gate the net
holds silently, and a page reaches Google described by its own throat-clearing.

So (3) now catches only what the gate cannot see: a page outside the nav, which
``--strict`` already refuses on the other side. It stays because a build that
raises here should still be a build that would have rendered.

Everything is HTML-escaped once, here, because mkdocs renders templates with
autoescape off and Material's base.html prints ``page.meta.description`` raw.
The templates in overrides/ print these values raw for the same reason.

── the card's image ─────────────────────────────────────────────────────────
Its width and height are measured from the file, never declared: the page a
reader is shown is drawn on a machine that will not fetch the image to check
them. That holds for a page's own ``image:`` and, since the size stopped being
a tuple in this file, for the one every other page falls back to. After the
build each card is read back against the bytes it names, so the two cannot
drift however the numbers were arrived at.

    usage: tools/hooks/seo.py --selftest

--selftest covers that much of this file and no more: a PNG and a JPEG
measured, a default that is missing or unreadable refused, and a built card
whose size is not the image's refused.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import struct
import subprocess
import sys
import tempfile

from mkdocs.exceptions import PluginError

# The brand as it is written everywhere else: the wordmark, `pip install
# digline`, site_name, the repository. Lower case. One constant, so that a
# decision to capitalise it in titles is one edit and not thirty.
BRAND = "digline"

# The person behind it, for the JSON-LD below. The name that a query for
# "digline" has to be able to reach, and the one thing on the site that the
# Idaho utility company of the same name cannot also claim.
AUTHOR = "Alessandro Prandini"

REPO_URL = "https://github.com/digline/digline"
PYPI_URL = "https://pypi.org/project/digline/"
LICENSE_URL = "https://www.apache.org/licenses/LICENSE-2.0"

def _jsonld(description: str, config) -> str:
    """The one structured-data block on the site, on the home page only.

    It is data, not behaviour: nothing in it runs, nothing is fetched, and a
    reader with script blocked loses nothing — which is why it can be here at
    all. What it is for is the name: "digline" belongs to an unrelated company
    with a decade of links behind it, and the only way to be a second, distinct
    thing rather than a weaker copy of the first is to say plainly what this one
    is — a developer tool, at this URL, under this licence, by this person, with
    its source there and its package there.

    Everything below is stated somewhere else on the site already. No ratings,
    no offers, no counts: a field that cannot be checked against the rest of the
    site is a field that should not be here.
    """
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": BRAND,
        "url": (config["site_url"] or "").rstrip("/"),
        "applicationCategory": "DeveloperApplication",
        "description": description,
        "license": LICENSE_URL,
        "author": {"@type": "Person", "name": AUTHOR},
        "sameAs": [REPO_URL, PYPI_URL],
    }
    # `</` cannot appear inside a <script> block whatever it is quoting, and
    # `\/` is a JSON escape for `/`, so this is a change of spelling and not of
    # value. Nothing in `data` contains it today; the day someone writes an
    # angle bracket into a description is not the day to find out.
    return json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")


def _attr(value: str) -> str:
    """Escape for an HTML attribute, and only as far as that needs.

    `html.escape` also turns every apostrophe into `&#x27;`, which is correct
    and unreadable — these strings are half prose and they are read in view
    source. The values only ever land in double-quoted attributes and in
    `<title>`, so four characters is the whole of it.
    """
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )

# The social image. It already exists in the repository (docs/assets/) and is
# the wordmark over the navy, with the product's own sentence under it. Its
# size is not written here: it is measured, like every other card's, in
# on_config, and a build whose default image is gone or unreadable stops there.
OG_IMAGE = "assets/digline-wordmark.png"
OG_IMAGE_ALT = "digline — did my change make it worse?"

# A page may put its own image on the card instead. A post whose subject *is* a
# screenshot is better pasted as that screenshot than as the wordmark, and every
# post after this one will have one. Two keys in the front matter, and they come
# as a pair:
#
#     image:     assets/digline-noise-floor-post.png   ← the path under docs/
#     image_alt: The digline compare report: three checks worse…
#
# The size is read out of the file rather than declared beside it: a declared
# size is a second copy of a fact, and the copy is the one that goes stale when
# the image is re-exported. A missing file, a missing alt, or a format this
# cannot measure fails the build — the card is the one part of a page nobody
# proof-reads, because it is only ever drawn somewhere else.
#
# That was true of every image except the one every page falls back to, whose
# size was a tuple up here, three lines under the comment saying why it should
# not be. It is measured now, and after the build every card the site wrote is
# read back against the bytes of the file it names: a width and a height that
# are not the image's cannot be shipped, whether they were typed or computed.

# SOF0-SOF15, less the four markers in that range that are not frame headers
# (DHT, JPG, DAC, DNL).
_JPEG_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _image_size(path: str) -> tuple[int, int] | None:
    """(width, height) of a PNG or JPEG, or None if the bytes do not say.

    Header parsing rather than a dependency: the two formats a screenshot or a
    photograph arrives in both carry their size in the first few bytes, and the
    build already refuses to grow a package for something it can do itself.
    """
    try:
        with open(path, "rb") as fh:
            head = fh.read(24)
            if head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
                width, height = struct.unpack(">II", head[16:24])
                return int(width), int(height)
            if head[:2] == b"\xff\xd8":
                fh.seek(2)
                while True:
                    marker = fh.read(2)
                    if len(marker) < 2 or marker[0] != 0xFF:
                        return None
                    if marker[1] in _JPEG_SOF:
                        fh.read(3)  # segment length, then sample precision
                        height, width = struct.unpack(">HH", fh.read(4))
                        return int(width), int(height)
                    (length,) = struct.unpack(">H", fh.read(2))
                    fh.seek(length - 2, os.SEEK_CUR)
    except (OSError, struct.error):
        return None
    return None

# The pages copied in from digline/digline. Keyed by the path under docs/.
PRODUCT: dict[str, tuple[str, str]] = {
    "product/guide.md": (
        "Guide",
        "Working with digline in eight chapters, in the order the problems "
        "arrive: a baseline, the judge's noise, sampling, thresholds, and the "
        "comparison in CI.",
    ),
    "product/metrics.md": (
        "Metrics",
        "One card per assertion and per aggregate: when to reach for it, what "
        "it takes, what it produces, and what it will do to you if you are not "
        "looking.",
    ),
    "product/calibration.md": (
        "Calibrating a judge",
        "Four ways to ask whether an LLM judge can be believed: a person's yes "
        "or no, a band on the scale, the labels, and the judge against itself.",
    ),
    "product/selection.md": (
        "Testing a selection",
        "How to check a system that chooses items from a set it was given: "
        "declare the offered set per case in a suite.py, and two checks cover "
        "what was invented, what leaked and what went missing.",
    ),
    "product/retrieval-gate.md": (
        "A retrieval gate without a model",
        "How to gate the step that picks the sections a model will read: a "
        "target returns their ids, exact checks hold them, and no model is called.",
    ),
    "product/tools.md": (
        "Watching an MCP server",
        "How to tell whether an MCP server's tool descriptions changed under "
        "you: dump tools/list canonically, declare it as a digline artifact, "
        "and why a stale dump is worse than no check at all.",
    ),
    "product/agents.md": (
        "digline for agents",
        "How to hold an agent whose path changes between runs: checks on its "
        "steps that name what must hold, a judged rubric on what the customer "
        "reads, and the noise measured so a move can be read.",
    ),
    "product/steps.md": (
        "Checks on the path an agent took",
        "The refund went out: did the approval come first? Each check on an "
        "agent's path, asked of one case, with what it says when it fails.",
    ),
    "product/declarative.md": (
        "Suites as data",
        "How to write a suite in a suite.toml rather than a suite.py: what the "
        "format covers, where it stops and Python takes over, and why both "
        "forms build the same objects and share one baseline.",
    ),
    "product/api.md": (
        "Public API",
        "Reference for writing a digline suite: what digline.core and "
        "digline.run export, the Judge protocols, and the verdict an assertion "
        "returns.",
    ),
    "product/diff.md": (
        "digline diff",
        "Two runs, neither of them a baseline: the report that answers "
        "\u201cshould I switch?\u201d, names neither run the reference, and "
        "always exits 0.",
    ),
    "product/explain.md": (
        "digline explain",
        "The run read back at length: what ran, what moved, against which "
        "measured interval, and what differed underneath \u2014 a reading that "
        "states and never advises.",
    ),
    "product/log.md": (
        "digline log",
        "Which model answered, read down the stored runs: the spans of one "
        "sent model, the rolls between the answering ones, and every absence "
        "named for what it is. Never a gate.",
    ),
    "product/register.md": (
        "digline register",
        "Record what a person decided about a comparison \u2014 accepted, "
        "rejected or unsure \u2014 as one committed line, with the reason in "
        "the commit message and no agent able to write it.",
    ),
    "product/rejudge.md": (
        "digline rejudge",
        "Change the judge, the rubric or a threshold and see what the same "
        "answers score: no call to the target, and a run that says it was "
        "replayed and cannot be promoted.",
    ),
    "product/view.md": (
        "digline view",
        "The local browser UI over .digline/: four screens on your runs, the "
        "baseline and the comparison. Stdlib only, no JavaScript, no state of "
        "its own.",
    ),
    "product/migrate.md": (
        "digline migrate",
        "Bring the stored runs and the baseline of a suite up to the schema "
        "version this release reads, and what a scan does with a document it "
        "cannot read.",
    ),
    "product/delete.md": (
        "digline delete",
        "Remove a run and every replay chained from it from the store. A "
        "promoted run is refused, and a delete is not an erasure.",
    ),
    "product/record.md": (
        "digline record",
        "Keep the calls an application makes to a model as cases: a wrapper, a "
        "switch, an import a person names, a comparison by setup, and a local "
        "page. The command arrives with digline 1.1.",
    ),
    "product/proposing-a-suite.md": (
        "Letting an agent propose a suite",
        "A coding agent proposes a first digline suite by its method: it never "
        "marks an answer, always adds a counterexample, and you commit. The "
        "skill arrives with digline 1.1.",
    ),
    "product/suggest.md": (
        "digline suggest",
        "A first suite, proposed beside yours from the recordings, the reviewed "
        "answers and the runs: nothing marked, nothing read until you copy it. "
        "The command arrives with digline 1.1.",
    ),
    "product/record-java.md": (
        "digline for Java",
        "Record a Java application's calls to a model: a writer and a hook "
        "for the official SDKs, or the proxy. Arrives with digline 1.1.",
    ),
    "product/record-node.md": (
        "digline for Node",
        "Record a Node application's calls to a model through digline record "
        "proxy: three lines, nothing installed. Arrives with digline 1.1.",
    ),
    "product/recording-format.md": (
        "The recording document",
        "The contract of a recording: the JSON file one call is kept as, and "
        "what a writer in another language must put in it to be read.",
    ),
    "product/docker.md": (
        "The Docker image",
        "The official ghcr.io/digline/digline image: what it contains and what "
        "it deliberately does not, the tags it publishes, and how to derive it "
        "for a suite with dependencies of its own.",
    ),
    "product/mcp.md": (
        "digline over MCP",
        "The digline-mcp server: the eight tools that let an agent read a "
        "result and measure a new one, and why promoting a baseline is not one "
        "of them.",
    ),
    "product/pytest.md": (
        "digline in pytest",
        "The pytest-digline plugin: a digline comparison as one row per check "
        "in pytest's own report, gating on the baseline committed in your "
        "repository \u2014 and why a pytest run costs nothing by default.",
    ),
    "product/repository.md": (
        "Where digline lives in a repository",
        "digline.toml at a repository's top: the roots that hold a .digline/, "
        "the root a command uses, the files a root shares and the key they "
        "are recorded under, and the risk between instances.",
    ),
    "product/github-action.md": (
        "The GitHub Action",
        "digline-action, the gate on a pull request: its exit codes in three "
        "kinds, what an empty output means, the version they hold from, and "
        "the two limits of its comment.",
    ),
    "product/operator.md": (
        "The operator loop",
        "Who watches the measurement when nobody is looking: an agent that "
        "re-runs your suite on a schedule, absorbs the judge's noise, and "
        "wakes a human only for the drift that deserves a decision \u2014 in "
        "your perimeter, with your keys.",
    ),
    "product/security.md": (
        "Security",
        "How digline thinks about its own attack surface: the five surfaces, "
        "the boundaries it declares rather than assumes, the fixes it found "
        "and the four advisories it published \u2014 and the signs you can "
        "check for yourself.",
    ),
    "product/roadmap.md": (
        "Roadmap",
        "Where digline goes next: tracks and gates rather than dates, and the "
        "two things that will never be on it — a hosted service that takes "
        "your payloads, and usage data.",
    ),
    "product/changelog.md": (
        "Changelog",
        "What changed for you in each release of digline, three lines a "
        "version. The reasoning behind the changes lives in the decision "
        "records.",
    ),
    "product/adr/index.md": (
        "Decisions",
        "Why digline is shaped the way it is: one architecture decision record "
        "per decision, oldest first, each with its status and the date it was "
        "taken, and nothing deleted when a decision changes.",
    ),
    "product/adr/0001-verdict-not-score.md": (
        "ADR 0001: Verdict, not score",
        "Why an assertion produces a three-state verdict rather than a bare "
        "score, and why the comparison against the baseline lives in the core.",
    ),
    "product/adr/0002-three-worlds-and-where-the-data-lives.md": (
        "ADR 0002: Three worlds, and where the data lives",
        "Developer, consultancy and customer want different things from the "
        "same runs. Where each kind of data lives, so that no customer's "
        "payload leaves its own world.",
    ),
    "product/adr/0003-artifacts-travel-only-when-the-suite-says-so.md": (
        "ADR 0003: Artifacts travel only when the suite says so",
        "A run records the verdicts and the commit, but not the prompt that "
        "produced them. Why digline stores the files under test, and only the "
        "ones the suite names.",
    ),
    "product/adr/0004-every-plugin-is-a-target-and-a-judge.md": (
        "ADR 0004: Every plugin is a target and a judge",
        "digline.core declares the Judge protocols and implements none. Why "
        "every provider plugin ships both sides: the system under test and the "
        "judge that evaluates it.",
    ),
    "product/adr/0005-the-configuration-of-the-system-under-test.md": (
        "ADR 0005: The configuration of the system under test",
        "Why a run records which model answered, at what temperature and "
        "under what token cap, beside the suite's fingerprint rather than "
        "inside it, and which of those fields stay inside the perimeter.",
    ),
    "product/adr/0006-repeated-samples-and-the-noise-floor.md": (
        "ADR 0006: Repeated samples and the noise floor",
        "Why a case is asked more than once, and why a drop is a regression "
        "only when it clears the noise those samples measured — the answer to "
        "a tool that cries wolf on its own measurement error.",
    ),
    "product/adr/0007-the-declarative-suite-format.md": (
        "ADR 0007: The declarative suite format",
        "What a suite written as TOML can express, where it stops and Python "
        "takes over, and why both forms build the same objects and are "
        "measured against one baseline.",
    ),
    "product/adr/0008-the-two-run-report.md": (
        "ADR 0008: The two-run report",
        "Why \u201cshould I switch?\u201d is a different question from "
        "\u201cdid it get worse?\u201d, and why the report that answers it "
        "calls neither run the reference and gates nothing.",
    ),
    "product/adr/0009-boundary-semantics.md": (
        "ADR 0009: Boundary semantics",
        "One rule for every limit digline compares \u2014 read at the precision "
        "the document stores, and inclusive \u2014 so a threshold met exactly "
        "passes and no edge is decided by a residue nobody can see.",
    ),
    "product/adr/0010-per-group-aggregates.md": (
        "ADR 0010: Per-group aggregates",
        "Why one number over the whole run hides a class that is broken, and "
        "how a suite splits an aggregate by a variable its cases already "
        "carry without giving up the noise floor.",
    ),
    "product/adr/0011-the-mcp-server.md": (
        "ADR 0011: The MCP server",
        "Why the MCP surface has no tool that promotes a baseline \u2014 an "
        "absence rather than a refusal \u2014 and what a run projected for an "
        "agent may and may not carry.",
    ),
    "product/adr/0012-the-reading.md": (
        "ADR 0012: The reading",
        "Why the command that reads a run back at length gives no advice and "
        "quotes no judge \u2014 the reading, not the counsel \u2014 and why "
        "its facts are a type that cannot hold a payload.",
    ),
    "product/adr/0013-the-pytest-plugin.md": (
        "ADR 0013: The pytest plugin",
        "Why a pytest row is one check rather than one case, why the plugin "
        "compares without running unless you say so, and what it does with "
        "digline's exit codes.",
    ),
    "product/adr/0014-what-may-ride-a-schema-bump.md": (
        "ADR 0014: What may ride a schema bump",
        "The three conditions a field meets to ride a schema bump — the "
        "hash untouched, a migration that invents nothing, nothing new "
        "crossing a boundary — and what schema 10 carries.",
    ),
    "product/adr/0015-the-recorded-output-and-the-declared-re-judge.md": (
        "ADR 0015: The recorded output, and the declared re-judge",
        "Why digline records the model's answers only when a suite asks, lets "
        "no boundary see them, strips them on promotion — and re-judges "
        "them in a run that says so.",
    ),
    "product/adr/0016-the-canary-case.md": (
        "ADR 0016: The canary case",
        "When the alias rolls and the provider says nothing: a case that "
        "watches the model rather than measuring it, left out of every metric, "
        "and a stop when it moves beyond its noise.",
    ),
    "product/adr/0017-the-journal-and-the-resumed-run.md": (
        "ADR 0017: The journal and the resumed run",
        "Why a killed run no longer loses every paid call: a journal per case "
        "that holds nothing the run file would not, and a --resume refused "
        "unless every fact the run asserts is true of both halves.",
    ),
    "product/adr/0018-the-recorded-trajectory-and-the-agent-under-test.md": (
        "ADR 0018: The recorded trajectory",
        "Why a suite that judged an agent's tool calls could never be "
        "re-judged, and what closing that cost: the trajectory recorded beside "
        "the answer, arguments that never travel, and an agent under the gate.",
    ),
    "product/adr/0019-the-reasoning-operator.md": (
        "ADR 0019: The reasoning operator",
        "Why the operator's escalation rules became data: a policy in TOML the "
        "agent exercises and never edits, a decision that cites its clause, and "
        "a clause that may hold but never wake.",
    ),
    "product/adr/0020-the-reading-across-runs.md": (
        "ADR 0020: The reading across runs",
        "Why digline reads which model answered down the stored runs: a roll "
        "declared by the record and never deduced from scores, seven absences "
        "named rather than collapsed, and a replay that is never a sighting.",
    ),
    "product/adr/0021-the-register.md": (
        "ADR 0021: The register",
        "Why a rejected comparison is now written down: a committed, per-tenant "
        "register of human dispositions, counts and keys only, beside a "
        "decision journal that stays the machine's memory.",
    ),
    "product/adr/0022-the-declared-price.md": (
        "ADR 0022: The declared price",
        "Why a data suite can now declare what its endpoint charges: four "
        "per-million rates that enter the suite's identity because a price is "
        "the ruler a cost budget reads on, withheld at a named endpoint.",
    ),
    "product/adr/0023-capture.md": (
        "ADR 0023: Capture: the human's label, made a regression",
        "How what a person did with a model's answer would become a regression "
        "case: a source declared in code, cases proposed by pattern and elected "
        "by a person, the label kept verbatim, and the commit as the signature.",
    ),
    "product/adr/0024-the-judge-as-an-instrument.md": (
        "ADR 0024: The judge as an instrument",
        "Why the judge gets measurements of its own: a calibration case whose "
        "known partial answer must score inside a band, repeatability beside "
        "it, and the suite's shape and spread.",
    ),
    "product/adr/0025-the-tokens-and-the-bill.md": (
        "ADR 0025: The tokens and the bill",
        "Why a run now states what it consumed, as two lines \u2014 the target's "
        "and the judge's \u2014 and why the totals leave the perimeter while the "
        "per-call counts stay with the answer they belong to.",
    ),
    "product/adr/0026-the-thinking-a-model-charged-for.md": (
        "ADR 0026: The thinking a model charged for",
        "Why a reply's thinking tokens are recorded beside the output they are "
        "part of and never priced again, why nothing reported is never written "
        "as a zero, and why a total that folds an unknown split stays unknown.",
    ),
    "product/adr/0027-the-run-reconciles.md": (
        "ADR 0027: The run reconciles with what it was asked",
        "Why a run checks that every question its suite asked came back as a "
        "verdict, why a gap is named rather than counted, and why it exits 2 "
        "without ever being called a regression.",
    ),
    "product/adr/0028-the-rules-that-moved.md": (
        "ADR 0028: The rules that moved",
        "Why a changed suite names which threshold, tolerance, sample count or "
        "gate moved and in which direction, why every one of them is derived "
        "from the stored runs rather than recorded, and why it reports without "
        "ever gating.",
    ),
    "product/adr/0029-the-artifact-that-must-not-drift.md": (
        "ADR 0029: The artifact that must not drift",
        "Why a file under test that must not change is a declaration read at "
        "comparison time rather than an assertion, why a drifted one exits 2 "
        "and is never called a regression, and why a pin nobody could check "
        "says so instead of passing.",
    ),
    "product/adr/0030-the-configuration-an-application-reports.md": (
        "ADR 0030: The configuration an application reports",
        "Why an HTTP application's self-reported model and provider are not "
        "covered by the rule that lets a plugin's travel, why withholding them "
        "would cost the reading more than it buys, and why the suite declaring "
        "the system it expects restores the review instead.",
    ),
    "product/adr/0031-the-reference-promote-replaces.md": (
        "ADR 0031: The reference a promotion replaces",
        "Why promote refuses to replace a baseline other than the one the run "
        "was compared against, why the key comes from the person rather than "
        "the run document, why there is no force flag, and why the guard makes "
        "the replacement never silent without making it impossible.",
    ),
    "product/adr/0032-the-second-path-to-an-absent-tool.md": (
        "ADR 0032: The second path to an absent tool",
        "Why digline view stops promoting by default once a guarantee says no "
        "surface can, why the refusal is an absent control rather than one "
        "that fails, why the hook watches the flag and not the command, and "
        "why migrate is allowed by a condition instead of a permission.",
    ),
    "product/adr/0033-the-server-that-promotes-for-one-browser.md": (
        "ADR 0033: The server that promotes, for one browser",
        "Why digline view --allow-promote mints a launch key per start and "
        "promotes only for the browser that opens the address it prints, why "
        "the key has no home and nothing to configure, and why a missing key "
        "is a 403 there while the default server answers 404.",
    ),
    "product/adr/0034-the-store-outside-and-the-reference-that-names-nothing.md": (
        "ADR 0034: The store outside the repository, and the reference that "
        "names nothing",
        "Why the store, the cases and the full reference sit inside the "
        "perimeter of the company that owns them while the repository holds "
        "only the key and a projection with no names in it, why an "
        "unclassified field is refused instead of filtered, and why a green "
        "check says no string rather than no content.",
    ),
    "product/adr/0035-the-record-of-a-deletion.md": (
        "ADR 0035: The record of a deletion",
        "Why a removal from the store is recorded in two append-only ledgers "
        "per tenant at the data owner's side, one of row removals and one of "
        "run removals, apart from the data and at paths the owner configures, "
        "why an entry names a removed run by its timestamp and carries no "
        "digest, and why the ledger reduces what a backup exposes without "
        "removing it.",
    ),
    "product/adr/0036-the-name-table-and-the-process-that-owns-it.md": (
        "ADR 0036: The name table, and the process that owns it",
        "Why the name table lives outside the store and digline is only handed "
        "it, why a token is 128 random bits with no scope, why the run key "
        "joins nothing in the table, and why erasure is assisted rather than "
        "automatic.",
    ),
    "product/adr/0037-the-review-interface-and-the-election-recorded-where-the-text-is-not.md": (
        "ADR 0037: The review interface, and the election recorded where the text is not",
        "Why an expected written at review can become a case but not enter the "
        "aggregate, why either party may elect at a served page and the "
        "election says which, and why the software house records a token and "
        "never the text.",
    ),
    "product/adr/0038-the-projection-of-a-run-nobody-promoted.md": (
        "ADR 0038: The projection of a run nobody promoted",
        "Why a page served to the software house may project a run that was "
        "never promoted, why it carries what a projected reference carries "
        "and no more, and why two projections may be compared but a "
        "comparison may not be rebuilt into a run.",
    ),
    "product/adr/0039-disclosure-on-request.md": (
        "ADR 0039: Disclosure on request",
        "Why the software house may ask to see one case in clear without the "
        "end company authorising it, why the control is a trace of who looked "
        "and why, and why that trace keeps the rule that the payload stays "
        "where it is born.",
    ),
    "product/adr/0040-a-runs-key-and-the-two-answers-the-store-gives.md": (
        "ADR 0040: A run's key, and the two answers the store gives",
        "Why a run has one name, the one its time and configuration digest "
        "give, why the store refuses a file renamed by hand when it lists "
        "runs, and why a copy is told from a rename.",
    ),
    "product/adr/0041-the-exit-code-of-a-failure-nobody-anticipated.md": (
        "ADR 0041: The exit code of a failure nobody anticipated",
        "Why a failure digline did not anticipate exits 70 and not 1, which "
        "means worse, and how it is told apart from a refused request and "
        "from the suite's own code failing while it loads.",
    ),
    "product/adr/0042-the-two-boundaries-of-an-artifact.md": (
        "ADR 0042: The two boundaries of an artifact",
        "Why a file outside the repository is never read as an artifact, and "
        "why one from the store or from .git is refused wherever its text "
        "would leave the run, promotion included.",
    ),
    "product/adr/0043-a-message-digline-did-not-write.md": (
        "ADR 0043: A message digline did not write",
        "Why an exception's message written by a suite or a library is payload, "
        "and why the frame that raised it, not its type, decides whether a "
        "refusal may carry it to an MCP agent.",
    ),
    "product/adr/0044-the-run-delete.md": (
        "ADR 0044: The run delete",
        "How a stored run is removed with its journal and every replay of it "
        "across the tenant, and why the run under the current baseline is "
        "refused before anything is touched.",
    ),
    "product/adr/0045-one-declared-path-resolved-once.md": (
        "ADR 0045: One declared path, resolved once",
        "Why one declared path is resolved once, by whoever opens the file, so "
        "the file checked and recorded is the file read, and where a path is "
        "anchored to the suite.",
    ),
    "product/adr/0046-a-widening-is-a-declared-class.md": (
        "ADR 0046: A widening is a class declared in reviewed code",
        "Why widening what crosses a boundary stays in reviewed code, and why "
        "a disclosure made at a page selects within a declared class without "
        "amending fixed decision 9.",
    ),
    "product/adr/0047-what-a-case-in-clear-contains.md": (
        "ADR 0047: What a case in clear contains",
        "What a case shown in clear to the software house contains, what it "
        "never contains, and why its input is read at the data owner's page "
        "and carried by nothing.",
    ),
    "product/adr/0048-the-versions-a-suite-holds-and-the-one-in-force.md": (
        "ADR 0048: The versions a suite holds, and the one in force",
        "Why a suite's store holds every version it receives and declares one "
        "in force, why moving that pointer is a promotion, and why it leaves "
        "the baseline alone.",
    ),
    "product/adr/0049-a-run-that-judged-nothing-does-not-pass.md": (
        "ADR 0049: A run that judged nothing does not pass, and a front end "
        "does not say green where digline did not",
        "Why a run that judged nothing exits 2 and cannot be promoted, and why "
        "an errored figure beside judged cases moves no exit code.",
    ),
    "product/adr/0050-the-noise-floor-compares-a-range-with-means.md": (
        "ADR 0050: The noise floor compares a range of single samples with a "
        "movement of means",
        "Why a movement of means is to be measured against the dispersion of "
        "the mean, not the range of single samples, and only where a check "
        "declares a floor.",
    ),
    "product/adr/0051-a-pinned-path-the-run-no-longer-records.md": (
        "ADR 0051: A pinned path the judged run no longer records",
        "Why a pinned path that is gone, beside a pinned file with no "
        "reference, is to exit 2, and why either alone is to be reported and "
        "move nothing.",
    ),
    "product/adr/0052-a-suite-loaded-again-reads-its-application-again.md": (
        "ADR 0052: A suite loaded again reads its application again",
        "Why what digline put in place for a suite is to be taken out before it "
        "loads another in the same process, and a module it did not load is to "
        "be named, not refused.",
    ),
    "product/adr/0053-promote-refuses-a-pin-nobody-named.md": (
        "ADR 0053: A promotion refuses a pin nobody named",
        "Why a drifted or lost pin is to refuse a promotion whatever the exit "
        "code, and how --accepting-pin names the paths that accept it.",
    ),
    "product/adr/0054-the-names-a-server-lets-out.md": (
        "ADR 0054: The names a server lets out",
        "Why digline-mcp is to require a declaration of whether a store's names "
        "may leave in clear, and how it is to project them when they may not.",
    ),
    "product/adr/0055-a-migration-step-that-renames.md": (
        "ADR 0055: A migration step that renames",
        "The rule for a schema migration step that renames a key instead of "
        "adding one: the value carried unchanged, absent left absent, both names refused.",
    ),
    "product/adr/0056-a-migration-step-that-transforms.md": (
        "ADR 0056: A migration step that transforms",
        "The rule for a schema migration step that computes a new shape from the "
        "old one: no default, a named refusal, and no silent third outcome.",
    ),
    "product/adr/0057-the-replay-reads-the-trajectory-the-live-run-read.md": (
        "ADR 0057: The replay reads the trajectory the live run read",
        "Why a run records a reply's finish and tool names beside its tool calls, "
        "so a re-judged run reads the trajectory the live run read.",
    ),
    "product/adr/0058-the-recorder-a-call-recorded-where-the-application-makes-it.md": (
        "ADR 0058: The recorder: a call recorded where the application makes it",
        "Why a test set made by hand lags the application it tests, and how a "
        "call is recorded where the application makes it, in the shape a suite reads.",
    ),
    "product/adr/0059-a-reviewed-answer-a-grouped-listing-a-source-as-data.md": (
        "ADR 0059: The import of recordings: a reviewed answer, a grouped listing, "
        "a source declared as data",
        "Why a person's yes or no at the import judges the recorded answer and not "
        "the class of the input, and how the listing groups without ranking.",
    ),
    "product/adr/0060-the-steps-of-a-trajectory-live-recorded-and-collected.md": (
        "ADR 0060: The steps of a trajectory: read live, recorded in the run, "
        "collected from the calls a target makes",
        "Why an agent's trajectory was one reply long, and how every call a target "
        "makes becomes steps that four assertions can judge.",
    ),
    "product/adr/0061-a-local-page-whose-views-other-packages-may-extend.md": (
        "ADR 0061: A local page over .digline/, whose views other packages may extend",
        "How digline view becomes a local page that reads recordings and writes "
        "only behind a flag and a launch key, on loopback, with nothing inline.",
    ),
    "product/adr/0062-the-recorder-out-of-process-and-in-other-processes.md": (
        "ADR 0062: The recorder out of process, and in other processes",
        "How an application not written in Python is recorded: a proxy, an "
        "interceptor per language, and one format everything downstream reads.",
    ),
    "product/adr/0063-suggest-a-first-suite-proposed-and-never-marked.md": (
        "ADR 0063: digline suggest, a first suite, proposed and never marked",
        "Why digline proposes a first suite in a file of its own that no command "
        "reads, chooses no case, and marks no answer.",
    ),
    "product/adr/0064-a-runs-cost-estimated-before-and-capped-during.md": (
        "ADR 0064: a run's cost, estimated before it and capped during it",
        "Why digline estimates a run's cost from the last run, never as a "
        "bound, and stops a run on what it has measured it spent.",
    ),
    "product/adr/0065-a-case-excluded-at-promotion-and-the-cases-a-run-was-made-with.md": (
        "ADR 0065: a case excluded at promotion, and the cases a run was made with",
        "Why digline promote leaves a case out only by name, and refuses a run "
        "made with other cases than the suite declares.",
    ),
    "product/adr/0066-the-state-of-a-suite-and-a-review-one-answer-at-a-time.md": (
        "ADR 0066: the state of a suite, and a review one answer at a time",
        "Why digline view reviews a recorded answer one at a time, read whole, "
        "with two buttons and the person's name, and never more than one.",
    ),
    "product/adr/0067-calibrating-the-judge-against-a-person.md": (
        "ADR 0067: calibrating the judge against a person",
        "Why digline has the judge judge first, the person review blind, "
        "and a held-out set decide whether a judged suite can gate.",
    ),
    "product/adr/0068-a-judge-set-up-in-the-suite-toml.md": (
        "ADR 0068: a judge set up in the suite.toml",
        "Why a suite.toml may give its judge a max_tokens, a temperature and "
        "a price, and why the instruction is recorded per kind of judge.",
    ),
    "product/adr/0069-an-expectation-per-case.md": (
        "ADR 0069: an expectation per case",
        "How a hand-written case says what it expects of a check, read by a "
        "key's name, and why a case that says nothing is not asked that check.",
    ),
    "product/adr/0070-the-perimeter-and-the-root.md": (
        "ADR 0070: the perimeter and the root",
        "How a suite records a file shared by several roots of one "
        "repository, and how a store below the top is found: digline.toml.",
    ),
    "product/adr/0071-the-commands-that-do-not-measure-and-the-target.md": (
        "ADR 0071: the commands that do not measure, and the target",
        "Why every command pays for a suite.py that builds its target at "
        "import, and how a slow import is said, with the remedy: build it at "
        "the first call.",
    ),
    "product/adr/0072-promoting-a-case-that-does-not-pass.md": (
        "ADR 0072: promoting a case that does not pass",
        "How promote and compare say the cases a reference does not pass, and "
        "how a declared case is kept out of it by name.",
    ),
    "product/adr/0073-the-cost-of-a-series-of-runs.md": (
        "ADR 0073: the cost of a series of runs",
        "How the runs toward one measurement are named as a series, their "
        "spend read together, and capped by one ceiling.",
    ),
    "product/adr/0074-reviewed-answers-after-a-setup-changed.md": (
        "ADR 0074: reviewed answers after a setup changed",
        "How the questions reviewed under an earlier setup are carried to the "
        "setup in force, awaiting a new verdict.",
    ),
    "product/adr/0075-the-distance-between-two-outputs-measured-and-deferred.md": (
        "ADR 0075: the distance between two outputs, measured and deferred",
        "Seven distances between two outputs without a judge, measured on the "
        "examples, and why none is built: on free text none separates.",
    ),
    "product/adr/0076-a-partial-measurement.md": (
        "ADR 0076: a partial measurement",
        "A few cases and a sample count chosen at launch, written as a partial "
        "measurement that compare and promote refuse and diff reads.",
    ),
    "product/adr/0077-named-timings-inside-a-sample.md": (
        "ADR 0077: named timings inside a sample",
        "A part of a sample timed by name, summarised on the run, kept by the "
        "reference, and gated through a latency budget.",
    ),
    "product/adr/0078-the-aggregate-over-the-cases-both-runs-judged.md": (
        "ADR 0078: the aggregate over the cases both runs judged",
        "An aggregate recounted on the cases both runs judged, when a suite "
        "grew or a case went unjudged, with the causes of a moved count said.",
    ),
    "product/adr/0079-what-the-person-rejected-from-a-proposal.md": (
        "ADR 0079: what the person rejected from a proposal",
        "A file beside the suite naming the checks a person rejected from a "
        "proposal, with a reason, so digline suggest does not propose them again.",
    ),
    "product/adr/0080-schema-train-26.md": (
        "ADR 0080: schema train 26",
        "Five records' keys landing as one schema, one migration step that "
        "removes a zero tolerance, and the order the code follows.",
    ),
    "product/adr/0081-launch-and-a-proposals-numbers-changed-from-the-page.md": (
        "ADR 0081: launch from the page",
        "A partial measurement launched from digline view, behind a flag, a "
        "typed-back count of calls and a ceiling; then a proposal's numbers.",
    ),
    "product/adr/0082-the-register-from-the-page-the-command-not-the-write.md": (
        "ADR 0082: the register from the page",
        "The comparison page shows the digline register command, none chosen, "
        "and writes nothing; register refuses a partial measurement.",
    ),
    "product/adr/0083-rejudging-another-suites-recorded-answers.md": (
        "ADR 0083: re-judging another suite's answers",
        "digline rejudge --from-suite judges the recorded answers of another "
        "suite of the same tenant, once their cases and target are checked.",
    ),
    "product/adr/0084-not-recorded-and-declared-empty.md": (
        "ADR 0084: not recorded, and declared empty",
        "An empty field is read as not recorded unless something declared it: "
        "promotion times, configurations, a judge's calls.",
    ),
    "product/adr/0085-schema-train-27.md": (
        "ADR 0085: schema train 27",
        "Schema 27, journal 5 and output 9 in one release: three records' "
        "keys, one migration step that writes nothing, and the order of work.",
    ),
    "product/adr/0086-checking-a-reference-without-its-run.md": (
        "ADR 0086: checking a reference without its run",
        "digline reference holds a committed reference against the suite in "
        "force from its document alone, and says what it could not ask.",
    ),
    "product/adr/0087-what-a-program-reading-a-store-may-rely-on.md": (
        "ADR 0087: what a program reading a store may rely on",
        "What a program reading a digline store may rely on, what may change "
        "in a minor, and the two run --json documents that carry no run.",
    ),
    "product/adr/0088-the-judges-time-and-a-runs-duration.md": (
        "ADR 0088: the judges' time and a run's duration",
        "A run records how long its target, its judges and the whole run "
        "took, and a resumed run is the same document less those times.",
    ),
    "product/adr/0089-a-target-that-declares-it-replays-captured-answers.md": (
        "ADR 0089: a target that declares it replays captured answers",
        "A run whose answers were given before it says so in every reading, "
        "and is compared only with a reference of its own kind.",
    ),
    "product/adr/0090-what-a-checks-noise-floor-says-about-its-own-false-alarms.md": (
        "ADR 0090: what a check's noise floor says about its own false alarms",
        "How often a digline check with a noise floor is reported worse when "
        "nothing changed, the smallest drop it reports, and the run's count.",
    ),
    "product/adr/0091-a-rule-held-at-each-step-against-a-state.md": (
        "ADR 0091: a rule held at each step, against a state",
        "A digline check on an agent's path: a state is computed from the "
        "steps before each one, and the rule holds where it applies.",
    ),
    "product/adr/0092-not-applicable-a-third-outcome.md": (
        "ADR 0092: not applicable, a third outcome",
        "Why a digline check whose rule met nothing to judge stops passing, and "
        "what the counts, the comparison and the exit code say of it.",
    ),
    "product/walkthroughs/index.md": (
        "Walkthroughs",
        "Come to see how digline is used: five applications, from the first "
        "recorded call to a gate, every step run.",
    ),
    "product/walkthroughs/java-quarkus-bedrock.md": (
        "Walkthrough: a Quarkus application on Bedrock",
        "A Quarkus application calling Bedrock through the AWS SDK for Java, "
        "from its first recorded call to a proposed suite, a person's yes and "
        "no, and a gate.",
    ),
    "product/walkthroughs/python-three-prompts.md": (
        "Walkthrough: a Python application with three prompts",
        "Three prompts are three suites and three verdicts: each recorded, "
        "proposed, reviewed and gated on its own, and no verdict of the whole "
        "application.",
    ),
    "product/walkthroughs/node.md": (
        "Walkthrough: a Node application on three SDKs",
        "A Node service on the OpenAI, Anthropic and Bedrock SDKs, streams "
        "included, from its first recorded call to a proposed suite and a gate.",
    ),
    "product/walkthroughs/from-the-ide-over-mcp.md": (
        "Walkthrough: from the IDE's agent, over MCP",
        "The agent in the IDE reads and measures through digline-mcp, from the "
        "recordings to a suite and a gate, and the person gives every yes and no.",
    ),
    "product/walkthroughs/an-agent.md": (
        "Walkthrough: an agent in Python",
        "An agent's turns recorded as episodes with their steps, a check written "
        "on the order of its tools, and the gate red where it contradicts a "
        "person's yes.",
    ),
    "product/examples/index.md": (
        "Examples",
        "Worked examples of digline, each named by the question it answers \u2014 "
        "from a prompt with no application yet to a suite watched on a schedule "
        "\u2014 with the suite, the committed baseline and the CI job behind it.",
    ),
    "product/examples/prompt-first.md": (
        "Example: a prompt, no application yet",
        "A prompt, five cases and two checks: enough to tell whether an edit "
        "made the answers better or only different, before there is an "
        "application around it.",
    ),
    "product/examples/classifier.md": (
        "Example: a classifier",
        "Keeping an LLM classifier under control: five samples per case and a "
        "majority, precision over the whole set as the gate, thresholds "
        "measured rather than chosen.",
    ),
    "product/examples/rag.md": (
        "Example: a RAG",
        "Checking that a RAG does not make things up: the passages frozen into "
        "each case so the generator is what is measured, and faithfulness "
        "counted rather than scored.",
    ),
    "product/examples/external-app.md": (
        "Example: an application digline cannot import",
        "Your service is Java, Go or a shell script behind nc: digline needs a "
        "body it can post and a field it can read back, so what produced the "
        "answer is not its business.",
    ),
    "product/examples/langchain.md": (
        "Example: a LangChain pipeline",
        "What a LangChain upgrade changed, with digline importing the chain "
        "and calling it in process: no server, no HTTP and no port between the "
        "suite and the thing it measures.",
    ),
    "product/examples/langgraph.md": (
        "Example: a LangGraph agent",
        "Whether an agent still calls the right tools with the right arguments: "
        "the trajectory held against a committed baseline, the tools real and "
        "the model scripted, and no key anywhere.",
    ),
    "product/examples/llamaindex.md": (
        "Example: a LlamaIndex query engine",
        "Whether a LlamaIndex RAG still answers from the right page: retrieval "
        "left running rather than frozen, and each case declaring the page "
        "that ought to answer it.",
    ),
    "product/examples/langchain4j.md": (
        "Example: a LangChain4j service",
        "What belongs in the repository of a Spring Boot or Quarkus service "
        "when the endpoint, and not the framework behind it, is the contract "
        "digline is held to.",
    ),
    "product/examples/quickstart-toml.md": (
        "Example: a team that writes no Python",
        "Gating a prompt in CI with a suite.toml and a cases.json: the "
        "declarative form end to end, with no code in the suite and the same "
        "baseline a Python suite would produce.",
    ),
    "product/examples/mcp-tools.md": (
        "Example: an MCP server you do not control",
        "One tool description gains a clause, no name and no schema changes, "
        "and a tool stops being called — with the canonical tools/list dump "
        "declared as an artifact so the diff sits above the scores it moved.",
    ),
    "product/examples/support-agent.md": (
        "Example: a support agent and its approvals",
        "A real model with five fake tools handling refunds: no refund while "
        "an approval is pending, the lookups in either order, the email judged, "
        "and the model's turns replayed so CI needs no key.",
    ),
    "product/examples/operator.md": (
        "Example: a suite watched on a schedule",
        "The operator loop, assembled: a scheduled re-run within a declared "
        "stopping rule, a draw told from a drift, and a three-layer alert "
        "whose judgement is marked as an opinion.",
    ),
}


# ── the description of last resort ───────────────────────────────────────────
# The page's own first paragraph, which is the one sentence its author wrote to
# say what the page is. Nothing here rewrites it; it is cut at a sentence.

_FENCE = re.compile(r"^(```|~~~)")
_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
# Backticks, asterisks and the marks that open a line. Not the underscore: it
# is emphasis far less often than it is part of a name, and `config_hash`
# arriving as "confighash" is worse than a stray one getting through.
_MD_MARK = re.compile(r"[*`>#]+")
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")

LIMIT = 165  # where Google stops reading, near enough


def _lead(markdown: str) -> str:
    text = _HTML_COMMENT.sub("", markdown)
    lines = text.splitlines()
    para: list[str] = []
    seen_heading = False
    fenced = False
    for line in lines:
        stripped = line.strip()
        if _FENCE.match(stripped):
            # A page can open with a console block — `digline view` does. Step
            # over it and keep looking for the prose, unless prose has already
            # been found, in which case the block is what ends it.
            if para:
                break
            fenced = not fenced
            continue
        if fenced:
            continue
        if stripped.startswith("#"):
            seen_heading = True
            continue
        if not stripped:
            if para:
                break
            continue
        # Front matter, tables, lists, admonitions and block quotes are not
        # prose; the first paragraph is what is wanted, not the first line.
        if stripped[0] in "-|!>:" or stripped.startswith("---"):
            if para:
                break
            continue
        if not seen_heading and not para:
            continue
        para.append(stripped)

    sentence = _SPACE.sub(" ", " ".join(para)).strip()
    sentence = _MD_LINK.sub(r"\1", sentence)
    sentence = _TAG.sub("", sentence)
    sentence = _MD_MARK.sub("", sentence)
    sentence = _SPACE.sub(" ", sentence).strip()

    if len(sentence) <= LIMIT:
        return sentence
    cut = sentence[:LIMIT]
    stop = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if stop > 60:
        return cut[: stop + 1]
    return cut[: cut.rfind(" ")].rstrip(",;:—-") + "…"


# ── when the page last changed ───────────────────────────────────────────────
# <lastmod> is only worth writing if it is true. The date of the commit that
# last touched the file is the closest thing to the truth there is, and it is
# stable: rebuilding the site on Friday does not make every page Friday's.
#
#   * pages written here      → git log in this repository
#   * pages under product/    → git log in digline/digline, read out of the
#                               manifest tools/sync-docs.sh leaves behind
#   * anything else           → the file's own mtime
#
# Both lookups need real history. The workflow checks both repositories out
# with fetch-depth: 0 for this reason; a shallow clone would date every page
# the same day and the sitemap would be lying in a new way.

MANIFEST = ".lastmod.tsv"


def _git_dates(root: str, *paths: str) -> dict[str, str]:
    """{path relative to root: YYYY-MM-DD of the commit that last touched it}."""
    try:
        # The day in UTC, not %cs, the day in the committer's own zone: a
        # commit made at 01:10 in Tokyo is the day before in UTC, and
        # tools/check-sitemap.py, reading today in UTC, refused it as a date
        # in the future. A past instant's UTC day is never after today's.
        out = subprocess.run(
            [
                "git", "-C", root, "log", "--date=format-local:%Y-%m-%d",
                "--format=%x01%cd", "--name-only", "--", *paths,
            ],
            env={**os.environ, "TZ": "UTC"},
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if out.returncode != 0:
        return {}

    dates: dict[str, str] = {}
    date = ""
    for line in out.stdout.splitlines():
        if line.startswith("\x01"):
            date = line[1:].strip()
        elif line.strip() and date:
            # git log walks newest first, so the first time a path appears is
            # the last time it was touched.
            dates.setdefault(line.strip(), date)
    return dates


class _Dates:
    def __init__(self, config) -> None:
        self.repo = os.path.dirname(os.path.abspath(config["config_file_path"]))
        self.docs_dir = config["docs_dir"]
        rel = os.path.relpath(self.docs_dir, self.repo)
        # docs/ for the pages, overrides/ because a presentation page is its
        # template — see `of()`.
        self.git = _git_dates(self.repo, rel, "overrides")
        self.prefix = rel.replace(os.sep, "/").rstrip("/") + "/"
        self.product = self._manifest()

    def _manifest(self) -> dict[str, str]:
        path = os.path.join(self.repo, MANIFEST)
        out: dict[str, str] = {}
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    src, _, date = line.rstrip("\n").partition("\t")
                    if src and date:
                        out[src] = date
        except OSError:
            pass
        return out

    def of(self, page) -> str:
        src_uri = page.file.src_uri
        best = self.product.get(src_uri) or self.git.get(self.prefix + src_uri)

        # A presentation page is its template: docs/index.md is a stub, and the
        # words on the landing live in overrides/home.html. Whichever of the two
        # moved last is when the page changed.
        template = (page.meta or {}).get("template")
        if template:
            for d in self._template_dirs():
                cand = os.path.join(d, template)
                rel = os.path.relpath(cand, self.repo).replace(os.sep, "/")
                if rel in self.git:
                    best = max(best or "", self.git[rel])
                    break

        if best:
            return best
        try:
            mtime = os.path.getmtime(page.file.abs_src_path)
        except OSError:
            return datetime.date.today().isoformat()
        return datetime.date.fromtimestamp(mtime).isoformat()

    def _template_dirs(self) -> list[str]:
        return [os.path.join(self.repo, "overrides")]


_dates: _Dates | None = None
_leads: dict[str, str] = {}
# The default card's size, measured in on_config from the file OG_IMAGE names.
_default_size: tuple[int, int] | None = None


# ── the hooks mkdocs calls ───────────────────────────────────────────────────


_FRONT_MATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*\r?\n", re.S)
_DESCRIBES = re.compile(r"^description:[ \t]*\S", re.M)


def _declares_description(path: str) -> bool:
    """Whether the page's own front matter carries a `description:`.

    Read off disk rather than from `page.meta`, because `on_nav` runs before a
    single page has been read — which is the whole point of checking there: the
    build stops before rendering thirty pages to tell you about one line.
    """
    try:
        with open(path, encoding="utf-8") as fh:
            head = fh.read(4096)
    except OSError:
        return False
    front = _FRONT_MATTER.match(head)
    return bool(front and _DESCRIBES.search(front.group(1)))


def on_nav(nav, config, files, **kwargs):
    """Refuse a page nobody has described.

    Two ways to describe one, and which applies is decided by where the page is
    written: everything under `product/` is copied in from digline/digline by
    tools/sync-docs.sh and overwritten on every build, so its copy has to live
    in `PRODUCT` here. A page written in this repository carries its own, in
    front matter, next to the words it describes.
    """
    product: list[tuple[str, str]] = []
    local: list[tuple[str, str]] = []
    for page in nav.pages:
        src = page.file.src_uri
        if src in PRODUCT or _declares_description(page.file.abs_src_path):
            continue
        title = page.title or "no title in the nav"
        (product if src.startswith("product/") else local).append((src, title))

    if not (product or local):
        return nav

    parts: list[str] = [
        f"seo: {len(product) + len(local)} page(s) in the nav with nothing to "
        "put in <meta name=\"description\">."
    ]
    if product:
        parts.append(
            "\nCopied in from digline/digline, so the copy lives here — add to "
            "PRODUCT in tools/hooks/seo.py:\n"
            + "\n".join(
                f'    "{src}": (\n        "…",  # {title}\n        "…",\n    ),'
                for src, title in product
            )
        )
    if local:
        parts.append(
            "\nWritten in this repository — add `description:` to the front "
            "matter of:\n" + "\n".join(f"    {src}  # {title}" for src, title in local)
        )
    parts.append(
        "\nOne sentence saying what the page is, for somebody reading a search "
        "result and deciding whether to open it. Not the title again."
    )
    raise PluginError("\n".join(parts))


def default_image(docs_dir: str) -> tuple[int, int]:
    """The size of the image every page falls back to, from its bytes.

    The same reading, and the same two refusals, a page's own `image:` gets —
    written once here because the fallback is not a special case, it is only
    the card nobody declared. A build that cannot measure it would put a width
    and a height on every page of the site without having read either.
    """
    path = os.path.join(docs_dir, *OG_IMAGE.split("/"))
    if not os.path.isfile(path):
        raise PluginError(
            f"seo: the card every page falls back to is missing: {path}. "
            f"`OG_IMAGE` names docs/{OG_IMAGE}.")
    size = _image_size(path)
    if size is None:
        raise PluginError(
            f"seo: cannot read the pixel size of docs/{OG_IMAGE} — PNG and "
            "JPEG only. It is the card every page falls back to, and its "
            "width and height are measured, never declared.")
    return size


def on_config(config, **kwargs):
    global _dates, _leads, _default_size
    _dates = _Dates(config)
    _leads = {}
    _default_size = default_image(config["docs_dir"])
    # The git log for the whole tree is one subprocess, run once. If it came
    # back empty the history is shallow or absent and every date will fall back
    # to an mtime — worth saying out loud rather than shipping a flat sitemap.
    if not _dates.git and not _dates.product:
        import logging

        logging.getLogger("mkdocs.hooks.seo").warning(
            "seo: no git history and no %s — <lastmod> will fall back to file "
            "mtimes",
            MANIFEST,
        )
    return config


def on_page_markdown(markdown, page, config, files, **kwargs):
    # Kept for on_page_content, which runs once page.title exists but no longer
    # has the source in hand.
    _leads[page.file.src_uri] = markdown
    return markdown


def on_page_content(html_content, page, config, files, **kwargs):
    """Everything is decided here, and here rather than in on_page_context.

    mkdocs writes sitemap.xml before it renders a single page, so a
    `page.update_date` set at page-context time would arrive after the sitemap
    was already on disk. This event is the last one in the read-everything
    phase, which is also the first point at which `page.title` — the h1 of the
    page, for the pages that do not declare one — exists.
    """
    meta = page.meta if page.meta is not None else {}
    src_uri = page.file.src_uri
    topic, described = PRODUCT.get(src_uri, (None, None))

    description = (
        meta.get("description")
        or described
        or _lead(_leads.get(src_uri, ""))
        or config["site_description"]
    )
    description = _SPACE.sub(" ", str(description)).strip()

    title = meta.get("seo_title") or topic or page.title or config["site_name"]
    title = _SPACE.sub(" ", str(title)).strip()

    # "<topic> — digline", except where the topic already opens with the name:
    # the landing ("digline — catch LLM quality regressions…") and the two
    # command pages ("digline view", "digline migrate"), which would otherwise
    # come out saying it twice.
    lead_word = title.split(" ", 1)[0].strip(":—,").lower()
    full = title if lead_word == BRAND else f"{title} — {BRAND}"

    site_url = (config["site_url"] or "").rstrip("/") + "/"
    meta["seo_title"] = _attr(full)
    meta["description"] = _attr(description)
    # The same sentence before the escaping. Everything on this side of the
    # site writes it into an attribute, so the escaped one is the useful form;
    # a value read as data rather than written as HTML needs the other — the
    # JSON-LD below, and the one blog.py builds for a post.
    meta["description_text"] = description
    # And the title before it, for the same reason: feed.py names the channel
    # with it, and an RSS document escapes its own text.
    meta["seo_title_text"] = full
    assert _default_size is not None
    image, size, image_alt = OG_IMAGE, _default_size, OG_IMAGE_ALT
    if meta.get("image"):
        rel = str(meta["image"]).strip().lstrip("/")
        abs_path = os.path.join(config["docs_dir"], *rel.split("/"))
        alt = meta.get("image_alt")
        found = os.path.isfile(abs_path)
        measured = _image_size(abs_path) if found else None

        wrong: list[str] = []
        if not found:
            wrong.append(f"no such file: {config['docs_dir']}/{rel}")
        elif measured is None:
            wrong.append(f"cannot read the pixel size of {rel} — PNG and JPEG only")
        if not alt:
            wrong.append(
                "no `image_alt:` beside it. A card carries its own alt text: the "
                "one on the image in the page describes it for a reader who is "
                "already here, and it is the wrong length for a link preview."
            )
        if wrong:
            raise PluginError(
                f"seo: `image:` on {src_uri} is not usable.\n  " + "\n  ".join(wrong)
            )

        image, size = rel, measured
        image_alt = _SPACE.sub(" ", str(alt)).strip()

    meta["og_image"] = site_url + image
    meta["og_image_width"] = str(size[0])
    meta["og_image_height"] = str(size[1])
    meta["og_image_alt"] = _attr(image_alt)
    meta["og_type"] = "website" if page.is_homepage else "article"

    # One page carries it, and it is the page the name is about. Repeating the
    # same node on all twenty-nine says nothing the first one did not.
    if page.is_homepage:
        meta["jsonld"] = _jsonld(description, config)
    page.meta = meta

    assert _dates is not None
    page.update_date = _dates.of(page)
    return html_content


_CARD = re.compile(
    r'<meta property="og:image" content="([^"]*)">\s*'
    r'<meta property="og:image:width" content="([^"]*)">\s*'
    r'<meta property="og:image:height" content="([^"]*)">')


def card_of(html: str) -> tuple[str, str, str] | None:
    """(url, width, height) of the card in a rendered page, or None."""
    found = _CARD.search(html)
    return found.groups() if found else None


def check_cards(site_dir: str, site_url: str) -> list[str]:
    """Every card the build wrote, against the bytes of the file it names.

    The width and the height reach a reader on a machine that will never fetch
    the image to check them, which is what makes them worth checking here: a
    card drawn at the wrong size is a card nobody on this side of the wire ever
    sees go wrong.
    """
    prefix = (site_url or "").rstrip("/") + "/"
    errors: list[str] = []
    sizes: dict[str, tuple[int, int] | None] = {}
    for folder, _, names in os.walk(site_dir):
        for name in sorted(names):
            if not name.endswith(".html"):
                continue
            page = os.path.join(folder, name)
            with open(page, encoding="utf-8") as fh:
                card = card_of(fh.read())
            if card is None:
                continue
            url, width, height = card
            where = os.path.relpath(page, site_dir)
            if not url.startswith(prefix):
                errors.append(f"{where}: og:image is {url}, which is not under {prefix}")
                continue
            rel = url[len(prefix):]
            path = os.path.join(site_dir, *rel.split("/"))
            if rel not in sizes:
                sizes[rel] = _image_size(path) if os.path.isfile(path) else None
            size = sizes[rel]
            if size is None:
                errors.append(f"{where}: og:image names {rel}, which the build "
                              "did not write, or whose size it cannot read")
            elif (width, height) != (str(size[0]), str(size[1])):
                errors.append(
                    f"{where}: the card says {rel} is {width}x{height}, and it "
                    f"is {size[0]}x{size[1]}")
    return errors


def on_post_build(config, **kwargs):
    errors = check_cards(config["site_dir"], config["site_url"] or "")
    if errors:
        raise PluginError(
            "seo: the card of %d page(s) does not match the image it names.\n    %s"
            % (len(errors), "\n    ".join(errors)))


# ── the selftest ─────────────────────────────────────────────────────────────
#
# The card's image only: what this file measures, what it refuses to measure,
# and what it reads back out of the build. The rest of seo.py — the titles, the
# descriptions and the dates — is exercised by every build there is, and its
# gate on_nav names the page to fix; the size of an image is the one thing here
# that nobody on this side of the wire would ever see go wrong.


def _png(width: int, height: int) -> bytes:
    """The first 24 bytes of a PNG, which is all _image_size reads."""
    return (b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
            + struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00")


def _jpeg(width: int, height: int) -> bytes:
    """SOI, one segment to skip, then the SOF0 that carries the size."""
    return (b"\xff\xd8"
            + b"\xff\xe0" + struct.pack(">H", 4) + b"\x00\x00"
            + b"\xff\xc0" + struct.pack(">H", 17) + b"\x08"
            + struct.pack(">HH", height, width) + b"\x03" + b"\x00" * 9)


def _card(url: str, width, height) -> str:
    return (f'<meta property="og:image" content="{url}">\n'
            f'<meta property="og:image:width" content="{width}">\n'
            f'<meta property="og:image:height" content="{height}">\n')


def selftest() -> int:
    failures: list[str] = []
    site_url = "https://digline.dev/"

    def expect(label, actual, wanted):
        if actual != wanted:
            failures.append(f"{label}: {actual!r}, wanted {wanted!r}")

    def refused(label, call, needle):
        try:
            call()
        except PluginError as error:
            if needle not in str(error):
                failures.append(f"{label}: refused, but not for this: {error}")
            else:
                print(f"seo selftest: refused, as it must — {label}")
            return
        failures.append(f"{label}: accepted, which it exists to refuse")

    with tempfile.TemporaryDirectory() as tmp:
        docs = os.path.join(tmp, "docs", "assets")
        os.makedirs(docs)
        wide = os.path.join(tmp, "docs", *OG_IMAGE.split("/"))
        # Deliberately not a card shape, and deliberately not the real
        # image's: these bytes exist to be measured, and a fixture that
        # echoes the size of docs/assets/digline-wordmark.png reads like
        # a declaration of it — the second copy this file exists to avoid.
        # The real one is measured at the end of this selftest instead.
        with open(wide, "wb") as fh:
            fh.write(_png(640, 480))

        # 1. The two formats, measured from their bytes.
        expect("a PNG", _image_size(wide), (640, 480))
        jpeg = os.path.join(docs, "shot.jpg")
        with open(jpeg, "wb") as fh:
            fh.write(_jpeg(1200, 675))
        expect("a JPEG", _image_size(jpeg), (1200, 675))

        # 2. What the bytes do not say. _image_size answers None and its two
        #    callers turn that into the refusal — it is not one itself.
        short = os.path.join(docs, "truncated.png")
        with open(short, "wb") as fh:
            fh.write(_png(10, 10)[:16])
        expect("a PNG cut short", _image_size(short), None)
        prose = os.path.join(docs, "notes.png")
        with open(prose, "w", encoding="utf-8") as fh:
            fh.write("this is not an image")
        expect("a file that is not an image", _image_size(prose), None)
        expect("a file that is not there", _image_size(os.path.join(docs, "no.png")),
               None)

        # 3. The default card: measured, and refused when it cannot be.
        expect("the default, measured", default_image(os.path.join(tmp, "docs")),
               (640, 480))
        os.replace(prose, wide)
        refused("a default image whose bytes say nothing",
                lambda: default_image(os.path.join(tmp, "docs")),
                "cannot read the pixel size")
        os.remove(wide)
        refused("a default image that is not there",
                lambda: default_image(os.path.join(tmp, "docs")),
                "the card every page falls back to is missing")

    # 4. The card read back out of a built page, and each way it stops matching
    #    the file it names.
    with tempfile.TemporaryDirectory() as site:
        assets = os.path.join(site, "assets")
        os.makedirs(assets)
        with open(os.path.join(assets, "wordmark.png"), "wb") as fh:
            fh.write(_png(640, 480))

        def page(name: str, html: str) -> None:
            folder = os.path.join(site, name)
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as fh:
                fh.write(html)

        right = _card(site_url + "assets/wordmark.png", 640, 480)
        expect("the card read back", card_of(right),
               (site_url + "assets/wordmark.png", "640", "480"))
        expect("a page with no card", card_of("<title>x</title>"), None)

        page("why", right)
        page("start", right)
        expect("two pages on one measured image", check_cards(site, site_url), [])

        page("wrong-width", _card(site_url + "assets/wordmark.png", 320, 480))
        expect("a width that is not the image's",
               check_cards(site, site_url),
               ["wrong-width/index.html: the card says assets/wordmark.png is "
                "320x480, and it is 640x480"])
        os.remove(os.path.join(site, "wrong-width", "index.html"))

        page("wrong-height", _card(site_url + "assets/wordmark.png", 640, 240))
        expect("a height that is not the image's",
               check_cards(site, site_url),
               ["wrong-height/index.html: the card says assets/wordmark.png is "
                "640x240, and it is 640x480"])
        os.remove(os.path.join(site, "wrong-height", "index.html"))

        page("gone", _card(site_url + "assets/missing.png", 1200, 630))
        expect("an image the build did not write",
               check_cards(site, site_url),
               ["gone/index.html: og:image names assets/missing.png, which the "
                "build did not write, or whose size it cannot read"])
        os.remove(os.path.join(site, "gone", "index.html"))

        page("elsewhere", _card("https://example.com/card.png", 1200, 630))
        expect("an image on another host",
               check_cards(site, site_url),
               ["elsewhere/index.html: og:image is https://example.com/card.png, "
                "which is not under https://digline.dev/"])

    # 5. The size of the default is nowhere but in the file. This is what the
    #    change is: the name it was declared under is gone, and a wrong one
    #    cannot be typed back in without the check above catching it.
    expect("no declared size for the default",
           "OG_IMAGE_SIZE" in globals(), False)
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    real = os.path.join(root, "docs", *OG_IMAGE.split("/"))
    if os.path.isfile(real):
        expect(f"docs/{OG_IMAGE} as the build measures it",
               default_image(os.path.join(root, "docs")), _image_size(real))

    for failure in failures:
        print(f"seo selftest: {failure}", file=sys.stderr)
    if failures:
        return 1
    print("seo selftest: a PNG and a JPEG measured from their bytes, the "
          "default card measured and not declared, and a truncated image, a "
          "missing default, an unreadable default, a wrong width, a wrong "
          "height, an image the build did not write and one on another host "
          "each refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(selftest())
