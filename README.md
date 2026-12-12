# 学生成绩管理系统

本项目采用前后端分离架构：FastAPI + SQLAlchemy + MySQL 后端，Vue 3 + Vite + Axios + Bootstrap 前端。本地提供**开发环境**和**模拟线上环境**，两套环境使用独立数据库，数据互不影响。

默认管理员为 `admin`，密码为 `Admin@123`，数据库中只保存 bcrypt 哈希。

## 1. 两套本地环境

| 环境 | 用途 | 前端地址 | 后端地址 | 数据库 |
|---|---|---|---|---|
| 开发环境 | 写代码、热重载、调试、自测 | `http://127.0.0.1:5173` | `http://127.0.0.1:8000` | 独立容器 `student-management-dev-mysql`，宿主机端口 `3306` |
| 模拟线上环境 | 构建、部署、验收、回归测试 | `http://127.0.0.1:8080` | 仅容器网络内访问 `8000` | Compose 独立 MySQL，宿主机端口 `13307` |

模拟线上环境由 Docker Compose 编排 Nginx、FastAPI 和 MySQL。Nginx 提供前端静态文件，并将 `/api` 请求反向代理到后端；后端关闭热重载。**模拟线上环境只部署已经提交到 Git 的代码，不直接发布未提交的本地修改。**

## 2. 目录结构

```text
student_Repository/
├── backend/
│   ├── Dockerfile
│   ├── main.py
│   ├── requirements.txt
│   ├── sql/init.sql
│   └── app/
│       ├── config.py
│       ├── database.py
│       ├── core/              # 异常、安全与统一响应
│       ├── models/            # SQLAlchemy ORM
│       ├── schemas/           # Pydantic 请求与响应模型
│       ├── repositories/      # SQL、事务与数据访问
│       ├── services/          # 唯一性、排序白名单、总分等业务规则
│       └── routers/           # 参数接收、路由与统一响应
├── frontend/
│   ├── Dockerfile             # Vite 构建 + Nginx 运行镜像
│   ├── nginx.conf             # 静态资源与 /api 反向代理
│   ├── index.html             # Vite 入口
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   ├── public/
│   ├── css/style.css
│   └── src/
│       ├── main.js
│       ├── App.vue
│       ├── router/            # Vue Router 路由
│       ├── layouts/           # 页面布局
│       ├── views/             # 登录、注册、首页、学生、老师页面
│       ├── components/        # 公共组件
│       ├── services/          # Axios 与本地登录状态
│       └── utils/             # UI 工具
├── compose.yaml               # 模拟线上环境编排
├── .gitignore
└── README.md
```

当前 Vue 应用入口为 `frontend/index.html` 和 `frontend/src/main.js`，页面代码集中在 `frontend/src/views/`。

## 3. 准备开发环境

### 3.1 安装基础工具

- Docker Desktop，并确保 Docker 已启动。
- Python 3.10 或更高版本，推荐 Python 3.12。
- Node.js 20 或更高版本，以及 npm。
- Git。

所有命令均从当前项目目录执行：

```bash
cd /Users/a/Documents/student_Repository
```

### 3.2 启动开发数据库

开发环境使用独立的 MySQL 8.4 容器，不依赖模拟线上数据库，也不要求在本机另外安装 MySQL。

如果容器已经存在，直接启动：

```bash
docker start student-management-dev-mysql
```

首次创建容器时执行：

```bash
cd /Users/a/Documents/student_Repository
docker run -d \
  --name student-management-dev-mysql \
  --restart unless-stopped \
  -p 127.0.0.1:3306:3306 \
  -e MYSQL_ROOT_PASSWORD=123456 \
  -v student-management-dev-mysql-data:/var/lib/mysql \
  -v "$PWD/backend/sql/init.sql:/docker-entrypoint-initdb.d/01-init.sql:ro" \
  mysql:8.4
```

`init.sql` 会创建 `student_management` 数据库、`users`、`students`、`teachers` 三张表以及初始管理员。初始化脚本只会在 MySQL 数据卷为空时自动执行；修改脚本不会自动修改已有数据表。

后端默认连接地址与上述开发容器一致：

```text
mysql+pymysql://root:123456@127.0.0.1:3306/student_management?charset=utf8mb4
```

如果需要连接其他 MySQL，在启动后端前设置环境变量即可，无需修改代码。密码包含 `@`、`:`、`/` 等字符时，需要先进行 URL 编码。

```bash
export DATABASE_URL='mysql+pymysql://用户名:密码@127.0.0.1:3306/student_management?charset=utf8mb4'
```

### 3.3 启动开发后端

