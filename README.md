# Todo Web Service

一个前后端分离的 Todo Web 项目。

- **Frontend**：纯静态页面，负责展示便利贴式 UI 并通过浏览器调用后端 API
- **Backend**：Flask + SQLite，负责提供 Todo CRUD API 和数据持久化
- **Deployment**：推荐使用 Docker / docker-compose 启动前后端两个独立服务

## 架构说明

项目采用前后端分离架构：

```text
浏览器
  │
  ├── 访问 Frontend (http://<host>:8080)
  │       └── 提供静态文件：index.html / styles.css / app.js
  │
  └── 调用 Backend API (http://<host>:8000/api)
          ├── GET    /api/health
          ├── GET    /api/todos
          ├── GET    /api/todos/<id>
          ├── POST   /api/todos
          ├── PUT    /api/todos/<id>
          └── DELETE /api/todos/<id>
                  │
                  └── SQLite 数据库：backend/data/todos.db
```

### 为什么这算前后端分离

1. 前端代码和后端代码位于不同目录：`frontend/` 与 `backend/`
2. 前端页面由独立服务提供，不再由 Flask 内嵌模板渲染
3. 浏览器通过 HTTP API 与后端通信，而不是服务端拼接页面
4. 前后端可以独立启动、独立替换、独立部署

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
│   ├── app.js               # 前端逻辑，调用后端 API
│   └── Dockerfile           # 前端镜像构建文件
├── docker-compose.yml       # 本地开发编排文件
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

### 2. 启动前端

可以直接用任意静态文件服务启动：

```bash
cd frontend
python3 -m http.server 8080
```

前端默认监听：

- `http://127.0.0.1:8080`

前端会自动把 API 请求发到：

- `http://<当前主机>:8000/api`

## Docker 运行方式

项目根目录提供了 `docker-compose.yml`，用于启动两个独立服务：

- `backend`：Flask API 服务，端口 `8000`
- `frontend`：静态页面服务，端口 `8080`

```bash
docker compose up --build
```

如果环境里没有 `docker compose` 插件，也可以分别运行两个容器：

### 启动 backend

```bash
docker run --rm -p 8000:8000 -v "$PWD/backend:/app" -w /app python:3.11-slim \
  sh -c "pip install --no-cache-dir -r requirements.txt && python app.py"
```

### 启动 frontend

```bash
docker run --rm -p 8080:8080 -v "$PWD/frontend:/app" -w /app python:3.11-slim \
  python -m http.server 8080 --directory /app
```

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
- SQLite 持久化存储
- Docker 开发与部署

