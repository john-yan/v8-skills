---
name: gerrit-cl-monitoring
description: Monitor a Gerrit CL for approval, land it when ready, and handle review comments. Use when asked to "watch", "monitor", "babysit" a CL, or to check if a CL is approved and land it.
---

# Gerrit CL Monitoring

Monitor a Chromium Gerrit CL through the review cycle: watch for comments, address feedback, and land when approved.

## Setup

Schedule a monitoring loop that invokes `/gerrit-cl-check` every 5 minutes:

```
/loop 5m /gerrit-cl-check <BRANCH_NAME>. Cancel the loop after the CL is landed.
```

Each iteration the `gerrit-cl-check` skill will:
1. Fetch comments (using `tail -30` to catch buried approvals)
2. Address unresolved comments (fix, format, test on p11, re-upload)
3. Land the CL if approved

## After the CL lands

Cancel the monitoring loop:

```
CronDelete <job_id>
```

For CL chains, rebase downstream branches:

```bash
git fetch origin main
git checkout <next-branch>
git branch --set-upstream-to=origin/main <next-branch>
git rebase origin/main
# Rebase all downstream branches too
```

## CL chain setup

For a series of dependent CLs, set each branch's upstream to the previous branch so `git cl upload` only sends one commit per CL:

```bash
git branch --set-upstream-to=origin/main branch-B1
git branch --set-upstream-to=branch-B1 branch-B2
git branch --set-upstream-to=branch-B2 branch-B3
```

To update a CL description from the local commit message:

```bash
git cl description -n + -f
```

## Common issues

### Auth expired
If upload fails with "ReAuth", ask the user to run:
```
! git credential-luci reauth
```

### CQ fails with Review-Enforcement
The CR+1 didn't carry over to the latest patchset. The reviewer needs to re-approve on the current patchset.

### Cherry-pick reverts changes
When cherry-picking onto a modified base, git's 3-way merge can silently revert earlier changes. After each cherry-pick, verify critical changes are preserved:
```bash
grep -n '<function_name>' <file>
```
