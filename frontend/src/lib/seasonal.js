import { useSyncExternalStore } from 'react';

const SITE_TIME_ZONE = 'Africa/Nairobi';

const DATE_FORMATTER = new Intl.DateTimeFormat('en-GB', {
  timeZone: SITE_TIME_ZONE,
  month: 'numeric',
  year: 'numeric',
});

export const getSeasonalSnapshot = () => {
  const parts = DATE_FORMATTER.formatToParts(new Date());
  const month = Number(parts.find((part) => part.type === 'month')?.value);
  const year = parts.find((part) => part.type === 'year')?.value;

  // Optional preview override, e.g. /?season=new-year to inspect the January
  // design without waiting for the date to change.
  if (typeof window !== 'undefined') {
    const preview = new URLSearchParams(window.location.search).get('season');
    if (preview === 'christmas' || preview === 'new-year') {
      const previewYear =
        preview === 'new-year' && month === 12 ? String(Number(year) + 1) : year;
      return `${preview}|${previewYear}`;
    }
  }

  if (month === 12) return `christmas|${year}`;
  if (month === 1) return `new-year|${year}`;
  return null;
};

const MONTH_FORMATTER = new Intl.DateTimeFormat('en-GB', {
  timeZone: SITE_TIME_ZONE,
  year: 'numeric',
  month: 'numeric',
});

const EAT_OFFSET_MS = 3 * 60 * 60 * 1000; // Africa/Nairobi is UTC+3 year-round.

const getMsUntilNextMonth = () => {
  const parts = MONTH_FORMATTER.formatToParts(new Date());
  const year = Number(parts.find((part) => part.type === 'year')?.value);
  const month = Number(parts.find((part) => part.type === 'month')?.value);
  // Date.UTC takes a 0-based month, so passing the 1-based current month
  // gives 00:00 on the first day of the following month.
  const nextMonthStart = Date.UTC(year, month, 1, 0, 0, 0) - EAT_OFFSET_MS;
  return Math.max(nextMonthStart - Date.now() + 50, 1000);
};

export const subscribeSeasonal = (onChange) => {
  // Fire exactly at midnight EAT on the 1st of the next month (e.g. Jan 1
  // 00:00 switches from Christmas to New Year). A 60s interval and tab
  // visibility listener act as fallbacks after sleep/clock changes.
  let monthTimeout = null;

  const scheduleNextMonth = () => {
    if (monthTimeout) window.clearTimeout(monthTimeout);
    monthTimeout = window.setTimeout(() => {
      onChange();
      scheduleNextMonth();
    }, getMsUntilNextMonth());
  };

  scheduleNextMonth();
  const timer = window.setInterval(onChange, 60_000);
  const onVisibilityChange = () => {
    if (document.visibilityState === 'visible') onChange();
  };
  document.addEventListener('visibilitychange', onVisibilityChange);

  return () => {
    if (monthTimeout) window.clearTimeout(monthTimeout);
    window.clearInterval(timer);
    document.removeEventListener('visibilitychange', onVisibilityChange);
  };
};

export const useSeasonalSnapshot = () =>
  useSyncExternalStore(subscribeSeasonal, getSeasonalSnapshot, () => null);
