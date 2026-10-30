import React, { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { Sprout, User, Sun, Moon, Menu, X, ChevronDown } from 'lucide-react';
import { LoginModal } from './LoginModal';

interface NavbarProps {
  currentLanguage: 'kn' | 'en';
  onToggleLanguage: (lang: 'kn' | 'en') => void;
  isDarkMode: boolean;
  onToggleTheme: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentLanguage,
  onToggleLanguage,
  isDarkMode,
  onToggleTheme,
}) => {
  const [isLoginOpen, setIsLoginOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const kn = currentLanguage === 'kn';

  const navItems = [
    { to: '/', label: 'Home', k: 'ಮುಖಪುಟ' },
    { to: '/market-prices', label: 'Market Prices', k: 'ಮಾರುಕಟ್ಟೆ ಬೆಲೆ' },
    { to: '/demand-trends', label: 'Demand Trends', k: 'ಬೇಡಿಕೆ ಮಾಹಿತಿ' },
    { to: '/buyers', label: 'Nearby Buyers', k: 'ಖರೀದಿದಾರರು' },
    { to: '/nearby-markets', label: 'Nearby Markets', k: 'ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆ' },
    { to: '/smart-sell', label: 'Smart Sell', k: 'ಸ್ಮಾರ್ಟ್ ಮಾರಾಟ' },
    { to: '/knowledge-hub', label: 'Knowledge Hub', k: 'ಜ್ಞಾನ ಕೇಂದ್ರ' },
    { to: '/about', label: 'About', k: 'ನಮ್ಮ ಬಗ್ಗೆ' },
  ];

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-border/60 bg-background/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4 px-6 py-3">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 group">
            <Sprout size={40} className="text-primary transition-transform group-hover:scale-105" />
            <div className="leading-none">
              <p className="text-2xl font-extrabold text-foreground tracking-tight">KrishiMitra</p>
              <p className="text-xl font-bold text-primary">MarketLink</p>
            </div>
          </Link>

          {/* Desktop Navigation */}
          <nav className="hidden gap-8 text-[15px] font-medium xl:flex">
            {navItems.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `border-b-2 pb-1 transition-colors ${
                    isActive
                      ? 'border-primary font-semibold text-primary'
                      : 'border-transparent text-foreground/80 hover:text-primary'
                  }`
                }
              >
                {kn ? n.k : n.label}
              </NavLink>
            ))}
          </nav>

          {/* Right Action Controls */}
          <div className="flex items-center gap-3">
            {/* Language Dropdown */}
            <div className="relative">
              <select
                value={currentLanguage}
                onChange={(e) => onToggleLanguage(e.target.value as 'kn' | 'en')}
                aria-label="Language"
                className="h-10 rounded-xl border border-border bg-card px-3 pr-8 text-sm font-semibold appearance-none cursor-pointer outline-none focus:ring-2 focus:ring-primary/20"
              >
                <option value="kn">ಕನ್ನಡ</option>
                <option value="en">English</option>
              </select>
              <ChevronDown size={14} className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
            </div>

            {/* Theme Toggle Button */}
            <button
              onClick={onToggleTheme}
              aria-label="Toggle appearance"
              className="flex h-10 w-[72px] items-center justify-between rounded-full border border-border bg-card px-1.5 transition-colors cursor-pointer"
            >
              <Sun size={18} className={isDarkMode ? 'text-muted-foreground' : 'text-amber-500'} />
              <span
                className={`h-7 w-7 rounded-full transition-transform ${
                  isDarkMode ? 'bg-primary translate-x-0' : 'bg-muted-foreground/60'
                }`}
              />
              <Moon size={16} className={isDarkMode ? 'text-primary' : 'text-transparent'} />
            </button>

            {/* Profile Avatar Icon */}
            <Link
              to="/profile"
              aria-label="Profile"
              className="grid h-10 w-10 place-items-center rounded-full bg-primary text-primary-foreground hover:opacity-90 transition-opacity"
            >
              <User size={18} />
            </Link>

            {/* Login Button */}
            <button
              onClick={() => setIsLoginOpen(true)}
              className="hidden rounded-xl bg-primary px-6 py-2.5 font-semibold text-primary-foreground transition-all hover:opacity-90 active:scale-95 md:block shadow-sm"
            >
              {kn ? 'ಲಾಗಿನ್' : 'Login'}
            </button>

            {/* Mobile Hamburger Toggle */}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2 rounded-xl border border-border text-foreground xl:hidden hover:bg-muted"
              aria-label="Toggle navigation menu"
            >
              {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation Dropdown */}
        {mobileMenuOpen && (
          <div className="xl:hidden border-t border-border bg-card px-6 py-4 space-y-2 shadow-lg animate-in slide-in-from-top duration-150">
            {navItems.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === '/'}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-xl px-4 py-3 text-sm font-semibold transition-colors ${
                    isActive
                      ? 'bg-secondary text-primary font-bold'
                      : 'text-foreground/80 hover:bg-muted'
                  }`
                }
              >
                <span>{n.label}</span>
                <span className="text-xs text-primary">{n.k}</span>
              </NavLink>
            ))}
            <div className="pt-2">
              <button
                onClick={() => {
                  setMobileMenuOpen(false);
                  setIsLoginOpen(true);
                }}
                className="w-full rounded-xl bg-primary py-3 font-semibold text-primary-foreground text-center"
              >
                {kn ? 'ಲಾಗಿನ್ (Login)' : 'Login (ರೈತರ ಲಾಗಿನ್)'}
              </button>
            </div>
          </div>
        )}
      </header>

      {/* Login Modal */}
      <LoginModal isOpen={isLoginOpen} onClose={() => setIsLoginOpen(false)} />
    </>
  );
};
