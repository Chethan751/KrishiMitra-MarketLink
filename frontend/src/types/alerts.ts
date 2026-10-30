export type AlertCondition = 'above' | 'below';
export type AlertFrequency = 'instant' | 'daily_summary';

export interface PriceAlertItem {
  id: string;
  commodity: string;
  targetMarket: string;
  triggerPrice: number;
  condition: AlertCondition;
  frequency: AlertFrequency;
  smsEnabled: boolean;
  phoneNumber?: string;
  createdAt: string;
  isActive: boolean;
}

export interface SmsNotificationPreferences {
  enabled: boolean;
  phoneNumber: string;
  dltConsentGiven: boolean;
  consentTimestamp?: string;
  language: 'kn' | 'en';
}

