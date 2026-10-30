import React from 'react';
import { Clock, RefreshCw, AlertCircle, CheckCircle2 } from 'lucide-react';
import { FreshnessStatus } from '../../types';

interface FreshnessIndicatorProps {
  status: FreshnessStatus;
  lastUpdated?: string;
  source?: string;
  className?: string;
  compact?: boolean;
}

export const FreshnessIndicator: React.FC<FreshnessIndicatorProps> = ({
  status,
  lastUpdated,
  source = 'Karnataka APMC Mandis',
  className = '',
  compact = false,
}) => {
  const statusMap: Record<
    FreshnessStatus,
    {
      color: string;
      dot: string;
      icon: React.ComponentType<{ className?: string }>;
      label: string;
      detail: string;
    }
  > = {
    awaiting_ingestion: {
      color: 'bg-amber-50 text-amber-800 border-amber-200',
      dot: 'bg-amber-500',
      icon: Clock,
      label: 'Awaiting Live Ingestion',
      detail: 'Market Linkage Ingestion Pipeline',
    },
    fresh: {
      color: 'bg-emerald-50 text-emerald-800 border-emerald-200',
      dot: 'bg-emerald-500 animate-pulse',
      icon: CheckCircle2,
      label: 'Live / Fresh Data',
      detail: 'Updated within 24h',
    },
    delayed: {
      color: 'bg-amber-50 text-amber-800 border-amber-200',
      dot: 'bg-amber-500',
      icon: Clock,
      label: 'Delayed Trade Session',
      detail: 'Trade session > 1 day old',
    },
    stale: {
      color: 'bg-rose-50 text-rose-800 border-rose-200',
      dot: 'bg-rose-500',
      icon: AlertCircle,
      label: 'Cached / Stale Data',
      detail: 'Needs refresh',
    },
    syncing: {
      color: 'bg-blue-50 text-blue-800 border-blue-200',
      dot: 'bg-blue-500',
      icon: RefreshCw,
      label: 'Synchronizing Mandis',
      detail: 'Connecting to e-NAM / AGMARKNET',
    },
  };

  const config =
    statusMap[status] || {
      color: 'bg-gray-50 text-gray-800 border-gray-200',
      dot: 'bg-gray-500',
      icon: Clock,
      label: 'Market Data',
      detail: '',
    };

  const Icon = config.icon;

  if (compact) {
    return (
      <span
        title={`Source: ${source}${lastUpdated ? ` • Last Updated: ${lastUpdated}` : ''}`}
        className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${config.color} ${className}`}
      >
        <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${config.dot}`} />
        <span>{config.label}</span>
      </span>
    );
  }

  return (
    <div
      className={`flex items-center justify-between p-3 rounded-lg border text-xs ${config.color} ${className}`}
    >
      <div className="flex items-center space-x-2">
        <Icon className="w-4 h-4 shrink-0" />
        <div>
          <span className="font-semibold">{config.label}</span>
          <span className="mx-1.5 text-gray-400">|</span>
          <span className="text-gray-600">Source: {source}</span>
        </div>
      </div>
      <div className="flex items-center space-x-2 text-[11px] text-gray-600">
        {lastUpdated ? (
          <span>Last sync: {lastUpdated}</span>
        ) : (
          <span className="italic">{config.detail}</span>
        )}
      </div>
    </div>
  );
};
