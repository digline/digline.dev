"""llms.txt, and the Markdown behind every page it lists.

An agent that lands on this site gets HTML written for a person: a theme, a
sidebar, a palette switch, and the words somewhere inside it. llms.txt is the
other door — https://llmstxt.org — a single file at the root that says what the
site is and which page answers which question, in the order a reader should
meet them.

Two things are written here, both after the build, both derived and neither
committed:

  * ``site/llms.txt``   the index: an H1, a summary, and one section per group
    in the navigation, each link carrying a line about what the page answers.
  * ``site/<page>.md``  the source Markdown of every page, front matter off, at
    the path the page has in ``docs/``.

The second is what makes the first worth having: the links in llms.txt point at
Markdown, so an agent that follows one gets the page and not the chrome around
it. Mirroring the source path — ``docs/handbook/02-cases.md`` becomes
``/handbook/02-cases.md`` — is not only tidy: the relative links *inside* those
files then resolve against each other exactly as they do in the repository, so
the Markdown side of the site is navigable on its own.

Why a hook and not a plugin: there is a plugin for this, and taking it would put
a dependency in the build for two files this repository can write itself. The
descriptions are the only part that cannot be derived, and they live below.

── the gate ─────────────────────────────────────────────────────────────────
Every page in the nav needs a line in ``DESCRIPTIONS`` and the build fails
naming the ones that do not have it. That is the whole anti-rot mechanism, and
it leans on the one already there: a page that reaches ``docs/`` without a nav
entry fails ``--strict`` (``validation.omitted_files``), and a page that reaches
the nav without a description fails here. Neither can arrive quietly.

A description says what the page *answers*, not what it is called — the title is
already in the link. It is read by something deciding whether to spend a fetch.
"""

from __future__ import annotations

import os
import re
import sys
from types import SimpleNamespace

from mkdocs.exceptions import PluginError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import languages  # noqa: E402  tools/languages.py

# The pages that are not in any nav section: Home, Start here, Why, digline for
# agents, About and Contact. They need a heading of their own
# because llms.txt has no nesting — every section is an H2 — and "the ones that
# are not the documentation" is what they have in common.
#
# Not "Start here", which is what this said until one of those pages was given
# that name: a link titled "Start here" inside a section titled "Start here"
# reads, to something deciding what to fetch, as though the section were about
# the page. The label is only ever printed as that H2, so it names the group and
# leaves the name to the page.
ROOT_SECTION = "Overview"

# The pages in the build that no nav lists and llms.txt still does, after every
# section of the nav, under a heading of their own: source path → the title
# they are listed with. Each needs a line in DESCRIPTIONS like any other page.
#   style.md  /style/, the look of the site, linked from the footer only
OUT_OF_NAV = {"style.md": "Style"}
OUT_OF_NAV_SECTION = "This site"

# The summary, after the line under the H1. That line, the `>`, is not written
# here: it is mkdocs.yml's site_description, read in on_post_build, so this
# file does not repeat it. Material prints the same value as the meta
# description of the 404, which declares none of its own. The home's
# description, in docs/index.md's front matter, carries the same sentence, and
# nothing holds the two equal: change one, change the other.
SUMMARY = """\
The reference is a file in your repo, reviewed like any other change. The
answer is an exit code, so the same commands run in CI. There is no hosted
service that receives your payloads and no usage data collection: the runs
happen on your machines.

Every link below is the page's Markdown source. Drop the `.md` for the rendered
page — `/why.md` is `/why/`.\
"""

# ── what each page answers ───────────────────────────────────────────────────
# Keyed by the path under docs/, which for everything under product/ is the path
# tools/sync-docs.sh gives it. One line, no full stop needed at the end of a
# clause that is already a sentence, and never a restatement of the title: the
# title is in the link, this is the reason to open it.

