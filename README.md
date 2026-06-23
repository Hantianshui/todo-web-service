# Todo Web Service

一个前后端分离、并通过 Nginx 提供统一入口的 Todo Web 项目。

- **Nginx**：统一对外入口，负责托管前端静态资源并反向代理 `/api/*`
- **Frontend**：纯静态页面，负责展示便利贴式 UI
- **Backend**：Flask + SQLite，负责提供语义清晰的 Todo API 和数据持久化
- **Deployment**：推荐使用 Docker / docker-compose 启动 Nginx + Backend 两个服务

## 架构说明

项目采用前后端分离架构：

```text
浏览器
  │
  └── 访问 Nginx 统一入口 (http://<host>:8080)
          ├── /                -> 前端静态页面
          └── /api/*           -> 反向代理到 Flask Backend
                                  │
                                  ├── GET    /api/health
                                  ├── GET    /api/todos/list
                                  ├── GET    /api/todos/<id>/detail
                                  ├── POST   /api/todos/create
                                  ├── PUT    /api/todos/<id>/content
                                  ├── PUT    /api/todos/<id>/status
                                  └── DELETE /api/todos/<id>/delete
                                          │
                                          └── SQLite 数据库：backend/data/todos.db
```

### 为什么这算前后端分离

1. 前端代码和后端代码位于不同目录：`frontend/` 与 `backend/`
2. 前端页面由 Nginx 独立托管，不再由 Flask 内嵌模板渲染
3. 浏览器通过明确语义的 HTTP API 与后端通信，而不是服务端拼接页面
4. Nginx 和 Backend 可以独立替换、独立部署

## 接口设计

本项目刻意使用“**功能见名知意**”的接口定义，让每个接口的职责直接体现在路径中。

### API 文档入口

项目内置了 OpenAPI 文档与 Swagger UI：

- Swagger UI：`/api/docs`
- OpenAPI JSON：`/api/openapi.json`

在统一入口下访问时：

- `http://<host>:8080/api/docs`
- `http://<host>:8080/api/openapi.json`

| 方法 | 路径 | 功能 |
|---|---|---|
| GET | `/api/health` | 检查后端服务是否可用 |
| GET | `/api/todos/list` | 获取全部 Todo 列表 |
| GET | `/api/todos/<todo_id>/detail` | 获取指定 Todo 的详情 |
| POST | `/api/todos/create` | 创建新的 Todo |
| PUT | `/api/todos/<todo_id>/content` | 只更新 Todo 内容 |
| PUT | `/api/todos/<todo_id>/status` | 只更新 Todo 完成状态 |
| DELETE | `/api/todos/<todo_id>/delete` | 删除指定 Todo |

### 为什么这样设计

- `list` / `detail`：直接表达查询意图
- `create`：直接表达创建动作
- `content` / `status`：把“改内容”和“改状态”拆成两个明确接口，避免一个更新接口承担过多语义
- `delete`：路径上直接体现删除动作，便于阅读和演示

## 目录结构

```text
todo-web-service/
├── backend/
│   ├── app.py               # Flask API 服务
│   ├── requirements.txt     # 后端依赖
│   ├── Dockerfile           # 后端镜像构建文件
│   ├── data/                # SQLite 数据目录（运行时生成/挂载）
│   └── tests/
│       └── test_app.py      # 后端单元测试
├── frontend/
│   ├── index.html           # 前端入口页
│   ├── styles.css           # 页面样式
│   └── app.js               # 前端逻辑，通过 /api 调用后端
├── nginx/
│   ├── Dockerfile           # Nginx 镜像构建文件
│   └── default.conf         # Nginx 路由与反向代理配置
├── docker-compose.yml       # 本地开发编排文件（Nginx + Backend）
├── .gitignore
└── README.md
```

## 本地开发方式

### 1. 启动后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

后端默认监听：

- `http://127.0.0.1:8000`

### 2. 启动前端静态页面

可以直接用任意静态文件服务启动：

```bash
cd frontend
python3 -m http.server 8080
```

前端默认监听：

- `http://127.0.0.1:8080`

如果不经过 Nginx，前端默认会把 API 请求发到当前域名下的 `/api`，因此本地裸跑时更推荐直接使用 Nginx 方案。

## Docker 运行方式

项目根目录提供了 `docker-compose.yml`，用于启动两个服务：

- `backend`：Flask API 服务，仅在容器网络中暴露 `8000`
- `nginx`：统一入口，对外暴露 `8080`，同时托管前端并转发 `/api/*`

```bash
docker compose up --build
```

如果环境里没有 `docker compose` 插件，也可以分别运行两个容器，但建议通过同一个 Docker 网络连接：

```bash
docker network create todo-web-net
```

### 启动 backend

```bash
docker run --rm --name todo-backend --network todo-web-net -v "$PWD/backend:/app" -w /app python:3.11-slim \
  sh -c "pip install --no-cache-dir -r requirements.txt && python app.py"
```

### 启动 nginx

```bash
docker build -t todo-nginx -f nginx/Dockerfile .
docker run --rm --name todo-nginx --network todo-web-net -p 8080:80 todo-nginx
```

访问地址：

- `http://127.0.0.1:8080`

## 测试

运行后端单元测试：

```bash
PYTHONPATH=backend python3 -m unittest discover -s backend/tests
```

## 当前能力

- 新增 Todo
- 编辑 Todo 内容
- 删除 Todo
- 切换完成状态
- Nginx 统一入口与 API 反向代理
- SQLite 持久化存储
- Docker 开发与部署
