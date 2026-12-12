// components/hire-request.jsx
import { useCallback, useState } from 'react';
import {
  ArrowRight,
  BadgeCheck,
  Check,
  Copy,
  Globe,
  Mail,
  MessageCircle,
  ShieldCheck,
} from 'lucide-react';
import { Container } from './layout.jsx';
import Turnstile from './turnstile.jsx';
import { HIRE_EMAIL, hireWhatsAppUrl } from '../constants.js';
import { EMPLOYMENT_TYPES, WORK_ARRANGEMENTS } from './hire.data.js';
import { getTurnstileSiteKey } from '../lib/turnstile.js';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';
const TURNSTILE_SITE_KEY = getTurnstileSiteKey();

const EMPTY_FORM = {
  name: '',
  organisation: '',
  email: '',
  roles: '',
  skills: '',
  people: '',
  employment: '',
  arrangement: '',
  startDate: '',
  notes: '',
};

const REQUIRED_FIELDS = [
  'name',
  'organisation',
  'email',
  'roles',
  'skills',
  'people',
  'employment',
  'arrangement',
];

const FIELD_LABELS = {
  name: 'Full name',
  organisation: 'Organisation',
  email: 'Work email',
  roles: 'Roles required',
  skills: 'Skills required',
  people: 'Number of people',
  employment: 'Employment type',
  arrangement: 'Work arrangement',
};

// Mirrors the server-side limits in services/serializers.py.
const FIELD_LIMITS = {
  name: 200,
  organisation: 200,
  email: 254,
  roles: 300,
  skills: 300,
  notes: 600,
};

const SINGLE_LINE_FIELDS = new Set(['name', 'organisation', 'email', 'roles', 'skills']);
const MAX_PEOPLE = 1000;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const NUL_CHAR = String.fromCharCode(0);

/**
 * Remove NUL bytes and collapse line breaks in fields that end up in an email
 * header (especially the organisation in the message subject).
 */
const cleanValue = (field, value) => {
  let text = String(value ?? '').split(NUL_CHAR).join('');
  if (SINGLE_LINE_FIELDS.has(field)) {
    text = text.replace(/[\r\n]+/g, ' ');
  }
  const limit = FIELD_LIMITS[field];
  return typeof limit === 'number' ? text.slice(0, limit) : text;
};

const validate = (values) => {
  const errors = {};

  REQUIRED_FIELDS.forEach((field) => {
    if (!String(values[field] ?? '').trim()) {
      errors[field] = `${FIELD_LABELS[field]} is required.`;
    }
  });

  Object.entries(FIELD_LIMITS).forEach(([field, limit]) => {
    if (String(values[field] ?? '').length > limit) {
      errors[field] = `${FIELD_LABELS[field]} must be ${limit} characters or fewer.`;
    }
  });

  if (values.email && !EMAIL_PATTERN.test(values.email)) {
    errors.email = 'Enter a valid work email address.';
  }

  if (values.people) {
    const people = Number(values.people);
    if (!Number.isInteger(people) || people < 1 || people > MAX_PEOPLE) {
      errors.people = `Enter a whole number between 1 and ${MAX_PEOPLE}.`;
    }
  }

  if (values.startDate && !DATE_PATTERN.test(values.startDate)) {
    errors.startDate = 'Enter a valid date.';
  }

  return errors;
};

const buildBrief = (values) => {
  const briefValue = (field, fallback = '') =>
    cleanValue(field, values[field]).trim() || fallback;

  return [
    'New talent request — Zone01 Kisumu',
    '',
    `Name: ${briefValue('name')}`,
    `Organisation: ${briefValue('organisation')}`,
    `Work email: ${briefValue('email')}`,
    `Roles required: ${briefValue('roles')}`,
    `Skills required: ${briefValue('skills')}`,
    `Number of people: ${briefValue('people')}`,
    `Employment type: ${briefValue('employment')}`,
    `Work arrangement: ${briefValue('arrangement')}`,
    `Approximate start date: ${briefValue('startDate', 'Flexible')}`,
    '',
    `Additional information: ${briefValue('notes', 'None')}`,
  ].join('\n');
};

const inputClasses = (hasError) =>
  [
    'body-copy w-full rounded-lg border bg-white px-4 py-3 font-sans text-body-m text-secondary',
    'placeholder:text-black-900/35 transition-colors',
    'focus:outline-none focus:ring-2',
    hasError
      ? 'border-red-400 focus:border-red-500 focus:ring-red-500/15'
      : 'border-secondary/15 focus:border-primary focus:ring-primary/20',
  ].join(' ');

