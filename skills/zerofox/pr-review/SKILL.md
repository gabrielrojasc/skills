---
name: pr-review
description: Use when reviewing a GitHub PR.
---

# PR review

Review one or more GitHub PRs with a reviewer subagent, check its findings with
a fresh verifier, raise only what needs the user's judgment, and submit one
review per PR. `<SKILL_DIR>` is this file's directory.

## Setup

Create a run directory with `mktemp -d`, with a folder per PR named
`<owner>__<repo>__<number>__<short-head-sha>`, and fetch the head with
`<SKILL_DIR>/scripts/fetch-source.sh <owner>/<repo> <head-sha> <pr-folder>/src`
and the merge base the same way into `<pr-folder>/base`. Get the merge base
with
`gh api repos/<owner>/<repo>/compare/<base-branch>...<head-sha> --jq .merge_base_commit.sha`.
Subagents write their reports to the folder, and the review is built from those
files, not from the conversation. Every report starts with `## Target head` and
the head SHA; reject one whose head differs from its folder's. If the head
moves before you submit, follow [When the head moves](references/head-moves.md).

When a tool sets the session title, such as T3's `t3_thread_update` with
`action: "rename"`, follow [Session title](references/session-title.md). With
several PRs, start each PR's review as soon as its setup is done, and triage
them one at a time in the order their verification finishes.

Run `<SKILL_DIR>/scripts/changes-since-review.py <owner>/<repo> <n>` per PR:

- `none` or `unknown`: review in full, and for `unknown` say why.
- `same` without a rebase: report the status of the user's earlier threads and
  stop. If the script reports that review as dismissed, ask whether to submit
  its event again.
- `changed`, or `same` after a rebase: review only the printed differences and
  what the patch relies on that changed on the base, with the full diff as
  context. Report only problems they introduce.

## Review

Start, in the background, one reviewer subagent per PR, and a Spec reviewer
when the PR's title, branch, body, or commits name a Linear issue, such as
`EPL-123`. Run the reviewer on Codex, or on Claude when the commits or branch
show Codex wrote the PR, such as a `codex/` branch, using `delegate_task` when
that isn't your own provider. Without `delegate_task`, run it as your own
subagent.

The reviewer judges the diff against these standards, read from `src/`: the
repository's `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the docs they point
to, any file under `docs/` about how code is written, and any review guide
whose scope covers the diff, such as `REVIEW.md`. Add more by repository:

| PR | Also apply | Spec reviewer, when a Linear issue is named |
|---|---|---|
| riskive/API | Python standards and the api-specialist lens | Only for `t-executive-protection` authors |
| Other Python repositories | Python standards | Yes |
| Dependency bumps | Upgrade risk instead of the rest | No |

Python standards live under `docs/` in `riskive/python-standards`. For
riskive/API, non-Python infrastructure, and dependency bumps, read
[Choosing the review](references/choose-review.md) first. When the diff changes
documentation or agent instructions, or makes them false, the reviewer and
verifier read [Documentation and agent
instructions](references/documentation-review.md).

The reviewer also:

- Reads the problem, its ticket, and the earlier threads before the diff, and
  names at most two simpler routes, such as existing code, a framework feature,
  or a config change, that keep required behavior and remove a real cost.
  These go in `## Approach`, with the evidence and switching cost for each, or
  the existing code it compared against when it found none.
- Rates the risk `low`, `medium`, or `high` with a reason per path. It checks
  authentication, authorization, tenant isolation, secrets, stored-data
  schemas, CI and infrastructure, shared code with many callers, and effects a
  revert can't undo, and whether the PR says how to undo or notice a failure.
  It finds who else writes the data the diff relies on and who consumes what
  it returns, and checks the change holds for each.
- States, for each hook, signal, callback, task, or retry the diff adds or
  changes, when it runs, what is saved by then, and what happens when it fails
  or runs twice.
- Skips points already made in a thread and problems CI reports on the same
  line, and drafts a +1 on an unresolved bot comment that meets the finding
  bar. A +1 takes the label the bot's concern would get, and the verifier
  checks the bot's claim.
- Lists every instance of a problem in one finding, anchored to a changed line
  that owns it or else to the review body.

