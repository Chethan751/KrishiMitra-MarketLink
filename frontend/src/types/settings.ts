export type AppLanguage = 'en' | 'kn';

export interface FarmerProfile {
  name: string;
  phone: string;
  district: string;
  taluk: string;
  village?: string;
  primaryCrops: string[];
  preferredMarkets: string[];
}

export interface UserPreferences {
  language: AppLanguage;
  largeTextMode: boolean;
  highContrastMode: boolean;
  lowBandwidthOptimization: boolean;
  enableOfflineCache: boolean;
}

