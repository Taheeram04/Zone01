// Cloudflare Turnstile widget for the public Hire Talent form.
//
// The site key is public and baked in at build time. When it is empty the
// widget is not rendered, which keeps local development and the bundled
// fallback content working without Cloudflare credentials.
import { useEffect, useRef } from 'react';
import { getTurnstileSiteKey } from '../lib/turnstile.js';

const SITE_KEY = getTurnstileSiteKey();
const SCRIPT_ID = 'cf-turnstile-script';
const SCRIPT_SRC =
  'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';

let scriptPromise = null;

const loadScript = () => {
  if (window.turnstile) return Promise.resolve();
  if (scriptPromise) return scriptPromise;

  scriptPromise = new Promise((resolve, reject) => {
    const existing = document.getElementById(SCRIPT_ID);
    if (existing) {
      existing.addEventListener('load', resolve, { once: true });
      existing.addEventListener('error', reject, { once: true });
      return;
    }

    const script = document.createElement('script');
    script.id = SCRIPT_ID;
    script.src = SCRIPT_SRC;
    script.async = true;
    script.defer = true;
    script.onload = resolve;
    script.onerror = () => reject(new Error('Turnstile script failed to load'));
    document.head.appendChild(script);
  });

  return scriptPromise;
};

const Turnstile = ({ action, onToken, onExpire, onError, resetSignal }) => {
  const containerRef = useRef(null);
  const widgetId = useRef(null);

  useEffect(() => {
    if (!SITE_KEY) return undefined;

    let cancelled = false;

    loadScript()
      .then(() => {
        if (cancelled || !containerRef.current || !window.turnstile) return;
        if (widgetId.current !== null) return;

        widgetId.current = window.turnstile.render(containerRef.current, {
          sitekey: SITE_KEY,
          action,
          theme: 'light',
          callback: (token) => onToken?.(token),
          'expired-callback': () => onExpire?.(),
          'timeout-callback': () => onExpire?.(),
          'error-callback': () => onError?.(),
        });
      })
      .catch(() => {
        if (!cancelled) onError?.();
      });

    return () => {
      cancelled = true;
      if (widgetId.current !== null && window.turnstile) {
        window.turnstile.remove(widgetId.current);
        widgetId.current = null;
      }
    };
  }, [action, onToken, onExpire, onError]);

  useEffect(() => {
    if (
      resetSignal > 0 &&
      widgetId.current !== null &&
      window.turnstile
    ) {
      window.turnstile.reset(widgetId.current);
      onExpire?.();
    }
  }, [resetSignal, onExpire]);

  if (!SITE_KEY) return null;

  return <div ref={containerRef} data-testid="turnstile-widget" />;
};

export default Turnstile;
