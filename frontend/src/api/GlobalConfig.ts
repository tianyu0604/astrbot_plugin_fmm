// GlobalConfig.ts
// 前端环境配置：通过 Vite 环境变量区分测试版与正式版。

export type ApiEnvironment = 'test' | 'production';

declare global {
  interface Window {
    API_ENV?: ApiEnvironment;
    API_BASE_URL?: string;
  }
}

const viteEnv = ((import.meta as any).env || {}) as Record<string, string | undefined>;
const defaultBase = viteEnv.VITE_FMM_API_BASE || '/fmm-api/api/v1/fmm';

export const ENV_CONFIG: Record<ApiEnvironment, string> = {
  test: viteEnv.VITE_FMM_API_BASE_TEST || defaultBase,
  production: viteEnv.VITE_FMM_API_BASE_PROD || defaultBase,
};

const DEFAULT_ENV: ApiEnvironment =
  viteEnv.VITE_APP_ENV === 'production' ? 'production' : 'test';
const STORAGE_KEY = 'fmm_api_env';

function storedEnvironment(): ApiEnvironment | null {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === 'test' || value === 'production' ? value : null;
  } catch {
    return null;
  }
}

// 环境切换函数
export function switchEnvironment(env: ApiEnvironment) {
  try {
    localStorage.setItem(STORAGE_KEY, env);
  } catch {
    // 忽略无痕模式下不可写的情况
  }
  if (typeof window !== 'undefined') {
    window.API_ENV = env;
    window.API_BASE_URL = ENV_CONFIG[env];
  }
}

// 获取当前环境
export function getCurrentEnvironment(): ApiEnvironment {
  if (typeof window !== 'undefined' && window.API_ENV) {
    return window.API_ENV;
  }
  return storedEnvironment() || DEFAULT_ENV;
}

// 获取API基础URL
export function getApiBaseUrl(): string {
  if (typeof window !== 'undefined' && window.API_ENV) {
    return ENV_CONFIG[window.API_ENV];
  }
  return ENV_CONFIG[getCurrentEnvironment()];
}

// 同步一次全局变量，供仍在使用 window.API_ENV 的旧代码读取
if (typeof window !== 'undefined') {
  window.API_ENV = getCurrentEnvironment();
  window.API_BASE_URL = getApiBaseUrl();
}

export { };
