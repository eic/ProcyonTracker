# Procyon tracker

Read [`README.md`](README.md) before doing anything in this repository. It is normative.

## What an agent may and may not do here

- **File** an issue for a matter a pull request in the code repository cannot resolve, through the
  worker's `gh-safe-issue-create`, with the marker and the sections the README defines. Look for
  an open issue on the same plan target first; if the matter is the same, comment there instead.
- **Comment** on an issue with new evidence: another pull request that met it, a stage of its
  resolution you observed, with the link.
- **Never** label, assign, close, reopen, transfer or edit an issue. Triage and state are human
  decisions; the two stages that can be observed are recorded by the `advance` workflow, from the
  `procyon-fixes` marker of a merged pull request. Put that marker in a pull request you prepare
  that makes the fix of an issue.
- **Never** propose the resolution of a `plan` issue on the strength of a result. State the
  options, and state everything that has already been seen.
- **Never** file here what belongs elsewhere: a fix the pull request can make, a contested review
  finding, a request to an upstream project, a new analysis.
- **Never** commit to this repository. Its files are human-owned.

End every issue and comment with the line that says which agent prepared it.