DESCRIPTIONS: dict[str, str] = {
    # Overview
    "index.md": (
        "What digline is in one screen: the sentence, what `digline compare` "
        "prints, and the two things that will never be on the roadmap"
    ),
    "start.md": (
        "What a silent LLM regression is and why an ordinary test cannot see "
        "one, for a reader who has not met the problem yet — plus a short "
        "video of `digline compare` finding one"
    ),
    "why.md": (
        "Why an ordinary pass/fail test cannot see a quality regression — the "
        "same prompt scores 4 one morning and 3 the next, and the model moves "
        "under you — and what an approved baseline measures instead"
    ),
    "agents.md": (
        "What a coding agent can reach on each surface — MCP, the operator "
        "loop, pytest, the Action — and why none of them lets it promote a "
        "baseline"
    ),
    "comparison/index.md": (
        "Which question each family of tools answers — snapshot testing, "
        "observability, exploration, benchmarking, and regression testing "
        "against an approved baseline — and why the last one is digline's: "
        "did it get worse than what I approved? Links to a page per tool "
        "underneath"
    ),
    "comparison/promptfoo.md": (
        "What promptfoo does well — the prompt and provider matrix, its "
        "assertion library, `promptfoo redteam` — and where digline "
        "differs: a committed reference rather than a threshold, a noise floor "
        "measured per case, and a three-state verdict as the exit code"
    ),
    "comparison/deepeval.md": (
        "What DeepEval does well — its metric library, `assert_test` "
        "inside pytest, `Synthesizer`, DeepTeam — and where digline "
        "differs: the approved run is a committed file rather than an official "
        "run on Confident AI"
    ),
    "comparison/braintrust.md": (
        "What Braintrust does well — `Eval()`, experiments against a "
        "persistent baseline, Loop, hybrid self-hosting — and where "
        "digline differs: the same comparison, with the reference in git and "
        "no platform to run"
    ),
    "comparison/langsmith.md": (
        "What LangSmith does well — tracing, datasets and experiments, "
        "`evaluate()`, annotation queues, online evaluation — and where "
        "digline differs: one pre-deploy question, a committed reference and "
        "an exit code"
    ),
    "comparison/langfuse.md": (
        "What Langfuse does well — OpenTelemetry tracing, prompt "
        "management, batch evaluation over past traces, an MIT self-hosted "
        "core — and where digline differs: no platform at all, and the "
        "approval kept in git"
    ),
    "comparison/inspect-ai.md": (
        "What Inspect AI does well — `Task`, solvers and scorers, "
        "sandboxed execution, epochs and reducers — and where digline "
        "differs: an approved reference to regress against rather than a "
        "benchmark to score"
    ),
    "comparison/opik.md": (
        "What Opik does well — Apache-2.0 tracing, experiments, "
        "guardrails, the Agent Optimizer, a self-hostable platform — and "
        "where digline differs: a file in your repository instead of a backend "
        "to deploy"
    ),
    "about.md": "Who builds digline, under which licence, and where the code is",
    "style.md": (
        "The look of digline.dev: the colour tokens and what sage, terracotta "
        "and grey mean here, the two faces and their licence, the sizes, and "
        "how the bricks are drawn and checked"
    ),
    "contact.md": (
        "Where to write about digline: mail for questions, GitHub issues for "
        "bugs, the same address for security reports"
    ),
    # Handbook
    "handbook/index.md": (
        "What the nine chapters cover and the order to read them in — about "
        "evaluating an LLM feature, not about the tool: nothing here needs "
        "digline installed"
    ),
    "handbook/00-before-the-prompt.md": (
        "The four decisions that come before the prompt and decide whether an "
        "LLM feature can be measured at all, and what each one costs once the "
        "feature is in production"
    ),
    "handbook/01-what-you-are-shipping.md": (
        "Why a model call looks like a function and is not one, and what that "
        "costs you once it is in front of users"
    ),
    "handbook/02-cases.md": (
        "What a case is, why almost every team has a prompt and no cases, and "
        "how to have twenty of them by this afternoon"
    ),
    "handbook/03-ground-truth.md": (
        "Where the expected answer comes from when nobody gives you one, and "
        "why whether it can be collected is decided when you write the feature"
    ),
    "handbook/04-checks.md": (
        "How to turn an output into a verdict, and the rule that saves the most "
        "time: use a model to judge only what nothing else can"
    ),
    "handbook/05-the-judge.md": (
        "How to measure how often your judge disagrees with itself, and why "
        "that number has to exist before any score it produces can be read"
    ),
    "handbook/06-the-reference.md": (
        "Why a threshold is not a reference, and how to choose the one number "
        "you agree to be measured against"
    ),
    "handbook/07-maintenance.md": (
        "When to run the suite, what should make you look, and what to do the "
        "morning it turns red and you changed nothing"
    ),
    "handbook/08-for-teams-building-for-others.md": (
        "The two extra jobs a suite does when the LLM feature belongs to a "
        "client, and the one rule about their data that cannot be bent"
    ),
    # Docs
    "product/guide.md": (
        "How to work with digline end to end, in the order the problems arrive: "
        "a first suite, a baseline, the judge's noise, sampling, thresholds, "
        "and the comparison in CI"
    ),
    "product/metrics.md": (
        "Which metric to reach for, per assertion and per aggregate: what each "
        "one takes, what it produces, and how it misleads you if you are not "
        "looking"
    ),
    "product/calibration.md": (
        "Whether a judge can be believed, asked four ways in one suite: "
        "reviewed answers against a person's yes or no, calibration cases "
        "against a band on the scale, the aggregates against the labels, and "
        "repeated samples against the judge itself; each read in explain, the "
        "report or --json, and none a command of its own"
    ),
    "product/selection.md": (
        "How to test a system that selects items from its input: the offered "
        "set declared per case in a `suite.py`, and why an empty selection must "
        "never pass alone"
    ),
    "product/retrieval-gate.md": (
        "How to gate a retriever with no model: a target that returns the ids "
        "of the sections it found, exact checks, a reference and a comparison, "
        "at a cost of zero"
    ),
    "product/tools.md": (
        "How to detect a rewritten MCP tool description: a canonical "
        "`tools/list` dump declared as an artifact, and the stale dump that "
        "reads as a verification that happened"
    ),
    "product/agents.md": (
        "How to hold an agent whose path changes between runs: `Before`, "
        "`Never`, `Subsequence` and `MaxSteps` on its steps, a judged rubric on "
        "its email, and the noise measured over two live runs"
    ),
    "product/steps.md": (
        "Each check on an agent's path asked in turn of one refund that must "
        "wait for an approval: `Before`, `Never` under a condition, "
        "`Subsequence`, `ToolsCalled`, `MaxSteps` and `ToolCalledWith`, with "
        "the sentence each prints when the rule is broken"
    ),
    "product/declarative.md": (
        "How to write a suite as data in a `suite.toml` rather than a "
        "`suite.py`, and which suites should stay Python"
    ),
    "product/roadmap.md": (
        "What is being built next, as tracks and gates rather than dates, and "
        "the two things that will never be built"
    ),
    "product/changelog.md": "What changed for you in each release of digline",
    # Reference
    "product/api.md": (
        "What to import when writing a suite: what `digline.core` and "
        "`digline.run` export, the Judge protocols, and what an assertion "
        "returns"
    ),
    "product/diff.md": (
        "How to choose between two runs neither of which is a baseline \u2014 "
        "prompt A or prompt B, one model or another \u2014 with a report that "
        "names no reference and gates nothing"
    ),
    "product/explain.md": (
        "How to read one run back at length \u2014 what moved, against which "
        "measured interval, what differed underneath \u2014 from a command "
        "that states the facts and gives no advice"
    ),
    "product/log.md": (
        "How to tell whether the model behind your alias changed, read down the "
        "runs you already stored \u2014 what each side sent, what the provider "
        "said answered, and why most of that history is absence"
    ),
    "product/register.md": (
        "How to write down what a person decided about a comparison \u2014 "
        "accepted, rejected or unsure \u2014 where the reason goes, and why no "
        "agent and no schedule may record one"
    ),
    "product/rejudge.md": (
        "How to see what the same answers score under a changed judge, rubric "
        "or threshold without paying the target again, why that is a replay "
        "that declares itself rather than a cache, and why it cannot be promoted"
    ),
    "product/view.md": (
        "How to read your runs, the baseline and a comparison in a local "
        "browser UI over `.digline/` — stdlib only, no JavaScript, no state of "
        "its own"
    ),
    "product/migrate.md": (
        "How to bring stored runs and a baseline up to the schema version this "
        "release reads, and what a scan does with a document it cannot read"
    ),
    "product/delete.md": (
        "Removes a run and every replay chained from it across the tenant, "
        "leaves first, after a plan that refuses the run under the current "
        "baseline before anything is removed, and it removes documents from "
        "the store's directory rather than erasing them"
    ),
    "product/record.md": (
        "Keeps the calls an application makes to a model, where it makes "
        "them, in the shape a suite reads: digline.recorder.wrap around the "
        "provider's client, streamed and asynchronous replies included, an "
        "agent's turn as an episode and its steps read live, a switch per "
        "tenant with digline record on, off and status, digline record import, "
        "which lists the recordings grouped and writes the answers a person "
        "names with --good, --bad and --by into the file the suite's capture "
        "source declares, digline record compare, which shows a case's "
        "answers by setup, and the same on the local page of digline view, "
        "whose writes sit behind --allow-record"
    ),
    "product/proposing-a-suite.md": (
        "How a coding agent proposes a first suite by digline's method, with "
        "the proposing-a-suite skill of the Claude Code plugin or the same "
        "procedure in AGENTS.md: it reads the recordings and the reviewed "
        "answers, chooses the checks, writes the suite with a case it fails "
        "on, runs it once, and hands it over; it never marks an answer, "
        "promotes or imports, and the commit is the person's"
    ),
    "product/suggest.md": (
        "digline suggest writes a first suite into suite.proposed.toml, beside "
        "the suite or for one that does not exist yet: the checks every "
        "recording holds, limits from the runs or a marked placeholder, a "
        "counterexample and a calibration skeleton; it chooses no case, marks "
        "nothing, and no command reads the file until you copy its lines"
    ),
    "product/record-java.md": (
        "How a Java application records its calls to a model as digline "
        "recordings: two files copied into the project, a writer and a hook "
        "for the official OpenAI, Anthropic or Bedrock client, with a suite "
        "named per call and a turn kept as an episode; LangChain4j and "
        "Quarkus through digline record proxy instead"
    ),
    "product/record-node.md": (
        "How a Node application records its calls to a model through digline "
        "record proxy, with nothing installed in it: the base URL, the suite "
        "in a header and the episode in another, each line run by a CI job "
        "against the openai and Anthropic SDKs"
    ),
    "product/recording-format.md": (
        "The contract of a recording, the JSON file one call to a model is "
        "kept as: where a file goes, the smallest one, the fields a writer must "
        "write and the ones that are free, so that a program in another "
        "language writes a file the import, digline record compare and digline "
        "record status read like one digline wrote"
    ),
    "product/docker.md": (
        "What the official `ghcr.io/digline/digline` image contains and what it "
        "deliberately does not, which tag to pin in CI, and how to derive it "
        "for a suite with dependencies of its own"
    ),
    "product/mcp.md": (
        "How a coding agent reads a digline result and measures a new one over "
        "MCP, and why the server has no tool that promotes a baseline"
    ),
    "product/pytest.md": (
        "How to gate a pytest run on a digline comparison: one row per check, "
        "a suspension as a skip, and no provider call unless you ask for one"
    ),
    "product/repository.md": (
        "Where digline keeps its data in a repository with several instances: "
        "digline.toml declares the roots and the files each shares, a command "
        "climbs to the first .git to find it, --root wins and says so, and a "
        "shared file is recorded under repo:/ with the risk between instances "
        "stated"
    ),
    "product/github-action.md": (
        "How the digline GitHub Action gates a pull request: which exit codes "
        "are the verdict, which are digline's without being one, and which are "
        "not digline's at all; what each output means when it is empty; how to "
        "tell 1 from 2; and that this holds from v1.2.0"
    ),
    "product/operator.md": (
        "What an operator may decide alone \u2014 re-run, classify a draw from "
        "a drift, diff two candidates, all under a stopping rule declared "
        "before the first run \u2014 what it must escalate, why `promote` is "
        "absent from its surface rather than forbidden, and why the loop runs "
        "in your perimeter instead of as a service of ours"
    ),
    "product/security.md": (
        "digline's own threat model: the five surfaces an input can reach, "
        "why a suite file executing is a declared boundary rather than a "
        "gap, the six fixes of 0.7.1 and 0.7.2 and the published advisories, "
        "the delta-pass rule "
        "\u2014 and the attestations, pins and Scorecard run you can check"
    ),
    # Walkthroughs
    "product/walkthroughs/index.md": (
        "Five applications taken from the first recorded call to a gate, every "
        "step run: Java on Bedrock, Python with three prompts, Node, an IDE's "
        "agent over MCP, and an agent"
    ),
    "product/walkthroughs/java-quarkus-bedrock.md": (
        "How a Quarkus application calling Bedrock through the AWS SDK for Java "
        "is recorded, gets a first suite proposed, a person's yes and no, and a "
        "gate"
    ),
    "product/walkthroughs/python-three-prompts.md": (
        "How an application with three prompts becomes three suites and three "
        "verdicts, each gated on its own, and why there is no verdict of the "
        "whole application"
    ),
    "product/walkthroughs/node.md": (
        "How a Node service on the OpenAI, Anthropic and Bedrock SDKs is "
        "recorded, streams included, and taken to a proposed suite and a gate"
    ),
    "product/walkthroughs/from-the-ide-over-mcp.md": (
        "How the agent in an IDE takes an application's recordings to a suite "
        "and a gate through digline-mcp, while the person gives every yes and no"
    ),
    "product/walkthroughs/an-agent.md": (
        "How an agent's turns are recorded as episodes with their steps, and how "
        "a check on the order of its tools contradicts a person's yes at the gate"
    ),
    # Examples
    "product/examples/index.md": (
        "Every worked example by the question it answers, each a directory with "
        "its suite, its committed baseline and its CI job, and a whole product "
        "built on digline"
    ),
    "product/examples/prompt-first.md": (
        "How to tell whether an edit to a prompt made the answers better or "
        "only different, when there is no application around it yet"
    ),
    "product/examples/classifier.md": (
        "How to keep an LLM classifier under control: several samples per case "
        "and a majority, precision over the whole set as the gate, thresholds "
        "measured rather than chosen"
    ),
    "product/examples/rag.md": (
        "How to check that a RAG does not make things up, with the retrieved "
        "passages frozen into each case so the generator is what is measured"
    ),
    "product/examples/external-app.md": (
        "How to test an application digline cannot import — Java, Go, a shell "
        "script behind a socket: a body it can post and a field it can read back"
    ),
    "product/examples/langchain.md": (
        "How to tell what a LangChain upgrade changed, with digline importing "
        "the chain and calling it in process: no server, no HTTP, no port"
    ),
    "product/examples/langgraph.md": (
        "How to gate a LangGraph agent on what it did rather than what it "
        "said: which tools it called, in what order, and with which arguments, "
        "with the tools executing for real and the model scripted so CI needs "
        "no key"
    ),
    "product/examples/llamaindex.md": (
        "How to tell whether a LlamaIndex RAG still answers from the right "
        "page, with retrieval running on every run instead of frozen into "
        "the cases"
    ),
    "product/examples/langchain4j.md": (
        "What to put in the repository of a LangChain4j service — Spring Boot "
        "or Quarkus — when the endpoint and not the framework is the contract"
    ),
    "product/examples/quickstart-toml.md": (
        "How a team that writes no Python gates a prompt in CI: a `suite.toml`, "
        "a `cases.json`, and no code at all"
    ),
    "product/examples/mcp-tools.md": (
        "One added clause in a tool description, no name or schema changed, "
        "and the tool stops being called — the tools/list dump declared as an "
        "artifact so the run says why"
    ),
    "product/examples/support-agent.md": (
        "A support agent with a real model and five fake tools: no refund "
        "while an approval is pending, the email judged, and a replay of the "
        "model's recorded turns that refuses a request it does not hold"
    ),
    "product/examples/operator.md": (
        "The operator loop assembled: a suite re-run on a schedule within a "
        "declared stopping rule, a draw told from a drift, a three-layer alert"
    ),
    # Decisions
    "product/adr/index.md": (
        "Every architecture decision behind digline, oldest first, each with "
        "its status and the date it was taken, and nothing deleted when a "
        "decision changes"
    ),
    "product/adr/0001-verdict-not-score.md": (
        "Why an assertion produces a three-state verdict rather than a bare "
        "score, and why the comparison against the baseline lives in the core"
    ),
    "product/adr/0002-three-worlds-and-where-the-data-lives.md": (
        "Where each kind of data lives across the developer's, the "
        "consultancy's and the customer's world, so that no customer's payload "
        "leaves its own"
    ),
    "product/adr/0003-artifacts-travel-only-when-the-suite-says-so.md": (
        "Why a run records the verdicts and the commit but not the prompt that "
        "produced them, and which files a suite can ask to store"
    ),
    "product/adr/0004-every-plugin-is-a-target-and-a-judge.md": (
        "Why every provider plugin ships both sides — the system under test and "
        "the judge that evaluates it — and the core implements neither"
    ),
    "product/adr/0005-the-configuration-of-the-system-under-test.md": (
        "How a run records the system under test — the model sent and the one "
        "the provider reported, temperature, token cap — beside `config_hash` "
        "rather than inside it, with perimeter fields withheld at a boundary"
    ),
    "product/adr/0006-repeated-samples-and-the-noise-floor.md": (
        "Why a case is run more than once, and why a drop is a regression only "
        "when it clears the noise floor those samples measure — the fix for a "
        "tool that cries wolf on its own measurement error"
    ),
    "product/adr/0007-the-declarative-suite-format.md": (
        "What the TOML suite format can express, where it stops and Python "
        "takes over, and why both forms build the same objects and share one "
        "baseline"
    ),
    "product/adr/0008-the-two-run-report.md": (
        "Why \"should I switch?\" is a different question from \"did it get "
        "worse?\", and why the report that answers it names neither run the "
        "reference and never gates a pipeline"
    ),
    "product/adr/0009-boundary-semantics.md": (
        "One rule for every limit \u2014 compared at the precision the document "
        "stores, and inclusive \u2014 and why a threshold met exactly must pass "
        "while a delta must not be decided by a residue nobody can see"
    ),
    "product/adr/0010-per-group-aggregates.md": (
        "Why an aggregate over the whole run hides a class that is broken, and "
        "how a suite splits one by a variable its cases already carry without "
        "losing the noise floor"
    ),
    "product/adr/0011-the-mcp-server.md": (
        "Why the MCP server has no tool that promotes a baseline \u2014 an "
        "absence, not a refusal \u2014 and what a run projected for an agent "
        "may and may not carry"
    ),
    "product/adr/0012-the-reading.md": (
        "Why the command that reads a run back at length states no advice and "
        "quotes no judge, and why the facts it is built from are a type that "
        "cannot hold a payload rather than a filter that drops one"
    ),
    "product/adr/0013-the-pytest-plugin.md": (
        "Why a pytest row is one check and not one case, why comparing is the "
        "default and running is a flag that refuses under --collect-only, and "
        "why there is no way to promote a baseline from a green test run"
    ),
    "product/adr/0014-what-may-ride-a-schema-bump.md": (
        "Why a field may ride a schema bump only if it leaves `config_hash` "
        "alone, migrates without inventing a value and widens nothing that "
        "travels — and why a document now says which digline wrote it"
    ),
    "product/adr/0015-the-recorded-output-and-the-declared-re-judge.md": (
        "Why the model's answers are recorded only on opt-in and released by "
        "no `Disclosure`, why a re-judge is a replay that declares itself "
        "rather than a cache, and why a replay can never become the baseline"
    ),
    "product/adr/0016-the-canary-case.md": (
        "How a suite notices that the model behind an alias changed when the "
        "provider says nothing: a case kept out of every metric that stops "
        "the pipeline when it moves beyond its noise, in either direction"
    ),
    "product/adr/0017-the-journal-and-the-resumed-run.md": (
        "How a run killed mid-flight is finished rather than paid for again: a "
        "per-case journal that holds nothing the run file would not, a "
        "`--resume` refused unless every fact the run asserts is true of both "
        "halves, and why the resumed run carries no marker and no schema bump"
    ),
    "product/adr/0018-the-recorded-trajectory-and-the-agent-under-test.md": (
        "Why a suite that judged an agent's tool calls could never be "
        "re-judged, and what it cost to close that: the trajectory recorded "
        "beside the answer it belongs to, arguments that are payload and never "
        "travel, and a check for the right tool asked the wrong question"
    ),
    "product/adr/0019-the-reasoning-operator.md": (
        "How the operator loop exercises a judgment somebody wrote down: a "
        "`[policy]` in `operator.toml` the agent may not edit, a decision that "
        "names the clause it applied and the policy's digest, clauses that may "
        "hold a cycle but never wake one, three floors none may lower, and an "
        "append-only journal where every hold is written"
    ),
    "product/adr/0020-the-reading-across-runs.md": (
        "How `digline log` reads the story of an alias down a suite's stored "
        "runs: a roll is only the same sent model answering as a different "
        "recorded one, seven absences each with its own sentence, a replay that "
        "asked the target nothing, a row with no score by type, and the MCP "
        "surface growing once to eight tools with `explain` beside it"
    ),
    "product/adr/0021-the-register.md": (
        "How a person's decision about a comparison is kept: `digline register` "
        "with a mandatory accepted, rejected or unsure, one committed line of "
        "counts and keys per disposition, the reason in the commit message, "
        "absent from the MCP, and one retention rule for both ledgers"
    ),
    "product/adr/0022-the-declared-price.md": (
        "How a suite prices an OpenAI-compatible aggregator, a gateway or a "
        "self-hosted model: `[target.pricing]` with four per-million rates, a "
        "declared price that wins over the plugin's list and enters "
        "`config_hash`, rates withheld at a named endpoint as a declared latch, "
        "and `promote --target` so a multi-target suite names what it signs"
    ),
    "product/adr/0023-capture.md": (
        "How `digline capture` would turn what a person did with a model's "
        "answer into a committed case: a source declared in code, explicit "
        "labels only, cases proposed by pattern and elected by a person, an id "
        "generated from the input, and a declared regime for the payload"
    ),
    "product/adr/0024-the-judge-as-an-instrument.md": (
        "How the judge is measured rather than trusted: read the rendered judge "
        "prompt before re-running anything, a calibration case with a written "
        "answer whose score outside its declared band exits 2 with no baseline, "
        "`judge_samples` never reported without that result, and two readings "
        "printed without thresholds until data sizes them \u2014 the share of "
        "judged scores at exactly 0 or 1, and the run-to-run range"
    ),
    "product/adr/0025-the-tokens-and-the-bill.md": (
        "What a run cost, recorded instead of thrown away: token counts had "
        "never reached any document and the judge's spending had never reached "
        "one at all, so run-level totals now stand on every run \u2014 target "
        "and judge kept apart, because one is the thing measured and the other "
        "the instrument \u2014 with per-call counts only where the suite "
        "already records answers, a `counted` that admits when a total covers "
        "part of the run, and the totals crossing a boundary while the per-call "
        "counts do not"
    ),
    "product/adr/0026-the-thinking-a-model-charged-for.md": (
        "The output tokens nobody reads, told apart from the ones they do: a "
        "model that reasons before it answers is billed for both, so a reply "
        "now records how many of its output tokens were thinking \u2014 a "
        "breakdown of a count already paid for, never added to it, which is "
        "the inverse of the cache-write case it will be mistaken for \u2014 "
        "with not-reported kept distinct from a measured zero, a reply "
        "claiming more thinking than output refused rather than clamped, and "
        "any unreported side making the total unreported"
    ),
    "product/adr/0027-the-run-reconciles.md": (
        "Whether a run recorded an answer to every question it asked: the "
        "driver reads its own dispatch back \u2014 a suspended case asked "
        "nothing, a calibration case its one check, every other case every "
        "assertion \u2014 and records each gap as an errored verdict naming "
        "the case and the check, so the run exits 2, cannot be promoted and "
        "says it is not a regression; with what no count can see, an exception "
        "the user's own code caught, stated rather than claimed"
    ),
    "product/adr/0028-the-rules-that-moved.md": (
        "What moved on the suite side when config_hash changes: every "
        "threshold, tolerance, sample count and aggregate gate named by value "
        "and by direction \u2014 loosened, tightened or merely changed \u2014 "
        "derived from the two stored runs rather than recorded, so no schema "
        "moves and every baseline ever written is readable by it; reported and "
        "never gated, because promotion is where a human signs a lowered bar"
    ),
    "product/adr/0029-the-artifact-that-must-not-drift.md": (
        "How a file that is the thing under test becomes a control: the suite "
        "names the paths that must not drift, the run records them, and a "
        "named path whose digest moved exits 2 \u2014 never folded into worse, "
        "because a changed input is not a regression; not an assertion, "
        "because an expected digest would reach config_hash and unpromote "
        "every baseline the moment the file moved; and a pin a redaction left "
        "uncheckable is counted and named rather than passed, because a "
        "control that goes quiet when it cannot run is worse than none"
    ),
    "product/adr/0030-the-configuration-an-application-reports.md": (
        "Which fields of a configuration an application reports over HTTP are "
        "measurements and which are the end company's perimeter: the rule that "
        "lets a plugin's model travel rests on the suite having been reviewed, "
        "and over HTTP the measured party writes every field, so the partition "
        "is unavailable rather than merely narrow; withholding the names would "
        "make them invisible without making them trustworthy and would cost "
        "the log its rows; the proposal is that the suite declares the system "
        "it expects and a reported configuration that contradicts it is "
        "refused, which restores the review the rule depends on"
    ),
    "product/adr/0031-the-reference-promote-replaces.md": (
        "Why promote refuses a baseline that moved since the comparison: the "
        "person names the reference being replaced with --replacing KEY or "
        "none, because a key recorded in the run document would be the wrong "
        "fact (the baseline at measure time, not the one compared against); "
        "compare prints the key so it can be carried; there is no force flag, "
        "because re-running the offline comparison costs one command; and the "
        "refusal names both keys, so replacing a moved reference is never "
        "silent, though a copied key still makes it possible"
    ),
    "product/adr/0032-the-second-path-to-an-absent-tool.md": (
        "Why a guarantee stated about one surface is a claim about every "
        "surface: the MCP has no promote tool, the hook matches the promote "
        "subcommand and the skill forbids the command, yet digline view "
        "serves POST /promote, so all three defend the decision by keying on "
        "a name and the act arrives through a fourth word; view therefore "
        "refuses promotion by default with --allow-promote to enable it, "
        "because an opt-in guarantee is one nobody has and the costs are "
        "asymmetric; the refusal is an absence in both places a caller looks, "
        "no button and no route, never a 403 that would imply a someone who "
        "may; the hook leaves bare view alone and watches the flag, which is "
        "the promote decision made ambient; and migrate, which also rewrites "
        "the committed baseline, is ruled by a condition rather than a "
        "permission, allowed for as long as every migration step is required "
        "to write nothing semantic"
    ),
    "product/adr/0033-the-server-that-promotes-for-one-browser.md": (
        "Why the flag that lets digline view promote cannot say who is asking: "
        "a person's flagged server answered a POST with no Origin from any "
        "process of the same user, an agent's shell included, and the hook "
        "never saw it; so the flagged server mints a launch key per start, "
        "held in memory, never written and never configurable, hands it to "
        "one browser as a cookie through the address it prints, never renders "
        "it in a page, and refuses a POST without it with a 403, because on "
        "that server somebody may promote while on the default server nobody "
        "may and the route stays a 404; the key is not a second control, and "
        "the world-2 version of the question is left to its own records"
    ),
    "product/adr/0034-the-store-outside-and-the-reference-that-names-nothing.md": (
        "Where each artifact lives once the cases may not leave the company "
        "that owns them, and what may cross back: the store, the cases and the "
        "full reference inside that perimeter, and in the software house's "
        "repository two things only — the key linking a commit to the "
        "reference it was judged against, and a projection of that reference in "
        "which every string that is not digline's own vocabulary is a token or "
        "absent, with an unclassified field refused rather than filtered, "
        "because “no string crosses” is checkable and “no "
        "dangerous string crosses” has to know which ones are; why a token "
        "and not an index or a digest, what the gate still exits on with no "
        "names in the file, and what it does not claim — six routes carry "
        "text out of a redacted document today, a name inside an integer under "
        "a declared key crosses every filter, so a green says no string rather "
        "than no content"
    ),
    "product/adr/0035-the-record-of-a-deletion.md": (
        "Where the fact of a removal is kept once the store can delete: two "
        "ledgers per tenant at the data owner's side, one of row removals and "
        "one of run removals, each written only by appending, apart from the "
        "data's backups at a path the owner configures, and each declaring its "
        "tenant and kind so that a writer refuses another's; an entry carries a "
        "removed row's token, who decided with its kind and source, and whether "
        "the token was handed out for a commit, or a removed run's timestamp, "
        "and when, never what was removed or who asked, and says the row was "
        "removed from this store rather than that the data no longer exists; "
        "no digest in an entry, because a config_hash was measured recoverable "
        "in seconds from a known template; immutability comes from the owner's "
        "storage and the ledger declares what it was told, its period "
        "included; retention is mandatory with no default; where a tenant "
        "declares no ledger nothing is written and it is said out loud; nothing "
        "in digline reads it; and it reduces, without removing, what a restored "
        "backup plus the ledger of rows reveals"
    ),
    "product/adr/0036-the-name-table-and-the-process-that-owns-it.md": (
        "The rules that make the name table work: one table per tenant and "
        "suite at the data owner's side, outside the store's API, which digline "
        "is handed as two callables and never opens; a token is 128 random "
        "bits in 22 characters with no scope, so it is never minted twice and "
        "finds nothing in the wrong tenant's table; the token alone is the key "
        "and the kind a check; tokens are stable per suite and the run key "
        "joins nothing, so removing a run removes no row; look-up-or-mint is "
        "keyed by kind and text and atomic because one process owns the table "
        "and runs its three writers; a resolver refuses a document in which no "
        "token resolves; and erasure is assisted, showing the cases with every "
        "row beside them"
    ),
    "product/adr/0037-the-review-interface-and-the-election-recorded-where-the-text-is-not.md": (
        "Capture where the text is the end company's: an expected written at "
        "review can become a case, kept in the gate and out of the aggregate "
        "accuracy; either party's person elects at a served page at the data "
        "owner's side, and the election records which party, with who attested "
        "it; opening that page is a disclosure for the software house's person; "
        "the software house records one line per elected case, a token and a "
        "date, never a word of the text; ADR 0023's two invocations give way to "
        "the page, whose specification is everything they protected: no "
        "ranking, no pre-selection, two per pattern, no elect-all; and the hash "
        "of an input never leaves, while the token that does rests on the name "
        "table"
    ),
    "product/adr/0038-the-projection-of-a-run-nobody-promoted.md": (
        "Projecting a run for a served page: ADR 0034's refusal to start from "
        "anything but a promotion narrows to the committed file, because its "
        "reason is to keep a non-reference out of a commit and a served page "
        "commits nothing; a served projection carries what a projected "
        "reference carries, plus a response count and digline's own "
        "vocabulary; rebuilding a run from a comparison stays refused, "
        "comparing two projections from one table is permitted, tokenising a "
        "comparison made in clear is left open; and serving a page writes the "
        "name table, which ADR 0036 is owed"
    ),
    "product/adr/0039-disclosure-on-request.md": (
        "Disclosure on request: the software house asks to see one case in "
        "clear and sees it; the end company does not authorise case by case, "
        "because a permission needs somebody available when it is needed; the "
        "control moves from permission to a trace that names a person, with "
        "the kind of who signed, a person or a machine, and the source of "
        "their identity, which says which register the name comes from and "
        "not whether the client can withdraw it; the reason is required, with "
        "a default computed where the data is; three problems named: the "
        "default has no subject at review, each disclosure hands over the "
        "case's own row of the name table and never a shared one, and payload "
        "crosses with no declaration in code, a crossing ADR 0046 squares "
        "with the rule that the payload stays where it is born"
    ),
    "product/adr/0040-a-runs-key-and-the-two-answers-the-store-gives.md": (
        "A run's key had two answers: the stored file's name, which the store "
        "lists and reads by, and key_of(created_at, config_hash), which the "
        "store writes under and every recorded key carries; three symptoms of "
        "a file renamed by hand, measured; three options priced, and one "
        "chosen: the store refuses a file whose name is not its key_of, "
        "checked when it lists runs and before the schema, so one badly named "
        "file does not stop latest for a whole suite; a copy is told from a "
        "rename, latest never claims a file it left out was newer, the repair "
        "is a refusal that explains, and a renamed file is a defect"
    ),
    "product/adr/0041-the-exit-code-of-a-failure-nobody-anticipated.md": (
        "A failure the command line did not translate exited 1, which means "
        "worse, from gates that measured nothing and from readings that never "
        "gate; a fifth exit code, 70, for a failure nobody anticipated, printed "
        "with its traceback; three refusals that reached the same path moved "
        "to 64 instead; and a suite that raises while it loads, refused with "
        "the line that raised, classified by who raised it"
    ),
    "product/adr/0042-the-two-boundaries-of-an-artifact.md": (
        "A suite could declare any readable file as an artifact and send it "
        "across a boundary under one flag; a file outside the perimeter is now "
        "never read, and one under .digline or .git, at any depth and in any "
        "case, refuses the command where its text would leave the run: the "
        "redacted report, the MCP and promotion"
    ),
    "product/adr/0043-a-message-digline-did-not-write.md": (
        "An exception's message written by the suite, its application or a "
        "library can quote a case's data, so it is payload: the frame that "
        "raised it decides who wrote it, through every wrap and whatever its "
        "type, and an agent receives the type, the location and the command "
        "that prints the traceback without the message"
    ),
    "product/adr/0044-the-run-delete.md": (
        "A sixth store method removes a run, its journal legs and every replay "
        "chained from it across the tenant, leaves first, after a plan that "
        "refuses before anything is removed: the run under the current "
        "baseline, a file whose key cannot be verified, a directory that cannot "
        "be read. No MCP tool carries it, and it is not an erasure"
    ),
    "product/adr/0045-one-declared-path-resolved-once.md": (
        "A declared path is resolved once, by whoever opens the file, and is "
        "reported already resolved, so read_artifacts no longer resolves what "
        "a target has opened, and a path is anchored to the suite only where a "
        "suite is necessarily present: it closes the divergence of path, not "
        "the divergence of time, so the text recorded is still not established "
        "to be the text sent"
    ),
    "product/adr/0046-a-widening-is-a-declared-class.md": (
        "A widening of what crosses a boundary is a class declared in reviewed "
        "code, and a recorded act, a person and a reason at a page, selects an "
        "instance within a declared class and is never a widening, so a "
        "disclosure on request does not amend fixed decision 9; a flag verifies "
        "one property of a document's form, and a declared source is verified by "
        "nobody"
    ),
    "product/adr/0047-what-a-case-in-clear-contains.md": (
        "A case in clear is a class declared in reviewed code: it never holds "
        "the judge's reason, the case's metadata, the recorded answers or the "
        "run's input; it resolves the case's own rows and never a shared one; "
        "and a captured case's input and its answers are shown at a page served "
        "at the data owner's side and carried by no document, --json or MCP "
        "response"
    ),
    "product/adr/0048-the-versions-a-suite-holds-and-the-one-in-force.md": (
        "A suite's store holds every version it has received and declares one "
        "in force; there is one pointer per (tenant, suite), state of the store "
        "behind the ResultStore protocol, and moving it is a promotion that "
        "leaves the baseline as it is; the pointer names a version by its "
        "declared string and carries no digest; the versions sit inside "
        ".digline/<tenant>/ as versioned documents, never an overwritten copy, "
        "and can be listed without loading a suite"
    ),
    "product/adr/0049-a-run-that-judged-nothing-does-not-pass.md": (
        "A run in which none of the cases its suite measures was judged exits "
        "2 and is never promoted, and a suite of canaries and calibration "
        "cases only is judged by them; an errored aggregate beside judged cases "
        "moves no exit code; a suspension never fails a case and does not pass a "
        "run; pytest-digline does not end a session green where digline does "
        "not exit 0, and ends it at 1 because pytest's 2 means interrupted"
    ),
    "product/adr/0050-the-noise-floor-compares-a-range-with-means.md": (
        "The noise floor is to measure a movement of means against the "
        "dispersion of the mean of the judged samples, not against the range "
        "of single samples, so that it narrows as K grows; it is to apply only "
        "where a check declares it, and a check that declares none is to be "
        "decided by its tolerance alone; and the change is a break: a check "
        "with tolerance 0 and a baseline that is not unanimous will report "
        "movements it used to call unchanged"
    ),
    "product/adr/0051-a-pinned-path-the-run-no-longer-records.md": (
        "A pin the reference held and the judged run does not hold is to be "
        "reported and to move no exit code; a pinned file with no reference "
        "value is to be reported as unchecked in its own right, and to move "
        "none either; and the two together, a pinned path the judged run no "
        "longer records beside a pinned file with no reference value, are to "
        "exit 2, because a rename and a removal cannot be told apart there and "
        "one of them loses the guarantee"
    ),
    "product/adr/0052-a-suite-loaded-again-reads-its-application-again.md": (
        "What digline put in place for a suite's scope is to be taken out "
        "before it loads a suite again in the same process: the modules that "
        "resolved in the suite's directory and the suite's own module, the "
        "directory on sys.path, the path hook, the importer cache entry and "
        "_scoped, and nothing it did not insert; a name in that scope already "
        "loaded from an origin digline did not load is to be named as "
        "modules_unchecked, not refused, and read in the comparison's headline "
        "from the judged run only, moving no number"
    ),
    "product/adr/0053-promote-refuses-a-pin-nobody-named.md": (
        "A promotion is to be refused while a pinned file drifted or a pin lost "
        "its path against the baseline it replaces, whatever the exit code, "
        "unless --accepting-pin names exactly the paths implicated; the causes "
        "of exit 2 are written once, in core, and read by exit_code and by the "
        "promotion's write step, after condition 8"
    ),
    "product/adr/0054-the-names-a-server-lets-out.md": (
        "digline-mcp is to require at start a declaration, clear or project, "
        "with no default; under project every tool's response and refusal "
        "carries tokens where it carries names, from the name table's two "
        "callables named by --name-table, a gate fails closed on a string it "
        "does not classify, and tenant and suite stay in clear; a minor, "
        "digline-mcp 0.7.0"
    ),
    "product/adr/0055-a-migration-step-that-renames.md": (
        "a migration step that renames a stored key carries the value "
        "unchanged, finds it by its position in the schema, leaves an absent "
        "key absent, refuses a document with both names, removes the old name, "
        "runs forward only, and owes a gate that reads every step by its "
        "declared nature; proposed, nothing built"
    ),
    "product/adr/0056-a-migration-step-that-transforms.md": (
        "a migration step that transforms reads declared paths and writes one "
        "of a new shape at a path it read; when the old value does not "
        "determine the new one it refuses by name and writes no default, every "
        "document ends transformed, refused or outside its declared domain, it "
        "runs forward only, and it owes a gate; proposed, nothing built"
    ),
    "product/adr/0057-the-replay-reads-the-trajectory-the-live-run-read.md": (
        "the run document keeps a reply's finish and its tool names beside its "
        "tool calls, written when the target reports them and absent where it "
        "did not, so a replay judges the trajectory the live run judged; "
        "schema 23, with a step that writes nothing; accepted, built in 1.1.1"
    ),
    "product/adr/0058-the-recorder-a-call-recorded-where-the-application-makes-it.md": (
        "a call to a model is recorded where the application makes it, in three "
        "compartments, case, setup and response, under the tenant it was made "
        "for; each call site names its suite, the recorder is off by default and "
        "switched on outside the code, an import refuses another tenant's "
        "recording, and a recording carries a version of its own; accepted, "
        "built in 1.1.1, except the rich import's sampling by output"
    ),
    "product/adr/0059-a-reviewed-answer-a-grouped-listing-a-source-as-data.md": (
        "the yes or no a person gives at the import of recordings makes a "
        "reviewed answer, not a case's label; a yes becomes an expected only "
        "where the suite declares it, the listing groups and counts and never "
        "ranks or proposes, and a suite can declare its source as data; "
        "accepted, built in 1.1.1"
    ),
    "product/adr/0060-the-steps-of-a-trajectory-live-recorded-and-collected.md": (
        "one function makes the steps of an agent's trajectory, read live as "
        "the response's steps, collected from every call a target makes and "
        "recorded in the run document, with four assertions on their order "
        "and their number; accepted, built in 1.1.1"
    ),
    "product/adr/0061-a-local-page-whose-views-other-packages-may-extend.md": (
        "digline view becomes a local page over .digline/ that reads the "
        "recordings, compares a case across setups and writes two things, the "
        "recorder's switch and an imported case, only behind --allow-record "
        "and the launch key; on loopback alone, nothing inline under a strict "
        "policy, and views from other packages read-only; accepted, built in "
        "1.1.1"
    ),
    "product/adr/0062-the-recorder-out-of-process-and-in-other-processes.md": (
        "an application not written in Python is recorded through three doors "
        "and one format: digline.recorder.wrap in a Python process, digline "
        "record proxy on 127.0.0.1 between an SDK and its provider, and an "
        "interceptor copied into the project, Java in 1.1; each writes the same "
        "recording, a public contract with its own version, and everything "
        "downstream reads it unchanged; accepted, the recording's input and the "
        "format contract built"
    ),
    "product/adr/0063-suggest-a-first-suite-proposed-and-never-marked.md": (
        "digline suggest proposes a first suite in suite.proposed.toml, a file "
        "no command reads: the checks every recording holds, limits from the "
        "runs or a marked placeholder, a counterexample and a calibration "
        "skeleton; it chooses no case and marks no answer; accepted, built "
        "without the model that would draft the rubric"
    ),
    "product/adr/0064-a-runs-cost-estimated-before-and-capped-during.md": (
        "before the first call digline run reads what the suite's newest run "
        "spent per case and says it as an estimate, since nothing can bound a "
        "run's cost in advance; --max-cost stops a run between two cases once "
        "what it measured is above the ceiling, exit 2, resumable; accepted, "
        "built"
    ),
    "product/adr/0065-a-case-excluded-at-promotion-and-the-cases-a-run-was-made-with.md": (
        "digline promote --exclude CASE --by NAME leaves a case the suite no "
        "longer declares out of a reference, recorded in it and said by "
        "compare; promote refuses a run whose case ids differ from the "
        "suite's, read beside config_hash and never inside it; accepted, "
        "built"
    ),
    "product/adr/0066-the-state-of-a-suite-and-a-review-one-answer-at-a-time.md": (
        "digline view gains a page that says a suite's state whole, from the "
        "functions its commands call, and a review of recorded answers one at "
        "a time, each press writing one answer through the path record import "
        "takes, behind --allow-record and the page's key; accepted, built in "
        "1.3.0"
    ),
    "product/adr/0067-calibrating-the-judge-against-a-person.md": (
        "How a judged suite is calibrated against a person: answers judged "
        "first, reviewed blind, compared check by check, corrected one round "
        "at a time on the reviewed answers alone, and tested on a held-out "
        "set; a contradiction accepted at promotion only where the judge's "
        "samples split, and at_least for k of n; accepted, built in 1.4.0"
    ),
    "product/adr/0068-a-judge-set-up-in-the-suite-toml.md": (
        "A judge in a suite.toml may be a table of model, max_tokens, "
        "temperature and pricing, and the digest of its instruction is "
        "recorded per kind of judge; accepted, the digest per kind of judge "
        "built in 1.3.0, the table in 1.4.0"
    ),
    "product/adr/0069-an-expectation-per-case.md": (
        "Three ways a hand-written case could declare what a check expects of "
        "it, a needle or a rubric read by a key's name, and the one "
        "recommended; accepted, built in 1.5.0"
    ),
    "product/adr/0070-the-perimeter-and-the-root.md": (
        "Four ways to let a suite record a file its root does not hold, and to "
        "find a store below the repository's top, and the one recommended; "
        "accepted, built in 1.5.0"
    ),
    "product/adr/0071-the-commands-that-do-not-measure-and-the-target.md": (
        "Three ways to spare the commands that do not call a target the cost "
        "of a suite.py that builds it at import, and the one recommended: the "
        "remedy said where a suite is written and when a load was slow; "
        "accepted, built in 1.5.0"
    ),
    "product/adr/0072-promoting-a-case-that-does-not-pass.md": (
        "Three ways to stop a reference promoted from a failing run from "
        "making those failures the norm, and to keep a declared case out of "
        "the reference, and the one recommended: a warning at promote, a fact "
        "compare reads from the reference, and --exclude widened; accepted, "
        "built in 1.5.0"
    ),
    "product/adr/0073-the-cost-of-a-series-of-runs.md": (
        "Three ways to read and cap what the runs toward one measurement cost "
        "together, and the one recommended: a series named on each run, its "
        "spend read in where, explain and the state page, and a ceiling that "
        "gives a run what the series has left; accepted, built in 1.5.0"
    ),
    "product/adr/0074-reviewed-answers-after-a-setup-changed.md": (
        "Three ways to review again, after a setup changed, the questions "
        "whose reviewed answers the earlier setup gave, and the one "
        "recommended: record import --carry, which carries the question and "
        "its held-out membership and never a verdict; accepted, built in "
        "1.5.0"
    ),
    "product/adr/0075-the-distance-between-two-outputs-measured-and-deferred.md": (
        "Seven distances between two outputs with no judge and no network, "
        "measured on the examples' own outputs: on free text a case's samples "
        "are as far apart as two cases, so nothing is built, and the record "
        "names the two conditions that reopen it; accepted as a deferral, not "
        "built"
    ),
    "product/adr/0076-a-partial-measurement.md": (
        "A few cases and a sample count chosen at launch with run --case and "
        "--samples, written as a partial measurement that promote and compare "
        "refuse, diff reads, and --run latest steps over; accepted, built in "
        "1.7.0"
    ),
    "product/adr/0077-named-timings-inside-a-sample.md": (
        "Timings a target reports by name inside a sample, the names the suite "
        "declares summarised on the run and kept by the reference, compared in "
        "compare and diff, and gated through LatencyBudget(timing=); accepted, "
        "built in 1.7.0"
    ),
    "product/adr/0078-the-aggregate-over-the-cases-both-runs-judged.md": (
        "The five shipped aggregates recounted on the cases both runs judged "
        "when a suite grew or a case went unjudged, from a case's label and "
        "group and an aggregate's over; a check of your own said, not "
        "computed; accepted, built in 1.7.0"
    ),
    "product/adr/0079-what-the-person-rejected-from-a-proposal.md": (
        "suite.rejected.toml beside the suite, written by the person: digline "
        "suggest proposes no check rejected there with the same parameters, "
        "marks one whose parameters moved, and never quotes a reason; "
        "accepted, built in 1.7.0"
    ),
    "product/adr/0080-schema-train-26.md": (
        "Schema 26 and journal format 4 for 1.7.0: every key the train "
        "carries, a migration step that removes a per-case tolerance of 0, "
        "OUTPUT_VERSION 8 with the aggregate recount, and the order of three "
        "pull requests; accepted, built in 1.7.0"
    ),
    "product/adr/0081-launch-and-a-proposals-numbers-changed-from-the-page.md": (
        "digline view --allow-run: a partial measurement launched from the "
        "page, with the planned calls typed back and a ceiling the page "
        "cannot raise; then a proposal's numbers changed and measured beside "
        "the suite; accepted, the launch (Part A) built in 1.7.0, the "
        "proposal's numbers (Part B) waiting for schema train 27"
    ),
    "product/adr/0082-the-register-from-the-page-the-command-not-the-write.md": (
        "the comparison page shows digline register for each disposition, "
        "none chosen, and writes nothing; register refuses a partial "
        "measurement; accepted, built in 1.7.0"
    ),
    "product/adr/0083-rejudging-another-suites-recorded-answers.md": (
        "rejudge --from-suite judges a run of another suite of the same "
        "tenant, cases paired by id and the target checked, and records where "
        "the answers came from; accepted, not built"
    ),
    "product/adr/0084-not-recorded-and-declared-empty.md": (
        "an empty promotion time, configuration or count of a judge's calls "
        "is read as not recorded unless something declared it; accepted, not "
        "built"
    ),
    "product/adr/0085-schema-train-27.md": (
        "schema 27, journal 5 and output 9 in one release: the keys of ADR "
        "0081, 0083, 0084, 0088 and 0089 and of a round on the reviewed "
        "answers, one migration step that writes nothing, and the order of the "
        "pull requests; accepted, not started"
    ),
    "product/adr/0086-checking-a-reference-without-its-run.md": (
        "digline reference holds the committed reference against the suite in "
        "force from its document alone, where its run is not in the store, and "
        "says what it could not ask; accepted, not released"
    ),
    "product/adr/0087-what-a-program-reading-a-store-may-rely-on.md": (
        "What a program that reads a store may rely on: a journal's process "
        "id and host, the fields of diffed and not its text, a declaration "
        "that may gain sets, and two run --json documents that carry no run; "
        "accepted, not released"
    ),
    "product/adr/0088-the-judges-time-and-a-runs-duration.md": (
        "A run records its duration, its target's time and its judges' time, "
        "and each case's judges' time, kept by the reference; a resumed run is "
        "byte for byte the uninterrupted one less those keys; accepted, not "
        "built, the legs of a resumed run held"
    ),
    "product/adr/0089-a-target-that-declares-it-replays-captured-answers.md": (
        "A target declares that it replays captured answers, and a run whose "
        "answers were given before it, by such a target or by a suite with no "
        "target, says so and is compared only with its own kind; accepted, not "
        "built"
    ),
    "product/adr/0090-what-a-checks-noise-floor-says-about-its-own-false-alarms.md": (
        "Each check with a noise floor states how often it is reported worse "
        "when nothing changed and the smallest drop it reports, and the run "
        "states how many such false alarms to expect; accepted, not released"
    ),
    "product/adr/0091-a-rule-held-at-each-step-against-a-state.md": (
        "EachStep holds a rule at each step of an agent's path against a state "
        "computed from the steps before it, such as an authorisation still "
        "valid; accepted, not released"
    ),
    "product/adr/0092-not-applicable-a-third-outcome.md": (
        "a check whose rule met nothing to judge says not applicable instead of "
        "passing: what the counts, the comparison and the exit code do with it; "
        "accepted, not built"
    ),
    # Writing
    "blog/index.md": (
        "The posts, newest first, each with the runs behind it \u2014 written "
        "from the pipelines the author runs rather than about the library"
    ),
    "blog/more-samples-less-floor.md": (
        "Why a noise floor built from the range of K single samples, compared "
        "against a mean, widens as K grows while the mean it judges steadies; "
        "what it adds on two real suites, a few comparisons in a hundred on "
        "one and nothing on the other; why it excuses every same-side "
        "movement of a binary check whose baseline split; and why paired "
        "differences per case, with a detection floor that carries its "
        "assumptions, should replace it"
    ),
    "blog/check-that-could-not-fail.md": (
        "A faithfulness check on an LLM call that scored 1.000 because the "
        "prompt already forbade the defect it measured: why a correct check "
        "can have nothing left to find, the question that exposes it, how to "
        "make a check red on purpose and what that costs, and why mutation "
        "cannot find a property that was never true"
    ),
    "blog/four-ways-past-the-hook.md": (
        "Four measured cases where a guard keyed on the name of an act and "
        "the act arrived spelled otherwise \u2014 a web route that promoted, "
        "two launchers the hook did not recognise, and an abbreviated flag; "
        "why reading the guard found none of them, the two ways to make a "
        "name-based guard complete, and three checks to run on your own"
    ),
    "blog/added-field.md": (
        "Why adding one field to an LLM judge's structured reply changed how "
        "it scored everything else, measured over repeated runs; why moving "
        "the field after the score did not undo it; and why a field that must "
        "not disturb an existing call belongs in a second call"
    ),
    "blog/denominator-trap.md": (
        "Why a case that errors, is suspended or carries no label leaves a "
        "run-level aggregate's denominator and raises the score exactly when "
        "it was the failing case; three questions to ask of your own eval "
        "code, and what digline's compare and explain now say when the two "
        "sides counted different cases"
    ),
    "blog/bad-evals-my-own.md": (
        "Five exercises on two LLM judges the author runs, artifacts first and "
        "explanations after: a noise floor that itself moves across sixteen "
        "identical runs, prompt edits a small judge misreads, a precision "
        "measured on a censored ground truth, a suite whose class balance "
        "decides the answer, a one-case threshold that stops holding as the "
        "suite grows, and five gaps the exercise found in the tool"
    ),
    "blog/my-llm-eval-cried-wolf.md": (
        "A worked example of a false alarm and the fix: why one reference "
        "score per case cannot tell a regression from a resample, how a "
        "min/max band over K=5 separates them on a public fixture, the three "
        "changes it judged the week after, and the three things it still "
        "cannot see"
    ),
}


