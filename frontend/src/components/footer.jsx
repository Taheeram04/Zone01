// components/footer.jsx
import { useState, useRef } from 'react';
import { motion, useInView, useReducedMotion } from 'framer-motion';
import { MapPin } from 'lucide-react';
import {
  FaFacebookF,
  FaLinkedinIn,
  FaInstagram,
  FaXTwitter,
  FaYoutube,
  FaTiktok,
} from 'react-icons/fa6';
import logo from '../assets/whitelogo.webp';

// The API can be hosted separately from the static frontend (see render.yaml).
const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

// Six social accounts matching the visual reference with existing project URLs
const SOCIAL_ACCOUNTS = [
  {
    key: 'facebook',
    Icon: FaFacebookF,
    href: 'https://www.facebook.com/share/1DLp6tDVmK/?mibextid=wwXIfr',
    label: 'Facebook',
    iconSize: 'w-[18px] h-[18px]',
  },
  {
    key: 'linkedin',
    Icon: FaLinkedinIn,
    href: 'https://www.linkedin.com/company/zone01kisumu/',
    label: 'LinkedIn',
    iconSize: 'w-[18px] h-[18px]',
  },
  {
    key: 'instagram',
    Icon: FaInstagram,
    href: 'https://www.instagram.com/zone01_kisumu/',
    label: 'Instagram',
    iconSize: 'w-[19px] h-[19px]',
  },
  {
    key: 'x',
    Icon: FaXTwitter,
    href: 'https://x.com/Zone01Kisumu',
    label: 'X (formerly Twitter)',
    iconSize: 'w-[17px] h-[17px]',
  },
  {
    key: 'youtube',
    Icon: FaYoutube,
    href: 'https://www.youtube.com/@Zone01Kisumu',
    label: 'YouTube',
    iconSize: 'w-[19px] h-[19px]',
  },
  {
    key: 'tiktok',
    Icon: FaTiktok,
    href: 'https://www.tiktok.com/@zone01kisumu?_r=1&_t=ZS-9ANaGVKhcEH',
    label: 'TikTok',
    iconSize: 'w-[18px] h-[18px]',
  },
];

const EASE = [0.2, 0.7, 0.2, 1];

