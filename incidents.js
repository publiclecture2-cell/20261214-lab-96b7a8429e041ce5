const newsList = document.querySelector('#incident-list');
const newsStatus = document.querySelector('#incident-status');
const newsScroll = document.querySelector('.incident-scroll');
const newsDate = new Intl.DateTimeFormat('ko-KR', {
  dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Seoul',
});
const newsPageSize = 5;
let newsItems = [];


function sizeNewsList() {
  const fifthItem = newsList.children[newsPageSize - 1];
  const height = fifthItem && newsList.children.length > newsPageSize
    ? Math.ceil(fifthItem.getBoundingClientRect().bottom - newsList.getBoundingClientRect().top)
    : 0;
  newsScroll.style.maxHeight = height ? `${height}px` : '';
  newsScroll.tabIndex = height ? 0 : -1;
}

new ResizeObserver(sizeNewsList).observe(newsList);

function renderNews() {
  const rows = newsItems.map(item => {
    const row = document.createElement('li');
    const link = document.createElement('a');
    link.href = item.url;
    link.textContent = item.title;
    const meta = document.createElement('span');
    meta.className = 'incident-meta';
    const date = document.createElement('time');
    date.dateTime = item.published;
    date.textContent = newsDate.format(new Date(item.published));
    meta.append(item.source, ' · ', date);
    link.append(meta);
    row.append(link);
    return row;
  });
  newsList.replaceChildren(...rows);
  newsScroll.scrollTop = 0;
  sizeNewsList();
}

async function loadNews() {
  let delay = 300_000;
  try {
    const response = await fetch('incident-feed.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('feed unavailable');
    const feed = await response.json();
    if (feed.status === 'loading') {
      newsStatus.textContent = '기사를 확인하고 있습니다.';
      delay = 4000;
    } else {
      if (JSON.stringify(newsItems) !== JSON.stringify(feed.items)) {
        newsItems = feed.items;
        renderNews();
      }
      newsStatus.textContent = feed.status === 'error' ?
        (newsItems.length ? '갱신에 실패해 이전 목록을 표시합니다.' : '지금은 기사를 불러올 수 없습니다.') :
        feed.status === 'partial' ? '일부 검색어의 결과를 확인하지 못했습니다.' :
          (newsItems.length ? '' : '현재 확인된 조건 일치 기사가 없습니다.');
    }
  } catch {
    newsStatus.textContent = '지금은 기사를 불러올 수 없습니다.';
  }
  window.setTimeout(loadNews, delay);
}

loadNews();
