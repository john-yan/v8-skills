---
name: v8-commit-message-checker-formater
description: >
  Check and fix V8 commit message formatting before `git cl upload`:
  subject line over 72 chars, trailing whitespace, body paragraphs not
  optimally wrapped at 72 chars, and runs of 2+ blank lines -- the same
  issues Gerrit's web-UI "Format" button would otherwise silently fix
  after the fact. Use when the user says "check my commit message",
  "format the commit message", "lint the commit message", or before
  any `git cl upload`/`git cl desc` step in another skill's workflow.
---

# V8 commit message checker/formatter

A standalone script, `check_commit_message.py`, that catches commit-message
formatting problems *before* upload instead of discovering them from a
Gerrit warning or the web UI's "Format" button afterward.

## Why this exists

Gerrit's web UI has a "Format" button on the description editor that silently
trims trailing whitespace, reflows paragraphs to 72 chars, and condenses
blank-line runs. If you only check "is any single line over 72 chars?", you
can still miss cases: a paragraph where every line individually fits under 72
chars can still get rewrapped by Gerrit if the lines aren't packed as full as
they could be, because Gerrit does a real greedy fill, not just a
too-long-line check. This script reflows each paragraph and diffs it against
the original to catch that case too.

## Check mode (default — report only, no changes)

```bash
git log -1 --format=%B | .claude/skills/v8-commit-message-checker-formater/check_commit_message.py
# or, to check a branch/ref without checking it out:
.claude/skills/v8-commit-message-checker-formater/check_commit_message.py <git-ref>
```

Exits 0 with `OK: no formatting issues found.` if clean, or exits 1 and lists
each issue (subject length, trailing whitespace, unwrapped paragraphs with
the suggested reflow shown, 2+ blank-line runs, or a trailer line not
separated from prose by a blank line).

## Fix mode

```bash
git log -1 --format=%B | .claude/skills/v8-commit-message-checker-formater/check_commit_message.py --fix | git commit --amend -F -
```

`--fix` mechanically repairs everything *except* an overlong subject line:
trims trailing whitespace, condenses blank-line runs, and reflows prose
paragraphs (trailer blocks like `IT:`/`Bug:`/`Change-Id:` are left alone,
one value per line, never reflowed).

It deliberately does **not** shorten an overlong subject — that requires a
human judgment call about wording, not a mechanical rewrite. If `--fix`'s
output still fails the check, it will only be for the subject; shorten it by
hand (see `cleanup-r0-ppc`'s convention: drop a redundant `Generate_` prefix,
or fall back to a compact `<Function>: r0 -> scratch reg` style) and re-amend.

## Typical pre-upload flow

```bash
git log -1 --format=%B | .claude/skills/v8-commit-message-checker-formater/check_commit_message.py
# if issues are reported and none of them are the subject:
git log -1 --format=%B | .claude/skills/v8-commit-message-checker-formater/check_commit_message.py --fix | git commit --amend -F -
# re-check to confirm clean (and fix the subject by hand if that's the only
# remaining issue), then:
git cl upload -f --bypass-hooks
```

If the CL was already uploaded once and you're only fixing the description,
sync it to Gerrit with `git cl desc -n + -f` before re-uploading (`git cl
upload` does not push description-only changes on its own).