const Field = ({ label, name, error, required = false, children }) => (
  <div>
    <label
      htmlFor={`employer-${name}`}
      className="mb-1.5 block font-mono text-body-s uppercase tracking-[0.12em] text-secondary/70"
    >
      {label}
      {required && (
        <span aria-hidden="true" className="ml-1 text-primary">
          *
        </span>
      )}
    </label>
    {children}
    {error && (
      <p id={`employer-${name}-error`} className="mt-1.5 font-sans text-xs text-red-600">
        {error}
      </p>
    )}
  </div>
);

/**
 * Talent request form. Submitting validates the brief and opens the visitor's
 * email app with the full request addressed to the talent team. The success
 * panel repeats the email link and offers a copy fallback.
 */
const HireRequest = () => {
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});
  const [status, setStatus] = useState('idle'); // idle | submitting | sent | error
  const [submitError, setSubmitError] = useState('');
  const [copied, setCopied] = useState(false);
  const [turnstileToken, setTurnstileToken] = useState('');
  const [turnstileError, setTurnstileError] = useState('');
  const [turnstileReset, setTurnstileReset] = useState(0);

  const handleTurnstileToken = useCallback((token) => {
    setTurnstileToken(token);
    setTurnstileError('');
    setErrors((previous) => {
      if (!previous.turnstile) return previous;
      const next = { ...previous };
      delete next.turnstile;
      return next;
    });
  }, []);

  const handleTurnstileExpire = useCallback(() => {
    setTurnstileToken('');
  }, []);

  const handleTurnstileError = useCallback(() => {
    setTurnstileToken('');
    setTurnstileError(
      'The security check could not load. Please refresh the page and try again.',
    );
  }, []);

  const resetTurnstile = useCallback(() => {
    setTurnstileToken('');
    setTurnstileReset((previous) => previous + 1);
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;
    const cleaned = cleanValue(name, value);
    setForm((previous) => ({ ...previous, [name]: cleaned }));
    setErrors((previous) => {
      if (!previous[name]) return previous;
      const next = { ...previous };
      delete next[name];
      return next;
    });
    if (status === 'error') {
      setStatus('idle');
      setSubmitError('');
    }
  };

  const brief = buildBrief(form);
  const safeOrganisation =
    cleanValue('organisation', form.organisation).trim() || 'Zone01 employer';
  const mailtoUrl = `mailto:${HIRE_EMAIL}?subject=${encodeURIComponent(
    `Talent request — ${safeOrganisation}`,
  )}&body=${encodeURIComponent(brief)}`;

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (status === 'submitting') return;

    const nextErrors = validate(form);
    if (TURNSTILE_SITE_KEY && !turnstileToken) {
      nextErrors.turnstile = 'Please complete the security check.';
    }
    if (Object.keys(nextErrors).length) {
      setErrors(nextErrors);
      setStatus('idle');
      setSubmitError('');
      const firstField = Object.keys(nextErrors).find((field) => field !== 'turnstile');
      if (firstField) document.getElementById(`employer-${firstField}`)?.focus();
      return;
    }

    setErrors({});
    setSubmitError('');
    setStatus('submitting');

    try {
      const response = await fetch(`${API_BASE}/api/services/talent-requests/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: form.name.trim(),
          organisation: form.organisation.trim(),
          email: form.email.trim(),
          roles: form.roles.trim(),
          skills: form.skills.trim(),
          people: Number(form.people),
          employment: form.employment,
          arrangement: form.arrangement,
          start_date: form.startDate || null,
          notes: form.notes.trim(),
          turnstile_token: turnstileToken,
        }),
      });
      const data = await response.json().catch(() => ({}));

      if (response.status === 429) {
        setStatus('error');
        setSubmitError('Too many requests. Please try again later.');
        resetTurnstile();
        return;
      }
      if (!response.ok) {
        const fieldErrors = Object.fromEntries(
          Object.entries(data.errors || {}).map(([field, messages]) => [
            field === 'start_date' ? 'startDate' : field,
            Array.isArray(messages) ? messages.join(' ') : String(messages),
          ]),
        );
        if (fieldErrors.turnstile) {
          setTurnstileError(fieldErrors.turnstile);
        }
        if (Object.keys(fieldErrors).length) setErrors(fieldErrors);
        setStatus('error');
        setSubmitError('We could not send your request. Please check the details and try again.');
        // Turnstile tokens are single-use; any failed submission needs a fresh
        // challenge before the visitor can retry.
        resetTurnstile();
        return;
      }

      setStatus('sent');
    } catch {
      setStatus('error');
      setSubmitError('Network error. Please try again or email us directly.');
      resetTurnstile();
    }
  };

  const handleCopy = async () => {
    if (!navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(brief);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  const handleReset = () => {
    setForm(EMPTY_FORM);
    setErrors({});
    setStatus('idle');
    setSubmitError('');
    setCopied(false);
    setTurnstileToken('');
    setTurnstileError('');
    setTurnstileReset((previous) => previous + 1);
  };

  return (
    <section
      id="request"
      data-nav-theme="dark"
      className="relative overflow-hidden bg-primary pb-8 pt-10 md:pb-10 md:pt-14"
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-24 top-0 h-80 w-80 rounded-full bg-white/10 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-secondary/20 blur-3xl"
      />

      <Container className="relative z-10">
        <div className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr] lg:gap-16">
          <div>
            <h2 className="font-sans text-[1.875rem] font-black leading-tight tracking-tight text-white sm:text-section-headline">
              Request a talent shortlist
            </h2>
            <p className="body-copy mt-4 max-w-md font-sans text-base leading-relaxed text-white sm:text-body-l">
              Tell us what you are hiring for. Shortlist requests are typically
              answered within five working days by the talent team.
            </p>

            <ul className="mt-8 space-y-4">
              {[
                {
                  icon: BadgeCheck,
                  text: 'Matched, screened profiles with project evidence.',
                },
                {
                  icon: ShieldCheck,
                  text: 'Clear terms before you commit. No cost to candidates.',
                },
                {
                  icon: Globe,
                  text: 'Remote, hybrid or onsite in Kisumu.',
                },
              ].map(({ icon: Icon, text }) => (
                <li key={text} className="flex items-start gap-3">
                  <span className="mt-0.5 flex h-8 w-8 flex-none items-center justify-center rounded-full bg-white/10 text-white">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span className="body-copy font-sans text-body-m leading-relaxed text-white">
                    {text}
                  </span>
                </li>
              ))}
            </ul>

            <div className="mt-9 space-y-3 border-t border-white/15 pt-6">
              <a
                href={`mailto:${HIRE_EMAIL}`}
                className="body-copy flex items-center gap-3 font-mono text-white transition-colors hover:text-white/80"
              >
                <Mail className="h-4 w-4 text-white" aria-hidden="true" />
                {HIRE_EMAIL}
              </a>
              <a
                href={hireWhatsAppUrl(
                  "Hi Zone01, I'd like to talk to an expert about hiring talent.",
                )}
                target="_blank"
                rel="noopener noreferrer"
                className="body-copy flex items-center gap-3 font-mono text-white transition-colors hover:text-white/80"
              >
                <MessageCircle className="h-4 w-4 text-white" aria-hidden="true" />
                WhatsApp the talent team
              </a>
            </div>
          </div>

          <div className="rounded-3xl bg-white p-6 shadow-[0_30px_80px_rgba(3,20,48,0.35)] sm:p-8">
            {status === 'sent' ? (
              <div className="flex h-full flex-col justify-center py-6">
                <span className="flex h-14 w-14 items-center justify-center rounded-full bg-emerald-50 text-emerald-600">
                  <Check className="h-7 w-7" aria-hidden="true" />
                </span>
                <h3 className="mt-6 font-sans text-cta-headline font-black tracking-tight text-secondary">
                  Request received.
                </h3>
                <p className="body-copy mt-3 max-w-md font-sans text-body-m leading-relaxed text-black-900/65">
                  The Zone01 talent team has your brief and will reply to{' '}
                  <strong>{form.email || 'your work email'}</strong> within five
                  working days. You can also keep a copy by email or copy the
                  brief below.
                </p>

                <div className="mt-7 flex flex-col gap-3 sm:flex-row">
                  <a
                    href={mailtoUrl}
                    className="inline-flex items-center justify-center gap-2 rounded-full bg-primary px-6 py-3 font-sans text-body-m font-semibold text-white transition-colors hover:bg-primary/90"
                  >
                    <Mail className="h-4 w-4" aria-hidden="true" />
                    Email a copy
                  </a>
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={handleCopy}
                    className="inline-flex items-center gap-2 rounded-full border border-secondary/20 px-4 py-2 font-sans text-body-s font-semibold text-secondary transition-colors hover:border-primary hover:text-primary"
                  >
                    {copied ? (
                      <Check className="h-4 w-4 text-emerald-600" aria-hidden="true" />
                    ) : (
                      <Copy className="h-4 w-4" aria-hidden="true" />
                    )}
                    <span aria-live="polite">
                      {copied ? 'Brief copied' : 'Copy the brief'}
                    </span>
                  </button>
                  <span className="font-mono text-body-s text-black-900/70">
                    Same text as the request
                  </span>
                </div>

                <button
                  type="button"
                  onClick={handleReset}
                  className="mt-6 w-fit font-mono text-body-s text-secondary/50 underline-offset-4 hover:text-secondary hover:underline"
                >
                  Start a new request
                </button>
              </div>
            ) : (
              <form onSubmit={handleSubmit} noValidate>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Full name" name="name" required error={errors.name}>
                    <input
                      id="employer-name"
                      name="name"
                      type="text"
                      autoComplete="name"
                      maxLength={FIELD_LIMITS.name}
                      value={form.name}
                      onChange={handleChange}
                      aria-invalid={Boolean(errors.name)}
                      aria-describedby={errors.name ? 'employer-name-error' : undefined}
                      className={inputClasses(errors.name)}
                      placeholder="Amina Otieno"
                    />
                  </Field>

                  <Field
                    label="Organisation"
                    name="organisation"
                    required
                    error={errors.organisation}
                  >
                    <input
                      id="employer-organisation"
                      name="organisation"
                      type="text"
                      autoComplete="organization"
                      maxLength={FIELD_LIMITS.organisation}
                      value={form.organisation}
                      onChange={handleChange}
                      aria-invalid={Boolean(errors.organisation)}
                      aria-describedby={
                        errors.organisation ? 'employer-organisation-error' : undefined
                      }
                      className={inputClasses(errors.organisation)}
                      placeholder="Company or team"
                    />
                  </Field>

                  <div className="sm:col-span-2">
                    <Field
                      label="Work email"
                      name="email"
                      required
                      error={errors.email}
                    >
                      <input
                        id="employer-email"
                        name="email"
                        type="email"
                        autoComplete="email"
                        maxLength={FIELD_LIMITS.email}
                        value={form.email}
                        onChange={handleChange}
                        aria-invalid={Boolean(errors.email)}
                        aria-describedby={errors.email ? 'employer-email-error' : undefined}
                        className={inputClasses(errors.email)}
                        placeholder="you@company.com"
                      />
                    </Field>
                  </div>

                  <div className="sm:col-span-2">
                    <Field
                      label="Roles required"
                      name="roles"
                      required
                      error={errors.roles}
                    >
                      <input
                        id="employer-roles"
                        name="roles"
                        type="text"
                        maxLength={FIELD_LIMITS.roles}
                        value={form.roles}
                        onChange={handleChange}
                        aria-invalid={Boolean(errors.roles)}
                        aria-describedby={errors.roles ? 'employer-roles-error' : undefined}
                        className={inputClasses(errors.roles)}
                        placeholder="e.g. Backend engineer, data engineer"
                      />
                    </Field>
                  </div>

                  <div className="sm:col-span-2">
                    <Field
                      label="Skills required"
                      name="skills"
                      required
                      error={errors.skills}
                    >
                      <input
                        id="employer-skills"
                        name="skills"
                        type="text"
                        maxLength={FIELD_LIMITS.skills}
                        value={form.skills}
                        onChange={handleChange}
                        aria-invalid={Boolean(errors.skills)}
                        aria-describedby={
                          errors.skills ? 'employer-skills-error' : undefined
                        }
                        className={inputClasses(errors.skills)}
                        placeholder="e.g. Go, PostgreSQL, CI/CD"
                      />
                    </Field>
                  </div>

                  <Field
                    label="Number of people"
                    name="people"
                    required
                    error={errors.people}
                  >
                    <input
                      id="employer-people"
                      name="people"
                      type="number"
                      min="1"
                      max={MAX_PEOPLE}
                      inputMode="numeric"
                      value={form.people}
                      onChange={handleChange}
                      aria-invalid={Boolean(errors.people)}
                      aria-describedby={
                        errors.people ? 'employer-people-error' : undefined
                      }
                      className={inputClasses(errors.people)}
                      placeholder="1"
                    />
                  </Field>

                  <Field
                    label="Employment type"
                    name="employment"
                    required
                    error={errors.employment}
                  >
                    <select
                      id="employer-employment"
                      name="employment"
                      value={form.employment}
                      onChange={handleChange}
                      aria-invalid={Boolean(errors.employment)}
                      aria-describedby={
                        errors.employment ? 'employer-employment-error' : undefined
                      }
                      className={`${inputClasses(errors.employment)} [&>option]:text-secondary`}
                    >
                      <option value="">Please select</option>
                      {EMPLOYMENT_TYPES.map((type) => (
                        <option key={type} value={type}>
                          {type}
                        </option>
                      ))}
                    </select>
                  </Field>

                  <Field
                    label="Work arrangement"
                    name="arrangement"
                    required
                    error={errors.arrangement}
                  >
                    <select
                      id="employer-arrangement"
                      name="arrangement"
                      value={form.arrangement}
                      onChange={handleChange}
                      aria-invalid={Boolean(errors.arrangement)}
                      aria-describedby={
                        errors.arrangement ? 'employer-arrangement-error' : undefined
                      }
                      className={`${inputClasses(errors.arrangement)} [&>option]:text-secondary`}
                    >
                      <option value="">Please select</option>
                      {WORK_ARRANGEMENTS.map((arrangement) => (
                        <option key={arrangement} value={arrangement}>
                          {arrangement}
                        </option>
                      ))}
                    </select>
                  </Field>

                  <Field
                    label="Approx. start date (optional)"
                    name="startDate"
                    error={errors.startDate}
                  >
                    <input
                      id="employer-startDate"
                      name="startDate"
                      type="date"
                      value={form.startDate}
                      onChange={handleChange}
                      aria-invalid={Boolean(errors.startDate)}
                      aria-describedby={
                        errors.startDate ? 'employer-startDate-error' : undefined
                      }
                      className={inputClasses(errors.startDate)}
                    />
                  </Field>

                  <div className="sm:col-span-2">
                    <Field
                      label="Additional information (optional)"
                      name="notes"
                      error={errors.notes}
                    >
                      <textarea
                        id="employer-notes"
                        name="notes"
                        rows="3"
                        maxLength={FIELD_LIMITS.notes}
                        value={form.notes}
                        onChange={handleChange}
                        aria-invalid={Boolean(errors.notes)}
                        aria-describedby={errors.notes ? 'employer-notes-error' : undefined}
                        className={`${inputClasses(errors.notes)} resize-y`}
                        placeholder="Timelines, seniority, team context or anything else we should know."
                      />
                    </Field>
                  </div>
                </div>

                {TURNSTILE_SITE_KEY && (
                  <div className="mt-5">
                    <p className="mb-2 font-mono text-body-s uppercase tracking-[0.12em] text-secondary/70">
                      Security check
                    </p>
                    <div className="overflow-hidden rounded-lg border border-secondary/15 bg-white p-3">
                      <Turnstile
                        action="talent_request"
                        onToken={handleTurnstileToken}
                        onExpire={handleTurnstileExpire}
                        onError={handleTurnstileError}
                        resetSignal={turnstileReset}
                      />
                    </div>
                    {(turnstileError || errors.turnstile) && (
                      <p
                        id="employer-turnstile-error"
                        role="alert"
                        className="mt-1.5 font-sans text-xs text-red-600"
                      >
                        {turnstileError || errors.turnstile}
                      </p>
                    )}
                  </div>
                )}

                {Object.keys(errors).length > 0 && (
                  <p
                    role="alert"
                    className="mt-5 rounded-lg bg-red-50 px-4 py-3 font-sans text-body-m text-red-700"
                  >
                    Please complete the highlighted fields so we can route your
                    request correctly.
                  </p>
                )}

                {submitError && (
                  <p
                    role="alert"
                    className="mt-5 rounded-lg bg-red-50 px-4 py-3 font-sans text-body-m text-red-700"
                  >
                    {submitError}{' '}
                    <a href={mailtoUrl} className="font-semibold underline">
                      Email {HIRE_EMAIL}
                    </a>
                  </p>
                )}

                <button
                  type="submit"
                  disabled={status === 'submitting'}
                  className="mt-6 flex w-full items-center justify-center gap-2 rounded-full bg-primary px-6 py-3.5 font-sans text-body-m font-semibold text-white transition-colors hover:bg-primary/90 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary/50 focus-visible:ring-offset-2 disabled:cursor-wait disabled:opacity-70"
                >
                  {status === 'submitting' ? 'Sending request...' : 'Request a talent shortlist'}
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>

                <p className="mt-3 text-center font-sans text-[11px] leading-relaxed text-black-900/70">
                  Your request is sent securely to the talent team at{' '}
                  {HIRE_EMAIL}. We only use these details to respond to your
                  request.
                </p>
              </form>
            )}
          </div>
        </div>
      </Container>
    </section>
  );
};

export default HireRequest;
