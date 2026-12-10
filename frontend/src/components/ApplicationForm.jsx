import { useState } from 'react';

// The frontend can be hosted separately from the Django API (see render.yaml),
// so use the same build-time base URL as the rest of the site.
const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

const TRACKS = [
  { value: 'fullstack', label: 'Full-Stack Development' },
  { value: 'data', label: 'Data & AI' },
  { value: 'devops', label: 'DevOps & Cloud' },
  { value: 'cybersecurity', label: 'Cybersecurity' },
  { value: 'other', label: 'Other' },
];

export default function ApplicationForm() {
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    choice: '',
    motivation: '',
  });
  const [status, setStatus] = useState('idle'); // idle | submitting | success | error
  const [errors, setErrors] = useState({});

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setStatus('submitting');
    setErrors({});
    try {
      const res = await fetch(`${API_BASE}/api/applicants/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const fieldErrors = Object.fromEntries(
          Object.entries(data.errors || {}).map(([field, messages]) => [
            field,
            Array.isArray(messages) ? messages.join(' ') : messages,
          ]),
        );
        setErrors(
          Object.keys(fieldErrors).length
            ? fieldErrors
            : { general: data.error || 'Submission failed.' },
        );
        setStatus('error');
        return;
      }
      setStatus('success');
      setForm({ name: '', email: '', phone: '', choice: '', motivation: '' });
    } catch {
      setErrors({ general: 'Network error. Please try again.' });
      setStatus('error');
    }
  };

  if (status === 'success') {
    return (
      <div className="application-form application-form--success">
        <h2>Application submitted</h2>
        <p>Thank you for applying to Zone01. We will be in touch.</p>
      </div>
    );
  }

  const formStyle = {
    background: '#0b3d2e',
    color: '#f5f5f5',
    padding: '2rem',
    borderRadius: '12px',
    maxWidth: '520px',
    margin: '0 auto',
  };
  const buttonStyle = {
    background: '#ff8c00',
    color: '#0b3d2e',
    border: 'none',
    padding: '0.75rem 1.5rem',
    borderRadius: '8px',
    fontWeight: 700,
    cursor: 'pointer',
  };

  return (
    <form className="application-form" style={formStyle} onSubmit={handleSubmit} noValidate>
      <h2>Apply to Zone01</h2>

      <label>
        Full Name
        <input
          name="name"
          value={form.name}
          onChange={handleChange}
          maxLength={200}
          required
        />
        {errors.name && <span className="field-error">{errors.name}</span>}
      </label>

      <label>
        Email
        <input
          type="email"
          name="email"
          value={form.email}
          onChange={handleChange}
          maxLength={254}
          required
        />
        {errors.email && <span className="field-error">{errors.email}</span>}
      </label>

      <label>
        Phone
        <input
          type="tel"
          name="phone"
          value={form.phone}
          onChange={handleChange}
          maxLength={30}
        />
        {errors.phone && <span className="field-error">{errors.phone}</span>}
      </label>

      <label>
        Track / Program
        <select name="choice" value={form.choice} onChange={handleChange} required>
          <option value="">Select a track</option>
          {TRACKS.map((t) => (
            <option key={t.value} value={t.value}>{t.label}</option>
          ))}
        </select>
        {errors.choice && <span className="field-error">{errors.choice}</span>}
      </label>

      <label>
        Motivation
        <textarea
          name="motivation"
          value={form.motivation}
          onChange={handleChange}
          maxLength={5000}
          required
          rows={4}
        />
        {errors.motivation && <span className="field-error">{errors.motivation}</span>}
      </label>

      {errors.general && <p className="form-error">{errors.general}</p>}

      <button type="submit" style={buttonStyle} disabled={status === 'submitting'}>
        {status === 'submitting' ? 'Submitting...' : 'Submit Application'}
      </button>
    </form>
  );
}
