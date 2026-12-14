// FieldManagementAPI.ts
import { CustomField, FieldType } from '../types/member';
import { request } from './client';
import { filterUiFields } from './fieldMapping';

// 定义操作类型
export type Operation =
    | { opType: 'create'; id: string; name: string; type: FieldType; options?: string[] }
    | { opType: 'update'; id: string; name?: string; type?: FieldType; options?: string[]; action?: 'hide' | 'show' }
    | { opType: 'delete'; id: string; action: 'hide' | 'delete' }
    | { opType: 'reorder'; orders: Array<{ id: string; displayOrder: number }> };

export interface SaveChangesRequest {
    operations: Operation[];
}

export interface SaveChangesResponse {
    code: number;
    msg: string;
    data?: any;
}

export interface GetCustomFieldsResponse {
    code: number;
    msg: string;
    data: {
        customFields: CustomField[];
    };
}

// 获取自定义字段
export async function getCustomFields(): Promise<GetCustomFieldsResponse> {
    const response = await request<GetCustomFieldsResponse>('/archive_field/getCustomFields', {
        method: 'GET',
    });
    return {
        ...response,
        data: { customFields: filterUiFields(response.data.customFields) },
    };
}

// 保存更改
export async function saveChanges(requestData: SaveChangesRequest): Promise<SaveChangesResponse> {
    return request<SaveChangesResponse>('/archive_field/saveChanges', {
        method: 'POST',
        body: JSON.stringify(requestData),
    });
}

// 导出环境切换相关函数
export { switchEnvironment, getCurrentEnvironment } from './GlobalConfig';
