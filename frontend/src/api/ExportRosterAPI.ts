// ExportRosterAPI.ts
import { request } from './client';

// 定义获取已使用选项的响应类型
export interface GetUsedOptionsResponse {
    code: number;
    msg: string;
    data?: any;
}

// 获取已使用的选项
export async function getUsedOptions(): Promise<GetUsedOptionsResponse> {
    return request<GetUsedOptionsResponse>('/export_roster/getUsedOptions', {
        method: 'GET',
    });
}
