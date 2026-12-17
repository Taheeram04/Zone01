import { useEffect, useRef } from 'react';
import { useSeasonalSnapshot } from '../lib/seasonal.js';
import '../styles/seasonal-theme.css';

const PARTICLES = Array.from({ length: 55 }, (_, index) => ({
  left: `${(index * 37 + 11) % 100}%`,
  size: `${(2 + (index % 7) * 0.55).toFixed(2)}px`,
  duration: `${9 + (index % 9) * 1.35}s`,
  delay: `-${((index * 1.37) % 14).toFixed(2)}s`,
  drift: `${((index % 7) - 3) * 18}px`,
  opacity: 0.5 + (index % 4) * 0.15,
  colour: ['#ffffff', '#FFD166', '#3D8BFD', '#2BE4B5', '#FF8FA3'][index % 5],
}));

const NEW_YEAR_BALLOONS = Array.from({ length: 9 }, (_, index) => ({
  left: `${(index * 11 + 6) % 94}%`,
  colour: ['#FACC15', '#3D8BFD', '#F472B6', '#2BE4B5', '#FB7185', '#A78BFA'][index % 6],
  duration: `${16 + (index % 5) * 2.4}s`,
  delay: `-${((index * 2.3) % 16).toFixed(2)}s`,
  size: 30 + (index % 4) * 6,
  drift: `${((index % 5) - 2) * 34}px`,
}));

const NEW_YEAR_CRACKERS = [
  { left: '7%', top: '22%', size: 78, colour: '#FDE68A', delay: '-0.2s' },
  { left: '84%', top: '34%', size: 66, colour: '#60A5FA', delay: '-1.1s' },
  { left: '72%', top: '68%', size: 58, colour: '#F472B6', delay: '-1.8s' },
  { left: '18%', top: '70%', size: 62, colour: '#2BE4B5', delay: '-0.7s' },
  { left: '45%', top: '14%', size: 50, colour: '#FEF08A', delay: '-1.5s' },
  { left: '92%', top: '62%', size: 46, colour: '#FCA5A5', delay: '-0.4s' },
];

const NEW_YEAR_SHOUTS = [
  { text: 'Happy New Year!', left: '10%', top: '34%', delay: '-0.4s' },
  { text: 'Cheers!', left: '74%', top: '26%', delay: '-2.2s' },
  { text: 'Woohoo!', left: '64%', top: '56%', delay: '-3.8s' },
  { text: 'Let’s celebrate!', left: '13%', top: '58%', delay: '-5s' },
];

const loadLottie = () => import('lottie-web/build/player/lottie_light.min.js');
const loadChristmasScene = () => import('../assets/seasonal/christmas-scene.json');
const loadChristmasBadge = () => import('../assets/seasonal/christmas-badge.json');
const loadChristmasSanta = () => import('../assets/seasonal/christmas-santa.json');

function LottieArt({ loader, speed }) {
  const containerRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    let animation = null;
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

    Promise.all([loadLottie(), loader()])
      .then(([lottieModule, dataModule]) => {
        if (cancelled || !containerRef.current) return;
        const lottie = lottieModule.default ?? lottieModule;
        const animationData = dataModule.default ?? dataModule;

        animation = lottie.loadAnimation({
          container: containerRef.current,
          renderer: 'svg',
          loop: true,
          autoplay: !reduced,
          animationData,
        });

        if (speed) animation.setSpeed(speed);
        if (reduced) animation.goToAndStop(0, true);
      })
      .catch(() => {
        // Decorative art: fail quietly if the animation chunk cannot load.
      });

    return () => {
      cancelled = true;
      animation?.destroy();
    };
  }, [loader, speed]);

  return <div ref={containerRef} className="seasonal-lottie" aria-hidden="true" />;
}

