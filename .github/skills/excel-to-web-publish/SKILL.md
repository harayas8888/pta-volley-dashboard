---
name: excel-to-web-publish
description: Use this skill after new PTA volleyball match data has been entered in the Excel workbook to convert and verify JSON, build and QA the web app, commit and push the approved data, and confirm the GitHub Pages deployment.
---

# Excel to web publish

Run the project's Excel-to-JSON update through publication. When this skill is explicitly invoked, complete the steps in order without asking for confirmation at each stage, but only while every safety gate passes. Stop immediately on any failure or uncertainty; never describe an unverified step as successful.

## Project commands and deployment

- `npm run data` runs `python scripts/excel_to_json/convert.py data-source/東陵中PTAバレー分析レポート2027.xlsx`.
- The converter writes `meta.json`, `overall.json`, `team.json`, `schools.json`, and `matches.json` under `public/data/`; its report and memo review are under `scripts/excel_to_json/out/`.
- `npm run build` is the production build.
- Browser QA commands documented in `README.md` are:
  - `bash scripts/qa/with_server.sh python3 scripts/qa/check_numbers.py data-source/東陵中PTAバレー分析レポート2027.xlsx`
  - `bash scripts/qa/with_server.sh python3 scripts/qa/check_edge.py`
- If QA dependencies are missing, use the documented setup commands: `pip install openpyxl` and `pip install playwright && playwright install chromium`. If setup or QA still fails, stop.
- `.github/workflows/deploy.yml` is named `Deploy to GitHub Pages`. It runs on pushes to `main` (and `workflow_dispatch`), builds with Node.js 20 and `npm ci`, then deploys the `dist` artifact through GitHub Pages. The repository's Pages source should be **GitHub Actions**.
- The published app is `https://harayas8888.github.io/pta-volley-dashboard/#/overall`; its deployed metadata is `https://harayas8888.github.io/pta-volley-dashboard/data/meta.json`.

## 1. Preflight

1. Confirm `git branch --show-current` is exactly `main`.
2. Confirm `git status --porcelain` is empty. If there are any tracked, staged, or untracked changes, stop and report them; do not clean, stash, stage, or overwrite them.
3. Confirm `data-source/東陵中PTAバレー分析レポート2027.xlsx` exists and is the intended, Excel-saved workbook. Read it only; never modify, stage, commit, or publish the workbook.
4. Confirm the repository Pages configuration uses GitHub Actions when that setting is accessible. If the setting cannot be inspected, do not claim that it was verified; the workflow and successful deployment must still be checked later.

## 2. Convert and verify the data

1. Run `npm run data`. Do not use `scripts/update_web.ps1` (it has been removed), add `--no-strict`, or change the converter or its aggregation logic.
2. Read `scripts/excel_to_json/out/convert_report.txt`. Require a reported verification count and exactly zero mismatches. Any mismatch, conversion error, or missing report is a stop condition; do not stage or publish.
3. Read `public/data/meta.json` and confirm `checks.verified` matches the report and `checks.mismatches` is `0`.
4. Inspect `scripts/excel_to_json/out/memo_review.txt` and the generated public JSON/diffs for personal or identifying information. The reviewer's flagged lines are leads, not proof of safety. If any information is present or reasonably suspected, stop before staging. Do not copy suspected personal details into chat or the final report.
5. Do not use `--exclude-memos` unless explicitly requested; it changes the generated public data.

## 3. Build, QA, and review the diff

1. Run `npm run build`; stop on any nonzero exit or build error.
2. Run both documented QA commands:
   - `bash scripts/qa/with_server.sh python3 scripts/qa/check_numbers.py data-source/東陵中PTAバレー分析レポート2027.xlsx`
   - `bash scripts/qa/with_server.sh python3 scripts/qa/check_edge.py`
   Both must exit successfully. Do not substitute an unrun check with an assumption or report it as passed.
3. Inspect `git status --short` and `git diff`. The only expected changed files are generated JSON files under `public/data/`. Stop if there is any other changed path, rename/copy, unexpected deletion, source workbook, memo-review file, or suspected personal data.
4. Identify and record the exact changed JSON paths. Never stage the whole repository or `data-source/`; never use `git add -f`.

## 4. Stage only reviewed JSON

1. Stage only the exact reviewed changed JSON paths, using `git add -- <reviewed public/data JSON paths>`.
2. Inspect `git diff --cached --name-only` and `git diff --cached`. Require the staged path list to equal the reviewed list exactly, with no workbook or other file.
3. If the list or staged diff differs, stop. Do not commit.

## 5. Commit

1. Commit only the reviewed staged paths with subject `Excelデータ更新・Webレポート反映`:
   `git commit -m "Excelデータ更新・Webレポート反映" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"`
2. Confirm the commit succeeded and `git status --porcelain` is empty. If not, stop; do not push.
3. Record the commit SHA for remote and deployment verification.

## 6. Push and synchronize

1. Run exactly `git push origin main`. Never use `--force` or `--force-with-lease`.
2. If push fails, stop and report the error. Do not force-push or create another commit.
3. Run `git fetch origin`, then compare `git rev-parse main` and `git rev-parse origin/main`. Require both SHAs to match the recorded commit. If they do not match, stop and report the state.
4. Confirm `git status --porcelain` remains empty.

## 7. Confirm GitHub Actions and GitHub Pages

1. Use the GitHub Actions integration or the repository's Actions page to find a `Deploy to GitHub Pages` run for branch `main`, event `push`, whose `head_sha` exactly matches the recorded commit.
2. Inspect the run and its jobs. Require the run to be `completed` with conclusion `success`, and both `build` and `deploy` jobs to be `completed` with conclusion `success`. If the run is queued, waiting, or in progress, wait for a terminal result when possible; do not report deployment success while it is running. If it fails or cannot be verified, stop and report that fact.
3. Open `https://harayas8888.github.io/pta-volley-dashboard/#/overall` in the browser and confirm the app loads. When possible, fetch `https://harayas8888.github.io/pta-volley-dashboard/data/meta.json` without cache and compare its `generatedAt`, `checks.verified`, and `checks.mismatches` with the committed `public/data/meta.json`. Report the site check as unverified if the page or metadata cannot be inspected.
4. Do not infer a successful update from an older Actions run, a successful local build, or an HTTP response alone.

## Stop conditions

Stop before the next operation on a dirty worktree, wrong branch, missing or unsaved workbook, conversion error, nonzero mismatch, suspected personal data, unexpected file change, failed build or QA, incorrect staged list, failed commit or push, unsynchronized refs, failed/pending deployment, or unverifiable publication. Preserve the state for inspection; do not reset, clean, or revert generated changes automatically.

## Final report

Report only observed results:

- Conversion outcome, verification count, and mismatch count.
- Personal-information review result (never include the personal information itself).
- Build and each QA result.
- Exact staged file list.
- Commit subject and SHA.
- Push result, and whether `main` and `origin/main` are synchronized.
- The matching Actions run and `build`/`deploy` conclusions.
- Whether the published app and deployed metadata were confirmed.

For a stopped run, identify the failed gate and state clearly which later steps were not run. Never imply that conversion, QA, push, Actions, or publication succeeded unless that step was actually verified.