打开第一个终端：

```bash
cd /Users/a/Documents/student_Repository/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

已有虚拟环境并完成依赖安装后，日常只需：

```bash
cd /Users/a/Documents/student_Repository/backend
source .venv/bin/activate
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

启动后可访问：

- 接口根地址：`http://127.0.0.1:8000/api`
- Swagger 文档：`http://127.0.0.1:8000/docs`

项目目录被移动或重命名后，如果虚拟环境脚本报 `bad interpreter`，使用上述 `python -m uvicorn` 方式启动；仍无法使用时，删除 `.venv` 并重新创建。

### 3.4 启动开发前端

打开第二个终端：

```bash
cd /Users/a/Documents/student_Repository/frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

`npm ci` 在首次安装或 `package-lock.json` 变化后执行，日常启动只需 `npm run dev -- --host 127.0.0.1 --port 5173`。

浏览器打开 `http://127.0.0.1:5173/login`，使用 `admin / Admin@123` 登录。Vite 和 Uvicorn 均已启用热重载，修改代码后即可在开发环境自测。

开发前端默认请求 `http://127.0.0.1:8000/api`，配置位于 `frontend/src/services/api.js`，也可以通过 `VITE_API_BASE_URL` 环境变量覆盖。登录状态只在 localStorage 中保存用户基本信息，不保存密码；当前项目未签发 token。

## 4. 编码与开发自测

日常按以下顺序操作：

1. 修改 `backend/` 或 `frontend/src/` 中的代码。
2. 在 `http://127.0.0.1:5173` 验证页面和交互。
3. 在 `http://127.0.0.1:8000/docs` 验证后端接口、参数和异常响应。
4. 执行前端生产构建检查：

```bash
cd /Users/a/Documents/student_Repository/frontend
npm run build
```

5. 按测试范围检查注册、登录、学生和老师的新增、查询、搜索、排序、分页、编辑、单条删除、批量删除，以及首页统计。
6. 检查空数据、必填项、错误分数、重复学号/工号、错误密码和接口异常等边界场景。
7. 需要验证隔离性时，在开发库新增一条测试数据，确认模拟线上环境不会出现该数据。

当前项目未配置自动化测试脚本，`npm run build` 只用于验证前端能否完成生产构建，不能替代功能测试和接口测试。

## 5. 提交准备部署的代码

完成开发自测后，先检查变更：

```bash
cd /Users/a/Documents/student_Repository
git status
git diff
```

将需要发布的项目文件加入 Git 并提交：

```bash
git add .gitignore README.md compose.yaml backend frontend
git diff --cached
git commit -m "feat: 完成本次功能与测试"
```

如果仓库尚无任何提交，上述命令会创建首个代码基线。后续每次部署前也要重新提交本次变更。

提交后再次执行 `git status --short`。部署前该命令应没有输出，表示没有未提交或未跟踪的文件；无需入库的缓存或工具产物应先加入 `.gitignore`。只有确认工作区干净、部署内容均已提交后，才进入模拟线上部署步骤。

## 6. 部署模拟线上环境

### 6.1 构建并启动

先启动 Docker Desktop，然后执行：

```bash
cd /Users/a/Documents/student_Repository
docker compose up -d --build
```

该命令会构建后端镜像、执行前端 `npm run build`、启动独立 MySQL，并通过 Nginx 发布到 `8080` 端口。

检查容器状态和日志：

```bash
docker compose ps
docker compose logs --tail=100 backend frontend mysql
```

持续跟踪日志时使用：

```bash
docker compose logs -f
```

### 6.2 部署后冒烟测试

浏览器打开 `http://127.0.0.1:8080/login`，使用 `admin / Admin@123` 登录，然后检查：

1. 首页统计数据和各科目图表是否正常显示。
2. 学生、老师列表是否可以查询、搜索、排序和翻页。
3. 新增、编辑、删除及批量删除是否正常，刷新页面后数据是否仍存在。
4. 非法输入、重复数据和错误密码是否有正确提示。
5. 浏览器开发者工具中是否存在接口、静态资源或 JavaScript 错误。

也可以通过 Nginx 验证登录接口：

```bash
curl -X POST 'http://127.0.0.1:8080/api/auth/login' \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"Admin@123"}'
```

模拟线上后端没有直接映射到宿主机，页面和接口统一通过 `8080` 访问。开发文档 `http://127.0.0.1:8000/docs` 不属于模拟线上入口。

### 6.3 连接模拟线上数据库

可使用 Navicat、DataGrip 等客户端连接：

