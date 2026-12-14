// MemberAPI.ts
import { request } from './client';
import { flatMemberToBackend, memberPayloadToFlat, toBackendFieldId } from './fieldMapping';

// 定义接口返回的数据类型
export interface MemberInfo {
    createTime: string;
    customFields: Record<string, any>;
    gender: string;
    id: string;
    name: string;
    qq: string;
    photo: string[];
    status: string;
    updateTime: string | null;
}

export interface GetMembersResponse {
    code: number;
    msg: string;
    data: MemberInfo[];
}

interface MemberPagePayload {
    members: Array<Record<string, any>>;
    page: number;
    pageSize: number;
    total: number;
    totalPages: number;
}

function toMemberInfo(member: Record<string, any>): MemberInfo {
    return {
        id: String(member.memberId || ''),
        name: String(member.memberName || ''),
        gender: String(member.sex || '未知'),
        status: String(member.memberState || '在职'),
        qq: String(member.QQ || ''),
        photo: member.memberPhoto ? [String(member.memberPhoto)] : [],
        customFields: memberPayloadToFlat(member),
        createTime: String(member.createTime || ''),
        updateTime: null,
    };
}

// 获取成员列表（后端分页，这里一次性取全量，保持页面原有用法）
export async function getMembers(): Promise<GetMembersResponse> {
    const pageSize = 200;
    const members: Record<string, any>[] = [];
    let page = 1;
    let totalPages = 1;

    do {
        const response = await request<{ code: number; msg: string; data: MemberPagePayload }>(
            `/member/getMembers?page=${page}&pageSize=${pageSize}`
        );
        const data = response.data;
        members.push(...(data.members || []));
        totalPages = Number(data.totalPages || 1);
        page += 1;
    } while (page <= totalPages);

    return { code: 200, msg: '查询成功', data: members.map(toMemberInfo) };
}

// 定义批量添加成员的请求和响应类型
export interface BatchMembersRequest {
    members: {
        name: string;
        gender: string;
        status: string;
        photo: string[];
        customFields: Record<string, any>;
    }[];
}

export interface BatchMembersResponse {
    code: number;
    msg: string;
    data?: any;
}

// 批量添加成员
export async function batchMembers(requestData: BatchMembersRequest): Promise<BatchMembersResponse> {
    const members = (requestData.members || []).map(member => flatMemberToBackend({
        name: member.name,
        gender: member.gender,
        status: member.status,
        qq: (member as any).qq,
        photo: member.photo,
        customFields: member.customFields,
    }));
    return request<BatchMembersResponse>('/member/batchMembers', {
        method: 'POST',
        body: JSON.stringify({ members }),
    });
}

// 定义更新成员的请求类型
export interface UpdateMemberRequest {
    id: string;
    updateDate: {
        name: string;
        gender: string;
        status: string;
        photo: string[];
        customFields: Record<string, any>;
    };
    reason: string;
}

export interface UpdateMemberResponse {
    code: number;
    msg: string;
    data?: any;
}

// 更新成员信息
export async function updateMember(requestData: UpdateMemberRequest): Promise<UpdateMemberResponse> {
    const updateDate = requestData.updateDate;
    const payload = flatMemberToBackend({
        name: updateDate.name,
        gender: updateDate.gender,
        status: updateDate.status,
        qq: (updateDate as any).qq,
        photo: updateDate.photo,
        customFields: updateDate.customFields,
    });
    // 团队籍号是成员主键，后端不允许修改；编辑表单里始终会带上它，这里需要剔除
    delete payload.memberId;
    return request<UpdateMemberResponse>('/member/updateMember', {
        method: 'POST',
        body: JSON.stringify({
            id: requestData.id,
            updateDate: payload,
            reason: requestData.reason,
        }),
    });
}

// 定义查询修改记录的请求类型
export interface GetHistoryRequest {
    id: string;
}

export interface GetHistoryResponse {
    code: number;
    msg: string;
    data: {
        afterDate: Record<string, any>;
        beforeDate: Record<string, any>;
        id: string;
        memberId: string;
        reason: string;
        updateTime: string;
    }[];
}

// 查询修改记录
export async function getHistory(requestData: GetHistoryRequest): Promise<GetHistoryResponse> {
    return request<GetHistoryResponse>('/member/getHistory', {
        method: 'POST',
        body: JSON.stringify(requestData),
    });
}

