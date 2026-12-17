// components/impact/LatestReports.jsx
import { useEffect, useMemo, useState } from 'react';
import { Download, ChevronDown, FileText } from 'lucide-react';
import annual2025Cover from '../../assets/reports/annual-2025.webp';
import q1_2025Cover from '../../assets/reports/q1-2025.webp';
import q2_2025Cover from '../../assets/reports/q2-2025.webp';
import q3_2025Cover from '../../assets/reports/q3-2025.webp';
import q1_2026Cover from '../../assets/reports/q1-2026.webp';
import q2_2026Cover from '../../assets/reports/q2-2026.webp';
import q3_2026Cover from '../../assets/reports/q3-2026.webp';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

// Bundled covers are only a visual fallback for the original seeded reports
// when an editor has not uploaded a cover image in the CMS yet. Future reports
// (2027, 2030, ...) use whatever cover is uploaded in the backend.
const LEGACY_COVERS = {
  'Q3 2026 Report': q3_2026Cover,
  'Q2 2026 Report': q2_2026Cover,
  'Q1 2026 Report': q1_2026Cover,
  '2025 Annual Report': annual2025Cover,
  'Q3 2025 Report': q3_2025Cover,
  'Q2 2025 Report': q2_2025Cover,
  'Q1 2025 Report': q1_2025Cover,
};

const INITIAL_REPORTS = [];
const REFRESH_MS = 60_000;

const dateFormatter = new Intl.DateTimeFormat('en-GB', {
  month: 'short',
  year: 'numeric',
});

const formatDate = (value) => {
  if (!value) return '';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '' : dateFormatter.format(date);
};

const timestamp = (value) => {
  if (!value) return 0;
  const parsed = new Date(value).getTime();
  return Number.isNaN(parsed) ? 0 : parsed;
};

const normalizeReport = (report, index) => {
  const parsedYear = Number(report.year);
  let year = Number.isInteger(parsedYear) && parsedYear > 0 ? parsedYear : null;

  if (!year && report.published_at) {
    const published = new Date(report.published_at);
    if (!Number.isNaN(published.getTime())) year = published.getFullYear();
  }

  if (!year) year = new Date().getFullYear();

  return {
    ...report,
    id: report.id ?? `${year}-${report.title}-${index}`,
    year,
    cover: report.cover || LEGACY_COVERS[report.title] || null,
  };
};

const orderReports = (a, b) =>
  b.year - a.year ||
  (a.order ?? 0) - (b.order ?? 0) ||
  timestamp(b.published_at) - timestamp(a.published_at) ||
  String(a.title).localeCompare(String(b.title));

export default function LatestReports() {
  const [reports, setReports] = useState(INITIAL_REPORTS);
  const [status, setStatus] = useState('loading');
  const [expanded, setExpanded] = useState(false);
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;

    const load = async () => {
      try {
        const response = await fetch(`${API_BASE}/api/reports/`, {
          signal: controller.signal,
          cache: 'no-store',
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const payload = await response.json();
        const results = Array.isArray(payload) ? payload : payload?.results;
        if (!active) return;

        // The backend is the single source of truth: adding, editing,
        // unpublishing or deleting a report is reflected on the next load,
        // including the empty state when no reports are published.
        setReports(Array.isArray(results) ? results : INITIAL_REPORTS);
        setStatus('ready');
      } catch (error) {
        if (error?.name === 'AbortError' || !active) return;
        setStatus((current) => (current === 'ready' ? 'ready' : 'error'));
      }
    };

    load();
    const timer = window.setInterval(load, REFRESH_MS);
    const onVisibilityChange = () => {
      if (document.visibilityState === 'visible') load();
    };
    document.addEventListener('visibilitychange', onVisibilityChange);

    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', onVisibilityChange);
      controller.abort();
    };
  }, [reloadToken]);

  const orderedReports = useMemo(
    () => reports.map(normalizeReport).sort(orderReports),
    [reports]
  );

  const visibleReports = expanded ? orderedReports : orderedReports.slice(0, 8);

  const groupedReports = useMemo(() => {
    const groups = new Map();
    visibleReports.forEach((report) => {
      if (!groups.has(report.year)) groups.set(report.year, []);
      groups.get(report.year).push(report);
    });
    return [...groups.entries()].sort((a, b) => b[0] - a[0]);
  }, [visibleReports]);

  return (
    <section
      id="impact-reports"
      data-nav-theme="dark"
      aria-labelledby="impact-reports-title"
      className="impact-reports-section"
    >
      <div className="impact-wrap">
        <header className="impact-reports-head">
          <h2 id="impact-reports-title" className="impact-reports-title">
            Our latest reports
          </h2>
          <p className="body-copy impact-reports-sub">
            Annual performance, programme outcomes and independent evidence from
            the Zone01 Kisumu journey.
          </p>
        </header>

        {orderedReports.length === 0 && status === 'loading' ? (
          <div className="impact-reports-state" role="status" aria-live="polite">
            <span className="impact-reports-spinner" aria-hidden="true" />
            Loading reports...
          </div>
        ) : null}

        {orderedReports.length === 0 && status === 'error' ? (
          <div className="impact-reports-state" role="alert">
            We could not load the latest reports right now.
            <button
              type="button"
              className="impact-reports-retry"
              onClick={() => {
                setStatus('loading');
                setReloadToken((value) => value + 1);
              }}
            >
              Try again
            </button>
          </div>
        ) : null}

        {orderedReports.length === 0 && status === 'ready' ? (
          <div className="impact-reports-state" role="status">
            No reports have been published yet. Check back soon.
          </div>
        ) : null}

        {groupedReports.map(([year, yearReports]) => (
          <div className="impact-reports-year" key={year}>
            <h3 className="impact-reports-year-title">{year}</h3>
            <div className="impact-reports-grid">
              {yearReports.map((report) => (
                <article className="impact-report-card" key={report.id}>
                  <div className="impact-report-cover">
                    {report.cover ? (
                      <img src={report.cover} alt="" loading="lazy" />
                    ) : (
                      <span className="impact-report-cover-fallback" aria-hidden="true">
                        <FileText size={28} strokeWidth={1.6} />
                      </span>
                    )}
                    {report.report ? <span className="impact-report-type">PDF</span> : null}
                  </div>

                  <div className="impact-report-body">
                    <h4 className="impact-report-title">{report.title}</h4>
                    {report.published_at ? (
                      <p className="impact-report-date">{formatDate(report.published_at)}</p>
                    ) : null}

                    {report.report ? (
                      <a
                        className="impact-report-link"
                        href={report.report}
                        download={report.report_name || `${report.title}.pdf`}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Download Report
                        <Download size={14} aria-hidden="true" />
                      </a>
                    ) : null}
                  </div>
                </article>
              ))}
            </div>
          </div>
        ))}

        {orderedReports.length > 8 ? (
          <div className="impact-reports-more">
            <button
              type="button"
              className={`impact-reports-more-btn${expanded ? ' is-open' : ''}`}
              onClick={() => setExpanded((value) => !value)}
              aria-expanded={expanded}
            >
              {expanded ? 'Show less' : 'Read more'}
              <ChevronDown size={15} aria-hidden="true" />
            </button>
          </div>
        ) : null}
      </div>
    </section>
  );
}