function NewYearBadge({ year }) {
  return (
    <svg viewBox="0 0 200 200" role="presentation">
      <defs>
        <radialGradient id="ny-badge-bg" cx="50%" cy="30%" r="70%">
          <stop offset="0%" stopColor="#2563EB" />
          <stop offset="55%" stopColor="#0A2E7A" />
          <stop offset="100%" stopColor="#061B33" />
        </radialGradient>
        <linearGradient id="ny-gold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FEF9C3" />
          <stop offset="45%" stopColor="#FACC15" />
          <stop offset="100%" stopColor="#D97706" />
        </linearGradient>
      </defs>
      <g className="ny-badge-glow">
        <circle cx="100" cy="100" r="94" fill="none" stroke="#FDE68A" strokeWidth="2" opacity="0.45" />
        <circle cx="100" cy="100" r="88" fill="url(#ny-badge-bg)" stroke="url(#ny-gold)" strokeWidth="6" />
      </g>
      <circle cx="100" cy="100" r="76" fill="none" stroke="rgba(255,255,255,0.4)" strokeWidth="1.5" strokeDasharray="3 8" />
      <g className="ny-badge-sparkles" fill="#FEF08A">
        <path d="M38 40 l2 4.8 4.8 2 -4.8 2 -2 4.8 -2 -4.8 -4.8 -2 4.8 -2Z" />
        <path d="M162 44 l1.7 4 4 1.7 -4 1.7 -1.7 4 -1.7 -4 -4 -1.7 4 -1.7Z" />
        <circle cx="44" cy="152" r="2.5" />
        <circle cx="158" cy="150" r="2.2" />
      </g>
      <text
        x="100"
        y="78"
        textAnchor="middle"
        fill="#FEF08A"
        fontFamily="Montserrat, sans-serif"
        fontSize="17"
        fontWeight="900"
        letterSpacing="2.2"
      >
        CHEERS TO
      </text>
      <text
        x="100"
        y="101"
        textAnchor="middle"
        fill="#FFFFFF"
        fontFamily="Montserrat, sans-serif"
        fontSize="17"
        fontWeight="900"
        letterSpacing="1"
      >
        NEW YEAR
      </text>
      <text
        x="100"
        y="139"
        textAnchor="middle"
        fill="url(#ny-gold)"
        fontFamily="Montserrat, sans-serif"
        fontSize="32"
        fontWeight="900"
        letterSpacing="2"
      >
        {year}
      </text>
      <g fill="#FFFFFF" opacity="0.85">
        <circle cx="72" cy="150" r="1.5" />
        <circle cx="128" cy="150" r="1.5" />
        <circle cx="100" cy="158" r="1.3" />
      </g>
    </svg>
  );
}

