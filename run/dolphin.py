#!/usr/bin/env python3
"""Bounded AI source collection, Dolphin assessment and explicit channel editions."""
import argparse
from contextlib import contextmanager, closing
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import fcntl
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from cricket import wire_size
from telegram_notifications import (NoRedirect, NotificationError, Telegram, read_config,
                                    read_private, write_private)

ROOT = Path.home() / '.local/state/herd-runtime/dolphin'
DESTINATION = Path.home() / '.config/herd/dolphin/channel.json'
TOKEN_CONFIG = Path.home() / '.config/herd/telegram/config.json'
CHANNEL = 'dolphinnewsletter'
AGENT_URL = 'http://192.168.0.3:17646'
SOURCES = (
    ('https://rss.arxiv.org/rss/cs.MA', 'paper', 'arXiv cs.MA'),
    ('https://rss.arxiv.org/rss/cs.SE', 'paper', 'arXiv cs.SE'),
    ('https://rss.arxiv.org/rss/cs.AI', 'paper', 'arXiv cs.AI'),
    ('https://github.com/microsoft/agent-framework/releases.atom', 'release', 'Microsoft Agent Framework'),
    ('https://github.com/langchain-ai/langgraph/releases.atom', 'release', 'LangGraph'),
    ('https://github.com/openai/openai-agents-python/releases.atom', 'release', 'OpenAI Agents SDK'),
    ('https://huggingface.co/blog/feed.xml', 'article', 'Hugging Face'),
)
TOPICS = ('multi-agent', 'multiagent', 'multi agent', 'agentic', 'agent', 'orchestration',
          'software engineering', 'software development', 'sdlc', 'software factory',
          'software factories', 'code generation', 'coding', 'local model', 'inference',
          'evaluation', 'llm', 'language model')


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def clean(value, cap):
    parser = Text()
    parser.feed(value)
    return ' '.join(' '.join(parser.parts).split())[:cap]


def public_link(url, source):
    """Keep links on the publisher declared by the fixed feed, never model URLs."""
    u = urllib.parse.urlsplit(url)
    if u.username or u.password or u.port not in (None, 443) or u.scheme not in ('http', 'https'):
        raise ValueError('Invalid primary link.')
    if source.startswith('https://rss.arxiv.org/'):
        valid = u.hostname == 'arxiv.org' and re.fullmatch(r'/abs/\d{4}\.\d{4,5}(v\d+)?', u.path)
        path = re.sub(r'v\d+$', '', u.path)
    elif source.startswith('https://github.com/'):
        prefix = urllib.parse.urlsplit(source).path.removesuffix('/releases.atom')
        valid = u.hostname == 'github.com' and u.path.startswith(prefix + '/releases/tag/')
        path = u.path
    else:
        valid = u.hostname == 'huggingface.co' and u.path.startswith('/blog/')
        path = u.path
    if not valid:
        raise ValueError('Primary link outside publisher scope.')
    return urllib.parse.urlunsplit(('https', u.hostname, path, '', ''))


