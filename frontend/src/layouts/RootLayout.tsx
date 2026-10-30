import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from '../components/landing/Navbar';
import { Footer } from '../components/landing/Footer';

export const RootLayout: React.FC = () => {
  const [currentLanguage, setCurrentLanguage] = useState<'kn' | 'en'>('en');
  const [isDarkMode, setIsDarkMode] = useState(false);

  const toggleLanguage = (lang: 'kn' | 'en') => {
    setCurrentLanguage(lang);
  };

  const toggleTheme = () => {
    setIsDarkMode(!isDarkMode);
    if (!isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  };

  return (
    <div className={`min-h-screen flex flex-col font-sans transition-colors ${isDarkMode ? 'dark bg-slate-950 text-slate-100' : 'bg-stone-50/50 text-gray-900'}`}>
      {/* Top Horizontal Navigation Bar */}
      <Navbar
        currentLanguage={currentLanguage}
        onToggleLanguage={toggleLanguage}
        isDarkMode={isDarkMode}
        onToggleTheme={toggleTheme}
      />

      {/* Main Content Area */}
      <main className="flex-1 w-full">
        <Outlet context={{ currentLanguage, isDarkMode }} />
      </main>

      {/* Clean Modern Footer */}
      <Footer />
    </div>
  );
};
