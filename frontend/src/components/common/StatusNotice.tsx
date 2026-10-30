import React from 'react';
import { Info, AlertTriangle, CheckCircle, ShieldAlert } from 'lucide-react';

interface StatusNoticeProps {
  type?: 'info' | 'warning' | 'success' | 'placeholder';
  title?: string;
  children: React.ReactNode;
  className?: string;
}

export const StatusNotice: React.FC<StatusNoticeProps> = ({
  type = 'info',
  title,
  children,
  className = '',
}) => {
  const styles = {
    info: {
      container: 'bg-blue-50/80 border-blue-200 text-blue-900',
      icon: <Info className="w-5 h-5 text-blue-600 shrink-0" />,
      badge: 'Information',
      badgeColor: 'bg-blue-100 text-blue-800',
    },
    warning: {
      container: 'bg-amber-50/80 border-amber-200 text-amber-900',
      icon: <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0" />,
      badge: 'Notice',
      badgeColor: 'bg-amber-100 text-amber-800',
    },
    success: {
      container: 'bg-emerald-50/80 border-emerald-200 text-emerald-900',
      icon: <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0" />,
      badge: 'Active',
      badgeColor: 'bg-emerald-100 text-emerald-800',
    },
    placeholder: {
      container: 'bg-slate-50 border-slate-300/80 text-slate-800',
      icon: <ShieldAlert className="w-5 h-5 text-slate-600 shrink-0" />,
      badge: 'UI Placeholder',
      badgeColor: 'bg-slate-200 text-slate-700',
    },
  }[type];

  return (
    <div className={`p-4 rounded-xl border flex items-start space-x-3 text-xs sm:text-sm leading-relaxed ${styles.container} ${className}`}>
      <div className="mt-0.5">{styles.icon}</div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          {title && <span className="font-semibold text-gray-900">{title}</span>}
          <span className={`text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full ${styles.badgeColor}`}>
            {styles.badge}
          </span>
        </div>
        <div className="text-gray-700">{children}</div>
      </div>
    </div>
  );
};

