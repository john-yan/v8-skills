#!/usr/bin/env python3
"""Check (and optionally fix) a commit message for the formatting issues
Gerrit's web UI "Format" button would otherwise silently apply: trailing
whitespace, paragraphs not optimally wrapped at 72 chars, and runs of 2+
blank lines. Also checks the subject line length (Gerrit's separate
72-char warning).

"Wrapped at 72 chars" means a real greedy reflow (like `textwrap.fill`),
not just "no single line exceeds 72 chars" -- a paragraph where every
line individually fits under 72 chars can still get rewrapped by Gerrit
if the lines aren't packed as full as they could be. This tool reflows
each prose paragraph and compares it against the original to catch that
case, not just overlong lines.

Trailer blocks (lines matching `Key: value`, e.g. `IT:`, `Bug:`,
`Change-Id:`) are never reflowed or length-checked -- they're meant to
stay one value per line.

By default this only CHECKS and reports issues (exit 0 if clean, 1 if
not) so problems can be fixed deliberately rather than silently
rewritten. Pass --fix to instead print a corrected message to stdout.
--fix can trim trailing whitespace, condense blank-line runs, and
reflow paragraphs, but it deliberately does NOT shorten an overlong
subject line -- that requires a human judgment call about wording (see
the cleanup-r0-ppc skill for the convention used there), not a
mechanical rewrite.

Usage:
  git log -1 --format=%B | check_commit_message.py          # check stdin
  check_commit_message.py <git-ref>                          # check a ref
  git log -1 --format=%B | check_commit_message.py --fix     # fix stdin
  check_commit_message.py --fix <git-ref>                    # fix a ref
"""
import re
import subprocess
import sys
import textwrap

TRAILER_RE = re.compile(r'^[A-Za-z][A-Za-z-]*:\s')
SUBJECT_LIMIT = 72
BODY_WIDTH = 72


def get_message(ref):
    if ref:
        return subprocess.check_output(
            ['git', 'log', '-1', '--format=%B', ref], text=True)
    return sys.stdin.read()


def find_blocks(lines):
    """Group 1-indexed body lines (everything after the subject) into
    contiguous non-blank blocks, skipping blank lines between them."""
    blocks = []
    current = []
    for i, line in enumerate(lines[1:], start=2):
        if line == '':
            if current:
                blocks.append(current)
                current = []
            continue
        current.append((i, line))
    if current:
        blocks.append(current)
    return blocks


def check(message):
    issues = []
    lines = message.rstrip('\n').split('\n')

    if not lines or not lines[0]:
        issues.append('Empty commit message.')
        return issues

    subject = lines[0]
    if len(subject) > SUBJECT_LIMIT:
        issues.append(
            f'Subject line is {len(subject)} chars (> {SUBJECT_LIMIT}): '
            f'{subject!r}')

    if len(lines) > 1 and lines[1] != '':
        issues.append('Line 2 should be blank (separates subject from body).')

    blank_run = 0
    for i, line in enumerate(lines, start=1):
        if line != line.rstrip():
            issues.append(f'Line {i} has trailing whitespace: {line!r}')
        if line == '':
            blank_run += 1
            if blank_run >= 2:
                issues.append(f'Line {i} is part of a run of 2+ blank lines.')
        else:
            blank_run = 0

    for block in find_blocks(lines):
        texts = [text for _, text in block]
        start_line = block[0][0]
        trailer_flags = [bool(TRAILER_RE.match(t)) for t in texts]

        if all(trailer_flags):
            continue  # footer block (IT:, Bug:, Change-Id:, ...) - not wrapped
        if any(trailer_flags):
            issues.append(
                f'Block starting at line {start_line} mixes prose with a '
                f'trailer line (e.g. "IT:"/"Change-Id:") - put a blank line '
                f'before the footer block.')
            continue

        joined = ' '.join(t.strip() for t in texts)
        refilled = textwrap.fill(joined, width=BODY_WIDTH).splitlines()
        if texts != refilled:
            issues.append(
                f'Paragraph starting at line {start_line} is not optimally '
                f'wrapped at {BODY_WIDTH} chars. Reflowed, it would be:\n'
                f'      ' + '\n      '.join(refilled))

    return issues


def fix(message):
    """Return a corrected message: trims trailing whitespace, condenses
    blank-line runs, and reflows prose paragraphs. Leaves the subject
    line and trailer blocks untouched."""
    lines = [l.rstrip() for l in message.rstrip('\n').split('\n')]

    condensed = []
    prev_blank = False
    for line in lines:
        if line == '':
            if prev_blank:
                continue
            prev_blank = True
        else:
            prev_blank = False
        condensed.append(line)
    lines = condensed

    out = lines[:]
    for block in reversed(find_blocks(lines)):
        texts = [text for _, text in block]
        line_nos = [n for n, _ in block]
        if any(TRAILER_RE.match(t) for t in texts):
            continue  # footer block, leave untouched
        joined = ' '.join(t.strip() for t in texts)
        refilled = textwrap.fill(joined, width=BODY_WIDTH).splitlines()
        if texts == refilled:
            continue
        start_idx = line_nos[0] - 1
        end_idx = line_nos[-1] - 1
        out[start_idx:end_idx + 1] = refilled

    return '\n'.join(out) + '\n'


def main(argv):
    args = argv[1:]
    do_fix = '--fix' in args
    args = [a for a in args if a != '--fix']
    ref = args[0] if args else None

    message = get_message(ref)

    if do_fix:
        sys.stdout.write(fix(message))
        return 0

    issues = check(message)
    if not issues:
        print('OK: no formatting issues found.')
        return 0
    print(f'Found {len(issues)} formatting issue(s):')
    for issue in issues:
        print(f'  - {issue}')
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
