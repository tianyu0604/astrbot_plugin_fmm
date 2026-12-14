# Member Profile Management System

## 运行

```bash
npm install
npm run dev        # 测试环境，前端 4108 -> 基础后端 6664、插件 8765
npm run dev:prod   # 正式环境模式，前端 4109，基础后端代理到 6665
```

端口约定：测试版（`dev` / `build:stage` / `preview:stage`）固定 4108，正式版（`dev:prod` / `preview`）固定 4109；端口被占用时直接报错，不会自动换端口。

## 构建

```bash
npm run build:stage   # 测试版，输出到 ../web-test
npm run build:prod    # 正式版，输出到 ../web
npm run build         # 等同于 build:prod
```

本地预览构建产物：

```bash
npm run preview:stage   # 测试版，4108
npm run preview         # 正式版，4109
```

`web/` 是 AstrBot 插件默认识别的静态目录；测试版单独输出到 `web-test/`，便于两套环境并存。

## 环境变量

Vite 按模式读取 `.env.development` / `.env.staging` / `.env.production`：

- `VITE_APP_ENV`：`test` 或 `production`
- `VITE_FMM_API_BASE`：基础模块接口前缀，默认 `/fmm-api/api/v1/fmm`
- `VITE_FMM_API_ORIGIN`：开发服务器代理目标，测试 `http://127.0.0.1:6664`，正式 `http://127.0.0.1:6665`

基础模块请求走 `/fmm-api`，开发时由 Vite 转发到新的 Python 后端；插件扩展接口继续走 `/api/v1/fmm`，转发到 8765。生产环境由 Nginx 把 `/fmm-api/` 转发到对应后端，示例见 `backend/README.md`。

## 登录

页面登录会同时登录插件后端和新基础后端，两个服务需要使用相同的管理密码，但 Cookie 名不同（`fmm_session` 与 `fmm_base_session`），不会互相覆盖。

成员档案列表默认每页 24 条，可切换 12/24/48 条；搜索和筛选会自动回到第一页。

本地联调可这样启动插件预览服务（密码与 `backend/configs/dev.yaml` 的 `auth.web_password` 一致）：

```powershell
$env:FMM_WEB_PASSWORD = '7pRaDeyfznqcFGsYaJyk'
python -m astrbot_plugin_fmm.dev --port 8765
```
