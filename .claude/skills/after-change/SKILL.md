---
name: after-change
description: Run the final_project after-change flow (Review with 3 read-only reviewers + verifier, Fix with one editor, E2E on real-world CSV files and a real app) for a tablib change. Use when asked to review/test a tablib PR, branch or patch, e.g. "/after-change pull/647/merge".
---

# After-change flow for tablib CSV changes

Arguments: `<head-ref or patch> [label] [minimal|full]`.
Examples: `/after-change pull/647/merge pr647`, `/after-change final_project/mutants/M1_noheader_drops_first_row.patch m1`.

Run everything from the repo root with the tools interpreter
(`final_project/work/venv-tools`, created by `final_project/after_change/setup_tools.sh`).
`AC=final_project/after_change/ac.py`, `R=final_project/results/after_change/<label>`.

## 0. Prepare
`python $AC prepare --label <label> --base master --head <ref>`
(or `--head-patch <file>` instead of `--head`). This creates two worktrees,
`work/ac/<label>/base` and `work/ac/<label>/head`, each with its own sandbox.

## 1. Review — 3 reviewers + verifier, all read-only
1. `python $AC evidence --label <label>` — deterministic inputs: base-vs-head
   test results, mutmut on `_csv.py`, diff-cover, new lint. Read `$R/evidence.md`.
2. Launch **in parallel, in one message**, the subagents
   `fp-correctness-reviewer`, `fp-completeness-reviewer`, `fp-refactor-reviewer`.
   Give each the label and the paths above. They have only Read/Grep/Glob.
3. Concatenate their JSON arrays into `$R/findings.json` (you write the file;
   reviewers cannot).
4. Launch `fp-verifier` on `$R/findings.json`; save its array to `$R/verifier.json`.
5. `python $AC verify --label <label>` — executes every repro on head and base.
   Only `confirmed` findings survive; `preexisting` ones are reported, not fixed
   in this change; `refuted` / `not_reproduced` are dropped.

## 2. Fix — one editor
Launch `fp-fixer` (the only agent allowed to edit) with `$R/verified.json`.
It fixes confirmed findings at the root cause, turns repros into tests, writes
`$R/fixes.json`, and runs `python $AC check --label <label>` once.
If no finding is confirmed, run `check` yourself and skip the fixer.

## 3. E2E — on the final code only
`python $AC e2e --label <label> --mode minimal` (this platform). For `full`,
dispatch `.github/workflows/final_project_after_change.yml` with `mode=full`
(adds Windows and macOS runners). Every check is `pass`, `fail`,
`preexisting` or `not_run`.

## 4. Report
`python $AC report --label <label>` → `$R/report.md`. Tell the user the
verdict, the surviving findings, and any E2E `fail`. Do not paste the whole
report.
