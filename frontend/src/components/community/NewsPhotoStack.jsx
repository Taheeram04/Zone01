import { useMemo, useState } from 'react';
import CommunityImagePlaceholder from './CommunityImagePlaceholder.jsx';

/**
 * A small stacked photo deck used for news galleries.
 *
 * The first photo sits on top; up to two more peek out behind it. The arrows
 * cycle through the gallery and the counter shows the current position. When a
 * story has no gallery the normal image placeholder is shown instead.
 */
export default function NewsPhotoStack({
  photos = [],
  fallbackImage = null,
  alt = '',
  tone = 'c',
  label = 'News photo',
  className = '',
}) {
  const deck = useMemo(() => {
    const cleaned = (Array.isArray(photos) ? photos : [])
      .map((photo, index) => {
        if (typeof photo === 'string') return { id: `photo-${index}`, image: photo };
        return {
          id: photo.id ?? `photo-${index}`,
          image: photo.image || null,
          caption: photo.caption || '',
        };
      })
      .filter((photo) => photo.image);

    if (cleaned.length === 0 && fallbackImage) {
      cleaned.push({ id: 'cover', image: fallbackImage, caption: '' });
    }

    return cleaned.slice(0, 10);
  }, [photos, fallbackImage]);

  const [active, setActive] = useState(0);

  if (deck.length === 0) {
    return (
      <CommunityImagePlaceholder
        alt={alt}
        tone={tone}
        label={label}
        className={className}
      />
    );
  }

  const current = active % deck.length;
  const layerCount = Math.min(deck.length, 3);
  const layers = Array.from({ length: layerCount }, (_, layer) => ({
    ...deck[(current + layer) % deck.length],
    layer,
  }));

  const step = (direction) =>
    setActive((index) => (index + direction + deck.length) % deck.length);

  return (
    <div className={`relative h-full w-full overflow-hidden ${className}`}>
      {layers.map((photo) => (
        <div
          key={`${photo.id}-${photo.layer}`}
          className="absolute inset-0 overflow-hidden rounded-[inherit] border border-white/30 shadow-[0_10px_30px_-12px_rgba(4,26,54,0.45)] transition-transform duration-500 ease-out"
          style={{
            zIndex: layerCount - photo.layer,
            transform:
              photo.layer === 0
                ? 'none'
                : `translate(${photo.layer * 10}px, ${photo.layer * 10}px) rotate(${photo.layer * -2}deg)`,
          }}
        >
          <img
            src={photo.image}
            alt={photo.layer === 0 ? photo.caption || alt : ''}
            loading="lazy"
            className="h-full w-full object-cover"
          />
        </div>
      ))}

      {deck.length > 1 && (
        <div className="absolute inset-x-0 bottom-0 z-10 flex items-center justify-between gap-2 bg-gradient-to-t from-[#041224]/85 via-[#041224]/45 to-transparent px-3 pb-3 pt-10 sm:px-4 sm:pb-4">
          <button
            type="button"
            onClick={() => step(-1)}
            aria-label="Previous photo"
            className="grid h-9 w-9 place-items-center rounded-full bg-white/90 text-[#041224] shadow-sm transition hover:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            <svg
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M19 12H5M11 6l-6 6 6 6" />
            </svg>
          </button>

          <span
            aria-live="polite"
            className="rounded-full bg-black/35 px-3 py-1 font-mono text-[10px] font-bold tracking-[0.14em] text-white backdrop-blur-sm"
          >
            {current + 1} / {deck.length}
          </span>

          <button
            type="button"
            onClick={() => step(1)}
            aria-label="Next photo"
            className="grid h-9 w-9 place-items-center rounded-full bg-white/90 text-[#041224] shadow-sm transition hover:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            <svg
              width="17"
              height="17"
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
          </button>
        </div>
      )}
    </div>
  );
}
