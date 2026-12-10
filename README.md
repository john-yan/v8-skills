# v8-skills

Agent skills for [V8](https://v8.dev) development on Chromium infrastructure,
with a focus on IBM PowerPC (ppc64le) and IBM Z (s390x) ports.

Each directory is an [Agent Skill](https://antigravity.google/docs/skills.md) —
a self-contained folder with a `SKILL.md` instruction file — usable by any
agent that supports the open skill format (Antigravity, Claude Code, Codex,
etc.).

## Skills

| Skill | Purpose |
|---|---|
| `v8-test-ppc` | Build and test V8 changes on native PPC64 hardware (remote docker container) |
| `v8-test-s390` | Build and test V8 changes on native IBM Z / s390x hardware |
| `v8-jenkins-ci` | Check, inspect, and manage IBM V8 Jenkins CI jobs and build logs via `jcli_ibm` |
| `cleanup-r0-ppc` | Replace explicit `r0` register usage with `UseScratchRegisterScope` in V8 PPC codegen, verify on hardware, and upload the CL |
| `v8-upload` | Format, amend, and upload V8 CLs to Chromium Gerrit code review |
| `v8-commit-message-checker-formater` | Check and fix V8 commit message formatting before upload |
| `gerrit-cl-check` | Check a Gerrit CL for comments/approval and land it when ready |
| `gerrit-cl-monitoring` | Monitor a Gerrit CL through the review cycle on a loop |

## Installation

Clone the repo and symlink (or copy) it into your agent's skills directory:

```bash
git clone https://github.com/john-yan/v8-skills.git ~/chromium/v8-skills

# Antigravity / open .agents format (per project)
ln -s ~/chromium/v8-skills /path/to/v8/.agents/skills

# Claude Code (per project)
ln -s ~/chromium/v8-skills /path/to/v8/.claude/skills
```

Or register it in Antigravity via `~/.gemini/config/skills.json`:

```json
{
  "entries": [
    { "path": "/home/you/chromium/v8-skills" }
  ]
}
```

## Prerequisites

The hardware-test skills expect:

- SSH aliases for the POWER/s390x test hosts (defined in your `~/.ssh/config`)
- Docker containers prepared on the remote hosts (see
  `v8-test-ppc/references/container-setup.md`)
- Chromium `depot_tools` (`git cl`, `fetch`, `gclient`) on your local machine

## License

[MIT](LICENSE)
