import { apiFetch } from './apiClient';

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  phase: string;
  database_status: string;
}

export async function checkBackendHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>('/health');
}

