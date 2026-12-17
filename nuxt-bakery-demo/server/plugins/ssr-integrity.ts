import { getResponseHeader, setResponseHeader } from 'h3';

export default defineNitroPlugin((nitroApp) => {
  nitroApp.hooks.hook('beforeResponse', (event) => {
    const contentType = getResponseHeader(event, 'Content-Type');
    if (
      !/^(?:text\/html|application\/xhtml\+xml)(?:\s*;|$)/i.test(
        String(contentType ?? ''),
      )
    ) {
      return;
    }

    // Cloudflare email obfuscation rewrites SSR nodes before Vue hydrates them.
    // Preserve the HTML and existing cache directives, without changing APIs,
    // versioned assets, or the CSP that protects executable content.
    const cacheControl = getResponseHeader(event, 'Cache-Control');
    const current = Array.isArray(cacheControl)
      ? cacheControl.join(', ')
      : String(cacheControl ?? '');
    if (/(?:^|,)\s*no-transform\s*(?:,|$)/i.test(current)) return;
    setResponseHeader(
      event,
      'Cache-Control',
      current ? `${current}, no-transform` : 'no-transform',
    );
  });
});
