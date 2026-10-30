import React, { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { User, Languages, MapPin, Bell, Heart, WifiOff, HelpCircle } from 'lucide-react';

const side = [
  { i: User, l: 'Profile' },
  { i: Languages, l: 'Language' },
  { i: MapPin, l: 'Location' },
  { i: Bell, l: 'Price Alerts' },
  { i: Heart, l: 'Saved Markets' },
  { i: WifiOff, l: 'Offline Data' },
  { i: HelpCircle, l: 'Help & Support' },
];

export const ProfilePage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  const [active, setActive] = useState('Profile');
  const rows = [
    ['Language', kn ? 'ಕನ್ನಡ (Kannada)' : 'English', 'Change'],
    ['Location', 'Bengaluru Rural (ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ)', 'Change'],
    ['Price Alerts', '2 Crops Configured', 'Manage'],
    ['Saved Markets', '3 APMC Mandis', 'View'],
    ['Offline Data', 'Synced & Available', 'Sync Now'],
  ];

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-10 md:px-20">
      <div>
        <h1 className="text-3xl font-extrabold text-foreground md:text-4xl">
          {kn ? 'ನನ್ನ ಪ್ರೊಫೈಲ್' : 'Farmer Profile & Settings'}
        </h1>
        <p className="mt-1 text-muted-foreground">
          {kn ? 'ನಿಮ್ಮ ಆದ್ಯತೆಗಳು ಮತ್ತು ಸೆಟ್ಟಿಂಗ್‌ಗಳು' : 'Manage your preferences, crops and market notifications'}
        </p>
        <p className="text-sm text-primary font-medium mt-1">ರೈತ ಪ್ರೊಫೈಲ್ ಮತ್ತು ಖಾತೆ ಮಾಹಿತಿ</p>
      </div>

      <div className="mt-8 grid gap-6 md:grid-cols-4">
        {/* Left Side Menu */}
        <div
          className="h-fit rounded-3xl border border-border bg-card p-3 shadow-md space-y-1"
          style={{ boxShadow: 'var(--shadow-soft)' }}
        >
          {side.map(({ i: Icon, l }) => (
            <button
              key={l}
              onClick={() => setActive(l)}
              className={`flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-sm font-semibold transition-colors cursor-pointer ${
                active === l
                  ? 'bg-secondary text-primary font-bold shadow-xs'
                  : 'text-foreground/80 hover:bg-muted'
              }`}
            >
              <Icon size={18} className="text-primary" />
              <span>{l}</span>
            </button>
          ))}
        </div>

        {/* Right Details Card */}
        <div
          className="rounded-3xl border border-border bg-card p-6 md:col-span-3 shadow-md"
          style={{ boxShadow: 'var(--shadow-soft)' }}
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-border">
            <div className="flex items-center gap-4">
              <div className="grid h-18 w-18 place-items-center rounded-full bg-secondary text-4xl shadow-xs">
                👨‍🌾
              </div>
              <div>
                <p className="text-xl font-extrabold text-foreground">Ramesh Gowda (ರಮೇಶ್ ಗೌಡ)</p>
                <p className="text-sm text-muted-foreground mt-0.5">Bengaluru Rural · +91 98xxx xxx21</p>
                <span className="mt-1 inline-block rounded-full bg-secondary px-2.5 py-0.5 text-xs font-bold text-primary">
                  Verified Farmer Member
                </span>
              </div>
            </div>
            <button className="rounded-full border border-primary px-6 py-2 text-sm font-bold text-primary hover:bg-secondary transition-colors cursor-pointer self-start sm:self-center">
              Edit Profile
            </button>
          </div>

          <div className="divide-y divide-border">
            {rows.map(([k, v, a]) => (
              <div key={k} className="flex flex-col sm:flex-row sm:items-center justify-between py-4 gap-2">
                <span className="font-semibold text-foreground text-sm">{k}</span>
                <div className="flex items-center justify-between sm:justify-end gap-4">
                  <span className="text-sm text-muted-foreground">{v}</span>
                  <button className="rounded-full bg-secondary px-4 py-1.5 text-xs font-bold text-primary hover:bg-secondary/80 transition-colors cursor-pointer">
                    {a}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

