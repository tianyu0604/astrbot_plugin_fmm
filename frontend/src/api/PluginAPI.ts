import { Member, CustomField } from '../types/member';

export interface Rule {
  id: string; name: string; platform_id: string; group_id: string; time: string;
  weekdays: number[]; pool: string[]; count: number; start_date: string;
  message: string; enabled: boolean; cursor: number; revision: number;
  next_members?: string[]; selection_error?: string; blocked?: boolean;
}
export interface Run {
  id: string; rule_id: string; day: string; kind: 'test' | 'scheduled';
  status: 'sending' | 'sent' | 'failed' | 'unknown' | 'skipped';
  error: string; created_at: string; message_id: string | null;
  snapshot: { rule: Rule; members: Member[]; text: string };
}
export interface PluginState {
  members: Member[]; fields: CustomField[]; rules: Rule[]; logs: Run[];
  platforms: { id: string; name: string }[]; server_time: string;
}
export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}
/** AstrBot 插件服务（默认 8765）没有部署或反代未配置时抛出，页面据此降级为基础模块模式。 */
export class PluginUnavailableError extends Error {
  constructor() { super('AstrBot 插件服务未部署或不可用'); }
}
const PLUGIN_BASE = '/api/v1/fmm';

function isPluginPayload(data: unknown): boolean {
  return !!data && typeof data === 'object' && typeof (data as { code?: unknown }).code === 'number';
}

/** 探测插件服务是否在线：反代没配 /api/v1/fmm 时会回落到 index.html，所以要校验返回的是带 code 的 JSON。 */
export async function probePlugin(): Promise<boolean> {
  try {
    const response = await fetch(`${PLUGIN_BASE}/state`, { credentials: 'same-origin' });
    if (response.status !== 200 && response.status !== 401) return false;
    return isPluginPayload(await response.json().catch(() => null));
  } catch {
    return false;
  }
}

export async function api<T = unknown>(path: string, method = 'GET', body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${PLUGIN_BASE}${path}`, {
      method, credentials: 'same-origin',
      headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new PluginUnavailableError();
  }
  const data = await response.json().catch(() => null);
  if (!isPluginPayload(data)) throw new PluginUnavailableError();
  const payload = data as { code: number; msg?: string; data?: T };
  if (!response.ok || payload.code !== 200) {
    // 插件会话失效只降级插件功能，不能连带退出基础模块的登录态，所以这里不派发 fmm-session-expired
    throw new ApiError(payload.msg || '请求失败', response.status);
  }
  return payload.data as T;
}
