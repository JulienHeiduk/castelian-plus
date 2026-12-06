---
description: Suggest and create a well-named git branch in the format type/short-description
---

You are helping the user pick the best name for a new git branch and create it. Branch names follow the same vocabulary as `/git:commit-helper` so branches, commits, and PR titles stay consistent:

```
<type>/<short-kebab-description>
```

## Steps

1. Run these commands in parallel to understand the context:
   - `git status` (no `-uall` flag)
   - `git branch --show-current`
   - `git branch -a --sort=-committerdate` to see existing names and the repo's naming convention
   - `git diff --stat` and `git diff --staged --stat` to see any work already in progress

2. Gather the intent of the branch from, in order of priority:
   - `$ARGUMENTS` (a free-text description of the work, an issue number, or a draft name)
   - Uncommitted changes in the working tree (infer what the work is about)
   - If both are empty, ask the user in one sentence what the branch is for. Do NOT invent a purpose.

3. If `$ARGUMENTS` contains an issue reference (e.g. `#42`, `GH-42`) and `gh` is available, run `gh issue view <number> --json title,labels` to ground the name in the issue title.

4. Build the name:

   **Type** (must be one of, same as commit types):
   - `feat` — a new feature
   - `fix` — a bug fix
   - `docs` — documentation only
   - `refactor` — restructuring without behavior change
   - `perf` — performance improvement
   - `test` — adding or fixing tests
   - `build` — build system or dependencies
   - `ci` — CI configuration
   - `chore` — maintenance that fits nothing else
   - `exp` — exploratory work: experiments, model trials, EDA notebooks that may never be merged

   **Description**:
   - kebab-case, lowercase ASCII only (`a-z`, `0-9`, `-`)
   - 2 to 5 words, under ~40 characters
   - Describe the outcome, not the activity (`add-xgboost-baseline`, not `working-on-model`)
   - Prefer domain words a reviewer would recognise (`churn`, `feature-store`, `cv-split`)
   - Drop filler words (`the`, `a`, `some`, `new`, `update`) unless they carry meaning
   - If an issue number exists, append it: `fix/null-dates-in-loader-42`

   **Convention check**: if the existing branches clearly follow a different convention (e.g. `feature/...`, `user/...`, `JIRA-123-...`), follow the repo's convention instead and say so.

5. Validate the name:
   - `git check-ref-format --branch <name>` must succeed
   - It must not already exist locally or on the remote (check the `git branch -a` output)

6. Present the result to the user and ask for confirmation:
   - **Recommended:** the best name, with a one-line reason
   - **Alternatives:** 2 other valid names (e.g. a different type or a shorter wording)

7. After confirmation, create and switch to the branch:

   ```bash
   git switch -c <name>
   ```

   Branch from the current HEAD by default. If the user is on a branch other than the default branch and the new work looks unrelated, ask whether to branch from the default branch instead (`git switch -c <name> origin/main` after `git fetch origin`).

8. Run `git status` to confirm the switch, and mention that uncommitted changes (if any) came along to the new branch. Suggest `/git:commit-helper` as the next step.

## Examples

- `feat/xgboost-churn-baseline`
- `fix/leakage-in-time-split`
- `docs/eda-findings-sales`
- `refactor/extract-feature-pipeline`
- `perf/vectorize-rolling-features`
- `exp/lightgbm-vs-catboost`
- `chore/bump-pandas-2-2`

## Rules

- NEVER push the new branch; this command only creates it locally.
- NEVER discard, stash, or reset uncommitted changes without asking.
- NEVER rename or delete an existing branch unless the user explicitly asks.
