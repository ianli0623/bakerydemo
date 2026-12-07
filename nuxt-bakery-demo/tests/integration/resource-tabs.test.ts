import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createServer } from 'node:http';
import test from 'node:test';

test('resource documents and FAQ render without waiting for the shared process', async () => {
  let processRequests = 0;
  const cms = createServer((request, response) => {
    const url = new URL(request.url!, 'http://cms.test');
    if (url.searchParams.get('slug') === 'certification') {
      processRequests += 1;
      // Deliberately never complete this secondary request.
      return;
    }
    response.setHeader('Content-Type', 'application/json');
    if (url.pathname === '/api/site-settings/') {
      response.end(
        JSON.stringify({
          locale: 'en',
          home_page_id: 1,
          home_path: '/en/',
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
    response.end(
      JSON.stringify({
        items: [
          {
            id: 2,
            title: 'Resources',
            introduction: '',
            meta: { slug: 'resources', seo_title: '', search_description: '' },
            body: [
              {
                id: 'cards',
                type: 'card_grid',
                value: {
                  heading: 'Implementation resources',
                  eyebrow: '',
                  introduction: '',
                  layout: 'three',
                  cards: [
                    'Official documents',
                    'Technical resources',
                    'FAQ',
                  ].map((title) => ({
                    title,
                    summary: `${title} introduction`,
                    number: '',
                    eyebrow: '',
                    link: null,
                  })),
                },
              },
              {
                id: 'documents',
                type: 'document_table',
                value: {
                  heading: 'Document list',
                  caption: '',
                  anchor_id: 'documents-table',
                  rows: [],
                },
              },
            ],
          },
        ],
      }),
    );
  });
  cms.listen(0, '127.0.0.1');
  await once(cms, 'listening');
  const cmsAddress = cms.address();
  assert(cmsAddress && typeof cmsAddress !== 'string');
  let output = '';
  let origin = '';
  const server = spawn(process.execPath, ['.output/server/index.mjs'], {
    cwd: new URL('../..', import.meta.url),
    env: {
      ...process.env,
      NITRO_HOST: '127.0.0.1',
      NITRO_PORT: '0',
      NUXT_BAKERY_BASE_URL: `http://127.0.0.1:${cmsAddress.port}`,
    },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  server.stdout.on('data', (chunk) => {
    output += chunk.toString();
    origin = output.match(/http:\/\/127\.0\.0\.1:\d+/)?.[0] ?? '';
  });
  server.stderr.on('data', (chunk) => {
    output += chunk.toString();
  });
  try {
    const deadline = Date.now() + 20_000;
    while (!origin && Date.now() < deadline && server.exitCode === null) {
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    assert(origin, `Built server did not start: ${output}`);
    for (const tab of ['documents', 'faq', 'technical']) {
      const response = await fetch(`${origin}/en/resources?tab=${tab}`, {
        signal: AbortSignal.timeout(5_000),
      });
      assert.equal(response.status, 200);
      const html = await response.text();
      assert.match(html, /role="tablist"/);
      assert.match(
        html,
        new RegExp(`id="resource-tab-${tab}"[^>]*aria-selected="true"`),
      );
      assert.match(html, /Document list/);
      assert.match(html, /FAQ introduction/);
      if (tab === 'technical')
        assert.match(html, /Loading the certification process/);
    }
    assert.equal(processRequests, 0, 'Secondary process must not block SSR');
  } finally {
    server.kill();
    if (server.exitCode === null) await once(server, 'exit');
    cms.closeAllConnections();
    await new Promise<void>((resolve) => cms.close(() => resolve()));
  }
});
