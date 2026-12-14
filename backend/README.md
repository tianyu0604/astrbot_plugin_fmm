# FMM 基础模块 Python 后端

本目录是 `astrbot_plugin_fmm` 的独立基础 API，只实现 `fmm` Go 后端的三个基础模块：

- 成员档案
- 自定义字段
- 花名册导出

MCP、排班、群同步、AI 工具、上传和发送记录不在本服务范围内。现有 AstrBot 插件入口继续使用 SQLite，不在此处修改。

## 运行

```powershell
cd astrbot_plugin_fmm/backend
python -m pip install -r requirements.txt
$env:ENV = 'dev'
python -m uvicorn fmm_api.main:app --host 0.0.0.0 --port 6664
```

正式环境：

```powershell
$env:ENV = 'prod'
python -m uvicorn fmm_api.main:app --host 0.0.0.0 --port 6665
```

健康检查：

- `GET /healthz`
- `GET /readyz`
- `GET /docs`

## 配置

`configs/dev.yaml` 和 `configs/prod.yaml` 复制自 `fmm`：

- dev：`fmm_system_test` + `fm_info_test`，端口 `6664`，Redis DB `2`
- prod：`fmm_system` + `fm_info`，端口 `6665`，Redis DB `1`

数据库使用现有 fmm MySQL，不导入插件 SQLite 数据。`migrations/` 只用于新环境初始化，不会删除或改写已有表。

本地开发时 Redis 没有密码，`dev.yaml` 中 `redis.password` 留空即可；部署到服务器时按实际 Redis 密码填写。

管理密码来源：

1. `auth.web_password`
2. `FMM_WEB_PASSWORD` 环境变量
3. `auth.password_file`
4. 自动生成 `data/admin_password.txt`

`dev.yaml` 与 `prod.yaml` 的 `auth.web_password` 统一为 `7pRaDeyfznqcFGsYaJyk`，与插件前端联调时无需额外设置；部署时可用 `FMM_WEB_PASSWORD` 覆盖。密码至少 12 位。

登录会话 Cookie 名为 `fmm_base_session`（插件自身使用 `fmm_session`，两个服务在同一域名下也不会互相覆盖），默认 8 小时；会话优先存 Redis，Redis 不可用时回退到进程内存储。

## 接口

统一前缀 `/api/v1/fmm`，响应格式：

```json
{"code": 200, "msg": "成功", "data": null}
```

基础模块接口：

- `POST /login`
- `POST /logout`
- `GET /archive_field/getCustomFields`
- `POST /archive_field/saveChanges`
- `POST /member/batchMembers`
- `GET /member/getMembers`
- `POST /member/updateMember`
- `DELETE /member/member/{id}`
- `POST /member/deleteMember`
- `POST /member/getHistory`
- `GET /export_roster/getExportLists`
- `POST /export_roster/getExportHistoryDetail`
- `POST /export_roster/deleteExportHistory`
- `POST /export_roster/getExportPreview`
- `POST /export_roster/saveExportHistory`
- `GET /export_roster/getUsedOptions`

## 前端对接

`frontend/` 已通过 `src/api/` 适配层对接本服务：

- `getMembers` 在后端分页接口上拉取全量，再转换回页面使用的 `MemberInfo[]`
- 成员系统字段（`memberName/sex/memberState/QQ/memberPhoto` 等）与页面扁平字段按固定字段 ID 双向映射
- `customFields` 以 archive_field 的字段 ID 为键
- 花名册选中的字段 ID 直接使用 fmm 字段 ID，旧的 `name/qq/gender/status/photo` 会自动映射
- 页面登录时会同时登录插件和新后端，两个 Cookie 名称不同、可以并存

前端基础模块请求使用 `/fmm-api/api/v1/fmm`，由 Vite 开发代理或 Nginx 转发到本服务；插件扩展接口仍使用 `/api/v1/fmm`。

同一域名部署时，Nginx 可这样转发（去掉 `/fmm-api` 前缀）：

```nginx
location /fmm-api/ {
    proxy_pass http://127.0.0.1:6665/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

测试环境把 `proxy_pass` 改成 `http://127.0.0.1:6664/`。

## 测试

```bash
cd astrbot_plugin_fmm/backend
python -m pytest tests -q
```

MySQL 集成测试需要可用的 fmm 测试库和 Redis；未配置时只运行不依赖数据库的服务与接口契约测试。
