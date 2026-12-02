import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Container } from '../layout.jsx';
import CommunitySectionHeader from './CommunitySectionHeader.jsx';
import CommunityImagePlaceholder from './CommunityImagePlaceholder.jsx';
import { INITIAL_EVENTS_DATA } from '../../data/community-events.data.js';
import '../../styles/community.css';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

/**
 * Community Events Section
 *
 * Placed on very light blue background (#EEF3FF).
 * Auto-fit grid (min 340px, 32px gap) of three ticket cards:
 * - Card 1: "Next up" event (primary blue fill, white text, pulsing live dot, countdown with blinking colons)
 * - Cards 2 & 3: White cards with thin image strip
 * - Notches on both edges and dashed divider
 * - Hover lifts card 6px
 */
export default function CommunityEventsSection() {
  const [events, setEvents] = useState(INITIAL_EVENTS_DATA.filter((e) => !e.isPast));

  useEffect(() => {
    const controller = new AbortController();

    const fetchEvents = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/community/`, {
          signal: controller.signal,
          cache: 'no-store',
        });
        if (!res.ok) return;
        const payload = await res.json();
        const eventPosts = Array.isArray(payload?.event)
          ? payload.event
          : Array.isArray(payload?.results?.event)
            ? payload.results.event
            : [];

        if (eventPosts.length > 0 && !controller.signal.aborted) {
          const mapped = eventPosts.map((ev, idx) => {
            const fallback = INITIAL_EVENTS_DATA[idx] || INITIAL_EVENTS_DATA[0];
            const dateObj = ev.event_date ? new Date(ev.event_date) : null;
            return {
              id: ev.id || `fetched-event-${idx}`,
              title: ev.title || fallback?.title || 'Event title placeholder, two lines at most',
              type: ev.category || fallback?.type || (idx === 0 ? 'Open day' : idx === 1 ? 'Workshop' : 'Demo day'),
              dateNumeral: dateObj ? String(dateObj.getDate()).padStart(2, '0') : fallback?.dateNumeral || 'DD',
              month: dateObj ? dateObj.toLocaleDateString('en-GB', { month: 'short' }) : fallback?.month || 'Mon',
              year: dateObj ? String(dateObj.getFullYear()) : fallback?.year || 'YYYY',
              startDate: ev.event_date || fallback?.startDate || '2026-12-05',
              time: ev.time || fallback?.time || '[00:00 – 00:00 EAT]',
              venue: ev.venue || fallback?.venue || 'Zone01 Kisumu Campus',
              image: ev.image || fallback?.image || null,
              registerUrl: ev.external_url || '/community/events',
              isPast: false,
              next: idx === 0,
              tone: idx === 0 ? 'c' : idx % 2 === 0 ? 'b' : 'a',
            };
          });

          setEvents(mapped);
        }
      } catch {
        // Fall back to INITIAL_EVENTS_DATA
      }
    };

    fetchEvents();

    return () => controller.abort();
  }, []);

  const displayCards = events.slice(0, 3);
  while (displayCards.length < 3) {
    displayCards.push(INITIAL_EVENTS_DATA[displayCards.length] || INITIAL_EVENTS_DATA[0]);
  }

  const nextUp = displayCards[0];
  const regularCards = displayCards.slice(1, 3);

  return (
    <section
      id="community-events"
      aria-labelledby="community-events-header"
      className="w-full bg-[var(--community-soft)] py-16 md:py-20"
    >
      <Container>
        <div className="w-full">
          <CommunitySectionHeader
            step="02 — Events"
            titleLead="Join us"
            titleAccent="in the Zone"
          />

          <div className="grid grid-cols-1 gap-6 md:grid-cols-3 lg:gap-8">
            {/* Card 1: Next Up (Full Image Card with Shared Gradient) */}
            <Link
              to="/community/events"
              className="group community-lift relative flex flex-col overflow-hidden rounded-[28px] text-white shadow-[0_30px_50px_-36px_rgba(9,44,62,0.45)] transition-all duration-300"
            >
              {/* Full background image */}
              <div aria-hidden="true" className="absolute inset-0 -z-0 overflow-hidden">
                <CommunityImagePlaceholder
                  src={nextUp.image}
                  alt={nextUp.title}
                  tone="c"
                  label=""
                  className="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                  imageClassName="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                />
                {/* Unified dark navy gradient overlay: lets the photo shine through clearly while keeping text readable */}
                <div className="absolute inset-0 bg-gradient-to-b from-[#041224]/75 via-[#06182E]/80 to-[#020B17]/92" />
              </div>

              <div className="relative z-10 flex min-h-[140px] flex-col justify-between p-6 pb-5 sm:min-h-[155px] sm:p-7 sm:pb-5">
                <div className="flex items-start justify-between">
                  <div className="flex items-end gap-2.5">
                    <span className="font-sans text-[54px] font-extrabold leading-none sm:text-[60px]">
                      {nextUp.dateNumeral}
                    </span>
                    <span className="pb-1 font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-[#9DBFFF]">
                      {nextUp.month}
                    </span>
                  </div>
                  <span className="flex items-center gap-2 rounded-full bg-[var(--community-blue)] px-2.5 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-white shadow-sm sm:text-[11px]">
                    <i className="community-live" />
                    Next up
                  </span>
                </div>

                <div
                  className="flex items-center gap-1.5 font-mono text-xs sm:text-[13px]"
                  aria-label="Countdown placeholder"
                >
                  <span>00 d</span>
                  <b className="community-colon">:</b>
                  <span>00 h</span>
                  <b className="community-colon">:</b>
                  <span>00 m</span>
                </div>
              </div>

              {/* Punched out semicircular notches */}
              <i
                aria-hidden="true"
                className="absolute -left-3.5 top-[calc(50%-12px)] z-20 h-6 w-6 rounded-full bg-[var(--community-soft)] sm:h-7 sm:w-7"
              />
              <i
                aria-hidden="true"
                className="absolute -right-3.5 top-[calc(50%-12px)] z-20 h-6 w-6 rounded-full bg-[var(--community-soft)] sm:h-7 sm:w-7"
              />

              {/* Dashed divider */}
              <div className="relative z-10 mx-5 border-t-[1.5px] border-dashed border-white/35 sm:mx-6" />

              <div className="relative z-10 flex flex-1 flex-col gap-4 p-6 pt-5 sm:p-7 sm:pt-5">
                <span className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-[#9DBFFF] sm:text-[11px]">
                  {nextUp.type}
                </span>

                <h3 className="font-sans text-base font-extrabold uppercase leading-snug tracking-tight text-white sm:text-[18px]">
                  {nextUp.title}
                </h3>

                <div className="flex flex-col gap-1.5 font-mono text-xs text-[#C9D6F5] sm:text-[13px]">
                  <span>{nextUp.time}</span>
                  <span>{nextUp.venue}</span>
                </div>

                <span className="community-pill community-pill-light mt-auto self-start">
                  <span>Register</span>
                  <i>
                    <svg
                      width="18"
                      height="18"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      aria-hidden="true"
                    >
                      <path d="M5 12h14M13 6l6 6-6 6" />
                    </svg>
                  </i>
                </span>
              </div>
            </Link>

            {/* Cards 2 and 3: Full Image Ticket Cards */}
            {regularCards.map((card, idx) => (
              <Link
                key={`${card.id}-${idx}`}
                to="/community/events"
                className="group community-lift relative flex flex-col overflow-hidden rounded-[28px] text-white shadow-[0_30px_50px_-36px_rgba(9,44,62,0.45)] transition-all duration-300"
              >
                {/* Full background image */}
                <div aria-hidden="true" className="absolute inset-0 -z-0 overflow-hidden">
                  <CommunityImagePlaceholder
                    src={card.image}
                    alt={card.title}
                    tone={card.tone || (idx === 0 ? 'a' : 'b')}
                    label=""
                    className="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                    imageClassName="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
                  />
                  {/* Dark navy overlay: lets the photo shine through clearly while keeping text readable */}
                  <div className="absolute inset-0 bg-gradient-to-b from-[#041224]/75 via-[#06182E]/80 to-[#020B17]/92" />
                </div>

                <div className="relative z-10 flex min-h-[140px] flex-col justify-between p-6 pb-5 sm:min-h-[155px] sm:p-7 sm:pb-5">
                  <div className="flex items-start justify-between">
                    <div className="flex items-end gap-2.5">
                      <span className="font-sans text-[54px] font-extrabold leading-none text-white sm:text-[60px]">
                        {card.dateNumeral}
                      </span>
                      <span className="pb-1 font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-[#9DBFFF]">
                        {card.month}
                      </span>
                    </div>
                    <span className="rounded-full bg-white/15 px-2.5 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-[#DCE7FF] backdrop-blur-sm sm:text-[11px]">
                      {card.type}
                    </span>
                  </div>
                </div>

                {/* Punched out semicircular notches */}
                <i
                  aria-hidden="true"
                  className="absolute -left-3.5 top-[calc(50%-12px)] z-20 h-6 w-6 rounded-full bg-[var(--community-soft)] sm:h-7 sm:w-7"
                />
                <i
                  aria-hidden="true"
                  className="absolute -right-3.5 top-[calc(50%-12px)] z-20 h-6 w-6 rounded-full bg-[var(--community-soft)] sm:h-7 sm:w-7"
                />

                {/* Dashed divider */}
                <div className="relative z-10 mx-5 border-t-[1.5px] border-dashed border-white/35 sm:mx-6" />

                <div className="relative z-10 flex flex-1 flex-col gap-4 p-6 pt-5 sm:p-7 sm:pt-5">
                  <h3 className="community-ttl font-sans text-base font-extrabold uppercase leading-snug tracking-tight text-white sm:text-[18px]">
                    {card.title}
                  </h3>

                  <div className="flex flex-col gap-1.5 font-mono text-xs text-[#C9D6F5] sm:text-[13px]">
                    <span>{card.time}</span>
                    <span>{card.venue}</span>
                  </div>

                  <span className="community-pill community-pill-light mt-auto self-start">
                    <span>Details</span>
                    <i>
                      <svg
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        aria-hidden="true"
                      >
                        <path d="M5 12h14M13 6l6 6-6 6" />
                      </svg>
                    </i>
                  </span>
                </div>
              </Link>
            ))}
          </div>

          {/* View All Events - Bottom Right */}
          <div className="mt-8 flex justify-end sm:mt-10">
            <Link to="/community/events" className="community-pill">
              <span>View all events</span>
              <i>
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M5 12h14M13 6l6 6-6 6" />
                </svg>
              </i>
            </Link>
          </div>
        </div>
      </Container>
    </section>
  );
}
