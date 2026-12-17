import {
  appendResponseHeader,
  getRequestProtocol,
  getResponseHeader,
  setResponseHeader,
} from 'h3';
import { getTransportCsp } from '../utils/transport-csp';

export default defineNitroPlugin((nitroApp) => {
  // Run after the SSR renderer and Nuxt Security have produced the nonce policy.
  nitroApp.hooks.hook('beforeResponse', (event) => {
    const policy = getResponseHeader(event, 'Content-Security-Policy');
    if (!policy) return;

    // The reverse proxy must overwrite this header with the client's protocol.
    // Our Nginx configuration already sends X-Forwarded-Proto: $scheme.
    appendResponseHeader(event, 'Vary', 'X-Forwarded-Proto');
    const secure = getRequestProtocol(event) === 'https';
    if (secure) return;

    if (typeof policy === 'string') {
      setResponseHeader(
        event,
        'Content-Security-Policy',
        getTransportCsp(policy, false),
      );
    } else if (Array.isArray(policy)) {
      setResponseHeader(
        event,
        'Content-Security-Policy',
        policy.map((value) => getTransportCsp(value, false)),
      );
    }
  });
});
