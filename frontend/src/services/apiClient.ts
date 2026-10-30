const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

export type QueryParamValue =
  | string
  | number
  | boolean
  | (string | number)[]
  | undefined
  | null;

export interface ApiFetchOptions extends RequestInit {
  params?: Record<string, QueryParamValue>;
}

export function buildQueryString(params?: Record<string, QueryParamValue>): string {
  if (!params) return '';

  const searchParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') {
      return;
    }
    if (Array.isArray(value)) {
      value.forEach((item) => {
        if (item !== undefined && item !== null) {
          searchParams.append(key, String(item));
        }
      });
    } else {
      searchParams.append(key, String(value));
    }
  });

  const queryStr = searchParams.toString();
  return queryStr ? `?${queryStr}` : '';
}

export async function apiFetch<T>(
  endpoint: string,
  options?: ApiFetchOptions
): Promise<T> {
  const { params, headers: customHeaders, ...fetchOptions } = options || {};
  const query = buildQueryString(params);
  const normalizedEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  const url = `${API_BASE_URL}${normalizedEndpoint}${query}`;

  const headers = {
    'Content-Type': 'application/json',
    ...(customHeaders || {}),
  };

  const response = await fetch(url, {
    ...fetchOptions,
    headers,
  });

  if (!response.ok) {
    let errorDetails = response.statusText;
    try {
      const errJson = await response.json();
      if (errJson && errJson.detail) {
        errorDetails = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
      }
    } catch {
      try {
        const text = await response.text();
        if (text) errorDetails = text;
      } catch {
        // use default
      }
    }
    throw new Error(`API Error [${response.status}]: ${errorDetails}`);
  }

  return response.json();
}

export { API_BASE_URL };
