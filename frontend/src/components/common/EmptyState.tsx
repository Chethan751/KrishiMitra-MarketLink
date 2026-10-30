import React from 'react';
import { AlertCircle } from 'lucide-react';

export interface EmptyStateProps {
  title: string;
  description: string;
  phaseInfo?: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
  secondaryNote?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  title,
  description,
  phaseInfo,
  icon,
  action,
  secondaryNote,
}) => {
  return (
    <div className="flex flex-col items-center justify-center p-8 sm:p-12 text-center bg-white border border-dashed border-gray-300 rounded-2xl shadow-xs">
      <div className="p-3.5 mb-4 rounded-full bg-emerald-50 text-emerald-700 ring-8 ring-emerald-50/50">
        {icon || <AlertCircle className="w-8 h-8" />}
      </div>
      <h3 className="text-lg font-bold text-gray-900 tracking-tight">{title}</h3>
      <p className="mt-2 text-sm text-gray-600 max-w-md leading-relaxed">{description}</p>
      
      {phaseInfo && (
        <span className="mt-4 inline-flex items-center px-3 py-1 text-xs font-semibold text-emerald-800 bg-emerald-100/90 rounded-full border border-emerald-200">
          {phaseInfo}
        </span>
      )}

      {secondaryNote && (
        <p className="mt-2 text-xs text-gray-500 italic max-w-sm">{secondaryNote}</p>
      )}

      {action && <div className="mt-5">{action}</div>}
    </div>
  );
};

