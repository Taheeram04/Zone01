import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Briefcase,
  Calendar,
  CheckCircle2,
  ChevronDown,
  Mail,
  MapPin,
  Send,
} from 'lucide-react';
import { Container } from '../components/layout.jsx';
import careersHeroImg from '../assets/careers-hero.webp';
import { fetchJobs } from '../lib/careers-api.js';

const toParagraphs = (value) =>
  (value || '')
    .split(/\n\s*\n/)
    .map((paragraph) => paragraph.trim())
    .filter(Boolean);

const toList = (value) =>
  (value || '')
    .split('\n')
    .map((line) => line.replace(/^[-•*]\s*/, '').trim())
    .filter(Boolean);

const formatDeadline = (value) => {
  if (!value) return '';
  const date = new Date(`${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date);
};

function JobCard({ job }) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [pinnedOpen, setPinnedOpen] = useState(false);
  const expanded = pinnedOpen || hovered || focused;
  const detailsId = `job-${job.slug}-details`;
  const summary = toParagraphs(job.summary);
  const about = toParagraphs(job.about);
  const responsibilities = toList(job.responsibilities);
  const requirements = toList(job.requirements);
  const whyJoin = toParagraphs(job.why_join);
  const howToApply = toParagraphs(job.how_to_apply);
  const deadline = formatDeadline(job.application_deadline);
  const subject = job.subject_line || job.title;
  const applyHref = job.apply_email
    ? `mailto:${job.apply_email}?subject=${encodeURIComponent(subject)}`
    : null;
  const websiteLabel = (job.website_url || '').replace(/^https?:\/\//, '').replace(/\/$/, '');

  return (
    <article
      id={`job-${job.slug}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setFocused(false);
      }}
      className="overflow-hidden rounded-3xl border border-brand-line bg-white shadow-[0_18px_50px_rgba(9,44,62,0.10)]"
    >
      {/* Card header */}
      <header className="relative overflow-hidden bg-[#0063F9] px-8 py-8 text-white sm:px-12 sm:py-10 lg:px-16">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-white/15 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 left-1/3 h-48 w-48 rounded-full bg-mint/20 blur-3xl"
        />

        <div className="relative text-center">
          <h3 className="inline-block rounded-2xl bg-[#0063F9] px-4 py-2 font-sans text-[clamp(1.45rem,2.7vw,2.35rem)] font-black leading-[1.1] tracking-tight text-white lg:whitespace-nowrap">
            {job.title}
          </h3>

          <div className="mt-5 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 font-mono text-xs text-white/85 sm:text-sm">
            {job.location && (
              <span className="inline-flex items-center gap-2">
                <MapPin aria-hidden="true" size={16} className="text-white" />
                {job.location}
              </span>
            )}
            {job.employment_type && (
              <span className="inline-flex items-center gap-2">
                <Briefcase aria-hidden="true" size={16} className="text-white" />
                {job.employment_type}
              </span>
            )}
            {deadline && (
              <span className="inline-flex items-center gap-2">
                <Calendar aria-hidden="true" size={16} className="text-white" />
                Apply by {deadline}
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={(event) => {
              if (pinnedOpen) {
                setPinnedOpen(false);
                setHovered(false);
                setFocused(false);
                event.currentTarget.blur();
              } else {
                setPinnedOpen(true);
              }
            }}
            aria-expanded={expanded}
            aria-controls={detailsId}
            className="mt-5 inline-flex items-center gap-2 rounded-full border border-white/50 px-4 py-2 font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-white transition-colors hover:bg-white hover:text-[#0063F9] focus:outline-none focus-visible:ring-2 focus-visible:ring-white"
          >
            {pinnedOpen ? 'Hide details' : 'View details'}
            <ChevronDown
              aria-hidden="true"
              size={15}
              className={`transition-transform duration-200 ${pinnedOpen ? 'rotate-180' : ''}`}
            />
          </button>
        </div>
      </header>

      {/* Card body — shown when hovering, focusing or opening the card */}
      {expanded && (
      <div
        id={detailsId}
        className="space-y-8 px-8 py-6 sm:px-12 sm:py-8 lg:px-16 lg:py-10"
      >
        {summary.length > 0 && (
          <div className="space-y-4 font-sans text-body-m leading-relaxed text-black-900/65">
            {summary.map((paragraph, index) => (
              <p key={index}>{paragraph}</p>
            ))}
          </div>
        )}

        {about.length > 0 && (
          <section aria-labelledby={`${job.slug}-about`}>
            <h4
              id={`${job.slug}-about`}
              className="font-sans text-lg font-bold leading-snug text-secondary"
            >
              About the role
            </h4>
            <div className="mt-3 space-y-4 font-sans text-body-m leading-relaxed text-black-900/65">
              {about.map((paragraph, index) => (
                <p key={index}>{paragraph}</p>
              ))}
            </div>
          </section>
        )}

        {(responsibilities.length > 0 || requirements.length > 0) && (
          <div className="grid gap-5 lg:grid-cols-2">
            {responsibilities.length > 0 && (
              <section
                aria-labelledby={`${job.slug}-responsibilities`}
                className="rounded-2xl border border-brand-line bg-campus-bg p-5 sm:p-6"
              >
                <h4
                  id={`${job.slug}-responsibilities`}
                  className="font-sans text-base font-extrabold tracking-tight text-[#092C3E]"
                >
                  Your role will be to
                </h4>
                <ul className="mt-4 space-y-3">
                  {responsibilities.map((item, index) => (
                    <li
                      key={index}
                      className="flex items-start gap-3 font-sans text-body-m leading-relaxed text-black-900/65"
                    >
                      <CheckCircle2
                        aria-hidden="true"
                        size={17}
                        className="mt-0.5 shrink-0 text-primary"
                      />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {requirements.length > 0 && (
              <section
                aria-labelledby={`${job.slug}-requirements`}
                className="rounded-2xl border border-brand-line bg-campus-bg p-5 sm:p-6"
              >
                <h4
                  id={`${job.slug}-requirements`}
                  className="font-sans text-base font-extrabold tracking-tight text-[#092C3E]"
                >
                  Apply if you have / are
                </h4>
                <ul className="mt-4 space-y-3">
                  {requirements.map((item, index) => (
                    <li
                      key={index}
                      className="flex items-start gap-3 font-sans text-body-m leading-relaxed text-black-900/65"
                    >
                      <CheckCircle2
                        aria-hidden="true"
                        size={17}
                        className="mt-0.5 shrink-0 text-primary"
                      />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        )}

        {whyJoin.length > 0 && (
          <section aria-labelledby={`${job.slug}-why-join`}>
            <h4
              id={`${job.slug}-why-join`}
              className="font-sans text-lg font-bold leading-snug text-secondary"
            >
              Why join Zone01 Kisumu?
            </h4>
            <div className="mt-3 space-y-4 font-sans text-body-m leading-relaxed text-black-900/65">
              {whyJoin.map((paragraph, index) => (
                <p key={index}>{paragraph}</p>
              ))}
            </div>
          </section>
        )}

        {(howToApply.length > 0 || applyHref) && (
          <section
            aria-labelledby={`${job.slug}-apply`}
            className="rounded-2xl border border-primary/20 bg-tint-blue p-5 sm:p-6"
          >
            <h4
              id={`${job.slug}-apply`}
              className="font-sans text-lg font-bold leading-snug text-secondary"
            >
              How to apply
            </h4>
            {howToApply.length > 0 && (
              <div className="mt-3 space-y-3 font-sans text-body-m leading-relaxed text-black-900/65">
                {howToApply.map((paragraph, index) => (
                  <p key={index}>{paragraph}</p>
                ))}
              </div>
            )}

            <div className="mt-5 flex flex-col items-center justify-center gap-3 text-center sm:flex-row sm:flex-wrap">
              {applyHref && (
                <a
                  href={applyHref}
                  className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full bg-primary px-6 py-3 font-mono text-sm font-medium text-white transition-colors hover:bg-primary/90 active:scale-[0.98]"
                >
                  <Send aria-hidden="true" size={16} />
                  Apply via email
                </a>
              )}
              {job.apply_email && (
                <a
                  href={`mailto:${job.apply_email}`}
                  className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full border border-primary/30 bg-white px-6 py-3 font-mono text-sm font-medium text-primary transition-colors hover:bg-primary hover:text-white"
                >
                  <Mail aria-hidden="true" size={16} />
                  {job.apply_email}
                </a>
              )}
            </div>

            {deadline && (
              <p className="mt-4 block w-full text-center font-sans text-body-m font-semibold leading-relaxed text-black-900/65">
                Application deadline: {deadline} at 11:59 PM EAT
              </p>
            )}
          </section>
        )}

        {(job.location ||
          websiteLabel ||
          job.info_email ||
          job.apply_email ||
          deadline) && (
          <footer className="flex flex-wrap justify-center gap-x-6 gap-y-2 border-t border-brand-line pt-5 text-center font-mono text-xs text-slate-body">
            {job.location && (
              <span>
                <span className="font-semibold text-[#092C3E]">Location:</span>{' '}
                {job.location}
              </span>
            )}
            {websiteLabel && (
              <span>
                <span className="font-semibold text-[#092C3E]">Website:</span>{' '}
                {job.website_url?.startsWith('http') ? (
                  <a
                    href={job.website_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="underline decoration-primary/40 underline-offset-2 hover:text-primary"
                  >
                    {websiteLabel}
                  </a>
                ) : (
                  websiteLabel
                )}
              </span>
            )}
            {job.info_email && (
              <span>
                <span className="font-semibold text-[#092C3E]">Email:</span>{' '}
                <a
                  href={`mailto:${job.info_email}`}
                  className="underline decoration-primary/40 underline-offset-2 hover:text-primary"
                >
                  {job.info_email}
                </a>
              </span>
            )}
          </footer>
        )}
      </div>
      )}
    </article>
  );
}

export default function CareersPage() {
  const [jobs, setJobs] = useState([]);
  const [status, setStatus] = useState('loading');

  useEffect(() => {
    const controller = new AbortController();

    const loadJobs = async () => {
      try {
        const results = await fetchJobs(controller.signal);
        if (controller.signal.aborted) return;
        setJobs(results);
        setStatus('ready');
      } catch (error) {
        if (error.name === 'AbortError') return;
        setStatus('error');
      }
    };

    loadJobs();
    return () => controller.abort();
  }, []);

  return (
    <div className="careers-landing">
      {/* Hero */}
      <section
        data-nav-theme="dark"
        className="relative flex min-h-screen w-full items-center justify-center overflow-hidden"
        style={{ minHeight: '100svh' }}
      >
        <img
          src={careersHeroImg}
          alt="Zone01 Kisumu learners collaborating around a laptop at the campus"
          className="absolute inset-0 h-full w-full object-cover object-center"
        />

        <div
          aria-hidden="true"
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(135deg, rgba(0,99,249,0.42) 0%, rgba(9,44,62,0.62) 48%, rgba(4,26,54,0.86) 100%)',
          }}
        />

        <Container className="relative z-10 w-full py-28 sm:py-32">
          <div className="max-w-5xl translate-y-36 pl-8 text-left sm:translate-y-64 sm:pl-48 lg:pl-64">
            <h1 className="font-sans text-[clamp(2rem,4.8vw,4.5rem)] font-black leading-[1.02] tracking-tight text-white">
              <span className="block lg:whitespace-nowrap">Build a career</span>
              <span className="block lg:whitespace-nowrap">that takes you further</span>
            </h1>
            <p className="mt-6 max-w-3xl font-mono text-[clamp(0.85rem,1.5vw,1rem)] leading-relaxed text-white/90">
              <span className="block lg:whitespace-nowrap">
                At Zone01 Kisumu, you learn the skills employers need, gain real
                experience
              </span>
              <span className="block lg:whitespace-nowrap">
                on live projects, and launch a career in tech with no degree
                required.
              </span>
            </p>

            <div className="mt-9 flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
              <Link
                to="/careers#job-applications"
                className="inline-flex min-h-[48px] w-full items-center justify-center rounded-full bg-primary px-7 py-3 font-mono text-sm font-medium text-white transition-colors hover:bg-primary/90 active:scale-[0.98] sm:w-auto"
              >
                Apply now
              </Link>
              <Link
                to="/about#careers"
                className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full border border-white/40 px-7 py-3 font-mono text-sm font-medium text-white transition-colors hover:border-white hover:bg-white hover:text-[#061B33]"
              >
                Explore career paths
                <ArrowRight aria-hidden="true" size={16} />
              </Link>
            </div>
          </div>
        </Container>
      </section>

      {/* Job applications */}
      <section
        id="job-applications"
        data-nav-theme="light"
        className="scroll-mt-24 bg-white py-10 sm:py-14"
        aria-labelledby="careers-jobs-title"
      >
        <Container>
          <div className="mb-6 flex justify-center">
            <h2
              id="careers-jobs-title"
              className="whitespace-nowrap text-center font-sans text-[clamp(0.95rem,3.5vw,2.75rem)] font-black leading-tight tracking-tight text-[#092C3E]"
            >
              Job Applications
            </h2>
          </div>

          {status === 'loading' && (
            <div
              role="status"
              aria-label="Loading job applications"
              className="rounded-3xl border border-brand-line bg-campus-bg p-6 sm:p-10"
            >
              <div className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
              <p className="mt-4 text-center font-mono text-sm text-slate-body">
                Loading job applications…
              </p>
            </div>
          )}

          {status === 'error' && (
            <div className="rounded-3xl border border-brand-line bg-campus-bg p-6 text-center sm:p-10">
              <p className="font-sans text-body-m leading-relaxed text-black-900/65">
                We couldn&apos;t load the current job applications. Please
                refresh the page or try again shortly.
              </p>
            </div>
          )}

          {status === 'ready' && jobs.length === 0 && (
            <div className="rounded-3xl border border-brand-line bg-campus-bg p-6 text-center sm:p-10">
              <p className="font-sans text-body-m leading-relaxed text-black-900/65">
                No job applications have been posted yet. Check back soon for
                open opportunities.
              </p>
            </div>
          )}

          {status === 'ready' && jobs.length > 0 && (
            <div className="mx-auto w-full max-w-[1400px] space-y-8">
              {jobs.map((job) => (
                <JobCard key={job.id ?? job.slug} job={job} />
              ))}
            </div>
          )}
        </Container>
      </section>
    </div>
  );
}
