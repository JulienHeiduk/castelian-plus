---
description: Write a clear PR title and description from the branch's commits and diff, then open or update the PR
---

You are helping the user open a pull request with the best possible title and description. The description is for a reviewer who has not seen the work: it must explain **what** changed, **why**, and **how to verify it**, using facts from the diff only.

## Steps

1. Run these commands in parallel to understand the current state:
   - `git status` (no `-uall` flag)
   - `git branch --show-current`
   - `git rev-parse --abbrev-ref --symbolic-full-name @{u}` (does the branch track a remote?)
   - `gh repo view --json defaultBranchRef --jq .defaultBranchRef.name` (fall back to `main` if `gh` fails)
   - `gh pr view --json number,title,body,url,state` (is there already a PR for this branch?)
   - Look for a PR template: `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `docs/pull_request_template.md`

2. Guard rails before going further:
   - If the current branch **is** the default branch, stop and suggest running `/git:branch-helper` first. A push to `main`/`master` is blocked by the repo's hook anyway.
   - If there are uncommitted changes, tell the user and suggest `/git:commit-helper` first. Ask whether to continue without them.

3. Collect what the PR contains, using `<base>` = the default branch (or `$ARGUMENTS` if it names a base branch):
   - `git fetch origin <base>`
   - `git log --oneline origin/<base>..HEAD` — every commit in the PR, not just the last one
   - `git diff --stat origin/<base>...HEAD`
   - `git diff origin/<base>...HEAD` (for very large diffs, read the stat first and then the most important files)

   If there are no commits ahead of base, stop and say so.

4. Write the **title**:
   - Conventional format, same as `/git:commit-helper`: `type(scope): description`
   - If the PR is a single commit, reuse its message. Otherwise summarise the whole branch; do not just copy the last commit.
   - Imperative mood, lowercase, no trailing period, under ~70 characters

5. Write the **description**. If a PR template exists, fill that template instead and keep its headings. Otherwise use:

   ```markdown
   ## Summary
   <1–3 sentences: what this PR does and why it is needed>

   ## Changes
   - <grouped bullet list of meaningful changes, by area; not a file-by-file dump>

   ## How to test
   - <concrete commands or steps a reviewer can run, e.g. `pytest tests/test_loader.py`, `python train.py --config ...`>

   ## Data & model impact
   <only for data-science changes; delete this section otherwise>
   - Data: <new sources, schema changes, preprocessing changes, leakage risks>
   - Model: <new model, features, hyperparameters; metrics before → after if the user provided them>
   - Reproducibility: <seeds, config files, data versions>

   ## Notes for reviewers
   <only if useful: risks, trade-offs, follow-ups, areas to look at closely; delete otherwise>
   ```

   Writing rules:
   - Every claim must come from the diff or commit messages. Never invent metrics, benchmark results, issue numbers, or test results. If metrics would help but are not in the diff, ask the user for them or leave the line out.
   - If a commit or `$ARGUMENTS` references an issue, add `Closes #<n>` at the end of the Summary.
   - Mention notebooks, large data files, or new dependencies explicitly; reviewers need to know.
   - Keep it short. A small PR gets a short description; drop empty sections.
   - End the body with the PR attribution line from your current instructions, if one is set.

6. Show the user the proposed title and description and ask for confirmation. Also ask whether it should be a **draft** PR (default: ready for review, unless `$ARGUMENTS` contains `draft`).

7. After confirmation:
   - Push the branch if it has no upstream or is ahead of it: `git push -u origin <branch>`
   - Write the body to a temporary file (avoids quoting issues on every shell), then:
     - **No existing PR:** `gh pr create --base <base> --title "<title>" --body-file <tmpfile>` (add `--draft` if requested)
     - **PR already exists:** show the old and new descriptions, and after confirmation run `gh pr edit <number> --title "<title>" --body-file <tmpfile>`
   - Delete the temporary file.

8. Print the PR URL.

## Example title

- `feat(ml): add xgboost churn baseline with time-based cv`
- `fix(data): prevent target leakage in rolling features`

## Rules

- NEVER push to `main`/`master`, and NEVER use `--force` / `--force-with-lease` unless the user explicitly asks.
- NEVER use `--no-verify` to skip hooks.
- NEVER create or edit the PR before the user confirms the title and description.
- NEVER overwrite an existing PR description without showing the old one first.
- If `gh` is not installed or not authenticated, still produce the title and description, and tell the user to run `! gh auth login` or paste the text into the GitHub UI.
