import { useEffect, useState } from 'react';
import { Container } from '../layout.jsx';
import CommunitySectionHeader from './CommunitySectionHeader.jsx';
import podcastCover from '../../assets/Podcast.webp';
import podcastPlaceholder from '../../assets/placeholders/podcast-placeholder.svg';
import {
  fetchCommunityGroups,
  mapPodcastPosts,
} from '../../lib/community-content.js';
import '../../styles/community.css';

const PODCAST_PLAYLIST_URL =
  'https://youtube.com/playlist?list=PLrqp13m-1b2HjFPL9IaASYv2MhbPgbC25&si=4keocD_7bRFOcisP';

const PODCAST_CARDS = [
  {
    id: 'podcast-ep-02',
    badge: 'Latest episode',
    label: 'In The Zone Podcast',
    titleLead: 'Accelerating',
    titleAccent: 'Action',
    subtitle: 'Episode 2 · Hosted by Cynthia Oyango',
    description:
      'Real conversations with the builders, mentors and partners behind Zone01 Kisumu — from first commit to first job and everything in between.',
    image: podcastCover,
    imageAlt: 'In The Zone Podcast, Episode 2 — Accelerating Action',
    ctaText: 'Watch the playlist',
    ctaUrl: PODCAST_PLAYLIST_URL,
  },
  {
    id: 'podcast-ep-placeholder',
    badge: 'Coming soon',
    label: 'In The Zone Podcast',
    titleLead: 'Episode Title',
    titleAccent: 'Placeholder',
    subtitle: 'Episode 1 · Hosted by [Host Name]',
    description:
      'Placeholder description detailing upcoming conversations with learners, ecosystem partners, and industry leaders across Western Kenya.',
    image: podcastPlaceholder,
    imageAlt: 'In The Zone Podcast — Episode Placeholder',
    ctaText: 'Watch on YouTube',
    ctaUrl: PODCAST_PLAYLIST_URL,
  },
];

/**
 * Community Podcast Section
 *
 * Renders the podcast cards side by side in a responsive grid:
 * - Card 1: Featured episode (Episode 2 — Accelerating Action)
 * - Card 2: Placeholder card with placeholder text and artwork
 * Both cards feature the dark navy background (#06182E), blurred ambient backdrop,
 * artwork container with badge, episode metadata, and pill CTA buttons.
 */
export default function CommunityPodcastBanner() {
  const [cards, setCards] = useState(PODCAST_CARDS);

  useEffect(() => {
    const controller = new AbortController();

    const loadPodcasts = async () => {
      try {
        const groups = await fetchCommunityGroups(controller.signal);
        if (controller.signal.aborted || groups.podcasts.length === 0) return;

        const mapped = mapPodcastPosts(groups.podcasts, PODCAST_CARDS);
        if (mapped.length > 0) setCards(mapped);
      } catch {
        // Keep the built-in episodes if the CMS is unavailable.
      }
    };

    loadPodcasts();
    return () => controller.abort();
  }, []);

  return (
    <section
      id="community-podcasts"
      aria-labelledby="community-podcasts-header"
      className="w-full bg-[var(--community-soft)] py-16 sm:py-20 md:py-24"
    >
      <Container>
        <div className="w-full">
          <CommunitySectionHeader
            titleLead="Voices from"
            titleAccent="the Zone"
          />

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 lg:gap-8">
            {cards.map((card) => (
              <div
                key={card.id}
                className="group relative flex min-h-[500px] flex-col overflow-hidden rounded-[28px] border border-white/10 bg-[#06182E] shadow-[0_25px_60px_-24px_rgba(9,44,62,0.6)] transition-transform duration-300 hover:-translate-y-1 sm:min-h-[520px] sm:rounded-[32px]"
              >
                {/* Subtle blurred ambient backdrop using the podcast cover */}
                <div
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 -z-0 opacity-20 blur-3xl scale-125"
                  style={{
                    backgroundImage: `url(${card.image})`,
                    backgroundPosition: 'center',
                    backgroundSize: 'cover',
                  }}
                />

                {/* Top: Podcast artwork with badge */}
                <div className="relative z-10 flex min-h-[220px] items-center justify-center bg-[#041224]/80 p-6 sm:min-h-[240px] sm:p-8">
                  <img
                    src={card.image}
                    alt={card.imageAlt}
                    className="mx-auto block h-[180px] w-auto max-w-[200px] rounded-xl object-contain shadow-[0_16px_36px_-16px_rgba(0,0,0,0.85)] transition-transform duration-700 ease-out group-hover:scale-[1.04] sm:h-[200px] sm:max-w-[220px] sm:rounded-2xl"
                  />
                  <span className="absolute left-5 top-5 rounded-full bg-[var(--community-blue)] px-2.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.16em] text-white sm:text-[10px]">
                    {card.badge}
                  </span>
                </div>

                {/* Bottom: Episode copy & CTA pill */}
                <div className="relative z-10 flex flex-1 flex-col justify-between gap-5 p-6 sm:p-8">
                  <div className="flex flex-col gap-3">
                    <span className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-[#9DBFFF] sm:text-[11px]">
                      {card.label}
                    </span>

                    <div>
                      <h3 className="font-sans text-[clamp(20px,2vw,26px)] font-extrabold uppercase leading-[1.15] tracking-tight text-white">
                        {card.titleLead}{' '}
                        <span className="text-[#9DBFFF]">{card.titleAccent}</span>
                      </h3>
                      <p className="mt-1 font-mono text-xs font-semibold uppercase tracking-[0.12em] text-white/55">
                        {card.subtitle}
                      </p>
                    </div>

                    <p className="font-mono text-xs leading-relaxed text-[#C9D6F5] sm:text-sm">
                      {card.description}
                    </p>
                  </div>

                  <div className="pt-2">
                    <a
                      href={card.ctaUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="community-pill community-pill-light self-start"
                    >
                      <span>{card.ctaText}</span>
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
                    </a>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </Container>
    </section>
  );
}