function NewYearScene({ year }) {
  return (
    <svg viewBox="0 0 240 240" role="presentation">
      <defs>
        <radialGradient id="ny-scene-bg" cx="50%" cy="45%" r="58%">
          <stop offset="0%" stopColor="rgba(96,165,250,0.34)" />
          <stop offset="100%" stopColor="rgba(96,165,250,0)" />
        </radialGradient>
        <linearGradient id="ny-scene-gold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FEF9C3" />
          <stop offset="45%" stopColor="#FACC15" />
          <stop offset="100%" stopColor="#F59E0B" />
        </linearGradient>
      </defs>
      <circle cx="120" cy="120" r="112" fill="url(#ny-scene-bg)" />

      {/* Animated firecracker bursts */}
      <g className="ny-firework ny-firework--1" stroke="#FDE68A" strokeWidth="2.5" strokeLinecap="round">
        <path d="M46 56 L46 24 M46 56 L22 36 M46 56 L70 36 M46 56 L26 68 M46 56 L66 68 M46 56 L38 18 M46 56 L54 18" />
        <circle cx="46" cy="56" r="3" fill="#FEF08A" stroke="none" />
      </g>
      <g className="ny-firework ny-firework--2" stroke="#60A5FA" strokeWidth="2.5" strokeLinecap="round">
        <path d="M194 68 L194 40 M194 68 L172 50 M194 68 L216 50 M194 68 L176 80 M194 68 L212 80 M194 68 L184 34 M194 68 L204 34" />
        <circle cx="194" cy="68" r="3" fill="#BFDBFE" stroke="none" />
      </g>
      <g className="ny-firework ny-firework--3" stroke="#F472B6" strokeWidth="2.2" strokeLinecap="round">
        <path d="M196 178 L196 156 M196 178 L178 166 M196 178 L214 166 M196 178 L182 188 M196 178 L210 188" />
        <circle cx="196" cy="178" r="2.6" fill="#FBCFE8" stroke="none" />
      </g>
      <g className="ny-firework ny-firework--4" stroke="#2BE4B5" strokeWidth="2.2" strokeLinecap="round">
        <path d="M44 182 L44 160 M44 182 L28 170 M44 182 L60 170 M44 182 L30 192 M44 182 L58 192" />
        <circle cx="44" cy="182" r="2.4" fill="#A7F3D0" stroke="none" />
      </g>

      {/* Twinkling stars */}
      <g fill="#FEF08A" className="ny-twinkle">
        <path d="M112 16 l1.5 3.7 3.7 1.5 -3.7 1.5 -1.5 3.7 -1.5 -3.7 -3.7 -1.5 3.7 -1.5Z" />
        <path d="M222 126 l1.3 3.2 3.2 1.3 -3.2 1.3 -1.3 3.2 -1.3 -3.2 -3.2 -1.3 3.2 -1.3Z" />
        <circle cx="82" cy="26" r="1.8" />
        <circle cx="212" cy="44" r="2" />
        <circle cx="20" cy="98" r="1.6" />
      </g>

      {/* Happy New Year headline in place of the clock */}
      <g className="ny-title" textAnchor="middle" fontFamily="Montserrat, sans-serif" fontWeight="900">
        <text
          x="120"
          y="108"
          fontSize="35"
          fill="url(#ny-scene-gold)"
          stroke="#061B33"
          strokeWidth="7"
          paintOrder="stroke"
          letterSpacing="1"
        >
          HAPPY
        </text>
        <text
          x="120"
          y="146"
          fontSize="31"
          fill="#FFFFFF"
          stroke="#061B33"
          strokeWidth="7"
          paintOrder="stroke"
          letterSpacing="0.5"
        >
          NEW YEAR
        </text>
        <text
          x="120"
          y="184"
          fontSize="27"
          fill="url(#ny-scene-gold)"
          stroke="#061B33"
          strokeWidth="5"
          paintOrder="stroke"
          letterSpacing="4"
        >
          {year}
        </text>
      </g>
      <g fill="#FEF08A" className="ny-title-sparks">
        <path d="M80 82 l1.8 4.4 4.4 1.8 -4.4 1.8 -1.8 4.4 -1.8 -4.4 -4.4 -1.8 4.4 -1.8Z" />
        <path d="M160 74 l1.5 3.7 3.7 1.5 -3.7 1.5 -1.5 3.7 -1.5 -3.7 -3.7 -1.5 3.7 -1.5Z" />
        <circle cx="74" cy="142" r="2" />
        <circle cx="166" cy="136" r="1.8" />
      </g>
    </svg>
  );
}

function NewYearRunner() {
  return (
    <svg viewBox="0 0 200 110" role="presentation">
      <defs>
        <linearGradient id="ny-star" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FEF9C3" />
          <stop offset="100%" stopColor="#F59E0B" />
        </linearGradient>
      </defs>
      <path d="M14 66 C64 34 106 26 148 18" fill="none" stroke="rgba(254,240,138,0.52)" strokeWidth="10" strokeLinecap="round" />
      <path d="M14 66 C64 34 106 26 148 18" fill="none" stroke="rgba(255,255,255,0.75)" strokeWidth="3" strokeLinecap="round" strokeDasharray="4 8" />
      <polygon
        points="156,6 164,22 182,24 169,37 172,55 156,46 140,55 143,37 130,24 148,22"
        fill="url(#ny-star)"
      />
      <g className="ny-runner-stars" fill="#FDE68A">
        <path d="M74 36 l1.6 3.9 3.9 1.6 -3.9 1.6 -1.6 3.9 -1.6 -3.9 -3.9 -1.6 3.9 -1.6Z" />
        <path d="M112 16 l1.3 3.2 3.2 1.3 -3.2 1.3 -1.3 3.2 -1.3 -3.2 -3.2 -1.3 3.2 -1.3Z" />
        <circle cx="48" cy="74" r="2.4" />
        <circle cx="190" cy="68" r="2" />
        <circle cx="184" cy="88" r="1.6" />
      </g>
    </svg>
  );
}

