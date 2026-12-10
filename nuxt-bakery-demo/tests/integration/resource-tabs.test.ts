import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { createServer } from 'node:http';
import test from 'node:test';

test('resource tabs render only their own process and never fetch certification content', async () => {
  let processRequests = 0;
  let includeProcess = true;
  const cms = createServer((request, response) => {
    const url = new URL(request.url!, 'http://cms.test');
    if (url.searchParams.get('slug') === 'certification') {
      processRequests += 1;
      response.writeHead(500);
      response.end('Certification must not be a resource content source');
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
          navigation: [
            {
              id: 2,
              title: 'Resources',
              slug: 'resources',
              path: '/en/resources/',
            },
            {
              id: 3,
              title: 'Certification',
              slug: 'certification',
              path: '/en/certification/',
            },
          ],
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
              {
                id: 'faq-content',
                type: 'faq_groups',
                value: {
                  heading: 'Questions',
                  categories: [
                    {
                      title: 'General questions',
                      items: [
                        {
                          question: 'Which equipment is covered?',
                          answer: '<p>Equipment with an operating system.</p>',
                          source: '',
                        },
                      ],
                    },
                    {
                      title: 'Certification Schedule',
                      items: [
                        {
                          question: 'How is delivery scheduled?',
                          answer: '<p>Arrange testing before delivery.</p>',
                          source: '',
                        },
                      ],
                    },
                    {
                      title: 'Scheme Participation',
                      items: [
                        {
                          question: 'How can a laboratory participate?',
                          answer: '<p>Apply for recognition.</p>',
                          source: '',
                        },
                      ],
                    },
                  ],
                },
              },
              {
                id: 'resource-guides',
                type: 'card_grid',
                value: {
                  heading: 'Scheme Participation and Application Guide',
                  introduction: '',
                  eyebrow: '',
                  layout: 'three',
                  resource_section: 'technical',
                  display_mode: 'cards',
                  cards: [
                    'Become a certification body',
                    'Become a laboratory',
                    'Apply for certification',
                  ].map((title, index) => ({
                    number: '',
                    eyebrow: '',
                    title,
                    summary: `${title} guidance`,
                    link:
                      index === 2
                        ? {
                            label: 'View the application guide',
                            href: '/en/resources/#vendor-process',
                            kind: 'internal',
                            new_tab: false,
                          }
                        : null,
                  })),
                },
              },
              ...(includeProcess
                ? [
                    {
                      id: 'resource-process',
                      type: 'process_steps',
                      value: {
                        heading: 'Resource-owned certification process',
                        introduction: 'Managed on the resources page',
                        anchor_id: 'vendor-process',
                        steps: [
                          {
                            number: '01',
                            title: 'Prepare equipment',
                            summary: 'Review readiness',
                            checklist: ['Confirm model'],
                            resource_links: [],
                          },
                        ],
                      },
                    },
                  ]
                : []),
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
      const markup = html.slice(html.indexOf('<body')).split('<script')[0];
      assert.doesNotMatch(markup, /id="resource-tab-/);
      assert.doesNotMatch(
        markup,
        /class="resource-tabs__panel"[^>]*role="tabpanel"/,
      );
      assert.match(markup, new RegExp(`id="resource-panel-${tab}"`));
      assert.match(markup, /Certification Process and Technical Guidance/);
      assert.equal(markup.includes('faq-groups__categories'), tab === 'faq');
      assert.equal(
        markup.includes('Scheme Participation and Application Guide'),
        tab === 'technical',
      );
      if (tab === 'technical') {
        assert(
          markup.indexOf('Scheme Participation and Application Guide') <
            markup.indexOf('Resource-owned certification process'),
        );
        assert.match(markup, /href="\/en\/resources\/?#vendor-process"/);
        assert.equal((markup.match(/aria-disabled="true"/g) || []).length, 0);
      }
      assert.equal(
        markup.includes('Which equipment is covered?'),
        tab === 'faq',
      );
      for (const anchor of ['faq-schedule', 'faq-participation']) {
        assert.equal(
          (markup.match(new RegExp(`id="${anchor}"`, 'g')) || []).length,
          tab === 'faq' ? 1 : 0,
        );
      }
      for (const [key, marker] of [
        ['documents', 'Document list'],
        ['faq', 'FAQ introduction'],
        ['technical', 'Resource-owned certification process'],
      ]) {
        if (key === tab) assert(markup.includes(marker));
        else assert(!markup.includes(marker));
      }
      assert.doesNotMatch(html, /Loading the certification process/);
    }
    includeProcess = false;
    const missing = await fetch(`${origin}/en/resources?tab=technical`, {
      signal: AbortSignal.timeout(5_000),
    });
    assert.equal(missing.status, 200);
    const emptyHtml = await missing.text();
    assert.match(emptyHtml, /No certification process has been published yet/);
    assert.match(emptyHtml, /Scheme Participation and Application Guide/);
    assert.doesNotMatch(emptyHtml, /Loading the certification process/);
    assert.doesNotMatch(emptyHtml, /Resource-owned certification process/);
    assert.equal(
      processRequests,
      0,
      'Resources must never request the certification page',
    );
  } finally {
    server.kill();
    if (server.exitCode === null) await once(server, 'exit');
    cms.closeAllConnections();
    await new Promise<void>((resolve) => cms.close(() => resolve()));
  }
});
