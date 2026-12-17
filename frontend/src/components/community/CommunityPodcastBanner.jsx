import { Container } from '../layout.jsx';
import CommunitySectionHeader from './CommunitySectionHeader.jsx';
import podcastCover from '../../assets/Podcast.webp';
import podcastPlaceholder from '../../assets/placeholders/podcast-placeholder.svg';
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
    imageAlt: 'In The Zone Podcast — Episode 1 Placeholder',
    ctaText: 'Watch on YouTube',
    ctaUrl: PODCAST_PLAYLIST_URL,
  },
  {
    id: 'podcast-ep-03-placeholder',
    badge: 'Coming soon',
    label: 'In The Zone Podcast',
    titleLead: 'Building From',
    titleAccent: 'Kisumu',
    subtitle: 'Episode 3 · Hosted by [Host Name]',
    description:
      'Placeholder description exploring apprentice journeys, software craftsmanship, and tech innovation emerging from the Zone01 Kisumu campus.',
    image: podcastPlaceholder,
    imageAlt: 'In The Zone Podcast — Episode 3 Placeholder',
    ctaText: 'Watch on YouTube',
    ctaUrl: PODCAST_PLAYLIST_URL,
  },
];

/**
 * Community Podcast Section
 *
 * Renders three podcast cards side by side in a responsive 3-column grid:
 * - Card 1: Featured episode (Episode 2 — Accelerating Action)
 * - Cards 2 & 3: Upcoming episode placeholder cards with placeholder text and artwork
 * All cards follow the Zone01 brand design tokens (--brand-navy, --brand-navy-deep,
 * --brand-primary, --brand-tint, --brand-tint-strong) from brand-tokens.css.
 */
export default function CommunityPodcastBanner() {
  return (
    <section
      id="community-podcasts"
      aria-labelledby="community-podcasts-header"
      className="w-full bg-[var(--brand-tint)] py-16 sm:py-20 md:py-24"
    >
      <Container>
        <div className="w-full">
          <CommunitySectionHeader
            titleLead="Voices from"
            titleAccent="the Zone"
          />

          <div className="grid grid-cols-1 gap-6 md:grid-cols-3 lg:gap-8">
            {PODCAST_CARDS.map((card) => (
              <div
                key={card.id}
                className="group relative flex flex-col overflow-hidden rounded-[28px] border border-[var(--brand-blue-700)]/60 bg-[var(--brand-navy)] shadow-[0_24px_48px_-20px_rgba(10,46,122,0.45)] transition-all duration-300 hover:-translate-y-1 hover:border-[var(--brand-primary)] hover:shadow-[0_28px_56px_-18px_rgba(0,99,249,0.45)]"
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
                <div className="relative z-10 flex min-h-[140px] items-center justify-center bg-[var(--brand-navy-deep)]/65 p-5 sm:min-h-[155px] sm:p-6">
                  <img
                    src={card.image}
                    alt={card.imageAlt}
                    className="mx-auto block h-[120px] w-auto max-w-[140px] rounded-xl object-contain shadow-[0_16px_36px_-16px_rgba(6,27,51,0.85)] transition-transform duration-700 ease-out group-hover:scale-[1.04] sm:h-[130px] sm:max-w-[155px]"
                  />
                  <span className="absolute left-4 top-4 rounded-full bg-[var(--brand-primary)] px-2.5 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-[var(--brand-white)] sm:text-[10px]">
                    {card.badge}
                  </span>
                </div>

                {/* Bottom: Episode copy & CTA pill */}
                <div className="relative z-10 flex flex-1 flex-col gap-3.5 p-6 pt-5 sm:p-7 sm:pt-5">
                  <span className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-[var(--brand-tint-strong)] sm:text-[11px]">
                    {card.label}
                  </span>

                  <div>
                    <h3 className="font-sans text-base font-extrabold uppercase leading-snug tracking-tight text-[var(--brand-white)] sm:text-[18px]">
                      {card.titleLead}{' '}
                      <span className="text-[var(--brand-tint-strong)]">{card.titleAccent}</span>
                    </h3>
                    <p className="mt-1 font-mono text-[11px] font-semibold uppercase tracking-[0.12em] text-white/75">
                      {card.subtitle}
                    </p>
                  </div>

                  <p className="line-clamp-3 font-mono text-xs leading-relaxed text-[var(--brand-tint)] sm:text-[13px]">
                    {card.description}
                  </p>

                  <div className="mt-auto pt-1">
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