def fetch(url):
    if url not in {s[0] for s in SOURCES}:
        raise ValueError('Source is not allowlisted.')
    request = urllib.request.Request(url, headers={'User-Agent': 'Herd-Dolphin/1.0 (read-only research)'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=15) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError('Feed size limit.')
    return raw


def article_excerpt(url):
    # Hugging Face's feed contains titles only; retrieve bounded publisher evidence.
    checked = public_link(url, SOURCES[-1][0])
    request = urllib.request.Request(checked, headers={'User-Agent': 'Herd-Dolphin/1.0 (read-only research)'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=15) as response:
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError('Article size limit.')
    class Article(Text):
        def __init__(self):
            super().__init__()
            self.depth = 0
        def handle_starttag(self, tag, attrs):
            super().handle_starttag(tag, attrs)
            if tag == 'div':
                if self.depth:
                    self.depth += 1
                elif 'blog-content' in dict(attrs).get('class', '').split():
                    self.depth = 1
        def handle_endtag(self, tag):
            super().handle_endtag(tag)
            if tag == 'div' and self.depth:
                self.depth -= 1
        def handle_data(self, data):
            if self.depth:
                super().handle_data(data)
    parser = Article()
    parser.feed(raw.decode('utf-8', errors='replace'))
    text = ' '.join(' '.join(parser.parts).split())
    if len(text) < 200:
        raise ValueError('Article body evidence is unavailable.')
    return text[:1800]


def timestamp(text):
    try:
        result = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        result = parsedate_to_datetime(text)
    if result.tzinfo is None:
        raise ValueError('Source date needs timezone.')
    return result.astimezone(timezone.utc)


def parse_feed(raw, source, kind, publisher, current, get_article=None, issues=None):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('XML declarations are not supported.')
    root = ET.fromstring(raw)
    atom = '{http://www.w3.org/2005/Atom}'
    rows = root.findall('./channel/item') if root.tag == 'rss' else root.findall(atom + 'entry')
    if root.tag not in ('rss', atom + 'feed'):
        raise ValueError('Unsupported feed.')
    result = []
    enriched = 0
    for row in rows[:200]:
        try:
            def field(name):
                return row.findtext(atom + name if root.tag != 'rss' else name, '')
            title = clean(field('title'), 200)
            if root.tag == 'rss':
                url = field('link')
                date = field('pubDate') or row.findtext('{http://purl.org/dc/elements/1.1/}date', '')
                excerpt = field('description')
            else:
                url = next(e.attrib['href'] for e in row.findall(atom + 'link')
                           if e.attrib.get('rel', 'alternate') == 'alternate')
                date = field('published') or field('updated')
                excerpt = field('summary') or field('content')
            published = timestamp(date)
            if not current - timedelta(days=7) <= published <= current + timedelta(minutes=5):
                continue
            url = public_link(url, source)
            excerpt = clean(excerpt, 1800)
            if not excerpt and source == SOURCES[-1][0] and get_article and enriched < 3:
                enriched += 1
                try:
                    excerpt = get_article(url)
                except (OSError, ValueError, NotificationError):
                    if issues is not None:
                        issues.append('article-unavailable')
                    continue
            text = (title + ' ' + excerpt).casefold()
            score = sum(bool(re.search(r'(?<!\w)' + re.escape(t) + r'(?!\w)', text)) for t in TOPICS)
            if not title or not excerpt or not score:
                continue
            result.append({'id': hashlib.sha256(url.encode()).hexdigest()[:20], 'title': title,
                           'url': url, 'publishedAt': published.isoformat(), 'kind': kind,
                           'publisher': publisher, 'excerpt': excerpt, 'score': score})
        except (OSError, NotificationError, ValueError, TypeError, KeyError, StopIteration, OverflowError):
            continue
    return result


def collect(current, known=frozenset(), get=fetch, get_article=article_excerpt):
    articles = {}
    sources = []
    for url, kind, publisher in SOURCES:
        try:
            issues = []
            rows = parse_feed(get(url), url, kind, publisher, current, get_article, issues)
            sources.append({'url': url, 'status': 'read', 'recentMatches': len(rows), 'articleFailures': len(issues)})
            for row in rows:
                if row['id'] not in known:
                    articles.setdefault(row['id'], row)
        except (OSError, ValueError, ET.ParseError, NotificationError):
            sources.append({'url': url, 'status': 'unavailable'})
    if not any(s['status'] == 'read' for s in sources):
        raise ValueError('All sources failed; no empty-success claim.')
    if not articles and any(s.get('articleFailures', 0) for s in sources):
        raise ValueError('Primary article retrieval failed; this is not an empty result.')
    ordered = sorted(articles.values(), key=lambda r: (r['score'], r['publishedAt']), reverse=True)
    # Prevent patch releases from one SDK crowding all other sources out.
    counts = {}
    candidates = []
    for row in ordered:
        publisher = row['publisher']
        if counts.get(publisher, 0) < 3:
            candidates.append(row)
            counts[publisher] = counts.get(publisher, 0) + 1
    snapshot = {'observedAt': current.isoformat(), 'topics': list(TOPICS),
                'articles': candidates[:12], 'sources': sources,
                'coverage': 'Seven fixed publisher feeds; seven-day window; bounded selection, not exhaustive news coverage.'}
    while wire_size(snapshot) > 30000 and snapshot['articles']:
        snapshot['articles'].pop()
    return snapshot


def selections(answer, snapshot):
    text = answer.strip()
    if text.startswith('```json') and text.endswith('```'):
        text = text[7:-3].strip()
    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != {'items'} or not isinstance(value['items'], list) or len(value['items']) > 3:
        raise ValueError('Invalid Dolphin edition.')
    allowed = {r['id']: r for r in snapshot['articles']}
    seen = set()
    selected = []
    release_publishers = set()
    for row in value['items']:
        if (not isinstance(row, dict) or set(row) != {'id', 'title', 'summary'}
                or not isinstance(row['id'], str) or row['id'] not in allowed or row['id'] in seen):
            raise ValueError('Unknown or repeated selection.')
        for name, cap in [('title', 180), ('summary', 500)]:
            if not isinstance(row[name], str) or not row[name].strip() or len(row[name]) > cap:
                raise ValueError('Invalid edition text.')
            if re.search(r'https?://|www\.|t\.me/', row[name], re.I):
                raise ValueError('Model links are not allowed.')
        source = allowed[row['id']]
        if source['kind'] == 'release':
            if source['publisher'] in release_publishers:
                raise ValueError('Repeated release story from the same SDK.')
            release_publishers.add(source['publisher'])
        seen.add(row['id'])
        selected.append(dict(allowed[row['id']], displayTitle=' '.join(row['title'].split()),
                             summary=' '.join(row['summary'].split())))
    return selected


@contextmanager
def state(root):
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if root.is_symlink() or root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        raise ValueError('Dolphin state must be private.')
    with (root / 'operation.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with closing(sqlite3.connect(root / 'editions.sqlite')) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS editions (id TEXT PRIMARY KEY, created TEXT, payload TEXT, status TEXT, messageId INTEGER)')
            db.execute('CREATE TABLE IF NOT EXISTS delivered (id TEXT PRIMARY KEY)')
            yield db


def assess():
    request = urllib.request.Request(AGENT_URL + '/api/chat',
        data=json.dumps({'message': 'Read ai.news.read on bastion resource ai-news exactly once. Select up to three distinct important developments from the source evidence, focusing on multi-agent systems, AI-assisted SDLC, software factories and local models. Return only the items JSON in your instructions. This is a draft; no external actions.'}).encode(),
        headers={'Content-Type': 'application/json'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=200) as response:
        raw = response.read(32001)
    if len(raw) > 32000:
        raise ValueError('Assessment response too large.')
    return json.loads(raw)['answer']


def research(root, current, get=fetch, evaluate=assess):
    with state(root) as db:
        db.execute("UPDATE editions SET status='expired' WHERE status='draft' AND created<?",
                   ((current - timedelta(hours=48)).isoformat(),))
        # Unsent drafts reserve candidates too; repeated research does not flood the outbox.
        known = {r[0] for r in db.execute('SELECT id FROM delivered')}
        for (payload,) in db.execute("SELECT payload FROM editions WHERE status IN ('draft','sending','uncertain')"):
            known.update(r['id'] for r in json.loads(payload)['items'])
        snapshot = collect(current, known, get)
        write_private(root / 'snapshot.json', snapshot)
        items = selections(evaluate(), snapshot) if snapshot['articles'] else []
        receipt = {'completedAt': current.isoformat(), 'candidates': len(snapshot['articles']),
                   'selected': len(items), 'sources': snapshot['sources'], 'coverage': snapshot['coverage']}
        if items:
            identity = hashlib.sha256((current.isoformat() + json.dumps(items, sort_keys=True)).encode()).hexdigest()[:20]
            payload = dict(receipt, id=identity, items=items)
            db.execute("INSERT OR IGNORE INTO editions VALUES(?,?,?,'draft',NULL)",
                       (identity, current.isoformat(), json.dumps(payload, ensure_ascii=False)))
            receipt['edition'] = identity
        write_private(root / 'last-research.json', receipt)
    return receipt


def bind_channel(path, token_config=TOKEN_CONFIG, client=None):
    if path.exists() or path.is_symlink():
        raise ValueError('Existing channel binding preserved.')
    client = client or Telegram(read_config(token_config)['botToken'])
    bot = client.call('getMe')
    if bot.get('username') != 'herd_carmona_bot':
        raise ValueError('Unexpected bot identity.')
    chat = client.call('getChat', chat_id='@' + CHANNEL)
    if chat.get('type') != 'channel' or chat.get('username', '').lower() != CHANNEL or type(chat.get('id')) is not int:
        raise ValueError('Unexpected channel identity.')
    member = client.call('getChatMember', chat_id=chat['id'], user_id=bot['id'])
    if member.get('status') != 'administrator' or member.get('can_post_messages') is not True:
        raise ValueError('Bot cannot publish to the channel.')
    write_private(path, {'version': 1, 'chatId': chat['id'], 'username': CHANNEL,
                         'botId': bot['id'], 'tokenConfig': str(token_config.resolve())})


def channel_client(path):
    config = read_private(path)
    if (config.get('version') != 1 or config.get('username') != CHANNEL
            or type(config.get('chatId')) is not int or config['chatId'] >= 0
            or type(config.get('botId')) is not int
            or config.get('tokenConfig') != str(TOKEN_CONFIG.resolve())):
        raise ValueError('Invalid Dolphin channel binding.')
    return config, Telegram(read_config(TOKEN_CONFIG)['botToken'])


def render(edition):
    lines = ['🐬 Dolphin · Radar IA', datetime.fromisoformat(edition['completedAt']).strftime('%d/%m/%Y'), '']
    labels = {'paper': 'Paper', 'release': 'Lanzamiento', 'article': 'Artículo'}
    for index, row in enumerate(edition['items'], 1):
        lines += [f'{index}. {row["displayTitle"]}', row['summary'],
                  f'{labels[row["kind"]]} · {row["publisher"]} · {row["publishedAt"][:10]}', row['url'], '']
    if any(s['status'] != 'read' or s.get('articleFailures', 0) for s in edition['sources']):
        lines += ['Cobertura parcial: alguna fuente no estuvo disponible.', '']
    lines += ['Selección de fuentes públicas; los papers no implican resultados reproducidos.']
    text = '\n'.join(lines)
    if len(text.encode('utf-16-le')) // 2 > 4000:
        raise ValueError('Edition exceeds Telegram message budget.')
    return text


def publish(root, path, identity, current, client=None):
    config, real_client = channel_client(path)
    client = client or real_client
    with state(root) as db:
        row = db.execute('SELECT payload,status FROM editions WHERE id=?', (identity,)).fetchone()
        if not row:
            raise ValueError('Unknown edition.')
        if row[1] == 'published':
            return 'already-published'
        if row[1] != 'draft':
            raise ValueError('Uncertain delivery requires operator reconciliation; no automatic resend.')
        edition = json.loads(row[0])
        age = current - timestamp(edition['completedAt'])
        if age > timedelta(hours=48) or age < -timedelta(minutes=5):
            raise ValueError('Draft is stale; research again.')
        bot = client.call('getMe')
        if bot.get('id') != config['botId'] or bot.get('username') != 'herd_carmona_bot':
            raise ValueError('Changed bot identity.')
        chat = client.call('getChat', chat_id='@' + CHANNEL)
        if chat.get('id') != config['chatId'] or chat.get('type') != 'channel' or chat.get('username', '').lower() != CHANNEL:
            raise ValueError('Changed channel identity.')
        member = client.call('getChatMember', chat_id=config['chatId'], user_id=config['botId'])
        if member.get('status') != 'administrator' or member.get('can_post_messages') is not True:
            raise ValueError('Channel publishing permission is missing.')
        text = render(edition)
        # Persist intent before network I/O; crashes/ambiguous acknowledgements never auto-resend.
        db.execute("UPDATE editions SET status='sending' WHERE id=?", (identity,))
        db.commit()
        try:
            sent = client.call('sendMessage', chat_id=config['chatId'], text=text,
                               link_preview_options={'is_disabled': True})
            if type(sent.get('message_id')) is not int or sent.get('chat', {}).get('id') != config['chatId']:
                raise ValueError('Telegram did not confirm the exact channel.')
        except (OSError, ValueError, NotificationError):
            db.execute("UPDATE editions SET status='uncertain' WHERE id=?", (identity,))
            db.commit()
            raise
        db.execute("UPDATE editions SET status='published',messageId=? WHERE id=?", (sent['message_id'], identity))
        db.executemany('INSERT OR IGNORE INTO delivered VALUES(?)', [(item['id'],) for item in edition['items']])
        db.commit()
        return sent['message_id']


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['bind-channel', 'research', 'preview', 'publish', 'status'])
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--channel-config', type=Path, default=DESTINATION)
    p.add_argument('--edition')
    a = p.parse_args()
    try:
        now = datetime.now(timezone.utc)
        if a.action == 'bind-channel':
            bind_channel(a.channel_config)
            print('Dolphin channel verified and bound; no message sent.')
        elif a.action == 'research':
            print(json.dumps(research(a.root, now)))
        elif a.action == 'publish':
            if not a.edition or not re.fullmatch('[a-f0-9]{20}', a.edition):
                raise ValueError('Explicit edition ID required.')
            print(json.dumps({'telegramMessageId': publish(a.root, a.channel_config, a.edition, now)}))
        else:
            with state(a.root) as db:
                if a.action == 'status':
                    print(json.dumps({'editions': db.execute('SELECT id,created,status,messageId FROM editions ORDER BY created DESC LIMIT 10').fetchall(), 'automaticDelivery': False}))
                else:
                    row = db.execute('SELECT payload FROM editions WHERE id=?', (a.edition,)).fetchone()
                    if not row:
                        raise ValueError('Explicit existing edition ID required.')
                    print(render(json.loads(row[0])))
        return 0
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, NotificationError):
        print('Dolphin operation failed; no completion claimed. Check private source receipts, agent health and channel permissions.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
