/** Keep HTTP-only LAN pages from requesting their assets over unavailable TLS. */
export function getTransportCsp(policy: string, secure: boolean): string {
  if (secure) return policy;

  return policy
    .split(';')
    .filter(
      (directive) =>
        directive.trim().toLowerCase() !== 'upgrade-insecure-requests',
    )
    .join(';');
}
