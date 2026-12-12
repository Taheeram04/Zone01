// components/community.jsx
import { useReducedMotion } from 'framer-motion';
import communityHeroVideoWebm from "../assets/Bocal's.webm";
import communityHeroVideoMp4 from "../assets/Bocal's.mp4";
import communityHeroPoster from '../assets/community-hero-poster.webp';

/**
 * Community — "Our Partners" hero.
 * Full-bleed testimonial montage with the same video treatment and gradient
 * as the Impact hero.
 */
const Community = () => {
  const reducedMotion = useReducedMotion();

  return (
    <section
      data-nav-theme="dark"
      className="relative flex min-h-screen w-full items-center justify-center overflow-hidden"
      style={{ minHeight: '100svh' }}
    >
      {/* Background layer — same video settings as the Impact hero */}
      {reducedMotion ? (
        <img
          src={communityHeroPoster}
          alt=""
          aria-hidden="true"
          className="absolute inset-0 z-0 h-full w-full object-cover pointer-events-none"
        />
      ) : (
        <video
          className="absolute inset-0 z-0 h-full w-full object-cover pointer-events-none"
          autoPlay
          muted
          loop
          playsInline
          preload="metadata"
          poster={communityHeroPoster}
          disablePictureInPicture
          disableRemotePlayback
          controlsList="nodownload noplaybackrate noremoteplayback"
          aria-hidden="true"
        >
          {/* WebM (VP9) is smaller; MP4/H.264 keeps the hero working on
              browsers that do not support VP9, including older iOS Safari. */}
          <source src={communityHeroVideoWebm} type="video/webm" />
          <source src={communityHeroVideoMp4} type="video/mp4" />
        </video>
      )}

      {/* Overlay: same gradient as the Impact hero */}
      <div
        aria-hidden="true"
        className="absolute inset-0 z-0 pointer-events-none"
        style={{
          background:
            'linear-gradient(90deg, rgba(0, 32, 84, 0.42) 0%, rgba(0, 54, 132, 0.26) 45%, rgba(0, 63, 160, 0.08) 100%), linear-gradient(180deg, rgba(4, 26, 54, 0.1) 0%, rgba(0, 99, 249, 0.02) 55%, rgba(4, 26, 54, 0.3) 100%)',
        }}
      />
    </section>
  );
};

export default Community;
