# fix(community): add an MP4 fallback for the hero video

## Summary

The community page hero already uses the testimonial WebM/VP9 video. This PR
adds the original H.264 MP4 as a fallback so the video also plays on browsers
that do not support VP9, including older iOS Safari versions.

## What changed

- Added `frontend/src/assets/Bocal's.mp4` (H.264/AAC, the universal fallback).
- `frontend/src/components/community.jsx` now declares both `<source>` entries:
  1. WebM/VP9 — smaller and used by browsers that support it.
  2. MP4/H.264 — fallback for Safari/iOS and any browser without VP9.
- Kept the existing poster, reduced-motion image fallback and `playsInline`
  settings, so the hero stays accessible and does not download the video for
  visitors who prefer reduced motion.

## Why

The community hero is a large background video. WebM/VP9 is efficient, but
Safari support varies by version and device. An MP4/H.264 source makes the
same clip play reliably without changing the visual design or the reduced-motion
behaviour.

## Testing

```bash
cd frontend
npx eslint src/components/community.jsx
npm run build
```

The build completes and prerenders all eight public routes. Browser check:
confirm the community hero video plays on desktop Chrome and Safari/iOS, and
that **Reduce Motion** still shows the poster image instead.