export default function SeasonalTheme() {
  const snapshot = useSeasonalSnapshot();

  if (!snapshot) return null;

  const [theme, year] = snapshot.split('|');
  const isChristmas = theme === 'christmas';
  const greeting = isChristmas ? 'Merry Christmas' : 'Happy New Year';

  return (
    <>
      <div className={`seasonal-theme seasonal-theme--${theme}`} aria-hidden="true">
        <div className="seasonal-particles">
          {PARTICLES.map((particle, index) => {
            const densityClass =
              index >= 35
                ? ' seasonal-particle--md-hide'
                : index >= 18
                  ? ' seasonal-particle--sm-hide'
                  : '';

            return (
              <span
                key={index}
                className={`${isChristmas ? 'seasonal-snow' : 'seasonal-confetti'}${densityClass}`}
                style={{
                  left: particle.left,
                  width: isChristmas ? particle.size : `${4 + (index % 4) * 1.6}px`,
                  height: isChristmas
                    ? particle.size
                    : index % 4 === 0
                      ? `${4 + (index % 4) * 1.6}px`
                      : `${10 + (index % 3) * 4}px`,
                  borderRadius: isChristmas ? '50%' : index % 4 === 0 ? '50%' : index % 3 === 0 ? '999px' : '2px',
                  animationDuration: particle.duration,
                  animationDelay: particle.delay,
                  backgroundColor: isChristmas ? '#ffffff' : particle.colour,
                  '--drift': particle.drift,
                  '--particle-opacity': particle.opacity,
                }}
              />
            );
          })}
        </div>

        {!isChristmas && (
          <div className="new-year-balloons">
            {NEW_YEAR_BALLOONS.map((balloon, index) => (
              <span
                key={index}
                className="new-year-balloon"
                style={{
                  left: balloon.left,
                  width: `${balloon.size}px`,
                  height: `${Math.round(balloon.size * 1.24)}px`,
                  animationDuration: balloon.duration,
                  animationDelay: balloon.delay,
                  '--balloon-colour': balloon.colour,
                  '--balloon-drift': balloon.drift,
                }}
              />
            ))}
          </div>
        )}

        {!isChristmas && (
          <>
            <div className="new-year-crackers" aria-hidden="true">
              {NEW_YEAR_CRACKERS.map((cracker, index) => (
                <svg
                  key={index}
                  viewBox="0 0 100 100"
                  className="ny-cracker"
                  style={{
                    left: cracker.left,
                    top: cracker.top,
                    width: `${cracker.size}px`,
                    height: `${cracker.size}px`,
                    color: cracker.colour,
                    animationDelay: cracker.delay,
                  }}
                >
                  <g stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" fill="none">
                    <path d="M50 50 L50 8 M50 50 L80 20 M50 50 L92 50 M50 50 L80 80 M50 50 L50 92 M50 50 L20 80 M50 50 L8 50 M50 50 L20 20 M50 50 L35 4 M50 50 L65 4 M50 50 L96 35 M50 50 L96 65 M50 50 L65 96 M50 50 L35 96 M50 50 L4 65 M50 50 L4 35" />
                  </g>
                  <circle cx="50" cy="50" r="6" fill="currentColor" />
                  <g fill="currentColor">
                    <circle cx="50" cy="4" r="2.5" />
                    <circle cx="96" cy="50" r="2.2" />
                    <circle cx="50" cy="96" r="2.5" />
                    <circle cx="4" cy="50" r="2.2" />
                  </g>
                </svg>
              ))}
            </div>

            <div className="new-year-shouts" aria-hidden="true">
              {NEW_YEAR_SHOUTS.map((shout) => (
                <span
                  key={shout.text}
                  className="ny-shout"
                  style={{
                    left: shout.left,
                    top: shout.top,
                    animationDelay: shout.delay,
                  }}
                >
                  {shout.text}
                </span>
              ))}
            </div>
          </>
        )}

        <div className="seasonal-frost" />

        <div className="seasonal-deco seasonal-deco--top seasonal-deco--right">
          {isChristmas ? (
            <LottieArt loader={loadChristmasScene} />
          ) : (
            <NewYearScene year={year} />
          )}
        </div>
        <div className="seasonal-deco seasonal-deco--top seasonal-deco--left">
          {isChristmas ? (
            <LottieArt loader={loadChristmasBadge} />
          ) : (
            <NewYearBadge year={year} />
          )}
        </div>

        <div className="seasonal-runner">
          <div className="seasonal-runner__inner">
            {isChristmas ? (
              <LottieArt loader={loadChristmasSanta} />
            ) : (
              <NewYearRunner />
            )}
          </div>
        </div>
      </div>

      <span className="sr-only" role="status" aria-live="polite">
        {greeting}
      </span>
    </>
  );
}
