import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createServer } from 'node:http';
import test from 'node:test';

test('explicit list modes keep ordinary cards, separate messages and independent page selection', async () => {
  let newsRequests = 0;
  const cms = createServer((request, response) => {
    const url = new URL(request.url!, 'http://cms.test');
    response.setHeader('Content-Type', 'application/json');
    if (url.pathname.includes('site-settings')) {
      const locale = url.searchParams.get('locale');
      response.end(
        JSON.stringify({
          locale,
          home_page_id: locale === 'en' ? 2 : 1,
          site_name: 'SEMI E187',
          brand_label: '',
          title_suffix: '',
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
          home_path: locale === 'en' ? '/en/' : '/zh-tw/',
        }),
      );
      return;
    }
    if (url.pathname.includes('/news/')) {
      newsRequests += 1;
      response.end(
        JSON.stringify({
          source: 'legacy',
          items: [],
          total_count: 0,
          page: 1,
          page_size: 15,
          total_pages: 1,
        }),
      );
      return;
    }
    const en = url.pathname.includes('/pages/2/');
    const card = (title: string, index = 0) => ({
      number: '20260830',
      eyebrow: '',
      title,
      summary: `Summary ${title}`,
      link: {
        kind: 'external',
        label: 'Repeated label',
        href: `https://example.com/${index}`,
        new_tab: true,
      },
    });
    const block = (
      id: string,
      heading: string,
      mode: string,
      cards: unknown[],
    ) => ({
      id,
      type: 'card_grid',
      value: {
        heading,
        introduction: `Introduction ${id}`,
        eyebrow: '',
        display_mode: mode,
        content_source: 'local',
        layout: 'two',
        cards,
      },
    });
    response.end(
      JSON.stringify({
        id: 1,
        title: 'SEMI E187',
        meta: {},
        hero_slides: [],
        body: [
          block('ordinary', 'Latest News', 'cards', [
            card('ORDINARY_CARD_MUST_REMAIN'),
          ]),
          block('notices', en ? 'Announcements' : '公告資訊', 'news_list', [
            card('ANNOUNCEMENT_ONLY'),
          ]),
          block(
            'updates',
            en ? 'Renamed updates' : '重新命名的消息',
            'news_list',
            Array.from({ length: 16 }, (_, i) => card(`UPDATE_${i}_END`, i)),
          ),
        ],
      }),
    );
  });
  cms.listen(0, '127.0.0.1');
  await once(cms, 'listening');
  const address = cms.address();
  assert(address && typeof address !== 'string');
  let output = '',
    origin = '';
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
    for (const path of ['/zh-tw/', '/en/?messages_updates_page=2']) {
      const response = await fetch(origin + path);
      assert.equal(response.status, 200);
      const html = await response.text();
      const body = html.slice(html.indexOf('<body')).split('<script')[0];
      assert.match(body, /ORDINARY_CARD_MUST_REMAIN/);
      assert.equal((body.match(/class="news-list__items"/g) || []).length, 2);
      const notices = body.match(
        /id="message-list-notices"[\s\S]*?<\/section>/,
      )?.[0];
      assert(notices);
      assert.match(
        notices,
        path.startsWith('/en/') ? /Announcements/ : /公告資訊/,
      );
      assert.match(notices, /ANNOUNCEMENT_ONLY/);
      assert.doesNotMatch(notices, /UPDATE_\d/);
      assert.match(notices, /Introduction notices/);
      assert.match(notices, /<time[^>]+datetime="2026-08-30"/);
      assert.match(notices, /role="tooltip"/);
      const updates = body.match(
        /id="message-list-updates"[\s\S]*?<\/section>/,
      )?.[0];
      assert(updates);
      assert.match(
        updates,
        path.startsWith('/en/') ? /UPDATE_15_END/ : /UPDATE_0_END/,
      );
      assert.doesNotMatch(
        updates,
        path.startsWith('/en/') ? /UPDATE_0_END/ : /UPDATE_15_END/,
      );
      assert.match(updates, /messages_updates_page/);
      const ids = Array.from(
        body.matchAll(/\sid="([^"]+)"/g),
        (match) => match[1],
      );
      assert.equal(new Set(ids).size, ids.length);
    }
    assert.equal(
      newsRequests,
      0,
      'local blocks must not fetch a separate message source',
    );
  } finally {
    server.kill();
    if (server.exitCode === null) await once(server, 'exit');
    cms.closeAllConnections();
    await new Promise<void>((resolve) => cms.close(() => resolve()));
  }
});
