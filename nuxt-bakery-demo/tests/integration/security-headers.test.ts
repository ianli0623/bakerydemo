import assert from 'node:assert/strict';
import { spawn, type ChildProcess } from 'node:child_process';
import { once } from 'node:events';
import { createServer } from 'node:net';
import test from 'node:test';

const requiredDirectives = [
  'default-src',
  'script-src',
  'script-src-attr',
  'style-src',
  'style-src-attr',
  'img-src',
  'connect-src',
  'font-src',
  'frame-src',
  'media-src',
  'manifest-src',
  'worker-src',
  'form-action',
  'object-src',
  'base-uri',
  'frame-ancestors',
] as const;

async function getAvailablePort(): Promise<number> {
  const server = createServer();
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const address = server.address();
  assert(address && typeof address !== 'string');
  server.close();
  await once(server, 'close');
  return address.port;
}

async function waitForServer(
  url: string,
  process: ChildProcess,
): Promise<void> {
  const deadline = Date.now() + 20_000;

  while (Date.now() < deadline) {
    if (process.exitCode !== null) {
      throw new Error(
        `Nitro exited before becoming ready (${process.exitCode})`,
      );
    }

    try {
      const response = await fetch(url, { redirect: 'manual' });
      if (response.status > 0) return;
    } catch {
      // The TCP listener is not ready yet.
    }

    await new Promise((resolve) => setTimeout(resolve, 100));
  }

  throw new Error('Timed out waiting for the built Nitro server');
}

function getNonce(csp: string): string {
  const match = csp.match(/'nonce-([^']+)'/);
  assert(match, `CSP does not contain a nonce: ${csp}`);
  return match[1];
}

function assertSecurityHeaders(response: Response): string {
  const csp = response.headers.get('content-security-policy');
  assert(csp, 'Content-Security-Policy header is required');
  assert.equal(response.headers.get('x-frame-options'), 'SAMEORIGIN');

  for (const directive of requiredDirectives) {
    assert.match(csp, new RegExp(`(?:^|;\\s*)${directive}(?:\\s|;|$)`));
  }

  assert.doesNotMatch(csp, /'unsafe-inline'/);
  return getNonce(csp);
}

function assertInlineElementsUseNonce(html: string, nonce: string): void {
  const inlineElements = [
    ...html.matchAll(/<(script|style)\b([^>]*)>([\s\S]*?)<\/\1>/gi),
  ].filter((match) => {
    const attributes = match[2];
    return match[1].toLowerCase() === 'style' || !/\bsrc\s*=/.test(attributes);
  });

  assert(inlineElements.length > 0, 'Expected generated inline elements');
  for (const element of inlineElements) {
    const attributes = element[2];
    assert(
      attributes.includes(`nonce="${nonce}"`) ||
        attributes.includes(`nonce='${nonce}'`),
      `Inline ${element[1]} is missing the response nonce`,
    );
  }
}

