import os
import sqlite3
from contextlib import closing
from typing import Any

from flask import Flask, abort, g, jsonify, request


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "todos.db")
SWAGGER_UI_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Todo API Docs</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
  <style>
    body { margin: 0; background: #fafafa; }
    .topbar { display: none; }
  </style>
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({
      url: '/api/openapi.json',
      dom_id: '#swagger-ui',
      deepLinking: true,
      displayRequestDuration: true,
      persistAuthorization: false,
    });
  </script>
</body>
</html>
"""


def build_openapi_spec() -> dict[str, Any]:
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Todo Web Service API",
            "version": "1.0.0",
            "description": "通过 Nginx 统一入口暴露的 Todo 后端 API。接口路径使用明确语义来表达每个操作的用途。",
        },
        "servers": [{"url": "/", "description": "Current server"}],
        "tags": [
            {"name": "system", "description": "系统状态相关接口"},
            {"name": "todos", "description": "Todo 管理接口"},
        ],
        "components": {
            "schemas": {
                "Todo": {
                    "type": "object",
                    "required": ["id", "title", "completed", "created_at", "updated_at"],
                    "properties": {
                        "id": {"type": "integer", "example": 1},
                        "title": {"type": "string", "example": "完成项目部署"},
                        "completed": {"type": "boolean", "example": False},
                        "created_at": {"type": "string", "example": "2026-06-23 10:13:31"},
                        "updated_at": {"type": "string", "example": "2026-06-23 10:13:31"},
                    },
                },
                "CreateTodoRequest": {
                    "type": "object",
                    "required": ["title"],
                    "properties": {
                        "title": {"type": "string", "example": "整理需求文档"},
                        "completed": {"type": "boolean", "example": False},
                    },
                },
                "UpdateTodoContentRequest": {
                    "type": "object",
                    "required": ["title"],
                    "properties": {
                        "title": {"type": "string", "example": "整理并评审需求文档"},
                    },
                },
                "UpdateTodoStatusRequest": {
                    "type": "object",
                    "required": ["completed"],
                    "properties": {
                        "completed": {"type": "boolean", "example": True},
                    },
                },
                "MessageResponse": {
                    "type": "object",
                    "properties": {
                        "message": {"type": "string", "example": "Todo 1 已删除"},
                    },
                },
                "ErrorResponse": {
                    "type": "object",
                    "properties": {
                        "error": {"type": "string", "example": "title 不能为空"},
                    },
                },
            }
        },
        "paths": {
            "/api/health": {
                "get": {
                    "tags": ["system"],
                    "summary": "检查后端服务状态",
                    "description": "用于确认 Todo API 服务是否健康可用。",
                    "operationId": "healthCheck",
                    "responses": {
                        "200": {
                            "description": "服务正常",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {"status": {"type": "string", "example": "ok"}},
                                    }
                                }
                            },
                        }
                    },
                }
            },
            "/api/todos/list": {
                "get": {
                    "tags": ["todos"],
                    "summary": "获取全部 Todo 列表",
                    "description": "按创建顺序倒序返回所有 Todo。",
                    "operationId": "listTodos",
                    "responses": {
                        "200": {
                            "description": "返回 Todo 列表",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {"$ref": "#/components/schemas/Todo"},
                                    }
                                }
                            },
                        }
                    },
                }
            },
            "/api/todos/create": {
                "post": {
                    "tags": ["todos"],
                    "summary": "创建新的 Todo",
                    "description": "创建一条新的待办事项。",
                    "operationId": "createTodo",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/CreateTodoRequest"}
                            }
                        },
                    },
                    "responses": {
                        "201": {
                            "description": "创建成功",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Todo"}
                                }
                            },
                        },
                        "400": {
                            "description": "请求参数错误",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                                }
                            },
                        },
                    },
                }
            },
            "/api/todos/{todo_id}/detail": {
                "get": {
                    "tags": ["todos"],
                    "summary": "获取单条 Todo 详情",
                    "description": "根据 Todo ID 获取详情。",
                    "operationId": "getTodoDetail",
                    "parameters": [
                        {
                            "name": "todo_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "Todo 唯一标识",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "返回 Todo 详情",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Todo"}
                                }
                            },
                        },
                        "404": {
                            "description": "Todo 不存在",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                                }
                            },
                        },
                    },
                }
            },
            "/api/todos/{todo_id}/content": {
                "put": {
                    "tags": ["todos"],
                    "summary": "更新 Todo 内容",
                    "description": "只更新 Todo 文本内容，不变更完成状态。",
                    "operationId": "updateTodoContent",
                    "parameters": [
                        {
                            "name": "todo_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "Todo 唯一标识",
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UpdateTodoContentRequest"}
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "更新成功",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Todo"}
                                }
                            },
                        },
                        "400": {
                            "description": "请求参数错误",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                                }
                            },
                        },
                    },
                }
            },
            "/api/todos/{todo_id}/status": {
                "put": {
                    "tags": ["todos"],
                    "summary": "更新 Todo 状态",
                    "description": "只更新 Todo 的完成状态。",
                    "operationId": "updateTodoStatus",
                    "parameters": [
                        {
                            "name": "todo_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "Todo 唯一标识",
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UpdateTodoStatusRequest"}
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "更新成功",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Todo"}
                                }
                            },
                        },
                        "400": {
                            "description": "请求参数错误",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                                }
                            },
                        },
                    },
                }
            },
            "/api/todos/{todo_id}/delete": {
                "delete": {
                    "tags": ["todos"],
                    "summary": "删除 Todo",
                    "description": "根据 Todo ID 删除指定待办。",
                    "operationId": "deleteTodo",
                    "parameters": [
                        {
                            "name": "todo_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "integer"},
                            "description": "Todo 唯一标识",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "删除成功",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/MessageResponse"}
                                }
                            },
                        },
                        "404": {
                            "description": "Todo 不存在",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                                }
                            },
                        },
                    },
                }
            },
        },
    }


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        DATABASE=DEFAULT_DB_PATH,
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    def get_db() -> sqlite3.Connection:
        if "db" not in g:
            db_path = app.config["DATABASE"]
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            g.db = sqlite3.connect(db_path)
            g.db.row_factory = sqlite3.Row
        return g.db

    def init_db() -> None:
        os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
        with closing(sqlite3.connect(app.config["DATABASE"])) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS todos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "completed": bool(row["completed"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def fetch_todo_or_404(todo_id: int) -> sqlite3.Row:
        row = get_db().execute(
            "SELECT id, title, completed, created_at, updated_at FROM todos WHERE id = ?",
            (todo_id,),
        ).fetchone()
        if row is None:
            abort(404, description=f"Todo {todo_id} 不存在")
        return row

    @app.teardown_appcontext
    def close_db(_: Exception | None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.errorhandler(400)
    @app.errorhandler(404)
    def handle_error(error):
        return jsonify({"error": error.description}), error.code

    @app.get("/")
    def index():
        return jsonify(
            {
                "service": "todo-backend",
                "mode": "api-behind-nginx",
                "frontend": "请通过 Nginx 统一入口访问，例如 http://<host>:8080",
                "docs": "/api/docs",
                "openapi": "/api/openapi.json",
                "endpoints": [
                    {
                        "name": "health_check",
                        "method": "GET",
                        "path": "/api/health",
                        "purpose": "检查后端 API 是否可用",
                    },
                    {
                        "name": "list_todos",
                        "method": "GET",
                        "path": "/api/todos/list",
                        "purpose": "获取全部 Todo 列表",
                    },
                    {
                        "name": "get_todo_detail",
                        "method": "GET",
                        "path": "/api/todos/<todo_id>/detail",
                        "purpose": "获取单条 Todo 详情",
                    },
                    {
                        "name": "create_todo",
                        "method": "POST",
                        "path": "/api/todos/create",
                        "purpose": "创建一条新的 Todo",
                    },
                    {
                        "name": "update_todo_content",
                        "method": "PUT",
                        "path": "/api/todos/<todo_id>/content",
                        "purpose": "更新 Todo 文本内容",
                    },
                    {
                        "name": "update_todo_status",
                        "method": "PUT",
                        "path": "/api/todos/<todo_id>/status",
                        "purpose": "更新 Todo 完成状态",
                    },
                    {
                        "name": "delete_todo",
                        "method": "DELETE",
                        "path": "/api/todos/<todo_id>/delete",
                        "purpose": "删除一条 Todo",
                    },
                ],
            }
        )

    @app.get("/api/docs")
    def api_docs():
        return SWAGGER_UI_HTML, 200, {"Content-Type": "text/html; charset=utf-8"}

    @app.get("/api/openapi.json")
    def openapi_json():
        return jsonify(build_openapi_spec())

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok"})

    @app.get("/api/todos/list")
    def list_todos():
        rows = get_db().execute(
            "SELECT id, title, completed, created_at, updated_at FROM todos ORDER BY id DESC"
        ).fetchall()
        return jsonify([row_to_dict(row) for row in rows])

    @app.get("/api/todos/<int:todo_id>/detail")
    def get_todo(todo_id: int):
        return jsonify(row_to_dict(fetch_todo_or_404(todo_id)))

    @app.post("/api/todos/create")
    def create_todo():
        payload = request.get_json(silent=True) or {}
        title = (payload.get("title") or "").strip()
        completed = bool(payload.get("completed", False))

        if not title:
            abort(400, description="title 不能为空")

        db = get_db()
        cursor = db.execute(
            "INSERT INTO todos (title, completed) VALUES (?, ?)",
            (title, int(completed)),
        )
        db.commit()
        todo = fetch_todo_or_404(cursor.lastrowid)
        return jsonify(row_to_dict(todo)), 201

    @app.put("/api/todos/<int:todo_id>/content")
    def update_todo_content(todo_id: int):
        fetch_todo_or_404(todo_id)
        payload = request.get_json(silent=True) or {}
        title = payload.get("title")

        if title is None:
            abort(400, description="title 字段不能为空")

        title = str(title).strip()
        if not title:
            abort(400, description="title 不能为空")

        db = get_db()
        db.execute(
            "UPDATE todos SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (title, todo_id),
        )
        db.commit()
        return jsonify(row_to_dict(fetch_todo_or_404(todo_id)))

    @app.put("/api/todos/<int:todo_id>/status")
    def update_todo_status(todo_id: int):
        fetch_todo_or_404(todo_id)
        payload = request.get_json(silent=True) or {}

        if "completed" not in payload:
            abort(400, description="completed 字段不能为空")

        completed = int(bool(payload.get("completed")))

        db = get_db()
        db.execute(
            "UPDATE todos SET completed = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (completed, todo_id),
        )
        db.commit()
        return jsonify(row_to_dict(fetch_todo_or_404(todo_id)))

    @app.delete("/api/todos/<int:todo_id>/delete")
    def delete_todo(todo_id: int):
        fetch_todo_or_404(todo_id)
        db = get_db()
        db.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        db.commit()
        return jsonify({"message": f"Todo {todo_id} 已删除"})

    init_db()
    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
