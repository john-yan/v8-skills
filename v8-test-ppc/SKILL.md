---
name: v8-test-ppc
description: >
  Build and test V8 changes on native PPC64 hardware.
  Syncs modified files to the remote docker container, builds with ninja,
  and runs the V8 test suite. Use when the user says "test on p9",
  "test on p10", "run ppc tests", "build on ppc", "test on native ppc",
  "/v8-test-ppc", or similar.
---

# V8 Native PPC Test

Set these variables before running commands. Defaults: P9 release build.

```bash
HOST=ibm-fyre-p9
CTR=johnyan
V8_MODE=release  # or debug
```

Available hosts (use SSH alias, not IP — bridge proxy required):

| Alias | CPU | Short name |
|---|---|---|
| `ibm-fyre-p9` | POWER9 | p9 |
| `powerforisv-p11` | POWER11 | p11 |

If the container does not exist on the remote, see
[references/container-setup.md](references/container-setup.md) to create
and prepare it first.

Run each step sequentially. Skip steps as needed (e.g. skip sync
if already up to date, skip tests if only checking build).

## Step 0: Verify container

Check that the container exists and is running, then confirm the base
commit matches.

```bash
ssh $HOST "docker inspect -f '{{.State.Status}}' $CTR 2>/dev/null || echo 'NOT_FOUND'"
```

- If `NOT_FOUND`: see [references/container-setup.md](references/container-setup.md)
- If `exited`: run `ssh $HOST "docker start $CTR"`
- If `running`: proceed

Verify dependencies exist inside the container:

```bash
ssh $HOST "docker exec $CTR bash -c 'which ninja && which gn && which clang++ && which rsync && rustc --version'" 
```

Any missing tool means the container was not fully prepared — see
[references/container-setup.md](references/container-setup.md).

## Step 1: Ensure V8 repo exists

```bash
ssh $HOST "docker exec $CTR bash -c 'ls /workdir/v8/.git'" 
```

If missing, fetch it (this takes a while on first run):

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir && fetch v8'"
```

## Step 2: Verify base commit (REQUIRED — run every time)

Always verify the base commit matches before syncing. If mismatched,
the diff will apply against the wrong base and produce wrong results.

```bash
.claude/skills/v8-test-ppc/scripts/verify-base-commit.sh $HOST $CTR
```

**If mismatched** — first try fetching from the upstream remote:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && git remote update && git checkout $LOCAL_HEAD'"
```

If that fails (commit not on any remote), transfer via git bundle:

```bash
git bundle create /tmp/v8.bundle FETCH_HEAD..HEAD
scp /tmp/v8.bundle $HOST:/tmp/
ssh $HOST "docker cp /tmp/v8.bundle $CTR:/tmp/ && \
  docker exec $CTR bash -c 'cd /workdir/v8 && git checkout -- . && \
  git fetch /tmp/v8.bundle HEAD && git checkout FETCH_HEAD'"
```

If that fails (no common ancestor), use a deeper range or `--all`:

```bash
git bundle create /tmp/v8.bundle HEAD~50..HEAD
```

## Step 3: Sync changes to remote

rsync only the modified files directly into the container. Only changed
bytes are transferred and only changed files trigger recompilation.

```bash
.claude/skills/v8-test-ppc/scripts/sync-to-ppc.sh $HOST $CTR
```

**Full reset (fallback)** — use when the remote is in a bad state and
needs to match the local tree exactly:

```bash
git diff > /tmp/patch.diff
scp /tmp/patch.diff $HOST:/tmp/
ssh $HOST "docker cp /tmp/patch.diff $CTR:/tmp/ && \
  docker exec $CTR bash -c 'cd /workdir/v8 && git checkout -- . && \
  git apply /tmp/patch.diff'"
```

## Step 4: Fetch dependencies

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && gclient sync -D'"
```

## Step 5: Strip unsupported compiler flags

The remote clang is older and doesn't support some flags. Run after
every `gclient sync -D`:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  find build/ \( -name \"*.gn\" -o -name \"*.gni\" \) | xargs sed -i \
    -e \"/-Wno-unsafe-buffer-usage-in-static-sized-array/d\" \
    -e \"/-Wno-uninitialized-const-pointer/d\" \
    -e \"/-Wno-unused-but-set-global/d\" \
    -e \"/-fno-lifetime-dse/d\" \
    -e \"/-fsanitize-ignore-for-ubsan-feature/d\" \
    -e \"/-fdiagnostics-show-inlining-chain/d\"'"
```

## Step 6: Ensure build directory exists

```bash
ssh $HOST "docker exec $CTR bash -c 'ls /workdir/v8/out/ppc64.$V8_MODE/args.gn'" 
```

If missing, create it:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  mkdir -p out/ppc64.$V8_MODE && \
  cp /home/ppc64/$V8_MODE.gn out/ppc64.$V8_MODE/args.gn && \
  gn gen out/ppc64.$V8_MODE'"
```

## Step 7: Build

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  gn gen out/ppc64.$V8_MODE && ninja -j16 -C out/ppc64.$V8_MODE'"
```

## Step 8: Run tests

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  tools/run-tests.py -j16 --outdir=out/ppc64.$V8_MODE -p dots --timeout=120 \
  2>&1 | tee /tmp/test-results.log | tail -30'"
```

With a test filter:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  tools/run-tests.py -j16 --outdir=out/ppc64.$V8_MODE -p dots --timeout=120 \
  \"cctest/test-api/*\" 2>&1 | tee /tmp/test-results.log | tail -30'"
```

## Notes

- Build uses `-j16` to avoid resource exhaustion on shared hardware.
- Always pipe command output through `tee` to save logs on the remote
  for later reference (e.g. `2>&1 | tee /tmp/build.log`).
