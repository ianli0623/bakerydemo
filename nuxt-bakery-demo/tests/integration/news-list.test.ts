import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createServer } from 'node:http';
import test from 'node:test';

test('built homepage reads bilingual news and pagination without repeating old card content', async () => {
  let emptyNews = false;
  let failNews = false;
  const requests: Array<{ locale: string | null; page: string | null }> = [];
  const cms = createServer((request, response) => {
    const url = new URL(request.url!, 'http://cms.test');
    response.setHeader('Content-Type', 'application/json');
    if (url.pathname === '/api/site-settings/') {
      const locale = url.searchParams.get('locale');
      response.end(
        JSON.stringify({
          locale,
          home_page_id: 1,
          home_path: locale === 'en' ? '/en/' : '/zh-tw/',
          brand_label: '',
          title_suffix: '',
          site_name: 'SEMI E187',
          site_tagline: '',
          footer_introduction: '',
          organisation_text: '',
          footer_logo: null,
          navigation: [],
          contact: {
            heading: '',
            name: '',
            context: '',
            phone: '',
            phone_href: '',
            email: '',
          },
        }),
      );
      return;
    }
    if (url.pathname === '/api/v2/news/') {
      if (failNews) {
        response.statusCode = 503;
        response.end(JSON.stringify({ error: 'Unavailable' }));
        return;
      }
      const locale = url.searchParams.get('locale');
      const page = Number(url.searchParams.get('page') || 1);
      requests.push({ locale, page: url.searchParams.get('page') });
      const title =
        locale === 'en' ? 'Single English announcement' : '唯一中文公告';
      response.end(
        JSON.stringify({
          source: 'unified',
          total_count: emptyNews ? 0 : 16,
          page,
          page_size: 15,
          total_pages: emptyNews ? 1 : 2,
          items: emptyNews
            ? []
            : [
                {
                  id: page,
                  date: '2026-12-03',
                  title,
                  summary:
                    locale === 'en'
                      ? 'English summary <em>as plain text</em>'
                      : '中文摘要 <em>純文字</em>',
                  category:
                    locale === 'en' ? 'Official announcement' : '官方公告',
                  link: {
                    label: title,
                    kind: 'external',
                    href: 'https://example.com/news',
                    new_tab: true,
                  },
                },
              ],
        }),
      );
      return;
    }
    response.end(
      JSON.stringify({
        id: 1,
        title: 'SEMI E187',
        meta: { seo_title: '', search_description: '' },
        hero_slides: [],
        body: [
          {
            id: 'old-news',
            type: 'card_grid',
            value: {
              heading: 'Old news',
              display_mode: 'news_list',
              content_source: 'site_news',
              layout: 'three',
              cards: [
                {
                  title: 'RETIRED_CARD_CONTENT',
                  summary: 'RETIRED_CARD_CONTENT',
                  link: null,
                },
              ],
            },
          },
        ],
      }),
    );
  });
  cms.listen(0, '127.0.0.1');
  await once(cms, 'listening');
  const address = cms.address();
  assert(address && typeof address !== 'string');
  let output = '';
  let origin = '';
  const server = spawn(process.execPath, ['.output/server/index.mjs'], {
    cwd: new URL('../..', import.meta.url),
    env: {
      ...process.env,
      NITRO_HOST: '127.0.0.1',
      NITRO_PORT: '0',
      NUXT_BAKERY_BASE_URL: `http://127.0.0.1:${address.port}`,
    },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  server.stdout.on('data', (chunk) => {
    output += chunk;
    origin = output.match(/http:\/\/127\.0\.0\.1:\d+/)?.[0] ?? '';
  });
  server.stderr.on('data', (chunk) => {
    output += chunk;
  });
  try {
    const deadline = Date.now() + 20_000;
    while (!origin && Date.now() < deadline && server.exitCode === null)
      await new Promise((resolve) => setTimeout(resolve, 50));
    assert(origin, output);
    for (const [path, title, newTab] of [
      ['/zh-tw/', '唯一中文公告', '另開新分頁'],
      [
        '/en/?messages_old-news_page=2',
        'Single English announcement',
        'opens in a new tab',
      ],
    ]) {
      const response = await fetch(origin + path, {
        signal: AbortSignal.timeout(10_000),
      });
      assert.equal(response.status, 200);
      const html = await response.text();
      const news = html.match(
        /<ul class="news-list__items">([\s\S]*?)<\/ul>/,
      )?.[1];
      assert(news);
      assert.equal(news.split(title).length - 1, 1);
      assert(news.includes(newTab));
      assert.match(news, /class="news-list__tooltip"/);
      assert.match(news, /role="tooltip"/);
      assert.doesNotMatch(news, /news-list__excerpt/);
      assert.match(news, /aria-expanded="false"/);
      assert(
        news.includes(path.startsWith('/en/') ? 'English summary' : '中文摘要'),
      );
      assert(news.includes('&lt;em&gt;'));
      assert.doesNotMatch(news, /<em>/);
      assert.match(news, /<time[^>]*datetime="2026-12-03"/);
      assert.doesNotMatch(news, /RETIRED_CARD_CONTENT/);
      assert.match(html, /aria-current="page"/);
      assert.match(html, /rel="noopener noreferrer"/);
    }
    assert(requests.some((item) => item.locale === 'en' && item.page === '2'));
    assert(
      requests.some((item) => item.locale === 'zh-hant' && item.page === '1'),
    );
    emptyNews = true;
    const emptyResponse = await fetch(origin + '/en/');
    const emptyHtml = await emptyResponse.text();
    const emptyBody = emptyHtml
      .slice(emptyHtml.indexOf('<body'))
      .split('<script')[0];
    assert.match(emptyBody, /news-list__empty/);
    assert.doesNotMatch(emptyBody, /RETIRED_CARD_CONTENT/);
    failNews = true;
    const failedResponse = await fetch(
      origin + '/en/?messages_old-news_page=3',
    );
    const failedHtml = await failedResponse.text();
    const failedBody = failedHtml
      .slice(failedHtml.indexOf('<body'))
      .split('<script')[0];
    assert.match(failedBody, /state-error/);
    assert.doesNotMatch(failedBody, /RETIRED_CARD_CONTENT/);
  } finally {
    server.kill();
    if (server.exitCode === null) await once(server, 'exit');
    cms.closeAllConnections();
    await new Promise<void>((resolve) => cms.close(() => resolve()));
  }
});
