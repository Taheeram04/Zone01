import { useEffect } from 'react';
import CommunityImagePlaceholder from './CommunityImagePlaceholder.jsx';

export default function BlogArticleDialog({ blog, onClose }) {
  useEffect(() => {
    if (!blog) return undefined;

    const onKeyDown = (event) => {
      if (event.key === 'Escape') onClose();
    };

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    document.addEventListener('keydown', onKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [blog, onClose]);

  if (!blog) return null;

  return (
    <div
      className="fixed inset-0 z-[80] flex items-start justify-center overflow-y-auto bg-black/60 p-4 backdrop-blur-sm sm:p-8"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="blog-article-title"
    >
      <div
        className="relative my-6 w-full max-w-4xl overflow-hidden rounded-[28px] bg-white shadow-2xl"
        onClick={(event) => event.stopPropagation()}
      >
        <button
          type="button"
          onClick={onClose}
          aria-label="Close article"
          className="absolute right-4 top-4 z-10 grid h-10 w-10 place-items-center rounded-full bg-black/60 text-2xl leading-none text-white transition-colors hover:bg-black/85 focus:outline-none focus-visible:ring-2 focus-visible:ring-white"
        >
          &times;
        </button>

        <div className="community-thumb relative aspect-[16/9] max-h-[360px] w-full overflow-hidden">
          <CommunityImagePlaceholder
            src={blog.cover}
            alt={blog.title}
            tone={blog.tone || 'c'}
            label="Article cover"
            className="community-zoom"
          />
        </div>

        <div className="p-6 sm:p-10">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-[var(--community-blue)]">
            <span>{blog.category}</span>
            {blog.readMinutes ? <span>/ {blog.readMinutes} min read</span> : null}
          </div>

          <h2
            id="blog-article-title"
            className="community-ttl mt-3 font-sans text-[clamp(24px,3.8vw,42px)] font-extrabold uppercase leading-[1.1] tracking-tight text-black"
          >
            {blog.title}
          </h2>

          <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 font-mono text-xs text-[var(--community-muted)]">
            <span>
              <strong className="font-semibold text-black">Date:</strong>{' '}
              {blog.dateLong || blog.date}
            </span>
            <span>
              <strong className="font-semibold text-black">Author:</strong>{' '}
              {blog.author?.name || 'Zone01 Kisumu'}
            </span>
          </div>

          <div
            className="community-article-body mt-6"
            dangerouslySetInnerHTML={{
              __html: blog.body || `<p>${blog.excerpt}</p>`,
            }}
          />
        </div>
      </div>
    </div>
  );
}
