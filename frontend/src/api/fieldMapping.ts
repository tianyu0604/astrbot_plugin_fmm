import { CustomField } from '../types/member';

// fmm 后端把系统字段放在成员对象顶层，archive_field 里则用固定 ID 表示。
export const SYSTEM_FIELD_KEYS: Record<string, string> = {
  '13dacc46-10c6-40e3-8734-6a43fea7bbfc': 'memberId',
  '27ea0d2b-34fa-437a-a8fc-d97a8096f3e9': 'memberName',
  '2b370ca9-5e6f-49dd-b663-d54e1eceb123': 'sex',
  '32259a0d-4195-4116-b204-d0717b9d3c9f': 'memberPhone',
  '343e899d-a3a1-4d94-8ac1-ea701384ac5d': 'memberGroup',
  '3f61d86d-19d6-40fe-9403-4e3fc4ab9bac': 'memberJob',
  '45866246-adf6-4a75-a155-e8475fb4b748': 'memberProfessionalTitle',
  '459c9f6a-7b71-438e-a478-b9ee34b2349b': 'memberRank',
  '476c2837-c990-47c2-a8d7-b9fd541888d8': 'memberFaculty',
  '49cde2b3-49b7-4165-b6ad-b2d70907acc2': 'memberMajor',
  '4e8746e2-b897-4f15-be3a-9cf7f96bb303': 'memberAchi',
  '534491a5-2fdb-4675-9e3c-fdada4d1a751': 'createTime',
  '53df05c7-6cfd-44a7-9286-ed3fc32d1dc7': 'stopTime',
  '569fe059-f6b4-461a-b4ae-aa02fce78ee7': 'memberState',
  '5b37bcc4-d0ef-4e4c-99f6-8b41b228b3d9': 'writeUser',
  '5d24eac6-db75-4b20-aeca-07350cd74e0d': 'infoState',
  '686bf53f-9eea-409c-a037-a5af0de987a1': 'memberPhoto',
  '7515b1ab-b444-4e16-b562-dc99959df8aa': 'memberEmail',
  '76b48819-6771-4c2f-b746-bbf07b2ac9dd': 'codeName',
  '77748819-6771-4c2f-b746-bbf07b2ac999': 'QQ',
  '86b48819-6771-4c2f-b746-bbf07b2ac999': 'memberDepartment',
};

// 页面已有固定的姓名/QQ/性别/状态/照片输入框，字段列表中不再重复展示。
export const HARDCODED_MEMBER_FIELD_IDS = new Set([
  '27ea0d2b-34fa-437a-a8fc-d97a8096f3e9',
  '77748819-6771-4c2f-b746-bbf07b2ac999',
  '2b370ca9-5e6f-49dd-b663-d54e1eceb123',
  '569fe059-f6b4-461a-b4ae-aa02fce78ee7',
  '686bf53f-9eea-409c-a037-a5af0de987a1',
]);

// 旧页面/旧导出记录使用的伪字段 ID。
export const LEGACY_FIELD_IDS: Record<string, string> = {
  name: '27ea0d2b-34fa-437a-a8fc-d97a8096f3e9',
  qq: '77748819-6771-4c2f-b746-bbf07b2ac999',
  gender: '2b370ca9-5e6f-49dd-b663-d54e1eceb123',
  status: '569fe059-f6b4-461a-b4ae-aa02fce78ee7',
  photo: '686bf53f-9eea-409c-a037-a5af0de987a1',
};

const NULLABLE_MEMBER_KEYS = new Set([
  'memberGroup',
  'memberJob',
  'memberProfessionalTitle',
  'memberAchi',
  'stopTime',
  'memberPhoto',
  'codeName',
]);

export function toBackendFieldId(fieldId: string): string {
  return LEGACY_FIELD_IDS[fieldId] || fieldId;
}

export function filterUiFields(fields: CustomField[]): CustomField[] {
  return fields.filter(field => !HARDCODED_MEMBER_FIELD_IDS.has(field.id));
}

function scalar(value: any): string {
  if (value === undefined || value === null) return '';
  if (Array.isArray(value)) return value.length > 0 ? String(value[0]) : '';
  return String(value);
}

export function memberPayloadToFlat(payload: Record<string, any>): Record<string, any> {
  const flat: Record<string, any> = {};
  for (const [fieldId, key] of Object.entries(SYSTEM_FIELD_KEYS)) {
    if (HARDCODED_MEMBER_FIELD_IDS.has(fieldId)) continue;
    const value = payload[key];
    if (value !== undefined && value !== null && value !== '') {
      flat[fieldId] = value;
    }
  }

  const custom = payload.customFields;
  if (custom && typeof custom === 'object') {
    for (const [fieldId, value] of Object.entries(custom)) {
      const systemKey = SYSTEM_FIELD_KEYS[fieldId];
      if (!systemKey) {
        flat[fieldId] = value;
      } else if (!HARDCODED_MEMBER_FIELD_IDS.has(fieldId) && flat[fieldId] === undefined) {
        flat[fieldId] = value;
      }
    }
  }
  return flat;
}

function systemValue(key: string, value: any): any {
  if (key === 'memberPhoto') {
    const text = scalar(value);
    return text || null;
  }
  if (value === undefined || value === null) {
    return NULLABLE_MEMBER_KEYS.has(key) ? null : '';
  }
  if (key === 'stopTime' && Array.isArray(value)) {
    return scalar(value) || null;
  }
  const text = scalar(value);
  if (!text && NULLABLE_MEMBER_KEYS.has(key)) return null;
  return text;
}

function customValue(value: any): any {
  if (value === undefined) return '';
  if (Array.isArray(value)) return value;
  if (typeof value === 'number') return value;
  if (value === null) return '';
  return value;
}

export interface FlatMemberInput {
  name?: string;
  gender?: string;
  status?: string;
  qq?: string;
  photo?: string | string[];
  customFields?: Record<string, any>;
}

export function flatMemberToBackend(input: FlatMemberInput): Record<string, any> {
  const payload: Record<string, any> = {};

  if (input.name !== undefined) payload.memberName = input.name;
  if (input.gender !== undefined) payload.sex = input.gender;
  if (input.status !== undefined) payload.memberState = input.status;
  if (input.qq !== undefined) payload.QQ = input.qq;
  if (input.photo !== undefined) {
    const photo = Array.isArray(input.photo) ? input.photo[0] : input.photo;
    payload.memberPhoto = photo || null;
  }

  const customFields: Record<string, any> = {};
  for (const [fieldId, value] of Object.entries(input.customFields || {})) {
    if (fieldId === 'name') {
      if (payload.memberName === undefined) payload.memberName = scalar(value);
      continue;
    }
    if (fieldId === 'qq') {
      if (payload.QQ === undefined) payload.QQ = scalar(value);
      continue;
    }
    if (fieldId === 'gender') {
      if (payload.sex === undefined) payload.sex = scalar(value);
      continue;
    }
    if (fieldId === 'status') {
      if (payload.memberState === undefined) payload.memberState = scalar(value);
      continue;
    }
    if (fieldId === 'photo') {
      if (payload.memberPhoto === undefined) {
        const photo = scalar(value);
        payload.memberPhoto = photo || null;
      }
      continue;
    }
    const key = SYSTEM_FIELD_KEYS[fieldId];
    if (!key) {
      customFields[fieldId] = customValue(value);
      continue;
    }
    if (HARDCODED_MEMBER_FIELD_IDS.has(fieldId) && payload[key] !== undefined) continue;
    if (payload[key] === undefined) payload[key] = systemValue(key, value);
  }
  payload.customFields = customFields;
  return payload;
}
