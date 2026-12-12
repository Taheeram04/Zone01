// Resolve the public Turnstile site key from either:
//  * VITE_TURNSTILE_SITE_KEY, baked in at build time, or
//  * a <meta name="turnstile-site-key"> tag injected by Django at runtime.
// The runtime path lets one Docker image serve staging and production without
// a rebuild. The key is public by design; the secret never reaches the browser.
const META_NAME = 'turnstile-site-key';

export const getTurnstileSiteKey = () => {
  const fromBuild = (import.meta.env.VITE_TURNSTILE_SITE_KEY || '').trim();
  if (fromBuild) return fromBuild;
  if (typeof document === 'undefined') return '';
  const meta = document.querySelector(`meta[name="${META_NAME}"]`);
  return (meta?.getAttribute('content') || '').trim();
};
