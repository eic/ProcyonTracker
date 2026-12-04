# Procyon tracker

Issues that a Procyon pull request cannot resolve by itself, tracked until the fix is rolled out
and active.

[Procyon](https://github.com/eic/Procyon) implements the analysis plans of
[ProcyonAnalyses](https://github.com/eic/ProcyonAnalyses). An agent that writes or reviews a pull
request there regularly meets something neither it nor the pull request may change: a plan that
leaves a choice open, a capability the shared EIC software lacks, a dataset that does not resolve,
a tool missing from the container, a defect in a human-owned script. Saying so on the pull request
is not enough, because the remark is lost when the pull request closes. Such a matter is filed
here, decided by a human, and followed until the code repository runs on the fix.

This repository holds issues and their conventions. It holds no code and no results.

## What is filed here

| Class | What it is | Who resolves it | Where the fix lands | Closed when |
| --- | --- | --- | --- | --- |
| `plan` | A plan is ambiguous, contradicts itself, leaves open a choice that decides a result, names a dataset or criterion that cannot be evaluated | a plan maintainer | a plan amendment in ProcyonAnalyses | the code repository's `plans.lock` pins the amended plan and the analysis is in line with it |
| `stack` | The shared EIC software lacks a capability an analysis had to build for itself | `@eic/procyon-humans`, then the upstream project | the register `StackRequests/requests.yaml` of ProcyonAnalyses, then the upstream project | the plan consumes the stack's version and the stand-in is deleted, or the plan keeps the stand-in for good |
| `input` | A dataset is missing, changed under its identifier, or cannot be read | a human, through the production working group | the storage, the catalogue, or the plan's dataset list | the manifests verify against the storage |
| `environment` | The container, CVMFS, a cluster or the network lacks or breaks something a workflow needs | a human | the container, the site, or the plan's container pin | a workflow runs on it |
| `framework` | A defect or a missing feature in what agents may not change: `scripts/`, `workflow/`, CI, the rubrics, the review engine, the worker | a human | a pull request in the repository concerned | that pull request is merged, and released where a release is what is used |

What is not filed here:

- Anything the pull request can fix. Fix it there.
- A disagreement with a review finding. Contest it in its thread on the pull request.
- A request to an upstream project. A human files that upstream in their own name; a `stack`
  issue here is the record that it is wanted, and the draft a human files from.
- A proposal for new physics, a new analysis or a new target. That is a plan, written by a human
  in ProcyonAnalyses.

## Who does what

| Step | Who | How |
| --- | --- | --- |
| File | the agent that met the problem (author, fixer or bump round), or a human | the worker's `gh-safe-issue-create`, or an issue form here |
| Triage | `@eic/procyon-humans` | label the class and `accepted` or `declined`; assign an owner |
| Resolve | the owner | where the table above says |
| Record progress | the `advance` workflow where a stage can be observed, else the owner | the state labels below |
| Close | the owner, or the pull request that makes the fix active | `Closes eic/ProcyonTracker#<n>` in that pull request, or by hand |

**Agents file and comment; humans decide.** An agent never labels, assigns, closes or reopens an
issue here, never edits another author's issue, and files at most one issue per matter: it looks
for an open issue on the same plan target first, and comments there if the matter is the same.
Issues appear under the account of the worker's operator, as its pull requests do, and say so.

## The life of an issue

```
filed ──► accepted ──► fix-merged ──► rolled-out ──► closed (active)
   └────► declined ──► closed
```

| Label | Meaning |
| --- | --- |
| none | Filed, awaiting triage. |
| `accepted` | A human agrees it is real and has taken it. |
| `fix-merged` | The fix exists where it belongs: the plan amendment is merged, the upstream release is out, the framework pull request is merged. Nothing runs on it yet. |
| `rolled-out` | What the code repository consumes carries the fix: `plans.lock` pins the amended plan, the plan pins the container or campaign, the worker release is on PyPI. |
| closed | Active: the analysis that met the problem runs on the fix, and whatever worked around it is gone. |
| `declined` | It will not be fixed as asked. The closing comment says what the pull request must do instead. |

For a `stack` issue the stages `fix-merged` and `rolled-out` correspond to the register's
`released`, and `in_container` or `in_campaign`. The register and the plan stay the authority;
the issue is where the matter is discussed and found.

## How a pull request refers to an issue

A pull request whose review cannot be resolved without the issue carries, on a line of its own in
its description:

```text
<!--procyon-blocked-on:v1 {"issue":"eic/ProcyonTracker#<n>"}-->
```

**Blocked.** The pull request cannot merge until the issue is resolved: the finding stays, and no
justification lifts it. This is the only link in use. It is what a `plan` issue that decides a
result always is, and what every finding on correctness, bias, blinding, reproducibility or scope
is. The review engine marks each finding with who can act on it (`needs: plan`, `stack`, `input`,
`environment`, `framework`); when every open finding of a pull request needs someone other than
its author and the description links an open issue here, the worker stops sending fix rounds at
it. It resumes when the head changes or the issue closes.

A pull request **in any Procyon repository** that makes the fix of an issue (the plan amendment,
the framework change, the worker release) carries, on a line of its own in its description:

```text
<!--procyon-fixes:v1 {"issue":"eic/ProcyonTracker#<n>"}-->
```

The workflow `advance` of this repository runs hourly, reads the pull requests that refer to each
open issue, and records what it can observe, with a label and one comment that names its evidence:

| Stage | Recorded when |
| --- | --- |
| `fix-merged` | a pull request of eic/Procyon, eic/ProcyonAnalyses, eic/ProcyonReview or eic/ProcyonWorker that carries the marker for the issue is merged |
| `rolled-out` | for a `plan` issue: `plans.lock` of the code repository pins a commit that contains every such merged amendment |

Everything else stays with a human: `accepted`, `declined`, `rolled-out` for the other classes,
and closing. Only a merge in one of those four repositories counts, and merging there is a
human's act; a marker on an unmerged pull request, or in any other repository, records nothing.
A label the workflow applied can be removed by hand; it is applied again while the evidence
holds, so decline an issue (`declined`) to stop it. The marker does not close the issue: the
amendment being merged is not the analysis running on it.

**Deferred** (planned, not in use). A pull request that may merge with a documented, tracked
limitation will carry `procyon-deferred-on` and a declaration in the code repository. Until that
exists, nothing is deferrable.

## What an issue contains

Every issue filed by an agent carries one marker, by which duplicates are found:

```text
<!--procyon-tracker:v1 {"class":"plan","analysis":"<Area>/<AnalysisName>","target":"T<n>.<m>","key":"<slug>"}-->
```

| Key | Value |
| --- | --- |
| `class` | `plan`, `stack`, `input`, `environment` or `framework`. |
| `analysis` | The plan's id, or `none` for a matter that belongs to no single plan. |
| `target` | The target's id, or `""`. |
| `key` | Lowercase words joined by hyphens that name the matter, not the pull request: `hard-scattering-vertex`, not `fix-pr-1`. For a `stack` issue, the gap's id in `procyon/stack_gaps.yaml`. |

and these sections, which the issue forms also ask for:

| Section | Content |
| --- | --- |
| **Where it was met** | The pull request, the review thread, the commit. |
| **What cannot be resolved there** | The matter, with the plan's sentence, the file and line, or the command and its output. |
| **Why the pull request cannot resolve it** | Which rule puts it outside the pull request: the plan decides, a human-owned path, an upstream project, the storage. |
| **What has been seen** | Every result the reporter or the pull request has already produced that bears on the decision: tables, counts, events inspected. A human who decides a plan question must know what was looked at before the question was asked. |
| **Options** | The possible resolutions, each with what it would mean. No recommendation that rests on a result. |
| **Done when** | The observable state in which the issue can close. |

A `plan` issue asks a question; it does not answer it. The person who amends the plan decides on
grounds that would have held before any event was read, and records in the amendment what had
been seen.
