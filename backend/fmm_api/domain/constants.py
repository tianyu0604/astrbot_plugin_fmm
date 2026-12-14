API_PREFIX = "/api/v1/fmm"

SPECIAL_FIELDS = {
    "5cfce2fa-552f-4759-8f87-56b207637a22": 1,
    "23dacc46-10c6-40e3-8734-6a43fea7bbfc": 1,
    "2b370ca9-5e6f-49dd-b663-d54e1eceb122": 1,
}

SPECIAL_ORDERS = {
    "5cfce2fa-552f-4759-8f87-56b207637a22": 1,
    "23dacc46-10c6-40e3-8734-6a43fea7bbfc": 2,
    "2b370ca9-5e6f-49dd-b663-d54e1eceb122": 3,
}

SYSTEM_FIELD_COLUMNS = {
    "13dacc46-10c6-40e3-8734-6a43fea7bbfc": "member_id",
    "27ea0d2b-34fa-437a-a8fc-d97a8096f3e9": "member_name",
    "2b370ca9-5e6f-49dd-b663-d54e1eceb123": "sex",
    "32259a0d-4195-4116-b204-d0717b9d3c9f": "member_phone",
    "343e899d-a3a1-4d94-8ac1-ea701384ac5d": "member_group",
    "3f61d86d-19d6-40fe-9403-4e3fc4ab9bac": "member_job",
    "45866246-adf6-4a75-a155-e8475fb4b748": "member_professional_title",
    "459c9f6a-7b71-438e-a478-b9ee34b2349b": "member_rank",
    "476c2837-c990-47c2-a8d7-b9fd541888d8": "member_faculty",
    "49cde2b3-49b7-4165-b6ad-b2d70907acc2": "member_major",
    "4e8746e2-b897-4f15-be3a-9cf7f96bb303": "member_achi",
    "534491a5-2fdb-4675-9e3c-fdada4d1a751": "create_time",
    "53df05c7-6cfd-44a7-9286-ed3fc32d1dc7": "stop_time",
    "569fe059-f6b4-461a-b4ae-aa02fce78ee7": "member_state",
    "5b37bcc4-d0ef-4e4c-99f6-8b41b228b3d9": "write_user",
    "5d24eac6-db75-4b20-aeca-07350cd74e0d": "info_state",
    "686bf53f-9eea-409c-a037-a5af0de987a1": "member_photo",
    "7515b1ab-b444-4e16-b562-dc99959df8aa": "member_email",
    "76b48819-6771-4c2f-b746-bbf07b2ac9dd": "code_name",
    "77748819-6771-4c2f-b746-bbf07b2ac999": "QQ",
    "86b48819-6771-4c2f-b746-bbf07b2ac999": "member_department",
}

SUPPORTED_FIELD_TYPES = {
    "text": "自由文本",
    "radio": "单选文本",
    "date": "日期",
    "number": "数字",
    "images": "图片相册",
}

MEMBER_REQUIRED = (
    "memberId",
    "memberName",
    "sex",
    "memberPhone",
    "memberDepartment",
    "memberRank",
    "memberFaculty",
    "memberMajor",
    "createTime",
    "memberState",
    "writeUser",
    "infoState",
    "memberEmail",
    "QQ",
)

MEMBER_LIMITS = {
    "memberId": 8,
    "memberName": 7,
    "sex": 255,
    "memberPhone": 11,
    "memberDepartment": 20,
    "memberGroup": 20,
    "memberJob": 50,
    "memberProfessionalTitle": 10,
    "memberRank": 5,
    "memberFaculty": 20,
    "memberMajor": 20,
    "memberAchi": 500,
    "createTime": 20,
    "stopTime": 20,
    "writeUser": 8,
    "memberPhoto": 100,
    "memberEmail": 30,
    "codeName": 255,
    "QQ": 255,
}

NULLABLE_MEMBER_FIELDS = {
    "memberGroup",
    "memberJob",
    "memberProfessionalTitle",
    "memberAchi",
    "stopTime",
    "memberPhoto",
    "codeName",
}

STATUS_FIELD_DELETIONS = {
    "劝退": ("2b370ca9-5e6f-49dd-b663-d54e1eceb122",),
    "光荣退休": (
        "5cfce2fa-552f-4759-8f87-56b207637a22",
        "23dacc46-10c6-40e3-8734-6a43fea7bbfc",
    ),
    "在职": (
        "5cfce2fa-552f-4759-8f87-56b207637a22",
        "23dacc46-10c6-40e3-8734-6a43fea7bbfc",
        "2b370ca9-5e6f-49dd-b663-d54e1eceb122",
    ),
}

DEFAULT_MEMBER_PASSWORD = "5c4ba54bf9dbb3253227fc94491d4c02"

DEFAULT_EXPORT_FIELDS = (
    "27ea0d2b-34fa-437a-a8fc-d97a8096f3e9",
    "13dacc46-10c6-40e3-8734-6a43fea7bbfc",
)

MEMBER_JSON_KEYS = (
    "memberId",
    "memberName",
    "sex",
    "memberPhone",
    "memberDepartment",
    "memberGroup",
    "memberJob",
    "memberProfessionalTitle",
    "memberRank",
    "memberFaculty",
    "memberMajor",
    "memberAchi",
    "createTime",
    "stopTime",
    "memberState",
    "writeUser",
    "infoState",
    "memberPhoto",
    "memberEmail",
    "codeName",
    "QQ",
)
