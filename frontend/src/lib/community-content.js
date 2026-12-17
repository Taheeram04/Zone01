import { plainText } from './plain-text.js';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';
const SITE_TIME_ZONE = 'Africa/Nairobi';
const MAX_GALLERY_PHOTOS = 10;

const dateFormatter = new Intl.DateTimeFormat('en-GB', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  timeZone: SITE_TIME_ZONE,
});

const longDateFormatter = new Intl.DateTimeFormat('en-US', {
  month: 'long',
  day: 'numeric',
  year: 'numeric',
  timeZone: SITE_TIME_ZONE,
});

const timeFormatter = new Intl.DateTimeFormat('en-GB', {
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
  timeZone: SITE_TIME_ZONE,
});

const dayFormatter = new Intl.DateTimeFormat('en-GB', {
  day: '2-digit',
  timeZone: SITE_TIME_ZONE,
});

const monthFormatter = new Intl.DateTimeFormat('en-GB', {
  month: 'short',
  timeZone: SITE_TIME_ZONE,
});

const yearFormatter = new Intl.DateTimeFormat('en-GB', {
  year: 'numeric',
  timeZone: SITE_TIME_ZONE,
});

const toDate = (value) => {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
};

const formatDate = (value, fallback = '[DD Mon YYYY]') => {
  const date = toDate(value);
  return date ? dateFormatter.format(date) : fallback;
};

const formatLongDate = (value, fallback = '') => {
  const date = toDate(value);
  return date ? longDateFormatter.format(date) : fallback;
};

const formatEventTime = (date) =>
  date ? `${timeFormatter.format(date)} EAT` : null;

const toneFor = (index) => (index % 3 === 0 ? 'c' : index % 2 === 0 ? 'b' : 'a');
const fallbackAt = (fallback, index) =>
  fallback.length ? fallback[index % fallback.length] : null;

/**
 * Normalise a CMS gallery (or a single fallback cover) into a bounded photo
 * list. The backend cap is ten photos; the frontend applies the same cap so a
 * malformed payload cannot overflow the stack.
 */
export function normaliseGallery(gallery, fallbackImage = null) {
  const photos = (Array.isArray(gallery) ? gallery : [])
    .map((photo, index) => {
      if (typeof photo === 'string') return { id: `photo-${index}`, image: photo };
      return {
        id: photo.id ?? `photo-${index}`,
        image: photo.image || null,
        caption: photo.caption || '',
      };
    })
    .filter((photo) => photo.image);

  if (photos.length === 0 && fallbackImage) {
    photos.push({ id: 'cover', image: fallbackImage, caption: '' });
  }

  return photos.slice(0, MAX_GALLERY_PHOTOS);
}

export async function fetchCommunityGroups(signal) {
  const res = await fetch(`${API_BASE}/api/community/`, {
    signal,
    cache: 'no-store',
  });

  if (!res.ok) throw new Error(`Community API responded with ${res.status}`);

  const payload = await res.json();
  const groups = payload?.results ?? payload ?? {};

  return {
    news: Array.isArray(groups.news) ? groups.news : [],
    events: Array.isArray(groups.event) ? groups.event : [],
    blogs: Array.isArray(groups.blog) ? groups.blog : [],
    podcasts: Array.isArray(groups.podcast) ? groups.podcast : [],
  };
}

export async function fetchNewsUpdates(signal) {
  const res = await fetch(`${API_BASE}/api/news/`, {
    signal,
    cache: 'no-store',
  });

  if (!res.ok) throw new Error(`News API responded with ${res.status}`);

  const payload = await res.json();
  if (Array.isArray(payload?.results)) return payload.results;
  return Array.isArray(payload) ? payload : [];
}

