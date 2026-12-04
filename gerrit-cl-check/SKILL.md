---
name: gerrit-cl-check
description: Check a Gerrit CL for new comments or approval. Address unresolved comments, or land if approved. Use with /loop for recurring monitoring. Pass the branch name as args.
---

# Gerrit CL Check

Single iteration of a CL monitoring cycle. Expects a branch name as ARGUMENTS.

## 1. Get CL status

```bash
git checkout <BRANCH>
ISSUE=$(git cl issue 2>&1 | grep -oP 'Issue number: \K\d+')
```

### Check submit requirements

```bash
.claude/skills/gerrit-cl-check/scripts/submit-requirement-check.py
```

Exit code 0 means all requirements satisfied — ready to land.

### Check for new comments

```bash
git cl comments 2>&1 | tail -30
```

**Always use `tail -30` or more** — approvals get buried under resolved comment threads.

### Check for merge conflicts

The submit-requirement-check script output or Gerrit status may show `Merge Conflict`. If so, rebase before doing anything else:

```bash
git fetch origin main
git rebase origin/main
# Resolve conflicts if needed
git cl format
git add -u && git commit --amend --no-edit
git cl upload --bypass-hooks -f
```

## 2. Evaluate

- Merge conflict — rebase first (see above)
- New `(unresolved)` comments — go to **Address comments** (even if submit requirements are satisfied)
- All submit requirements `SATISFIED` and no unresolved comments — go to **Land**
- Neither — do nothing, wait for next iteration

## 3a. Address comments

If there are new unresolved comments:

1. Read the comment and understand the requested change
2. `git checkout <branch>` — switch to the CL branch
3. Fix the code as requested
4. `git cl format` — format
5. `git add -u && git commit --amend --no-edit` — amend
6. Test on p11 with `/v8-test-ppc` skill
7. `git cl upload --bypass-hooks -f` — re-upload

## 3b. Land

If approved (`Code-Review+1` + `LGTM`):

```bash
git checkout <branch>
git cl set-commit
```

This sets CQ+2 and submits to the commit queue.
