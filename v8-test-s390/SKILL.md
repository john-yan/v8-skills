---
name: v8-test-s390
description: >
  Build and test V8 changes on native IBM Z (s390x) hardware.
  Syncs modified files to the remote docker container on ibm-fyre-z14,
  builds with ninja, and runs the V8 test suite. Use when the user says
  "test on s390", "test on z14", "test on s390x", "run s390 tests",
  "build on s390x", "/v8-test-s390", or similar.
---

# V8 Native S390x Test

Set these variables before running commands. Defaults: z14 release build.

```bash
HOST=ibm-fyre-z14
CTR=johnyan
V8_MODE=release  # or debug, ptrcompr_release, ptrcompr_debug
```

Available hosts (use SSH alias, not IP — bridge proxy required):

| Alias | CPU | Short name |
|---|---|---|
| `ibm-fyre-z14` | IBM z14 (s390x) | z14 / s390x |

If the container does not exist on the remote, see [setup-s390.md](../../../setup-s390.md) to create and prepare it first.

Run each step sequentially. Skip steps as needed (e.g. skip sync if already up to date, skip tests if only checking build).

## Step 0: Verify container

Check that the container exists and is running:

```bash
ssh $HOST "docker inspect -f '{{.State.Status}}' $CTR 2>/dev/null || echo 'NOT_FOUND'"
```

- If `NOT_FOUND`: see [setup-s390.md](../../../setup-s390.md)
- If `exited`: run `ssh $HOST "docker start $CTR"`
- If `running`: proceed

Verify dependencies exist inside the container:

```bash
ssh $HOST "docker exec $CTR bash -c 'which ninja && which gn && which clang++ && which rsync && rustc --version'"
```

## Step 1: Ensure V8 repo exists

```bash
ssh $HOST "docker exec $CTR bash -c 'ls /workdir/v8/.git'"
```

If missing, fetch it (this takes a while on first run):

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir && fetch v8'"
```

## Step 2: Verify base commit (REQUIRED — run every time)

Always verify the base commit matches before syncing:

```bash
.claude/skills/v8-test-s390/scripts/verify-base-commit.sh $HOST $CTR
```

**If mismatched** — fetch from upstream:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && git remote update && git checkout $LOCAL_HEAD'"
```

If that fails (commit not on remote), transfer via git bundle:

```bash
git bundle create /tmp/v8.bundle FETCH_HEAD..HEAD
scp /tmp/v8.bundle $HOST:/tmp/
ssh $HOST "docker cp /tmp/v8.bundle $CTR:/tmp/ && \
  docker exec $CTR bash -c 'cd /workdir/v8 && git checkout -- . && \
  git fetch /tmp/v8.bundle HEAD && git checkout FETCH_HEAD'"
```

## Step 3: Sync changes to remote

rsync only modified files directly into the container:

```bash
.claude/skills/v8-test-s390/scripts/sync-to-s390.sh $HOST $CTR
```

## Step 4: Fetch dependencies

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && gclient sync -D'"
```

## Step 5: Strip unsupported compiler flags

The remote clang is older/distro-packaged and doesn't support some flags. Run after every `gclient sync -D` (Note: do NOT strip `-Wno-uninitialized-const-pointer` as Clang 21 supports it and debug builds require it):

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  find build/ \( -name \"*.gn\" -o -name \"*.gni\" \) | xargs sed -i \
    -e \"/-Wno-stringop-overread/d\" \
    -e \"/-Wno-unsafe-buffer-usage-in-static-sized-array/d\" \
    -e \"/-Wno-unused-but-set-global/d\" \
    -e \"/-fno-lifetime-dse/d\" \
    -e \"/-fsanitize-ignore-for-ubsan-feature/d\" \
    -e \"/-fdiagnostics-show-inlining-chain/d\"'"
```

## Step 6: Ensure build directory exists

```bash
ssh $HOST "docker exec $CTR bash -c 'ls /workdir/v8/out/s390x.$V8_MODE/args.gn'"
```

If missing, create it from template:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  mkdir -p out/s390x.$V8_MODE && \
  cp /home/s390x/$V8_MODE.gn out/s390x.$V8_MODE/args.gn && \
  gn gen out/s390x.$V8_MODE'"
```

## Step 7: Build

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  gn gen out/s390x.$V8_MODE && ninja -j16 -C out/s390x.$V8_MODE'"
```

## Step 8: Run tests

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  tools/run-tests.py -j16 --outdir=out/s390x.$V8_MODE -p dots --timeout=120 \
  2>&1 | tee /tmp/test-results.log | tail -30'"
```

With a test filter:

```bash
ssh $HOST "docker exec $CTR bash -c 'cd /workdir/v8 && \
  tools/run-tests.py -j16 --outdir=out/s390x.$V8_MODE -p dots --timeout=120 \
  \"cctest/test-api/*\" 2>&1 | tee /tmp/test-results.log | tail -30'"
```
