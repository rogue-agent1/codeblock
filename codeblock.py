#!/usr/bin/env python3
"""codeblock — Extract, count, and manage code blocks from markdown files.

Usage:
    codeblock.py extract README.md
    codeblock.py extract README.md --lang python
    codeblock.py count README.md
    codeblock.py run README.md --block 1
    codeblock.py inject README.md --block 1 --file output.py
"""

import sys
import re
import os
import json
import argparse
import subprocess
import tempfile


FENCE_RE = re.compile(r'^```(\w*)\s*$')


def extract_blocks(text):
    """Extract all fenced code blocks from markdown."""
    blocks = []
    in_block = False
    lang = ''
    lines = []
    start_line = 0

    for i, line in enumerate(text.split('\n')):
        if not in_block:
            m = FENCE_RE.match(line)
            if m:
                in_block = True
                lang = m.group(1)
                lines = []
                start_line = i + 1
        else:
            if line.strip() == '```':
                blocks.append({
                    'index': len(blocks) + 1,
                    'lang': lang or 'text',
                    'code': '\n'.join(lines),
                    'start_line': start_line,
                    'end_line': i,
                    'lines': len(lines),
                })
                in_block = False
            else:
                lines.append(line)

    return blocks


def read_input(path):
    if path == '-':
        return sys.stdin.read()
    with open(path) as f:
        return f.read()


def cmd_extract(args):
    text = read_input(args.file)
    blocks = extract_blocks(text)

    if args.lang:
        blocks = [b for b in blocks if b['lang'] == args.lang]

    if args.block:
        blocks = [b for b in blocks if b['index'] == args.block]

    if args.json:
        print(json.dumps(blocks, indent=2))
        return

    for b in blocks:
        if len(blocks) > 1 or not args.raw:
            print(f'--- Block {b["index"]} ({b["lang"]}, {b["lines"]} lines, L{b["start_line"]}) ---')
        print(b['code'])
        if len(blocks) > 1:
            print()


def cmd_count(args):
    text = read_input(args.file)
    blocks = extract_blocks(text)

    lang_counts = {}
    total_lines = 0
    for b in blocks:
        lang_counts[b['lang']] = lang_counts.get(b['lang'], 0) + 1
        total_lines += b['lines']

    print(f'Code blocks: {len(blocks)}')
    print(f'Total lines: {total_lines}')
    print()
    for lang, count in sorted(lang_counts.items(), key=lambda x: -x[1]):
        print(f'  {lang:<15} {count}')


def cmd_run(args):
    text = read_input(args.file)
    blocks = extract_blocks(text)

    if args.block:
        target = [b for b in blocks if b['index'] == args.block]
    else:
        # Run first executable block
        executable = ('python', 'python3', 'bash', 'sh', 'node', 'js')
        target = [b for b in blocks if b['lang'] in executable][:1]

    if not target:
        print('No executable code block found')
        sys.exit(1)

    block = target[0]
    lang = block['lang']

    runners = {
        'python': ['python3'],
        'python3': ['python3'],
        'bash': ['bash'],
        'sh': ['sh'],
        'node': ['node', '-e'],
        'js': ['node', '-e'],
        'javascript': ['node', '-e'],
    }

    runner = runners.get(lang)
    if not runner:
        print(f'No runner for language: {lang}')
        sys.exit(1)

    if runner[-1] == '-e':
        # Inline execution
        result = subprocess.run(runner + [block['code']], capture_output=not args.live)
    else:
        # Temp file execution
        with tempfile.NamedTemporaryFile(mode='w', suffix=f'.{lang}', delete=False) as f:
            f.write(block['code'])
            tmp = f.name
        try:
            result = subprocess.run(runner + [tmp], capture_output=not args.live)
        finally:
            os.unlink(tmp)

    if not args.live and result.stdout:
        print(result.stdout, end='')
    if result.returncode != 0:
        if result.stderr:
            print(result.stderr, end='', file=sys.stderr)
        sys.exit(result.returncode)


def cmd_inject(args):
    """Replace a code block's content with file contents."""
    with open(args.file) as f:
        text = f.read()

    with open(args.source) as f:
        new_code = f.read().rstrip('\n')

    blocks = extract_blocks(text)
    target = [b for b in blocks if b['index'] == args.block]
    if not target:
        print(f'Block {args.block} not found')
        sys.exit(1)

    block = target[0]
    lines = text.split('\n')

    # Replace lines between fences
    new_lines = lines[:block['start_line']] + new_code.split('\n') + lines[block['end_line']:]
    result = '\n'.join(new_lines)

    with open(args.file, 'w') as f:
        f.write(result)
    print(f'Injected {len(new_code.split(chr(10)))} lines into block {args.block}')


def main():
    p = argparse.ArgumentParser(description='Markdown code block manager')
    p.add_argument('--json', action='store_true')
    sub = p.add_subparsers(dest='cmd', required=True)

    s = sub.add_parser('extract', help='Extract code blocks')
    s.add_argument('file')
    s.add_argument('--lang', help='Filter by language')
    s.add_argument('--block', type=int, help='Specific block number')
    s.add_argument('--raw', action='store_true', help='No headers')
    s.set_defaults(func=cmd_extract)

    s = sub.add_parser('count', help='Count code blocks by language')
    s.add_argument('file')
    s.set_defaults(func=cmd_count)

    s = sub.add_parser('run', help='Execute a code block')
    s.add_argument('file')
    s.add_argument('--block', type=int, help='Block number to run')
    s.add_argument('--live', action='store_true', help='Stream output')
    s.set_defaults(func=cmd_run)

    s = sub.add_parser('inject', help='Replace block content from file')
    s.add_argument('file', help='Markdown file')
    s.add_argument('--block', type=int, required=True)
    s.add_argument('--source', required=True, help='Source file')
    s.set_defaults(func=cmd_inject)

    args = p.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