for (const { cmsBaseUrl, imageOrigin } of [
  {
    cmsBaseUrl: 'http://127.0.0.1:8000',
    imageOrigin: 'http://127.0.0.1:8000',
  },
  {
    cmsBaseUrl: 'https://lularm.com/cms/?unused=value',
    imageOrigin: 'https://lularm.com',
  },
  { cmsBaseUrl: 'javascript:alert(1)', imageOrigin: null },
  { cmsBaseUrl: 'not-a-url', imageOrigin: null },
]) {
  test(`built Nuxt keeps strict CSP with CMS ${cmsBaseUrl}`, async () => {
    const port = await getAvailablePort();
    const origin = `http://127.0.0.1:${port}`;
    let output = '';
    const server = spawn(process.execPath, ['.output/server/index.mjs'], {
      cwd: new URL('../..', import.meta.url),
      env: {
        ...process.env,
        NITRO_HOST: '127.0.0.1',
        NITRO_PORT: String(port),
        NUXT_BAKERY_BASE_URL: cmsBaseUrl,
      },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    server.stdout?.on('data', (chunk) => {
      output += chunk.toString();
    });
    server.stderr?.on('data', (chunk) => {
      output += chunk.toString();
    });

    try {
      await waitForServer(`${origin}/en/`, server);

      const rootResponse = await fetch(`${origin}/`, { redirect: 'manual' });
      assert.equal(rootResponse.status, 301);
      assertSecurityHeaders(rootResponse);

      const firstResponse = await fetch(`${origin}/en/`);
      assert.equal(firstResponse.status, 200);
      assert.match(
        firstResponse.headers.get('cache-control') ?? '',
        /(?:^|,)\s*no-transform\s*(?:,|$)/i,
        'SSR HTML must reach Vue without CDN email/DOM rewriting',
      );
      const firstNonce = assertSecurityHeaders(firstResponse);
      const imageSources = firstResponse.headers
        .get('content-security-policy')!
        .split(';')
        .map((directive) => directive.trim().split(/\s+/))
        .find(([directive]) => directive === 'img-src')!
        .slice(1);
      assert.deepEqual(
        imageSources,
        ["'self'", 'data:', 'blob:', ...(imageOrigin ? [imageOrigin] : [])],
        'Allow only the configured HTTP(S) CMS image origin',
      );
      const firstHtml = await firstResponse.text();
      assertInlineElementsUseNonce(firstHtml, firstNonce);

      assert.doesNotMatch(
        firstResponse.headers.get('content-security-policy')!,
        /(?:^|;)\s*upgrade-insecure-requests(?:\s*;|\s*$)/,
        'HTTP pages must not send CSS and JavaScript to an unavailable HTTPS endpoint',
      );

      const httpsResponse = await fetch(`${origin}/en/`, {
        headers: { 'X-Forwarded-Proto': 'https' },
      });
      assertSecurityHeaders(httpsResponse);
      assert.match(
        httpsResponse.headers.get('content-security-policy')!,
        /(?:^|;)\s*upgrade-insecure-requests(?:\s*;|\s*$)/,
        'HTTPS deployments must retain insecure-resource upgrades',
      );
      for (const response of [firstResponse, httpsResponse]) {
        assert.match(response.headers.get('vary') ?? '', /X-Forwarded-Proto/i);
        assert.match(
          response.headers.get('cache-control') ?? '',
          /(?:^|,)\s*no-transform\s*(?:,|$)/i,
        );
      }

      const apiResponse = await fetch(`${origin}/api/bakery/site-settings`);
      assert.match(
        apiResponse.headers.get('content-type') ?? '',
        /application\/json/i,
      );
      assert.doesNotMatch(
        apiResponse.headers.get('cache-control') ?? '',
        /no-transform/i,
        'The HTML integrity policy must not change JSON API caching',
      );

      const stylesheetLinks = [
        ...firstHtml.matchAll(
          /<link\b(?=[^>]*\brel=["']stylesheet["'])[^>]*\bhref=["']([^"']+)["'][^>]*>/gi,
        ),
      ];
      assert(
        stylesheetLinks.length > 0,
        'The page must reference its CSS bundle',
      );
      for (const [, href] of stylesheetLinks) {
        const assetUrl = new URL(href, origin);
        assert.equal(
          assetUrl.origin,
          origin,
          'CSS must load from the page origin',
        );
        const asset = await fetch(assetUrl);
        assert.equal(asset.status, 200, `CSS not found: ${assetUrl.pathname}`);
        assert.match(asset.headers.get('content-type') ?? '', /^text\/css\b/i);
        assert.doesNotMatch(
          asset.headers.get('cache-control') ?? '',
          /no-transform/i,
          'Versioned static assets retain their existing cache policy',
        );
        assert((await asset.text()).length > 0, 'CSS must not be empty');
      }

      const secondResponse = await fetch(`${origin}/en/`);
      const secondNonce = assertSecurityHeaders(secondResponse);
      assert.notEqual(secondNonce, firstNonce);
      assert.doesNotMatch(
        secondResponse.headers.get('content-security-policy')!,
        /(?:^|;)\s*upgrade-insecure-requests(?:\s*;|\s*$)/,
        'An HTTPS request must not change the next HTTP response policy',
      );
    } catch (error) {
      throw new Error(`${String(error)}\nNitro output:\n${output}`);
    } finally {
      server.kill();
      if (server.exitCode === null) await once(server, 'exit');
    }
  });
}