const Footer = () => {
  const [email, setEmail] = useState('');
  const [subscribeStatus, setSubscribeStatus] = useState('idle'); // idle | submitting | success | error
  const [subscribeMessage, setSubscribeMessage] = useState('');
  const footerRef = useRef(null);
  const prefersReduced = useReducedMotion();

  // Reveal animation once when footer enters viewport
  const isInView = useInView(footerRef, { once: true, amount: 0.15 });

  const handleSubscribe = async (e) => {
    e.preventDefault();
    const trimmed = email.trim();
    if (!trimmed || subscribeStatus === 'submitting') return;

    setSubscribeStatus('submitting');
    setSubscribeMessage('');
    try {
      const res = await fetch(`${API_BASE}/api/newsletter/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: trimmed }),
      });
      const data = await res.json().catch(() => ({}));

      if (res.status === 429) {
        setSubscribeStatus('error');
        setSubscribeMessage('Too many attempts. Please try again later.');
        return;
      }
      if (!res.ok) {
        setSubscribeStatus('error');
        setSubscribeMessage('Please enter a valid email address.');
        return;
      }
      setSubscribeStatus('success');
      setSubscribeMessage(data.message || "You're subscribed to the Zone01 community list.");
      setEmail('');
    } catch {
      setSubscribeStatus('error');
      setSubscribeMessage('Network error. Please try again.');
    }
  };

  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <footer
      ref={footerRef}
      className="w-full bg-[#0063F9] text-white"
    >
      {/* Top Section: Centered Logo */}
      <div className="w-full py-10 sm:py-14 flex items-center justify-center">
        <motion.div
          initial={prefersReduced ? false : { opacity: 0, y: 18 }}
          animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 18 }}
          transition={{ duration: 0.7, ease: EASE }}
        >
          <a
            href="/"
            onClick={(e) => {
              e.preventDefault();
              scrollToTop();
            }}
            aria-label="Zone01 Kisumu Home"
            className="inline-block transition-transform duration-300 hover:scale-105 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white focus-visible:outline-offset-4 rounded-[4px]"
          >
            <img
              src={logo}
              alt="Zone 01 Kisumu"
              width="260"
              height="98"
              className="w-[180px] sm:w-[220px] md:w-[260px] h-auto object-contain"
            />
          </a>
        </motion.div>
      </div>

      {/* Full-width Divider Line */}
      <div className="w-full border-t border-white/40" />

      {/* Bottom Section: 3-column row */}
      <div className="w-full max-w-[1400px] mx-auto px-6 sm:px-10 lg:px-16 py-8 sm:py-12">
        <div className="flex flex-col lg:flex-row items-center justify-between gap-8 lg:gap-6 w-full">
          {/* Left Column: 6 White Circular Social Icons */}
          <motion.div
            initial={prefersReduced ? false : { opacity: 0, y: 16 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 16 }}
            transition={{ duration: 0.7, ease: EASE, delay: 0.1 }}
            className="flex items-center gap-4 sm:gap-6 shrink-0"
          >
            {SOCIAL_ACCOUNTS.map(({ key, Icon, href, label, iconSize }) => (
              <a
                key={key}
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={label}
                className="w-11 h-11 sm:w-12 sm:h-12 rounded-full bg-white text-[#0063F9] flex items-center justify-center shrink-0 transition-transform duration-200 hover:scale-110 active:scale-95 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white focus-visible:outline-offset-2"
              >
                <Icon className={iconSize} aria-hidden="true" />
              </a>
            ))}
          </motion.div>

          {/* Center Column: Location Pin & Address */}
          <motion.div
            initial={prefersReduced ? false : { opacity: 0, y: 16 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 16 }}
            transition={{ duration: 0.7, ease: EASE, delay: 0.2 }}
            className="flex items-center gap-3.5 sm:gap-4 text-white text-center lg:text-left"
          >
            <MapPin
              className="w-7 h-7 sm:w-8 sm:h-8 text-white shrink-0"
              strokeWidth={1.8}
              aria-hidden="true"
            />
            <div className="font-sans text-[14px] sm:text-[16px] text-white font-normal leading-snug">
              <div>Lake Basin Mall,</div>
              <div>Kisumu-Vihiga Road. Kisumu, Kenya</div>
            </div>
          </motion.div>

          {/* Right Column: Join Our Community + Email Form */}
          <motion.div
            initial={prefersReduced ? false : { opacity: 0, y: 16 }}
            animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 16 }}
            transition={{ duration: 0.7, ease: EASE, delay: 0.3 }}
            className="w-full sm:w-auto flex flex-col items-center lg:items-start"
          >
            <h3 className="font-sans text-[17px] sm:text-[19px] font-bold text-white mb-2.5">
              Join our community
            </h3>
            <form
              onSubmit={handleSubscribe}
              className="w-full sm:w-[380px] md:w-[420px] relative flex items-center bg-white p-1 pl-5 sm:pl-6 rounded-full shadow-sm"
            >
              <label htmlFor="footer-email-input" className="sr-only">
                Your email address
              </label>
              <input
                id="footer-email-input"
                type="email"
                name="email"
                required
                maxLength={254}
                autoComplete="email"
                disabled={subscribeStatus === 'submitting'}
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (subscribeStatus !== 'idle' && subscribeStatus !== 'submitting') {
                    setSubscribeStatus('idle');
                    setSubscribeMessage('');
                  }
                }}
                placeholder="Your email address"
                className="w-full min-w-0 bg-transparent border-0 font-sans text-[14px] sm:text-[15px] text-[#0063F9] placeholder:text-[#0063F9]/75 focus:outline-none pr-2 disabled:opacity-70"
              />
              <button
                type="submit"
                disabled={subscribeStatus === 'submitting'}
                className="h-[42px] px-5 sm:px-7 shrink-0 rounded-full bg-[#0063F9] text-white font-sans font-semibold text-[14px] sm:text-[15px] whitespace-nowrap hover:bg-[#0052D4] active:scale-[0.97] transition-all duration-200 cursor-pointer flex items-center justify-center focus-visible:outline focus-visible:outline-2 focus-visible:outline-white disabled:cursor-wait disabled:opacity-70"
              >
                {subscribeStatus === 'submitting'
                  ? 'Sending...'
                  : subscribeStatus === 'success'
                    ? 'Subscribed!'
                    : 'Get Started'}
              </button>
            </form>
            <p
              role="status"
              aria-live="polite"
              className={
                subscribeMessage
                  ? 'mt-2 font-sans text-[13px] sm:text-[14px] text-white'
                  : 'sr-only'
              }
            >
              {subscribeMessage}
            </p>
          </motion.div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
