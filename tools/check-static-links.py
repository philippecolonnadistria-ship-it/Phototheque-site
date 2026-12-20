"""Offline check of local HTML assets; no network or deployment.
Usage: python tools/check-static-links.py DIRECTORY
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import sys

class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if value and ((tag in ('img','script','source') and key == 'src') or (tag == 'link' and key == 'href')):
                self.links.append(value)

def check(root):
    root = Path(root).resolve()
    pages = list(root.rglob('*.html'))
    errors = [] if pages else ['No HTML pages found']
    for page in pages:
        parser = Assets()
        parser.feed(page.read_text(encoding='utf-8'))
        for link in parser.links:
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            path = unquote(url.path)
            target = ((root / path.lstrip('/')) if path.startswith('/') else (page.parent / path)).resolve()
            if not target.is_relative_to(root) or not target.is_file() or target.stat().st_size == 0:
                errors.append(f'{page.relative_to(root)}: invalid asset {link}')
    return errors

if __name__ == '__main__':
    errors = check(sys.argv[1])
    print('\n'.join(errors) if errors else 'Local HTML assets OK')
    sys.exit(bool(errors))
