import { getApiBaseUrl } from './GlobalConfig';

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

export async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${getApiBaseUrl()}${endpoint}`;
  const config: RequestInit = {
    ...options,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
  };

  const response = await fetch(url, config);
  let data: any = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok || !data || data.code !== 200) {
    if (response.status === 401 && endpoint !== '/login') {
      window.dispatchEvent(new Event('fmm-session-expired'));
    }
    throw new ApiError(data?.msg || `请求失败（HTTP ${response.status}）`, response.status);
  }
  return data as T;
}

export async function login(password: string): Promise<void> {
  await request('/login', {
    method: 'POST',
    body: JSON.stringify({ password }),
  });
}

export async function logout(): Promise<void> {
  await request('/logout', { method: 'POST', body: JSON.stringify({}) });
}