The Spec reviewer reports only requirements the diff misses, implements
partly, or gets wrong, quoting the ticket line for each. When the ticket has no
real spec for this change, it reports `no spec available` and stops.

Each writes `## Target head`, `## Risk` and `## Approach` (the reviewer only),
`## Findings`, and `## Notes`, and returns the file path. The reviewer numbers
its findings `R1`, `R2`, and so on, and the Spec reviewer `S1`, `S2`.

## Finding bar

A finding is a problem the diff introduces, or one that predates it in code it
touches. It names who is affected, the case they hit, and what goes wrong if
the change ships as written, with the evidence in the diff and the code or
instructions it affects. A `question:` instead names the missing fact and the
decision it affects. The reviewer, the Spec reviewer, and the verifier judge
each finding and +1 separately against this bar. A real defect meets it
however small its fix.

A missing test or a difference from the ticket is a finding only with such a
case. For a missing test, the case is the regression the tests would miss. A
missing test never blocks, and a defect already in the code earns its own
label. For a copy of existing logic, the case is the edit that would leave the
copies inconsistent and what then goes wrong. A test that passes even when the
behavior it claims to check breaks is a finding.

Two problems are findings without such a case. One is a broken documented rule
whose scope covers the changed code. The other is code or prose that does
nothing but must still be read and maintained, such as a redundant wrapper,
speculative abstraction, duplicated state, needless configuration, a check
for an impossible state, or a comment that narrates code. By itself, each is
a `suggestion (non-blocking)`.

Check what the PR, its commits, the ticket, and the author's replies say is
deliberate or deferred. Leave out the documented limitation itself, report
harm beyond it, such as a caller it breaks that the author doesn't name, and
always report a security case. Calling the PR a proof of concept defers
nothing. List each limitation left out, and any proof-of-concept statement,
in `## Notes` with a link to the author's words.

A **security case** is a change that does the harm itself. It shows someone
data they may not see, lets them do something they may not, lets a request
pass without a credential check it used to need, puts a working credential
somewhere not meant to hold it, such as a log, destroys or corrupts stored
data, or never saves an accepted record. A dropped credential check is a
security case even when the PR says it's deliberate, and its finding says how
to limit it. A deliberate change to who may access something is not one, and
neither is losing data when that is what the change is for. Changed code that
does the harm once a failure triggers it counts, such as a check that lets
everyone in while its service is down. When a separate failure does the harm,
such as an outage, a later misconfiguration, or an employee misusing access
they already have, it is not a security case and is at most a suggestion.

Everything else goes in the notes: preferences, nits a formatter or linter
would fix, even when a documented rule asks for them, style that hides no
bug, "cleaner" or "shorter", equally valid alternatives, speculative
benefits, extra defense or error handling for cases the code can't reach, and
short docstrings that restate the code.

Label each finding:

- `issue (blocking):` a defect in what the code does that normal use of what
  the PR adds or changes will hit, or a security case, which blocks even in
  new code or on a rare input. Normal use includes existing callers of changed
  code, whatever the PR's purpose, and the failure, race, or input the PR
  exists to handle.
- `suggestion (non-blocking):` a defect that shows only on a path outside the
  PR's purpose, in a rare case, in a developer's local setup or tools that the
  PR doesn't change, or as a small performance cost. Also a concrete problem
  with a test, documentation, or maintenance, such as a stale PR description.
- `issue (non-blocking, pre-existing):` a problem that predates the diff.
  Mark a small fix optional, and suggest a follow-up for a larger one.
- `question:` a fact only the author has, such as intent or a deployment
  constraint, without which you can't judge the PR. Never a preference, an
  option the PR body already weighed, or a doubt nothing in the PR points to.

Before labeling a finding `issue (blocking)`, trace the failing case from a
real entry point to the wrong result. Outside a security case, show what
worked at the base and breaks at the head, or which required behavior is still
missing. Then read the code the case runs through in `base/`. A case that goes
wrong the same way there, from the same entry point, is
`issue (non-blocking, pre-existing)`, unless fixing it is what the PR says it
does, or what its ticket asks for and the PR doesn't say it leaves out.

