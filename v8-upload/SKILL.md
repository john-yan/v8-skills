---
name: v8-upload
description: Format, amend, and upload V8 CLs to Chromium code review. Use when the user says "upload", "format amend upload", "/v8-upload", or wants to push the current CL to Gerrit.
---

# V8 Upload

Format, amend the current commit, check its message, and upload the CL to
Chromium code review.

## Reuse from another skill

Each step below states a precondition. When a calling skill has already
satisfied a step's precondition earlier in its own flow, skip straight past
that step instead of redoing it or re-asking the user — don't invoke this
skill wholesale from the top in that case, since Steps 0 and 2 can
interactively ask questions that would be redundant (or actively wrong) if
the calling skill already made that call deliberately. Steps 3-5 have no
interactive branches and are always safe to run as-is, so a caller that
already formatted/tested/committed can jump straight to Step 3.

## Steps

0. **Precondition: it's unknown whether this change has been tested on
   hardware.** Check if the current changes have been tested with
   `/v8-test-ppc` on p11 with both release and debug builds in this
   conversation. If not, ask the user whether testing is needed before
   proceeding. Skip this step if the calling context already ran and confirmed
   that verification itself — don't ask again.

1. **Precondition: the working tree may have unformatted source edits.**
   Format code:
   ```bash
   git cl format && git diff
   ```
   Safe to always run — a no-op if the calling context already formatted.

2. **Precondition: the change isn't committed yet, or the existing commit's
   message/content needs reconciling with new edits.** Determine commit
   strategy by checking if the branch has been uploaded before:
   ```bash
   git cl issue
   ```
   - **Has issue number** (previously uploaded): stage and amend the current
     commit:
     ```bash
     git add -u && git commit --amend --no-edit
     ```
   - **No issue number** (fresh branch): check if HEAD is already on the
     remote:
     ```bash
     git log origin/main..HEAD --oneline
     ```
     - If HEAD is on remote (no local-only commits), create a new commit:
       ```bash
       git add -u && git commit -m "<descriptive message>"
       ```
     - If HEAD has local-only commits, ask the user whether to amend or
       create a new commit.
   - **Skip this step** if the calling context already created the commit
     with its final message and there's nothing left to stage (`git status`
     clean). Re-running this step in that case would either no-op
     (`--amend --no-edit`) or, worse, trigger the "ask the user" branch for a
     decision the calling skill already made deliberately.

3. **Precondition: none — always run.** Check the commit message with the
   `v8-commit-message-checker-formater` skill — it catches the issues
   Gerrit's web-UI "Format" button would otherwise silently fix (trailing
   whitespace, body paragraphs not optimally wrapped at 72 chars, runs of 2+
   blank lines), plus the subject-line-length warning Gerrit prints
   non-fatally on upload:
   ```bash
   git log -1 --format=%B | .claude/skills/v8-commit-message-checker-formater/check_commit_message.py
   ```
   - If it reports issues other than the subject, fix them mechanically and
     re-amend:
     ```bash
     git log -1 --format=%B | .claude/skills/v8-commit-message-checker-formater/check_commit_message.py --fix | git commit --amend -F -
     ```
   - An overlong subject needs a human rewrite instead (`--fix` deliberately
     leaves it alone) — shorten it and re-amend, then re-check.

4. **Precondition: none — always run.** Upload:
   ```bash
   git cl upload --bypass-hooks -f
   ```

5. **Precondition: none — always run.** Print the CL URL from the upload
   output.

## Error Handling

- If upload fails with `You have not done ReAuth`, ask the user to run `! git credential-luci reauth` and retry.
