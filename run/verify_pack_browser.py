#!/usr/bin/env python3
"""Render the owned pack journey. No house, GPU, live image or service is used."""
import html
import json
from pathlib import Path
import subprocess
import sys
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import test_household_connection_browser as owned


class BrowserHA(owned.OwnedHA):
    def do_GET(self):
        parts = urllib.parse.urlsplit(self.path)
        if parts.path != '/auth/authorize':
            return super().do_GET()
        fields = urllib.parse.parse_qs(parts.query)
        target = fields['redirect_uri'][0] + '?' + urllib.parse.urlencode(dict(state=fields['state'][0], code='owned-code'))
        raw = ('<!doctype html><title>Owned HA fixture</title><h1>Owned authorization fixture</h1>'
            '<a href="' + html.escape(target) + '">Approve owned fixture</a>').encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def main():
    owned.OwnedHA = BrowserHA
    case = owned.ConnectionBrowserJourney()
    try:
        case.setUp()
        case.owned.f.process.terminate()
        case.owned.f.process.wait(8)
        case.owned.config['pack']['routinesEnabled'] = True
        case.owned.path.write_text(json.dumps(case.owned.config))
        case.owned.start_gateway()
        case.owned.start_worker()
        subprocess.run(['node', str(ROOT/'run/verify_pack_browser.mjs')], cwd=ROOT, timeout=150, check=True)
        assert not case.tokens.exists(), 'Browser revocation retained its credential'
        assert '/auth/revoke' in case.source.calls
        assert len(case.owned.model.calls) == 3, 'Management or display unexpectedly called inference'
    finally:
        case.doCleanups()


if __name__ == '__main__':
    main()