function mapExportRequest<T extends {
    selectedFields?: string[];
    sortRules?: Array<{ field: string; order: string }>;
}>(requestData: T): T {
    return {
        ...requestData,
        selectedFields: (requestData.selectedFields || []).map(toBackendFieldId),
        sortRules: (requestData.sortRules || []).map(rule => ({
            ...rule,
            field: toBackendFieldId(rule.field),
        })),
    };
}

// 导出花名册相关接口
export interface GetExportPreviewRequest {
    filter: {
        gender?: string[];
        status?: string[];
        customFields?: Record<string, string[]>;
    };
    selectedFields: string[];
    sortRules: Array<{
        field: string;
        order: 'ASC' | 'DESC';
    }>;
}

export interface GetExportPreviewResponse {
    code: number;
    msg: string;
    data?: {
        members: any[];
        total: number;
    };
}

export async function getExportPreview(requestData: GetExportPreviewRequest): Promise<GetExportPreviewResponse> {
    return request<GetExportPreviewResponse>('/export_roster/getExportPreview', {
        method: 'POST',
        body: JSON.stringify(mapExportRequest(requestData)),
    });
}

export interface SaveExportHistoryRequest {
    title: string;
    filter: {
        gender?: string[];
        status?: string[];
        customFields?: Record<string, string[]>;
    };
    selectedFields: string[];
    sortRules: Array<{
        field: string;
        order: 'ASC' | 'DESC';
    }>;
}

export interface SaveExportHistoryResponse {
    code: number;
    msg: string;
    data?: any;
}

export async function saveExportHistory(requestData: SaveExportHistoryRequest): Promise<SaveExportHistoryResponse> {
    return request<SaveExportHistoryResponse>('/export_roster/saveExportHistory', {
        method: 'POST',
        body: JSON.stringify(mapExportRequest(requestData)),
    });
}

export interface GetExportListsResponse {
    code: number;
    msg: string;
    data: Array<{
        id: string;
        title: string;
        createTime: string;
        fieldCount: number;
        ruleCount: number;
    }>;
}

export async function getExportLists(): Promise<GetExportListsResponse> {
    return request<GetExportListsResponse>('/export_roster/getExportLists', {
        method: 'GET',
    });
}

export interface GetExportHistoryDetailRequest {
    id: string;
}

export interface GetExportHistoryDetailResponse {
    code: number;
    msg: string;
    data?: {
        id: string;
        title: string;
        createTime: string;
        deletedTime: string | null;
        isDeleted: boolean;
        filter: {
            gender: string[];
            status: string[];
            customFields: Record<string, string[]>;
        };
        selectedFields: string[];
        sortRules: Array<{
            field: string;
            order: 'ASC' | 'DESC';
        }>;
        exportPreview?: {
            members: any[];
            total: number;
        };
    };
}

export async function getExportHistoryDetail(requestData: GetExportHistoryDetailRequest): Promise<GetExportHistoryDetailResponse> {
    const response = await request<GetExportHistoryDetailResponse>('/export_roster/getExportHistoryDetail', {
        method: 'POST',
        body: JSON.stringify(requestData),
    });
    if (response.data) {
        response.data.selectedFields = (response.data.selectedFields || []).map(toBackendFieldId);
        response.data.sortRules = (response.data.sortRules || []).map(rule => ({
            ...rule,
            field: toBackendFieldId(rule.field),
        }));
    }
    return response;
}

export interface DeleteExportHistoryRequest {
    id: string;
}

export interface DeleteExportHistoryResponse {
    code: number;
    msg: string;
    data?: any;
}

export async function deleteExportHistory(requestData: DeleteExportHistoryRequest): Promise<DeleteExportHistoryResponse> {
    return request<DeleteExportHistoryResponse>('/export_roster/deleteExportHistory', {
        method: 'POST',
        body: JSON.stringify(requestData),
    });
}

export interface GetUsedOptionsResponse {
    code: number;
    msg: string;
    data?: Array<{
        id: string;
        name: string;
        options: string[];
    }>;
}

export async function getUsedOptions(): Promise<GetUsedOptionsResponse> {
    return request<GetUsedOptionsResponse>('/export_roster/getUsedOptions', {
        method: 'GET',
    });
}
