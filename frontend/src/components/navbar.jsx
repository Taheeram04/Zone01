// components/navbar.jsx
import { useState, useEffect, useRef } from 'react';
import { Menu, X, ChevronDown } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import Button from './button.jsx';
import { Container } from './layout.jsx';
import { APPLICATION_URL } from '../constants.js';
import mainLogo from '../assets/mainlogo.webp';
import whiteLogo from '../assets/whitelogo.webp';

const navLinks = [
  { label: 'Home', href: '/' },
  { label: 'About Us', href: '/about' },
  { label: 'Community', href: '/community' },
  { label: 'Our Impact', href: '/impact' },
  { label: 'Hire Talent', href: '/hire' },
];

// Hosted Every.org donation flow.
export const DONATE_URL =
  'https://www.every.org/lakehub-foundation?donateTo=lakehub-foundation#/donate/card';

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [communityDropdownOpen, setCommunityDropdownOpen] = useState(false);
  const [mobileCommunityOpen, setMobileCommunityOpen] = useState(false);
  const communityDropdownRef = useRef(null);
  const hoverTimeoutRef = useRef(null);
  const location = useLocation();

  // Navbar flips between dark and light as sections scroll behind it.
  const [navTheme, setNavTheme] = useState('dark');

  // Ref to the nav element so we can sample which section sits behind it.
  const navRef = useRef(null);

  const toggleMenu = () => {
    setMenuOpen((prev) => {
      if (prev) setMobileCommunityOpen(false);
      return !prev;
    });
  };

  const closeMenus = () => {
    setCommunityDropdownOpen(false);
    setMobileCommunityOpen(false);
    setMenuOpen(false);
  };

  const handleMouseEnter = () => {
    if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
    setCommunityDropdownOpen(true);
  };

  const handleMouseLeave = () => {
    if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
    hoverTimeoutRef.current = setTimeout(() => {
      setCommunityDropdownOpen(false);
    }, 200);
  };

  // Clear any pending hover-close timer on unmount.
  useEffect(
    () => () => {
      if (hoverTimeoutRef.current) clearTimeout(hoverTimeoutRef.current);
    },
    [],
  );

  // Close the Community dropdown on click outside or Escape.
  useEffect(() => {
    if (!communityDropdownOpen) return undefined;

    const handleClickOutside = (event) => {
      if (communityDropdownRef.current && !communityDropdownRef.current.contains(event.target)) {
        setCommunityDropdownOpen(false);
      }
    };

    const handleKeyDown = (event) => {
      if (event.key === 'Escape') setCommunityDropdownOpen(false);
    };

    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('touchstart', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('touchstart', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [communityDropdownOpen]);

  // Whenever the user scrolls, work out which themed section is behind the
  // navbar. Sections opt in with `data-nav-theme="dark|light"`.
  useEffect(() => {
    let raf = null;

    const update = () => {
      raf = null;
      const nav = navRef.current;
      const sampleY = nav ? nav.getBoundingClientRect().height * 0.5 : 36;
      const sections = document.querySelectorAll('[data-nav-theme]');

      let found = null;
      sections.forEach((el) => {
        const rect = el.getBoundingClientRect();
        if (rect.top <= sampleY && rect.bottom > sampleY) {
          found = el.getAttribute('data-nav-theme') === 'light' ? 'light' : 'dark';
        }
      });

      if (found) setNavTheme((prev) => (prev === found ? prev : found));
    };

    const onScroll = () => {
      if (raf == null) raf = requestAnimationFrame(update);
    };

    update();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);

    return () => {
      if (raf != null) cancelAnimationFrame(raf);
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    };
  }, []);

  // Dark backgrounds (and the open mobile menu) need the white logo/labels.
  const useWhiteLogo = menuOpen || navTheme === 'dark';

  // Lock page scroll while the mobile menu is open, and let Escape close it.
  useEffect(() => {
    if (!menuOpen) return;

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') setMenuOpen(false);
    };

    // If the viewport grows back to desktop, drop the mobile menu so the
    // page scroll is never left locked.
    const handleResize = () => {
      if (window.innerWidth >= 768) setMenuOpen(false);
    };

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('resize', handleResize);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('resize', handleResize);
    };
  }, [menuOpen]);

  return (
    <>
      <nav
        ref={navRef}
        className={`fixed top-0 left-0 w-full z-40 transition-colors duration-300 ${
          useWhiteLogo
            ? 'bg-black-900/25 backdrop-blur-sm'
            : 'bg-white/75 backdrop-blur-md shadow-[0_1px_2px_rgba(9,44,62,0.08)]'
        }`}
        style={{ paddingTop: 'env(safe-area-inset-top)' }}
      >
        <Container>
          <div className="relative z-50 flex justify-between items-center py-4">
            <Link to="/" className="flex items-center" aria-label="Zone01 Kisumu home">
              <img
                src={useWhiteLogo ? whiteLogo : mainLogo}
                alt="Zone01 Kisumu"
                width="311"
                height="118"
                className="h-8 w-auto md:h-10 transition-opacity duration-300"
              />
            </Link>

            {/* Links + Apply button grouped together, pushed to the right */}
            <div className="hidden md:flex items-center gap-8">
              <ul
                className={`flex items-center space-x-6 lg:space-x-8 font-sans font-medium text-body-s transition-colors duration-300 ${
                  useWhiteLogo ? 'text-white' : 'text-black-900'
                }`}
              >
                {navLinks.map((link) => {
                  const isActive = location.pathname === link.href;

                  if (link.label === 'Community') {
                    return (
                      <li
                        key={link.href}
                        ref={communityDropdownRef}
                        className="relative"
                        onMouseEnter={handleMouseEnter}
                        onMouseLeave={handleMouseLeave}
                      >
                        <div className="flex items-center gap-0.5">
                          <Link
                            to={link.href}
                            onClick={() => setCommunityDropdownOpen(false)}
                            aria-current={isActive ? 'page' : undefined}
                            aria-haspopup="true"
                            aria-expanded={communityDropdownOpen}
                            className={`transition-colors whitespace-nowrap ${
                              isActive
                                ? useWhiteLogo
                                  ? 'text-accent'
                                  : 'text-primary'
                                : 'hover:text-primary'
                            }`}
                          >
                            {link.label}
                          </Link>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.preventDefault();
                              e.stopPropagation();
                              setCommunityDropdownOpen((prev) => !prev);
                            }}
                            aria-expanded={communityDropdownOpen}
                            aria-haspopup="true"
                            aria-controls="community-careers-menu"
                            aria-label="Toggle Community menu"
                            className="flex cursor-pointer items-center justify-center rounded p-1 -mr-1 transition-colors hover:text-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-current"
                          >
                            <ChevronDown
                              aria-hidden="true"
                              className={`h-3.5 w-3.5 transition-transform duration-200 ${
                                communityDropdownOpen ? 'rotate-180 text-primary' : ''
                              }`}
                            />
                          </button>
                        </div>

                        {communityDropdownOpen && (
                          <div
                            id="community-careers-menu"
                            className="absolute top-full left-0 z-50 pt-2"
                          >
                            <div className="min-w-[150px] rounded-xl border border-white/10 bg-black-900/90 p-2 shadow-2xl backdrop-blur-md">
                              <Link
                                to="/careers"
                                onClick={() => setCommunityDropdownOpen(false)}
                                className="block rounded-lg px-3 py-1.5 font-sans text-body-s font-medium text-white/85 whitespace-nowrap transition-colors hover:bg-white/10 hover:text-accent"
                              >
                                Careers
                              </Link>
                            </div>
                          </div>
                        )}
                      </li>
                    );
                  }

                  return (
                    <li key={link.href}>
                      <Link
                        to={link.href}
                        aria-current={isActive ? 'page' : undefined}
                        className={`transition-colors whitespace-nowrap ${
                          isActive
                            ? useWhiteLogo
                              ? 'text-accent'
                              : 'text-primary'
                            : 'hover:text-primary'
                        }`}
                      >
                        {link.label}
                      </Link>
                    </li>
                  );
                })}
                <li>
                  <a
                    href={DONATE_URL}
                    className={`inline-flex items-center justify-center px-5 py-2 rounded-full border text-body-s font-medium bg-transparent transition-all duration-300 whitespace-nowrap ${
                      useWhiteLogo
                        ? 'border-white text-white hover:bg-white hover:text-black-900'
                        : 'border-primary text-primary hover:bg-primary hover:text-white'
                    }`}
                  >
                    Donate
                  </a>
                </li>
              </ul>

              <Button
                variant="primary"
                href={APPLICATION_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="!px-6 !py-2 rounded-full text-body-s whitespace-nowrap"
              >
                Apply
              </Button>
            </div>

            <button
              type="button"
              className={`md:hidden z-50 -mr-2 p-2 rounded-lg transition-colors ${
                useWhiteLogo ? 'text-white active:bg-white/10' : 'text-black-900 active:bg-black-900/10'
              }`}
              onClick={toggleMenu}
              aria-label={menuOpen ? 'Close menu' : 'Open menu'}
              aria-expanded={menuOpen}
              aria-controls="mobile-menu"
            >
              {menuOpen ? (
                <X className="h-7 w-7" />
              ) : (
                <Menu className="h-7 w-7" />
              )}
            </button>
          </div>

          {menuOpen && (
            <>
              {/* Tappable backdrop to dismiss the menu */}
              <div
                className="md:hidden fixed inset-0 z-30 bg-black-900/50 animate-fade-in"
                onClick={() => setMenuOpen(false)}
                aria-hidden="true"
              />
              <div
                id="mobile-menu"
                role="dialog"
                aria-modal="true"
                aria-label="Site navigation"
                className="md:hidden relative z-50 mx-2 mb-3 max-h-[calc(100svh_-_7rem)] overflow-y-auto overscroll-contain rounded-2xl border border-white/10 bg-black-900/95 backdrop-blur-md px-4 py-4 shadow-2xl animate-menu-in"
              >
                <ul className="flex flex-col font-sans font-medium text-base text-white divide-y divide-white/10">
                  {navLinks.map((link) => {
                    const isActive = location.pathname === link.href;

                    if (link.label === 'Community') {
                      return (
                        <li key={link.href} className="flex flex-col">
                          <div className="flex items-center justify-between">
                            <Link
                              to={link.href}
                              aria-current={isActive ? 'page' : undefined}
                              className={`flex min-h-[48px] flex-1 items-center gap-2 rounded-lg px-3 -mx-1 transition-colors active:bg-white/10 ${
                                isActive ? 'text-accent' : 'text-white'
                              }`}
                              onClick={() => {
                                closeMenus();
                              }}
                            >
                              {link.label}
                            </Link>
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                setMobileCommunityOpen((prev) => !prev);
                              }}
                              aria-expanded={mobileCommunityOpen}
                              aria-controls="mobile-community-careers"
                              aria-label="Toggle Community careers submenu"
                              className="p-2 -mr-1 rounded text-white transition-colors hover:text-primary cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-current"
                            >
                              <ChevronDown
                                aria-hidden="true"
                                className={`h-4 w-4 transition-transform duration-200 ${
                                  mobileCommunityOpen ? 'rotate-180 text-primary' : ''
                                }`}
                              />
                            </button>
                          </div>

                          {mobileCommunityOpen && (
                            <ul
                              id="mobile-community-careers"
                              className="pl-3 mt-1 mb-2 space-y-1 border-l border-white/20 ml-2"
                            >
                              <li>
                                <Link
                                  to="/careers"
                                  className="block py-1.5 text-body-s text-white/80 transition-colors hover:text-primary"
                                  onClick={() => {
                                    setMobileCommunityOpen(false);
                                    setMenuOpen(false);
                                  }}
                                >
                                  Careers
                                </Link>
                              </li>
                            </ul>
                          )}
                        </li>
                      );
                    }

                    return (
                      <li key={link.href}>
                        <Link
                          to={link.href}
                          aria-current={isActive ? 'page' : undefined}
                          className={`flex min-h-[48px] items-center gap-2 rounded-lg px-3 -mx-1 transition-colors active:bg-white/10 ${
                            isActive ? 'text-accent' : 'text-white'
                          }`}
                          onClick={() => setMenuOpen(false)}
                        >
                          {link.label}
                        </Link>
                      </li>
                    );
                  })}
                  <li className="pt-2">
                    <a
                      href={DONATE_URL}
                      onClick={() => setMenuOpen(false)}
                      className="flex min-h-[44px] items-center justify-center rounded-full border border-white text-white hover:bg-white hover:text-black-900 active:bg-white/20 transition-colors text-center font-medium"
                    >
                      Donate
                    </a>
                  </li>
                  <li className="pt-3">
                    <Button
                      variant="primary"
                      href={APPLICATION_URL}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={() => setMenuOpen(false)}
                      className="w-full rounded-full text-body-s"
                    >
                      Apply
                    </Button>
                  </li>
                </ul>
              </div>
            </>
          )}
        </Container>
      </nav>
    </>
  );
}