Write each finding as the problem, the case the bar asks for, and one
correction. When one correction fixes several problems, name each, since the
author may fix it another way. For a broken rule, also cite the doc and line.
The correction is the smallest that works, deleting or narrowing code before
adding a lock, cache, helper, or option. Prefer a casual question ("do we need
X here so Y happens?") when the author is senior or the fix is obvious. Name
the specific problem, never "slop", and leave out who or what wrote it.

## Verify

A fresh read-only verifier per report checks each finding against the
[Finding bar](#finding-bar), the source at the head and the base, the threads,
the standards, and, for Spec, the ticket. It reads the report and primary
sources only, and returns `confirmed`, `revised` with a corrected draft, or
`refuted`, each with one line of evidence. It refutes anything below the bar,
such as a nit labeled as a suggestion. For each `issue (blocking)` it repeats
the failure trace and the `base/` check, gives one line of evidence for each,
and returns a finding that fails either as `revised` with the label it earns,
or as `refuted` when it earns none. It checks each simpler route: the code or
feature it names exists at the head and keeps the required behavior. It
confirms the reviewer's risk rating or corrects it with a reason per path, and
Triage and Submit use the verified rating. Drop refuted findings and routes,
with their reasons, into `triage.md`.

Set the event from the verified labels of confirmed and revised findings
and +1s, pre-existing ones excluded: `REQUEST_CHANGES` for any
`issue (blocking)`; otherwise `COMMENT` for a `question`; otherwise `APPROVE`.

## Triage

Re-check the PR's head and state first. A moved head follows [When the head
moves](references/head-moves.md); a merge or close ends the review.

Raise a finding for the user's judgment when it blocks, contradicts what the
author or another human reviewer said, or rests on an ambiguous ticket line.
Also raise one that Verify lowered from `issue (blocking)`, with the
verifier's evidence. Every other finding, +1s included, is routine.

When an HTML render tool is available, show the verdict header from [Rendered
header](references/rendered-report.md). Then report in Markdown:

1. The risk line, what the change does in three lines, CI at the head, what
   the author tested, each limitation the notes list as left out and any
   proof-of-concept statement, with its link, and what the review didn't
   check. On a re-review, each earlier thread as addressed, unaddressed, or
   author replied. On the third or later review with blockers still open,
   suggest a call or rethinking the approach.
2. The approach: how the PR solves the problem in one line, then each
   confirmed simpler route in one line with its evidence, or that none held up
   and what the reviewer compared against.
3. Each raised finding under a heading with its ID, with its link, the problem
   and the case where it goes wrong, why it matters, and the full draft.
4. Routine findings one line each, with ID, link, and full draft.

Link files with one run of
`<SKILL_DIR>/scripts/file-links.sh <owner>/<repo> <n> <path>:<line>...` per PR,
pasted unchanged; hand-typed links don't resolve. Write posted comments in
lowercase after their label, with no praise.

On the user's own PR, stop here; nothing posts. Otherwise post as
[Submit](#submit) allows, or ask one question for the whole batch: approving it
as shown posts it, or the user decides or rewords by ID. A note the user wants
posted becomes a finding. Label and verify a left-out limitation as if the
author hadn't documented it. Any other note is `nitpick (non-blocking)`, and a
verifier checks only its claim and anchor. Record every decision in
`triage.md`.

## Submit

A review with no findings is an `APPROVE`, never a `COMMENT`, even under an
instruction to post only `COMMENT` reviews.

The user grants standing permission to submit an `APPROVE` with no findings
or +1s when the risk is `low`, no simpler route was confirmed, Triage lists
no left-out limitation or proof-of-concept statement, and the diff doesn't
touch authentication, authorization, stored-data schemas, CI or
infrastructure, or irreversible behavior. Also submit a batch the user
approved as shown. Show any other review exactly and ask. An instruction not
to approve forbids posting the approval, not asking.

Right before submitting, re-check the head and that every target line is still
in the diff. Build `review.json` with `commit_id` (the verified head), `event`,
`body` only for unanchored findings, and `comments`, each with `path`, `line`,
`side: "RIGHT"`, and `body`. Submit once:

```bash
gh api repos/<owner>/<repo>/pulls/<n>/reviews -X POST --input <pr-folder>/review.json
```

Then add a `+1` reaction to each kept +1's comment. After the last PR, end with
the run directory and, per PR, whether the review was posted, skipped, or
deferred.