# ── the Markdown behind a page ───────────────────────────────────────────────

_FRONT_MATTER = re.compile(r"\A---\r?\n.*?\r?\n---[ \t]*\r?\n", re.S)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _source(page) -> str | None:
    """The page's Markdown with the front matter off, or None if it has none.

    The Markdown the page was rendered from, as the hooks left it — which for
    every page but two is the file without its front matter. The two are the
    indexes tools/hooks/indexes.py fills, whose files hold a placeholder where
    the copy should hold the list.

    None happens once, and it is the landing: docs/index.md is a stub whose
    words live in overrides/home.html. Copying it out would publish a file with
    a comment in it and link an agent at nothing, so that one page is listed by
    its rendered URL instead.
    """
    if page.markdown is not None:
        text = page.markdown
    else:
        try:
            with open(page.file.abs_src_path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            return None
    body = _FRONT_MATTER.sub("", text).lstrip()
    if not _HTML_COMMENT.sub("", body).strip():
        return None
    return body


# ── the shape of the file ────────────────────────────────────────────────────


def _sections(items, title: str) -> list[tuple[str, list]]:
    """[(heading, pages)] for one level of the nav and each of its groups, in
    the nav's order.

    Every group inside a level becomes a heading of its own — which is how the
    Docs groups (Essentials, the three command groups, Running it, Reference,
    Examples, Decisions) reach llms.txt as H2s in a format that has no H3s to
    give them. The pages sitting directly in a level come out under that
    level's own heading, where the first of them stands among its groups: Docs
    lists its groups first and ends on Changelog and Roadmap, so "## Docs"
    comes after Decisions; the root opens on Home, so "## Overview" comes
    first. One heading per level: the root's About and Contact, which close the
    nav, stay under that first "## Overview" rather than open a second one. A
    group holding only groups, like Commands, has no pages of its own and no
    heading.

    Nav entries that are neither — the one external link, to digline/brief —
    fall through: this file is an index of this site, and every URL in it has
    to be a page that is in the build.

    Translations are left out by name, whatever the nav says: this is the
    index of the English site, the original, and a page under one of
    languages.LANGUAGES' folders (docs/it/why.md) is never in it, nor is its
    Markdown copied beside it.
    """
    out: list[tuple[str, list]] = []
    pages = [item for item in items
             if item.is_page and not languages.is_translation(item.file.src_uri)]
    for item in items:
        if item.is_page and item is pages[0]:
            out.append((title, pages))
        elif item.is_section:
            out.extend(_sections(item.children, item.title))
    return out


_nav = None


# ── the hooks mkdocs calls ───────────────────────────────────────────────────


def on_nav(nav, config, files, **kwargs):
    """Hold on to the nav, and refuse a page nobody has described.

    Here rather than at post-build because this is the earliest event that has
    the whole nav in hand: the build stops before rendering thirty pages to
    tell you about a line you have to add.
    """
    global _nav
    _nav = nav

    missing = [
        (item.file.src_uri, item.title)
        for _, pages in _sections(nav.items, ROOT_SECTION)
        for item in pages
        if item.file.src_uri not in DESCRIPTIONS
    ]
    if missing:
        lines = [
            f'    "{src}": "…",  # {title or "no title in the nav"}'
            for src, title in missing
        ]
        raise PluginError(
            "llms.txt: "
            + f"{len(missing)} page(s) in the nav with no description.\n"
            + "Add to DESCRIPTIONS in tools/hooks/llms.py — one line saying "
            + "what the page answers:\n"
            + "\n".join(lines)
        )
    return nav


def on_post_build(config, **kwargs):
    """Write the Markdown copies first, then the index that points at them."""
    assert _nav is not None
    site_dir = config["site_dir"]
    site_url = (config["site_url"] or "").rstrip("/") + "/"

    tagline = " ".join((config["site_description"] or "").split())
    if not tagline:
        raise PluginError(
            "llms: mkdocs.yml has no site_description, and the line under "
            "llms.txt's H1 is that sentence"
        )
    out = [f"# {config['site_name']}", "", f"> {tagline}", "", SUMMARY, ""]

    for heading, pages in _sections(_nav.items, ROOT_SECTION):
        out += [f"## {heading}", ""]
        for page in pages:
            src_uri = page.file.src_uri
            body = _source(page)
            if body is None:
                url = site_url + page.url
            else:
                target = os.path.join(site_dir, *src_uri.split("/"))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "w", encoding="utf-8") as fh:
                    fh.write(body if body.endswith("\n") else body + "\n")
                url = site_url + src_uri
            title = page.title or config["site_name"]
            out.append(f"- [{title}]({url}): {DESCRIPTIONS[src_uri]}")
        out.append("")

    extra = [src for src in OUT_OF_NAV if os.path.isfile(os.path.join(config["docs_dir"], src))]
    if extra:
        out += [f"## {OUT_OF_NAV_SECTION}", ""]
    for src_uri in extra:
        if src_uri not in DESCRIPTIONS:
            raise PluginError(f"llms.txt: {src_uri} is in OUT_OF_NAV with no line in DESCRIPTIONS")
        shim = SimpleNamespace(markdown=None, file=SimpleNamespace(
            abs_src_path=os.path.join(config["docs_dir"], src_uri), src_uri=src_uri))
        body = _source(shim)
        target = os.path.join(site_dir, *src_uri.split("/"))
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(body if body.endswith("\n") else body + "\n")
        out.append(f"- [{OUT_OF_NAV[src_uri]}]({site_url + src_uri}): {DESCRIPTIONS[src_uri]}")
    if extra:
        out.append("")

    with open(os.path.join(site_dir, "llms.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out).rstrip("\n") + "\n")
