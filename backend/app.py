import os
import sqlite3
from contextlib import closing
from typing import Any

from flask import Flask, abort, g, jsonify, request


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "todos.db")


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
