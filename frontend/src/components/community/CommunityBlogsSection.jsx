import { useEffect, useState } from 'react';
import { Container } from '../layout.jsx';
import CommunitySectionHeader from './CommunitySectionHeader.jsx';
import CommunityImagePlaceholder from './CommunityImagePlaceholder.jsx';
import BlogArticleDialog from './BlogArticleDialog.jsx';
import { INITIAL_BLOGS_DATA } from '../../data/community-blogs.data.js';
import {
  fetchCommunityGroups,
  mapBlogPosts,
} from '../../lib/community-content.js';
import '../../styles/community.css';

/**
 * Community Blogs Section
 *
 * Three-column auto-fit grid (min 320px, 40px col gap, 56px row gap).
 * Each card has an arch-shaped 3:4 cover (top corners fully rounded, bottom corners 32px),
 * category and read time monospace line, 21px Montserrat title, two-line excerpt,
 * and author row with 32px avatar circle and name.
 * On screens 1000px and wider the middle card is offset downward by 56px (.community-off).
 * Hover lifts card 6px and zooms the cover image.
 */
export default function CommunityBlogsSection() {
  const [blogs, setBlogs] = useState(
    INITIAL_BLOGS_DATA.filter((b) => !b.featured).slice(0, 3),
  );
  const [fromBackend, setFromBackend] = useState(false);
  const [activeBlog, setActiveBlog] = useState(null);

  useEffect(() => {
    const controller = new AbortController();

    const fetchBlogs = async () => {
      try {
        const groups = await fetchCommunityGroups(controller.signal);
        const blogPosts = groups.blogs;

        if (blogPosts.length > 0 && !controller.signal.aborted) {
          setBlogs(mapBlogPosts(blogPosts, []));
          setFromBackend(true);
        }
      } catch {
        // Fall back to initial blogs
      }
    };

    fetchBlogs();

    return () => controller.abort();
  }, []);

  const displayCards = blogs.slice(0, 3);
  if (!fromBackend) {
    while (displayCards.length < 3) {
      const nextItem = INITIAL_BLOGS_DATA[displayCards.length + 1] || INITIAL_BLOGS_DATA[1];
      displayCards.push(nextItem);
    }
  }

  return (
    <section
      id="community-blogs"
      aria-labelledby="community-blogs-header"
      className="community-dark-bg relative w-full overflow-hidden py-16 text-white md:py-20"
    >
      {/* Dynamic Animated Motion Elements */}
      <div className="community-dark-blob-1" aria-hidden="true" />
      <div className="community-dark-blob-2" aria-hidden="true" />
      <div className="community-dark-field" aria-hidden="true" />
      <i
        className="community-ring"
        aria-hidden="true"
        style={{
          width: '130px',
          height: '130px',
          top: '50px',
          right: '8%',
          borderColor: 'rgba(255, 255, 255, 0.25)',
        }}
      />
      <i
        className="community-ring"
        aria-hidden="true"
        style={{
          width: '64px',
          height: '64px',
          bottom: '80px',
          left: '5%',
          borderColor: 'rgba(255, 255, 255, 0.18)',
          animationDelay: '-5s',
        }}
      />

      <Container className="relative z-10">
        <div className="w-full">
          <CommunitySectionHeader
            titleLead="BLOGS AND STORIES"
            viewAllText={blogs.length > 3 ? 'View all blogs' : undefined}
            viewAllLink={blogs.length > 3 ? '/community/blogs' : undefined}
            dark
          />

          <div className="grid grid-cols-1 items-start gap-6 sm:grid-cols-2 lg:grid-cols-3 lg:gap-8 w-full">
            {displayCards.map((blog, idx) => {
              const tone = blog.tone || (idx === 0 ? 'a' : idx === 1 ? 'c' : 'b');

              return (
                <button
                  key={`${blog.id ?? idx}`}
                  type="button"
                  onClick={() => setActiveBlog(blog)}
                  className="community-lift group flex w-full cursor-pointer flex-col gap-3.5 text-left sm:gap-4"
                >
                  {/* Arch-shaped cover: top fully curved as a semi-circle arch dome, bottom corners 20px */}
                  <div className="community-thumb relative aspect-[3/4] max-h-[340px] sm:max-h-[360px] lg:max-h-[380px] w-full overflow-hidden rounded-t-full rounded-b-[20px]">
                    <CommunityImagePlaceholder
                      src={blog.cover}
                      alt={blog.title}
                      tone={tone}
                      label="Cover 3:4"
                      className="community-zoom"
                    />
                  </div>

                  <div className="flex flex-col gap-2 px-1">
                    <span className="font-mono text-[10px] font-bold uppercase tracking-[0.14em] text-[#DCE7FF] sm:text-[11px]">
                      {blog.category} &nbsp;/&nbsp; {blog.readMinutes} min read
                    </span>

                    <h3 className="line-clamp-2 font-sans text-sm font-extrabold uppercase leading-snug tracking-tight text-white transition-colors duration-200 group-hover:text-[#DCE7FF] sm:text-[16px]">
                      {blog.title}
                    </h3>

                    <p className="line-clamp-2 font-mono text-xs leading-relaxed text-white/80">
                      {blog.excerpt}
                    </p>

                    <div className="mt-0.5 flex items-center gap-2 font-mono text-xs text-white">
                      <span className="h-6 w-6 shrink-0 rounded-full bg-white/25" />
                      <span>{blog.author?.name || '[Author name]'}{blog.dateLong ? ` · ${blog.dateLong}` : ''}</span>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>

        </div>
      </Container>
      <BlogArticleDialog blog={activeBlog} onClose={() => setActiveBlog(null)} />
    </section>
  );
}
