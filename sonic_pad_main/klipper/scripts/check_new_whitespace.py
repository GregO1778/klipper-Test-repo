#!/usr/bin/env python3
"""Compare Klipper whitespace diagnostics with the base revision."""

from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile

import check_whitespace as lint


def findings(path, report=False):
    issues = Counter()
    lines = path.read_bytes().split(b'\n')

    def record(filename, number, message):
        if report:
            print('%s:%d: %s' % (filename, number + 1, message))
        issues[(lines[number], message)] += 1

    lint.report_error = record
    lint.check_file(str(path))
    return issues


def main():
    base = subprocess.check_output(
        ['git', 'rev-parse', '--verify', sys.argv[1] + '^{commit}'],
        text=True).strip()
    prefix = subprocess.check_output(
        ['git', 'rev-parse', '--show-prefix'], text=True).strip()
    tracked = set(subprocess.check_output(
        ['git', 'ls-tree', '-r', '--name-only', '-z', base, '.'],
        text=True).split('\0'))
    failed = False
    with tempfile.TemporaryDirectory() as directory:
        for filename in sys.argv[2:]:
            path = Path(filename)
            current = findings(path, report=True)
            if not current:
                continue
            old = Counter()
            if filename in tracked:
                prior = Path(directory) / path.name
                prior.write_bytes(subprocess.check_output(
                    ['git', 'show', base + ':' + prefix + filename]))
                old = findings(prior)
            for (_, message), count in (current - old).items():
                print('%s: %d new: %s' % (filename, count, message))
                failed = True
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
