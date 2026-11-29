#!/usr/bin/env python3
"""Externalize embedded assets in the supplied standalone index.html.

The HTML and campaign content stay intact; data-URI fonts, images and films are
replaced by URLs to the byte-identical files already under assets/. This lets
the browser cache media independently and lazy-load images instead of parsing
and downloading the entire 4.5 MB document before first paint.

Usage: python3 tools/optimize_html.py [--check]
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / 'index.html'
ASSETS = ROOT / 'assets'
DATA_URI = re.compile(r'data:([^;]+);base64,([A-Za-z0-9+/=]+)')
ASSET_REF = re.compile(r'assets/[A-Za-z0-9_./-]+\.(?:woff2?|webp|jpe?g|png|gif|mp4|webm|css|js)')


def asset_index():
    return {
        hashlib.sha256(path.read_bytes()).hexdigest(): path.relative_to(ROOT).as_posix()
        for path in ASSETS.rglob('*') if path.is_file()
    }


def externalize(source: str, files: dict[str, str]):
    used: set[str] = set()
    def replace(match):
        payload = base64.b64decode(match.group(2), validate=True)
        digest = hashlib.sha256(payload).hexdigest()
        path = files.get(digest)
        if path is None:
            raise ValueError(f'No matching local asset for embedded {match.group(1)} ({len(payload)} bytes)')
        used.add(path)
        return path
    return DATA_URI.sub(replace, source), used


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if index.html still has embedded base64 assets')
    args = parser.parse_args()
    source = HTML.read_text(encoding='utf-8')
    files = asset_index()
    result, used = externalize(source, files)
    if args.check:
        if result != source:
            raise SystemExit(f'index.html contains {len(used)} embedded assets; run python3 tools/optimize_html.py')
        refs = set(ASSET_REF.findall(source))
        missing = sorted(ref for ref in refs if not (ROOT / ref).is_file())
        if missing:
            raise SystemExit('Missing external assets:\\n  ' + '\\n  '.join(missing))
        print(f'index.html optimized: {HTML.stat().st_size:,} bytes; {len(refs)} external asset refs verified')
        return
    if result == source:
        print(f'index.html already optimized: {HTML.stat().st_size:,} bytes')
        return
    HTML.write_text(result, encoding='utf-8')
    print(f'Externalized {len(used)} assets; HTML reduced from {len(source.encode()):,} to {len(result.encode()):,} bytes')


if __name__ == '__main__':
    main()
