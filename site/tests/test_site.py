"""Browser tests for the website. They build _site/ first and need Google Chrome.

    pip install pytest playwright requests
    pytest site/tests -v
"""

import functools
import json
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / '_site'
SRC = ROOT / 'sheets_to_banana' / 'src'

subprocess.run([sys.executable, ROOT / 'scripts' / 'build_site.py'], check=True)
# The built zip makes the package importable, so it doesn't have to be installed.
sys.path[:0] = [str(SITE / 'sheets_to_banana' / 'sheets_to_banana.zip'), str(ROOT / 'sheets_to_banana')]
from tests.csv_helpers import break_header, instrument_row, make_csv, section_label
from tests.test_e2e import EXPECTED_URLS, LIVE_SHEET_URL

SHEET = 'https://docs.google.com/spreadsheets/d/TEST/edit'
CORS = {'access-control-allow-origin': '*'}


@pytest.fixture(scope='session')
def site_url():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=SITE)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{server.server_port}/sheets_to_banana/'
    server.shutdown()


@pytest.fixture(scope='session')
def context():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome')
        yield browser.new_context(viewport={'width': 360, 'height': 740})
        browser.close()


@pytest.fixture
def page(context, site_url):
    page = context.new_page()
    page.goto(site_url)
    yield page
    page.close()


def convert(page, link, tempo='120'):
    """Fill in the form, convert, and return the finished result."""
    page.fill('#link', link)
    page.fill('#tempo', tempo)
    page.click('#convert')
    expect(page.locator('#convert')).to_be_enabled(timeout=90_000)
    return page.locator('#result')


def links(result):
    return [a.get_attribute('href') for a in result.locator('a').all()]


def mock_sheet(page, break_name):
    body = make_csv(break_header(break_name), section_label(), instrument_row('Caixa', ['X']))
    page.route('https://docs.google.com/**', lambda route: route.fulfill(
        body=body, headers={**CORS, 'content-type': 'text/csv'}))


def test_live_sheet(page):
    result = convert(page, LIVE_SHEET_URL)
    if links(result) != EXPECTED_URLS:  # depends on Google, so try twice
        result = convert(page, LIVE_SHEET_URL)
    assert links(result) == EXPECTED_URLS, result.inner_text()
    assert result.locator('a').all_inner_texts() == ['BananaDrum link'] * len(EXPECTED_URLS)
    expect(result).not_to_contain_text('https://')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'scrolls sideways at 360 px'


def test_invalid_link(page):
    expect(convert(page, 'https://example.com')).to_contain_text("doesn't look like a Google Sheets link")


def test_private_sheet(page):
    # Browsers block the redirect to Google's sign-in page.
    page.route('https://docs.google.com/**', lambda route: route.abort())
    expect(convert(page, SHEET)).to_contain_text("doesn't look public")


def test_branch_selector(page):
    def github_api(route):
        if '/branches' in route.request.url:
            data = [{'name': 'main'}, {'name': 'feature/test'}]
        else:
            assert route.request.url.endswith('/contents/sheets_to_banana/src?ref=feature%2Ftest')
            data = [{'name': f.name, 'download_url': f'https://raw.githubusercontent.com/{f.name}'}
                    for f in SRC.glob('*.py')]
        route.fulfill(body=json.dumps(data), headers=CORS)

    def github_file(route):
        source = (SRC / route.request.url.split('/')[-1]).read_text(encoding='utf-8')
        route.fulfill(body=source.replace('bananadrum.net/?', 'bananadrum.net/?from=branch&'), headers=CORS)

    page.route('https://api.github.com/**', github_api)
    page.route('https://raw.githubusercontent.com/**', github_file)
    mock_sheet(page, 'Levada')

    page.click('#advanced summary')
    page.select_option('#branch', 'feature/test')
    result = convert(page, SHEET)
    expect(result).to_contain_text('feature/test')
    assert ['from=branch' in link for link in links(result)] == [True]

    page.select_option('#branch', 'main')
    result = convert(page, SHEET)
    expect(result).not_to_contain_text('feature/test')
    assert ['from=branch' in link for link in links(result)] == [False]


def test_break_name_is_plain_text(page):
    mock_sheet(page, '<img src=x>Levada')
    result = convert(page, SHEET)
    expect(result).to_contain_text('BananaDrum link for "<img src=x>Levada"')
    expect(result.locator('img')).to_have_count(0)
