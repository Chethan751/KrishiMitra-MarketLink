import React from 'react';
import { useOutletContext } from 'react-router-dom';
import { Home, Leaf, Users, ShieldCheck } from 'lucide-react';

export const TrustSection: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  const trust = [
    {
      icon: Home,
      value: '150+',
      label: kn ? 'ಕರ್ನಾಟಕದ ಮಾರುಕಟ್ಟೆಗಳು' : 'Markets in Karnataka',
    },
    {
      icon: Leaf,
      value: '50+',
      label: kn ? 'ಪ್ರಮುಖ ಬೆಳೆಗಳು' : 'Crops Covered',
    },
    {
      icon: Users,
      value: '10K+',
      label: kn ? 'ರೈತ ಸಮುದಾಯ' : 'Farmers Using',
    },
    {
      icon: ShieldCheck,
      value: kn ? 'ವಿಶ್ವಾಸಾರ್ಹ ಮಾಹಿತಿ' : 'Reliable Data',
      label: kn ? 'ಅಧಿಕೃತ ಮೂಲಗಳಿಂದ' : 'From official sources',
    },
  ];

  return (
    <section className="bg-background border-t border-border/40 py-6">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-6 px-6 md:px-20 relative">
        {/* Subtle decorative watermark */}
        <div className="grid flex-1 grid-cols-2 gap-6 md:grid-cols-4 z-10">
          {trust.map(({ icon: Icon, value, label }) => (
            <div key={label} className="flex items-center gap-3">
              <div className="grid h-14 w-14 shrink-0 place-items-center rounded-2xl bg-secondary text-primary-deep shadow-2xs">
                <Icon size={26} className="text-primary" />
              </div>
              <div>
                <p className="font-extrabold text-foreground text-lg sm:text-xl leading-tight">{value}</p>
                <p className="text-xs sm:text-sm text-muted-foreground font-medium">{label}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Right Slogan */}
        <p className="flex items-center gap-2 text-base sm:text-lg font-bold text-primary-deep z-10">
          <Leaf className="fill-primary text-primary" size={20} />
          <span>ರೈತ ಸಮೃದ್ಧಿ, ಕರ್ನಾಟಕದ ಪ್ರಗತಿ</span>
        </p>
      </div>
    </section>
  );
};