| 配置 | 值 |
|---|---|
| 主机 | `127.0.0.1` |
| 端口 | `13307` |
| 数据库 | `student_management` |
| 用户名 | `student` |
| 密码 | `student123` |

该数据库与开发环境的 `3306` 数据库完全独立。模拟线上数据保存在 Compose 的 `mysql_data` 数据卷中，普通停止或重启容器不会清空数据。

## 7. 日常发布、停止与重置

每次发布新版本都执行同一闭环：

```text
开发修改 → 开发自测 → 前端构建检查 → Git 提交 → 确认无待发布改动 → docker compose up -d --build → 模拟线上验收
```

停止模拟线上环境但保留数据库：

```bash
cd /Users/a/Documents/student_Repository
docker compose down
```

重新启动已构建的服务：

```bash
docker compose up -d
```

代码变化后必须重新使用 `docker compose up -d --build`，不能只重启旧容器。

如需通过新提交撤销一次问题发布：

```bash
git revert <问题提交的commit-id>
docker compose up -d --build
```

如需清空模拟线上数据库并重新执行初始化脚本：

```bash
docker compose down -v
docker compose up -d --build
```

**注意：`docker compose down -v` 会永久删除模拟线上 MySQL 数据卷，只能在确认测试数据不再需要时执行。它不会删除开发数据库。**

## 8. 统一响应与通用参数

成功响应：

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

失败响应保持相同结构，例如：

```json
{
  "code": 409,
  "message": "学号已存在",
  "data": {}
}
```

分页列表通用查询参数：

| 参数 | 默认值 | 说明 |
|---|---:|---|
| page | 1 | 页码，从 1 开始 |
| page_size | 10 | 每页条数，范围 1–100 |
| keyword | 空字符串 | 学生匹配姓名/学号，老师匹配姓名/工号 |
| sort_field | id | 动态排序字段，后端白名单校验 |
| order | desc | `asc` 或 `desc` |

学生排序字段：`id`、`student_no`、`name`、`math`、`english`、`chinese`、`total_score`、`created_at`。

老师排序字段：`id`、`teacher_no`、`name`、`subject`、`phone`、`created_at`。

分页响应中的 `data`：

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 10
}
```

## 9. 接口清单与请求示例

以下示例默认使用开发后端 `http://127.0.0.1:8000`，请求体的 `Content-Type` 均为 `application/json`。测试模拟线上环境时，将 URL 中的 `http://127.0.0.1:8000` 替换为 `http://127.0.0.1:8080` 即可。

### 9.1 用户注册

`POST /api/auth/register`

```bash
curl -X POST 'http://127.0.0.1:8000/api/auth/register' \
  -H 'Content-Type: application/json' \
  -d '{"username":"teacher01","password":"Admin@123"}'
```

用户名最长 50 个字符。密码最长 72 个字符，且 UTF-8 编码后不能超过 72 字节。

### 9.2 用户登录

`POST /api/auth/login`

```bash
curl -X POST 'http://127.0.0.1:8000/api/auth/login' \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"Admin@123"}'
```

登录成功的 `data`：

```json
{
  "id": 1,
  "username": "admin",
  "created_at": "2026-12-12T10:00:00"
}
```

### 9.3 学生分页、搜索与排序

`GET /api/students`

```bash
curl --get 'http://127.0.0.1:8000/api/students' \
  --data-urlencode 'page=1' \
  --data-urlencode 'page_size=10' \
  --data-urlencode 'keyword=张' \
  --data-urlencode 'sort_field=total_score' \
  --data-urlencode 'order=desc'
```

### 9.4 查询单个学生

`GET /api/students/{id}`

```bash
curl 'http://127.0.0.1:8000/api/students/1'
```

### 9.5 新增学生

`POST /api/students`

```bash
curl -X POST 'http://127.0.0.1:8000/api/students' \
  -H 'Content-Type: application/json' \
  -d '{"student_no":"S2026001","name":"张三","math":90,"english":85.5,"chinese":88}'
```

总分由后端计算，本例返回的 `total_score` 为 `263.5`。

### 9.6 更新学生

`PUT /api/students/{id}`

```bash
curl -X PUT 'http://127.0.0.1:8000/api/students/1' \
  -H 'Content-Type: application/json' \
  -d '{"student_no":"S2026001","name":"张三","math":95,"english":90,"chinese":92}'
```

更新时会重新计算总分。

### 9.7 删除单个学生

`DELETE /api/students/{id}`

```bash
curl -X DELETE 'http://127.0.0.1:8000/api/students/1'
```

### 9.8 批量删除学生

`DELETE /api/students/batch`

