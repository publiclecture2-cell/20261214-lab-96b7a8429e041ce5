import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlencode
from urllib.request import Request, urlopen

KST = timezone(timedelta(hours=9))
KEYWORDS = ('자살', '자해', '정서적 위험', '살해', '과의존')
ARTICLE_URL = re.compile(r'https://n\.news\.naver\.com/(?:mnews/)?article/(\d{3}/\d{10})')
AI = re.compile(r'(?<![a-z])ai(?![a-z])|인공지능', re.IGNORECASE)
SKIP_TAGS = {'script', 'style', 'figure', 'figcaption'}


def fetch(url):
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(request, timeout=9) as response:
        return response.read(2_000_000).decode('utf-8', errors='replace')


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ''
        self.source = ''
        self.published = ''
        self.body = []
        self.in_body = False
        self.skip = []

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == 'meta' and attrs.get('property') == 'og:title':
            self.title = attrs.get('content', '')
        if tag == 'meta' and attrs.get('property') == 'og:article:author':
            self.source = attrs.get('content', '').split('|')[0].strip()
        if 'media_end_head_top_logo' in attrs.get('class', '').split():
            self.publisher_logo = True
        if tag == 'img' and getattr(self, 'publisher_logo', False):
            self.source = attrs.get('alt', '') or self.source
        if '_ARTICLE_DATE_TIME' in attrs.get('class', '').split():
            self.published = attrs.get('data-date-time', '')
        if tag == 'article' and attrs.get('id') == 'dic_area':
            self.in_body = True
        if self.in_body and tag in SKIP_TAGS:
            self.skip.append(tag)

    def handle_endtag(self, tag):
        if tag == 'a':
            self.publisher_logo = False
        if tag == 'article':
            self.in_body = False
        if self.skip and self.skip[-1] == tag:
            self.skip.pop()

    def handle_data(self, text):
        if self.in_body and not self.skip:
            self.body.append(text)


def matches(body):
    text = unicodedata.normalize('NFKC', body)
    compact = re.sub(r'\s+', '', text)
    return bool(AI.search(text)) and sum(term.replace(' ', '') in compact for term in KEYWORDS) >= 2


def read_article(article_id):
    url = f'https://n.news.naver.com/mnews/article/{article_id}'
    item = Article()
    try:
        item.feed(fetch(url))
        body = ' '.join(item.body)
        if not (item.title and item.source and item.published and matches(body)):
            return None
        published = datetime.fromisoformat(item.published).replace(tzinfo=KST)
        return {
            'url': url, 'title': item.title.strip(), 'source': item.source,
            'published': published.isoformat(), 'body': body,
        }
    except (OSError, ValueError):
        return None


def fingerprints(text, size):
    text = re.sub(r'[^가-힣a-z0-9]', '', text.lower())
    return {text[index:index + size] for index in range(len(text) - size + 1)}


def similarity(first, second):
    if not first or not second:
        return 0
    return len(first & second) / min(len(first), len(second))


def unique_articles(items):
    accepted = []
    for item in sorted(items, key=lambda value: value['published'], reverse=True):
        title = fingerprints(item['title'], 3)
        body = fingerprints(item['body'], 8)
        if any(similarity(title, old_title) >= .76 or similarity(body, old_body) >= .37
               for old_title, old_body, _ in accepted):
            continue
        public_item = {key: value for key, value in item.items() if key != 'body'}
        accepted.append((title, body, public_item))
    return [item for _, _, item in accepted][:50]


def search(keyword):
    query = urlencode({'where': 'news', 'query': keyword, 'sort': 0})
    try:
        html = fetch('https://search.naver.com/search.naver?' + query)
    except OSError:
        return []
    return ARTICLE_URL.findall(unescape(html).replace('\\/', '/'))


def collect():
    queries = [f'{name} {term}' for name in ('AI', '챗GPT', '챗봇', '인공지능')
               for term in KEYWORDS]
    queries.extend((
        'AI 자살 자해', '챗GPT 자살 과의존', '챗봇 자살 살해',
        'AI 자해 과의존', 'AI 정서적 위험 과의존', 'AI 챗봇 사망 소송',
        'AI 챗봇 청소년 정신건강', '챗GPT 가족 사망 사건',
    ))
    with ThreadPoolExecutor(max_workers=8) as pool:
        batches = list(pool.map(search, queries))
    ids = list(dict.fromkeys(article_id for batch in batches for article_id in batch))
    if not ids:
        raise RuntimeError('네이버 뉴스 검색에서 기사 링크를 확인하지 못했습니다.')
    with ThreadPoolExecutor(max_workers=10) as pool:
        candidates = list(pool.map(read_article, ids))
    return unique_articles(item for item in candidates if item), any(not batch for batch in batches)
