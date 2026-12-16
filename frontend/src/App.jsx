import { lazy, Suspense, useLayoutEffect } from 'react';
import { Routes, Route, useLocation } from 'react-router-dom';
import Layout from './components/layout.jsx';
import Home from './pages/Home.jsx';

// Route-level code splitting: the heavy Impact/Community bundles (GSAP, 3D
// globe, feeds), the Hire catalogue and the FAQ tables only download on the
// page that needs them. Home stays eager so the landing page paints instantly.
const About = lazy(() => import('./pages/About.jsx'));
const Register = lazy(() => import('./pages/Register.jsx'));
const Hire = lazy(() => import('./pages/Hire.jsx'));
const Impact = lazy(() => import('./pages/Impact.jsx'));
const Community = lazy(() => import('./pages/Community.jsx'));
const CommunityAllNews = lazy(() => import('./pages/CommunityAllNews.jsx'));
const CommunityAllEvents = lazy(() => import('./pages/CommunityAllEvents.jsx'));
const CommunityAllBlogs = lazy(() => import('./pages/CommunityAllBlogs.jsx'));
const Careers = lazy(() => import('./pages/Careers.jsx'));
const Faqs = lazy(() => import('./components/faqs.jsx'));
const ComingSoon = lazy(() => import('./components/coming-soon.jsx'));

const RouteFallback = () => (
  <div
    role="status"
    aria-label="Loading page"
    className="grid min-h-screen place-items-center bg-white"
  >
    <span className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
  </div>
);

// Every page opens at the top: browsers remember the scroll offset of each
// history entry and would otherwise drop the visitor back at the footer they
// left on the previous page (see main.jsx, which sets scrollRestoration).
function ScrollToTopOnNavigate() {
  const { pathname, hash } = useLocation();

  useLayoutEffect(() => {
    // Reset before the browser paints the new route. The global
    // `scroll-behavior: smooth` (index.css) is disabled for this jump so the
    // page starts at the top immediately instead of animating up from the
    // footer of the previous page (an animation the route change cancels).
    const root = document.documentElement;
    const previousBehavior = root.style.scrollBehavior;
    const resetScroll = () => {
      window.scrollTo(0, 0);
      root.scrollTop = 0;
    };

    root.style.scrollBehavior = 'auto';
    resetScroll();

    let frame = null;
    let attempts = 0;

    if (hash) {
      // Anchor links target sections on lazily loaded pages, so wait until the
      // element exists (up to ~1s) before scrolling to it.
      const id = decodeURIComponent(hash.slice(1));
      const scrollToHash = () => {
        const target = document.getElementById(id);
        if (target) {
          target.scrollIntoView({ block: 'start' });
          root.style.scrollBehavior = previousBehavior;
          return;
        }
        if (attempts++ < 60) {
          frame = window.requestAnimationFrame(scrollToHash);
          return;
        }
        resetScroll();
        root.style.scrollBehavior = previousBehavior;
      };
      frame = window.requestAnimationFrame(scrollToHash);
    } else {
      // Some browsers restore the previous offset one frame after the route
      // commits, so reset once more when that bookkeeping is done.
      frame = window.requestAnimationFrame(() => {
        resetScroll();
        root.style.scrollBehavior = previousBehavior;
      });
    }

    return () => {
      if (frame != null) window.cancelAnimationFrame(frame);
      root.style.scrollBehavior = previousBehavior;
    };
  }, [pathname, hash]);

  return null;
}

function App() {
  return (
    <>
      <ScrollToTopOnNavigate />
      <Suspense fallback={<RouteFallback />}>
      <Routes>
        <Route
          path="/"
          element={
            <Layout>
              <Home />
            </Layout>
          }
        />
        {/* Standalone dark registration page */}
        <Route path="/register" element={<Register />} />

        {/* About Us — hero, Know Us, Our Model Works, How to Apply, Careers */}
        <Route
          path="/about"
          element={
            <Layout>
              <About />
            </Layout>
          }
        />

        {/* Community — hero, partner directory, 3D staff carousel + community feed */}
        <Route
          path="/community"
          element={
            <Layout>
              <Community />
            </Layout>
          }
        />

        {/* Community — All News */}
        <Route
          path="/community/news"
          element={
            <Layout>
              <CommunityAllNews />
            </Layout>
          }
        />

        {/* Community — All Events */}
        <Route
          path="/community/events"
          element={
            <Layout>
              <CommunityAllEvents />
            </Layout>
          }
        />

        {/* Community — All Blogs */}
        <Route
          path="/community/blogs"
          element={
            <Layout>
              <CommunityAllBlogs />
            </Layout>
          }
        />

        {/* Careers — dedicated career paths page */}
        <Route
          path="/careers"
          element={
            <Layout>
              <Careers />
            </Layout>
          }
        />

        {/* FAQs — hover-to-reveal Q&A tables */}
        <Route
          path="/faq"
          element={
            <Layout>
              <Faqs />
            </Layout>
          }
        />

        {/* Hire Talent — service catalogue, technologies and employer CTA */}
        <Route
          path="/hire"
          element={
            <Layout>
              <Hire />
            </Layout>
          }
        />

        {/* Our Impact — cross-zoom hero, headline results and geographic reach */}
        <Route
          path="/impact"
          element={
            <Layout>
              <Impact />
            </Layout>
          }
        />

        {['/donate', '*'].map((path) => (
          <Route
            key={path}
            path={path}
            element={
              <Layout>
                <ComingSoon />
              </Layout>
            }
          />
        ))}
      </Routes>
    </Suspense>
    </>
  );
}

export default App;
