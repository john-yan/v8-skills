---
name: cleanup-r0-ppc
description: >
  Replace explicit r0 register usage with UseScratchRegisterScope in V8 PPC
  (ppc64) codegen, then verify on native PPC hardware and upload the CL.
  Use when the user says "replace r0 with UseScratchRegisterScope",
  "clean up r0 usage on ppc", "use a scratch register instead of r0",
  "/cleanup-r0-ppc", or points at r0 in a ppc macro-assembler / builtins file.
---

# Cleanup r0 usage on PPC

Replace hard-coded uses of the special `r0` register with a scratch register
acquired from `UseScratchRegisterScope`, in V8's PPC64 code generation. This
makes the code consistent with the register-allocator model and avoids relying
on `r0`'s special encoding behavior.

## Workflow order (proceed automatically — do NOT ask)

Run the steps below in order without pausing to ask the user how to sequence
them. In particular, the default is **test before commit/upload**: after the
edit and `git cl format`, go straight into the p11 verification (Step 5), and
only commit + upload (Steps 6–7) once BOTH release and debug pass. Do not ask
"should I test first or commit first?" — testing first is the intended default.

The only points where you still stop and ask the user are the ones already
called out in the steps: a function-signature change (Step 3), or a
verification failure. Otherwise carry the task through upload on your own.

## Background — why this change matters

- On PPC, `r0` is architecturally special: in many instructions (`addi`,
  address computation, etc.) the `r0` field encodes the literal value `0`
  rather than the register's contents. Using it as a genuine value register is
  legal for some instructions (`ld`, `cmp`) but is a footgun and inconsistent
  with how the rest of the assembler allocates temporaries.
- The real scratch pool comes from `Assembler::DefaultTmpList()` in
  `src/codegen/ppc/assembler-ppc.cc`. Verify its current contents before
  reasoning about headroom — historically `{ip, r25, r26, r11}` (4 registers),
  and notably **r0 is not in it**.
- `UseScratchRegisterScope::Acquire()` returns the first free register in that
  pool (historically `ip`).

## Step 0: Start clean from the latest main

Before touching any code, sync the local mirror and cut a fresh branch off the
current tip of `origin/main`, so the change is isolated and rebased on
tip-of-tree from the start:

```bash
git remote update
git checkout origin/main -b ppc-<short-desc>
```

- Pick `<short-desc>` from the function/area being cleaned (e.g.
  `ppc-r0-int32-divide`).
- Do this on a clean working tree. If you already have an uncommitted edit you
  want to carry onto the new branch, that's fine — `git checkout` brings
  non-conflicting changes along.
- The branch is created here, so Step 6 only stages + commits on it (no second
  `git checkout -b`).

## Step 1: Find r0 usages

Locate the `r0` uses to convert. Scope to the file the user selected:

Not every `r0` should be changed. Some are deliberate (e.g. where `r0` must
encode literal 0 in an instruction operand). Read each site before touching it.

## Step 2: Analyze each candidate (do NOT bulk-edit)

For every `r0` you intend to replace, confirm all of the following:

1. **It is used as a real value/temp register**, not for its special
   "literal 0" encoding. If the instruction relies on `r0 == 0` semantics,
   leave it alone.
2. **Scratch-pool headroom.** Check `DefaultTmpList()`. PPC memory ops
   (`LoadU64`, `StoreU64`, `LoadTaggedField` → `DecompressTagged`/`LoadU64`,
   etc.) acquire their OWN scratch internally via `UseScratchRegisterScope`
   for address computation. So if you `Acquire()` a register AND then call a
   load/store using it, the pool must have at least 2 free registers. With a
   4-register pool this is fine, but verify no other `UseScratchRegisterScope`
   is already active in the same function reserving registers.
3. **No aliasing.** The acquired register (e.g. `ip`) must not collide with
   the function's live inputs. Check the function's doc comment and any
   `DCHECK(!AreAliased(...))`. Many PPC helpers already document that they
   clobber `ip`, which makes it a safe acquire target.

State the analysis (per CLAUDE.md house rules: causes + risks + subjective
success rate) before editing.

## Step 3: Apply the minimal edit

Standard transformation — introduce a scoped scratch at the point of use:

```cpp
// before
LoadTaggedField(r0, MemOperand(slot_address));
CmpS64(r0, value);

// after
UseScratchRegisterScope temps(this);
Register scratch = temps.Acquire();
LoadTaggedField(scratch, MemOperand(slot_address));
CmpS64(scratch, value);
```

Keep the diff minimal — only the lines that used `r0`. Do not change function
signatures or restructure surrounding code unless the user asks.

If the `r0` was a scratch parameter of the function itself (like the historical
`Drop(Register count, Register scratch)`), you may instead drop the parameter
and acquire internally — but that changes the signature and all call sites, so
confirm with the user first and update the `.h` declaration and every caller.

## Step 4: Format

```bash
git cl format
```

## Step 5: Verify on native PPC

Build and run the full suite on p11 via the `v8-test-ppc` skill. Because most
of these are debug-only / assertion paths, run BOTH release and debug,
**sequentially** (release first, then debug — never in parallel on the same
host):

- Trigger: `/v8-test-ppc` (say "test on p11").
- Expect "All tests succeeded" for both modes. A register-substitution that is
  correct produces zero test-result changes.

The write-barrier / macro-assembler paths are exercised broadly across the
suite, so a clean full-suite pass in both modes is strong coverage even for a
flag-gated (`slow_debug_code`) block.

## Step 6: Commit

Follow project commit conventions (see CLAUDE.md):

- Message prefix `ppc64:`.
- No `Bug:`, `Change-Id:`, or `Co-Authored-By:` tags.
- End the message with `IT: 8`.
- Body: **fewer than 3 sentences** (at most 2). Keep it to the mechanical
  change: what used r0 and for what, and what is acquired instead. Do NOT
  mention that `r0` is architecturally special / encodes literal 0 in
  operand fields / is a footgun — that rationale stays out of the commit
  message entirely. Kept-r0 notes (e.g. deliberately-kept zero-base sites)
  may be compressed into one of the two sentences.

The dedicated branch already exists (created in Step 0), so just stage and
commit the change on it:

```bash
git add <changed files>
git commit -F - <<'EOF'
ppc64: use temps under <Function>

<what used r0 and how; acquire a scratch from UseScratchRegisterScope
instead. Optional second sentence: kept-r0 sites or safety note.>

IT: 8
EOF
```

The `ppc64: use temps under <Function>` subject fits within 72 chars for
function names up to ~49 chars. For longer names, fall back to the more
compact `ppc64: <Function>: use temps` form — Step 7 below will catch it
either way if it's still too long.

## Step 7: Check message and upload

Hand off to the `v8-upload` skill's Steps 3-5 (commit-message check/fix,
upload, print CL URL) — skip its Steps 0-2, since testing (Step 5 above) and
the commit itself (Step 6 above) are already done here and re-running those
would either no-op or incorrectly re-ask a question this skill already
answered on its own:

- Step 3: run `v8-commit-message-checker-formater`'s checker, `--fix` what
  it can, and hand-shorten the subject if that's what's still flagged (see
  the fallback form above).
- Step 4: `git cl upload -f --bypass-hooks`.
- Step 5: print the CL URL.

Notes carried over from `v8-upload`'s error handling:
- If it prints `You have not done ReAuth`, run `git credential-luci reauth`
  yourself (the security key is available to this session), then retry the
  upload.
- `git cl upload` does NOT update an existing CL's description. For a
  brand-new CL the commit message becomes the description automatically. To
  sync an edited message onto an existing CL (e.g. after fixing the message
  post-upload), run `git cl desc -n + -f` first.

## Safety checklist

- [ ] Started from a fresh branch off latest `origin/main` (`git remote update`).
- [ ] Confirmed each `r0` is a value/temp use, not a literal-0 encoding.
- [ ] Checked `DefaultTmpList()` has enough headroom for internal load/store scratch.
- [ ] No aliasing with live inputs; acquired reg already clobbered per doc comment.
- [ ] Minimal diff; no signature/architecture changes without approval.
- [ ] `git cl format` run.
- [ ] Release AND debug pass on p11, run sequentially.
- [ ] Commit message ends with `IT: 8`, no forbidden tags.
- [ ] Commit message body is at most 2 sentences and says nothing about
      `r0` being architecturally special / literal-0 encoding.
- [ ] `v8-commit-message-checker-formater` (`check_commit_message.py`) reports no issues (subject ≤ 72 chars, body wrapped at 72, no trailing whitespace, no 2+ blank-line runs).
