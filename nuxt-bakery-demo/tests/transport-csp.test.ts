import assert from 'node:assert/strict';
import test from 'node:test';
import { getTransportCsp } from '../server/utils/transport-csp.ts';

const policy =
  "default-src 'self'; script-src 'nonce-testNonce' 'strict-dynamic'; style-src 'self' 'nonce-testNonce'; upgrade-insecure-requests; frame-ancestors 'self'";

test('HTTP permits same-origin assets without changing nonce or source restrictions', () => {
  assert.equal(
    getTransportCsp(policy, false),
    "default-src 'self'; script-src 'nonce-testNonce' 'strict-dynamic'; style-src 'self' 'nonce-testNonce'; frame-ancestors 'self'",
  );
});

test('HTTPS keeps the original CSP exactly', () => {
  assert.equal(getTransportCsp(policy, true), policy);
});

test('HTTP preserves policies that contain no resource upgrade directive', () => {
  const unchanged = "default-src 'none'; report-uri /upgrade-insecure-requests";
  assert.equal(getTransportCsp(unchanged, false), unchanged);
});

test('HTTP handles directive case, whitespace, duplicates and end positions', () => {
  for (const value of [
    'upgrade-insecure-requests',
    ' Upgrade-Insecure-Requests ',
    'upgrade-insecure-requests;upgrade-insecure-requests',
  ]) {
    assert.equal(getTransportCsp(value, false), '');
  }
  assert.equal(
    getTransportCsp("default-src 'self'; upgrade-insecure-requests", false),
    "default-src 'self'",
  );
});
