#!/usr/bin/env python3
"""Build/check the readable preview without touching the supplied production page.

    python3 tools/build.py          regenerate index.dev.html from src/ + assets/
    python3 tools/build.py --check  verify the generated preview is current

The submitted index.html is intentionally independent: tools/optimize_html.py
externalizes its identical embedded assets and verifies those references.
"""
from __future__ import annotations
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
read = lambda path: open(path, encoding='utf8').read()


def assemble():
    doc = read(os.path.join(SRC, 'index.html'))
    links = re.findall(r'[ \t]*<link rel="stylesheet" href="(css/[^"]+\.css)">\n?', doc)
    if not links:
        sys.exit('build.py: no stylesheet links in src/index.html')
    css = ''.join(read(os.path.join(SRC, href)) for href in links)
    first = f'<link rel="stylesheet" href="{links[0]}">'
    last = f'<link rel="stylesheet" href="{links[-1]}">'
    start, end = doc.index(first), doc.index(last) + len(last)
    doc = doc[:start] + '<style>\n' + css + '</style>' + doc[end:]

    scripts = re.findall(r'<script src="([^"]+\.js)"></script>', doc)
    if not scripts:
        sys.exit('build.py: no script links in src/index.html')
    for name in scripts:
        body = read(os.path.join(SRC, name))
        doc = doc.replace(f'<script src="{name}"></script>', f'<script>\n{body}</script>', 1)
    return doc.replace('../../assets/', 'assets/').replace('../assets/', 'assets/')


def main():
    check = '--check' in sys.argv[1:]
    if any(arg != '--check' for arg in sys.argv[1:]):
        sys.exit('build.py: only --check is supported')
    text = assemble()
    path = os.path.join(ROOT, 'index.dev.html')
    old = open(path, 'rb').read() if os.path.exists(path) else b''
    new = text.encode('utf8')
    if check:
        if old != new:
            print(f'index.dev.html drift: {len(old):,} bytes on disk; {len(new):,} from src/')
            sys.exit(1)
        print(f'index.dev.html in sync ({len(new):,} bytes)')
        return
    with open(path, 'wb') as output:
        output.write(new)
    print(f'wrote index.dev.html ({len(new):,} bytes)')
    print('index.html preserved; verify it with python3 tools/optimize_html.py --check')


if __name__ == '__main__':
    main()