```bash
curl -X DELETE 'http://127.0.0.1:8000/api/students/batch' \
  -H 'Content-Type: application/json' \
  -d '{"ids":[1,2,3]}'
```

返回 `data.deleted_count` 表示实际删除数量，重复 ID 会先去重。

### 9.9 学生成绩统计

`GET /api/students/stats`

```bash
curl 'http://127.0.0.1:8000/api/students/stats'
```

返回示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "average_score": 87.83,
    "highest_score": 100,
    "lowest_score": 55,
    "pass_count": 8,
    "total_students": 10
  }
}
```

统计口径：

- `average_score`：所有学生、所有单科成绩的平均分。
- `highest_score`：所有单科成绩中的最高分。
- `lowest_score`：所有单科成绩中的最低分。
- `pass_count`：数学、英语、语文均达到 60 分的学生人数。
- `total_students`：学生总数；空表时所有统计值均为 0。

### 9.10 老师分页、搜索与排序

`GET /api/teachers`

```bash
curl --get 'http://127.0.0.1:8000/api/teachers' \
  --data-urlencode 'page=1' \
  --data-urlencode 'page_size=10' \
  --data-urlencode 'keyword=李' \
  --data-urlencode 'sort_field=created_at' \
  --data-urlencode 'order=desc'
```

### 9.11 查询单个老师

`GET /api/teachers/{id}`

```bash
curl 'http://127.0.0.1:8000/api/teachers/1'
```

### 9.12 新增老师

`POST /api/teachers`

```bash
curl -X POST 'http://127.0.0.1:8000/api/teachers' \
  -H 'Content-Type: application/json' \
  -d '{"teacher_no":"T2026001","name":"李老师","subject":"数学","phone":"13800138000"}'
```

`subject` 和 `phone` 可传 `null`；`teacher_no` 和 `name` 必填。

### 9.13 更新老师

`PUT /api/teachers/{id}`

```bash
curl -X PUT 'http://127.0.0.1:8000/api/teachers/1' \
  -H 'Content-Type: application/json' \
  -d '{"teacher_no":"T2026001","name":"李老师","subject":"高等数学","phone":"13900139000"}'
```

### 9.14 删除单个老师

`DELETE /api/teachers/{id}`

```bash
curl -X DELETE 'http://127.0.0.1:8000/api/teachers/1'
```

### 9.15 批量删除老师

`DELETE /api/teachers/batch`

```bash
curl -X DELETE 'http://127.0.0.1:8000/api/teachers/batch' \
  -H 'Content-Type: application/json' \
  -d '{"ids":[1,2,3]}'
```

## 10. 跨域与故障排查

1. 开发后端 CORS 已允许 `http://127.0.0.1:5173` 和 `http://localhost:5173`，开发页面应通过这两个源之一访问。
2. 开发前端接口地址集中在 `frontend/src/services/api.js`；模拟线上环境构建时通过 `VITE_API_BASE_URL=/api` 使用同源接口。
3. 模拟线上请求由 `frontend/nginx.conf` 代理到 `backend:8000`，不要将模拟线上前端地址改为 `5500` 或 `5173`。
4. 开发页面出现网络错误时，依次检查开发后端、开发数据库容器和 `DATABASE_URL`；可使用 `docker ps` 和 `docker logs student-management-dev-mysql` 查看数据库状态。
5. 模拟线上异常时，先执行 `docker compose ps`，再使用 `docker compose logs` 检查对应服务。
6. 出现 `409` 通常表示用户名、学号或工号重复；出现 `422` 时检查必填字段、字段长度、分页参数及分数范围。
7. 学生和老师的新增、更新都采用完整表单提交；老师的学科、电话可留空，其余必填项不能只输入空格。
8. MySQL 初始化脚本使用 `CREATE TABLE IF NOT EXISTS`，不会自动迁移旧表结构；已有数据卷中的表结构需要单独检查和维护。

## 11. 页面回归流程

1. 打开 `/login`，验证初始管理员登录、自行注册账号登录、错误密码和未登录访问受限页面。
2. 在 `/home` 查看平均分、最高分、最低分、及格人数、各科平均分柱状图及学生/老师总数。
3. 进入 `/students`，验证搜索、表头排序、翻页、每页条数、新增、编辑、单条删除和批量删除。
4. 进入 `/teachers`，按学生页面的相同维度验证老师管理功能。
5. 验证所有删除均有二次确认，请求期间显示 loading，成功和失败均有消息提示。
6. 点击“退出登录”，确认本地登录状态被清除并返回登录页。
7. 对同一用例分别在 `5173` 开发环境和 `8080` 模拟线上环境执行，确认构建后行为一致且测试数据互不影响。
