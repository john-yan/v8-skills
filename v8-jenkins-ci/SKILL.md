---
name: v8-jenkins-ci
description: >
  Check, inspect, and manage IBM V8 Jenkins CI jobs and build logs using
  `jcli_ibm` (a wrapper around `jcli` routed over the `csb-proxy` SOCKS5
  tunnel). Covers checking build history, fetching console logs, searching
  jobs, and triggering/stopping builds. Use when the user asks to check a
  V8 Jenkins job or build, inspect Jenkins CI failures or logs, trigger a
  Jenkins build, or run `/v8-jenkins-ci`.
---

# V8 Jenkins CI (`jcli_ibm`)

Use `jcli_ibm` to interact with the IBM V8 Jenkins CI server (`jenkins_ibm_ci`
profile in `~/.jenkins-cli.yaml`) over the `csb-proxy` SOCKS5 tunnel.

## How It Works

- **`~/.local/bin/jcli`**: Standalone Go Jenkins CLI (`jenkins-zh/jenkins-cli`).
- **`~/.local/bin/jcli_ibm`**: Wrapper modeled on `gh_ibm`:
  1. Auto-starts `ssh -fN csb-proxy` (SOCKS5 on `127.0.0.1:1080`) if not already listening.
  2. Reads the API token from `~/.cred/.jcli-token` (overridable via `JCLI_TOKEN_FILE`).
  3. Runs `jcli --proxy socks5://127.0.0.1:1080 --token "$TOKEN" "$@"`.
- **`~/.jenkins-cli.yaml`** (`0600`, secret-free): Holds server URLs, usernames, and `proxy: socks5://127.0.0.1:1080`.

> **Important:** `jcli` ignores `HTTP_PROXY` / `HTTPS_PROXY` environment variables. Always route via `jcli_ibm` (or pass `--proxy socks5://127.0.0.1:1080`).

## Common Commands

Always prefer `jcli_ibm` over raw `jcli` so the tunnel and token are handled automatically.

### Verify connection & auth
```bash
jcli_ibm user
```

### Search / list jobs
```bash
jcli_ibm job search
jcli_ibm job search s390x
```

### Check build history
```bash
jcli_ibm job history <job-name>
jcli_ibm job history <job-name> --filter ID=<build-id>
jcli_ibm job history <job-name> -o json
```

### Fetch build console log
**Always pass `-s <build-id>` (or `--history <build-id>`) for a specific build** — passing the build ID positionally can fall back to the latest build when combined with `--tail`.

```bash
# Tail of a specific build
jcli_ibm job log <job-name> -s <build-id> --tail 50

# Tail of the latest build
jcli_ibm job log <job-name> --tail 50

# Stream a running build until completion
jcli_ibm job log <job-name> --watch
jcli_ibm job log <job-name> --watch --exit-code
```

*(Note: V8 build logs can be very large; use `--tail <N>` by default instead of dumping the entire log.)*

### Trigger, inspect parameters, or stop a build
```bash
jcli_ibm job param <job-name>
jcli_ibm job build <job-name>
jcli_ibm job stop <job-name> <build-id>
```

### Target a non-default Jenkins profile
```bash
jcli_ibm -j <profile-name> <subcommand>
```

### Stop the SOCKS tunnel (optional)
```bash
pkill -f 'ssh -fN csb-proxy'
```

## Troubleshooting

- **Tunnel fails to start:** Verify the `csb-bridge` VM is running and `ssh csb-proxy` works.
- **401 / 403 authentication error:** Confirm `username` in `~/.jenkins-cli.yaml` matches the Jenkins User ID on `/me/configure`, and regenerate `~/.cred/.jcli-token` if needed.
- **Wrong build log returned:** Use `-s <build-id>` / `--history <build-id>` instead of a positional build number when passing `--tail`.
