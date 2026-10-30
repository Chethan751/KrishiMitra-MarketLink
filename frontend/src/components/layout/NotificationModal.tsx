import React from 'react';
import { X, Bell, Info, ShieldCheck, Check } from 'lucide-react';
import { Badge } from '../common/Badge';

interface NotificationModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const NotificationModal: React.FC<NotificationModalProps> = ({ isOpen, onClose }) => {
  if (!isOpen) return null;

  const notifications = [
    {
      id: '1',
      title: 'Phase 2 Frontend System Active',
      time: 'Just now',
      message: 'Design system, responsive layouts, and honest state controls have been initialized.',
      type: 'success' as const,
    },
    {
      id: '2',
      title: 'APMC Market Ingestion Pipeline',
      time: 'Scheduled for Phase 3',
      message: 'Live mandi rates across Karnataka mandis will be connected directly from Agmarknet/e-NAM.',
      type: 'info' as const,
    },
    {
      id: '3',
      title: 'SMS Gateway Integration',
      time: 'Scheduled for Phase 6',
      message: 'MSG91 consent-based SMS price alerts and DLT template verification will be activated in Phase 6.',
      type: 'info' as const,
    },
  ];

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-gray-200 overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div className="px-5 py-4 bg-emerald-900 text-white flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 bg-emerald-800 rounded-lg">
              <Bell className="w-5 h-5 text-emerald-200" />
            </div>
            <div>
              <h3 className="font-bold text-base">Notifications & System Alerts</h3>
              <p className="text-xs text-emerald-200">ಕೃಷಿಮಿತ್ರ ಅಧಿಸೂಚನೆಗಳು</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-emerald-800 text-emerald-200 hover:text-white transition-colors"
            aria-label="Close notifications"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-4 space-y-3 max-h-[60vh] overflow-y-auto">
          {notifications.map((item) => (
            <div
              key={item.id}
              className="p-3.5 rounded-xl border border-gray-100 bg-gray-50/70 hover:bg-emerald-50/30 transition-colors"
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="font-semibold text-xs text-gray-900 flex items-center gap-1.5">
                  {item.type === 'success' ? (
                    <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                  ) : (
                    <Info className="w-3.5 h-3.5 text-blue-600" />
                  )}
                  {item.title}
                </span>
                <span className="text-[10px] text-gray-500">{item.time}</span>
              </div>
              <p className="text-xs text-gray-600 leading-relaxed">{item.message}</p>
            </div>
          ))}
        </div>

        <div className="p-4 bg-gray-50 border-t border-gray-100 flex items-center justify-between">
          <Badge variant="emerald" size="sm" dot>
            System Nominal
          </Badge>
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-1.5 bg-emerald-800 text-white hover:bg-emerald-700 text-xs font-semibold rounded-lg transition-colors flex items-center gap-1"
          >
            <Check className="w-3.5 h-3.5" /> Dismiss
          </button>
        </div>
      </div>
    </div>
  );
};