export function mapNewsPosts(posts, fallback = []) {
  return posts.map((post, index) => {
    const base = fallbackAt(fallback, index) || {};
    const gallery = normaliseGallery(post.gallery, post.image || null);

    return {
      id: post.id ?? base.id ?? `fetched-news-${index}`,
      slug: post.slug || base.slug || `news-${index}`,
      title: post.title || base.title || 'News headline placeholder',
      excerpt:
        plainText(post.summary || post.information || post.body || '') ||
        base.excerpt ||
        '',
      category: post.category || base.category || 'News',
      authorName: post.author_name || base.authorName || '',
      date: formatDate(post.published_at, base.date),
      dateLong: formatLongDate(post.published_at, base.dateLong),
      image: post.image || gallery[0]?.image || null,
      gallery,
      pinned: Boolean(post.is_featured),
      tone: base.tone || toneFor(index),
    };
  });
}

export function mapEventPosts(posts, fallback = []) {
  return posts.map((post, index) => {
    const base = fallbackAt(fallback, index) || {};
    const date = toDate(post.event_date);
    const startDate = post.event_date || base.startDate || '';

    return {
      id: post.id ?? base.id ?? `fetched-event-${index}`,
      title: post.title || base.title || 'Event title placeholder',
      type: post.category || base.type || 'Event',
      dateNumeral: date ? dayFormatter.format(date) : base.dateNumeral || 'DD',
      month: date ? monthFormatter.format(date) : base.month || 'Mon',
      year: date ? yearFormatter.format(date) : base.year || 'YYYY',
      startDate,
      time: post.time || formatEventTime(date) || base.time,
      venue: post.location || post.venue || base.venue || 'Zone01 Kisumu Campus',
      image: post.image || base.image || null,
      gallery: normaliseGallery(post.gallery, post.image || null),
      registerUrl: post.external_url || '/community/events',
      isPast: date ? date.getTime() < Date.now() : Boolean(base.isPast),
      next: false,
      tone: base.tone || toneFor(index),
    };
  });
}

export function mapBlogPosts(posts, fallback = []) {
  return posts.map((post, index) => {
    const base = fallbackAt(fallback, index) || {};
    return {
      id: post.id ?? base.id ?? `fetched-blog-${index}`,
      slug: post.slug || base.slug || `blog-${index}`,
      title: post.title || base.title || 'Blog title placeholder',
      excerpt:
        plainText(post.summary || post.body || '') || base.excerpt || '',
      category: post.category || base.category || 'Community',
      author: {
        name: post.author_name || base.author?.name || '[Author name]',
        avatar: post.author_avatar || base.author?.avatar || null,
      },
      readMinutes: post.read_minutes ?? base.readMinutes ?? '[0]',
      date: formatDate(post.published_at, base.date),
      dateLong: formatLongDate(post.published_at, base.dateLong),
      body: post.body || '',
      cover: post.image || base.cover || null,
      gallery: normaliseGallery(post.gallery, post.image || null),
      aspect: 'arch-3:4',
      tone: base.tone || toneFor(index),
      featured: Boolean(post.is_featured),
    };
  });
}

export function mapPodcastPosts(posts, fallback = []) {
  return posts.map((post, index) => {
    const base = fallbackAt(fallback, index) || {};
    const title = post.title || base.titleLead || 'Podcast episode';
    const words = title.trim().split(/\s+/);
    const titleAccent = words.length > 1 ? words.pop() : '';
    const externalUrl = post.external_url || post.video_url || base.ctaUrl || '#';

    return {
      id: post.id ?? base.id ?? `fetched-podcast-${index}`,
      badge: post.is_featured ? 'Latest episode' : base.badge || 'Episode',
      label: post.category || base.label || 'In The Zone Podcast',
      titleLead: words.join(' ') || title,
      titleAccent,
      subtitle:
        post.author_name || post.summary || base.subtitle || '',
      description: plainText(post.body || '') || base.description || '',
      image: post.image || base.image || null,
      imageAlt: title,
      ctaText: post.external_url || post.video_url ? 'Listen now' : base.ctaText,
      ctaUrl: externalUrl,
    };
  });
}
