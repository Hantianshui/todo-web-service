import os
import sqlite3
from contextlib import closing
from typing import Any

from flask import Flask, abort, g, jsonify, render_template_string, request


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "data", "todos.db")
INDEX_HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Todo 便利贴</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7fb;
      --card: #fff8b8;
      --card-done: #d9f8d9;
      --text: #1f2937;
      --muted: #6b7280;
      --primary: #2563eb;
      --danger: #dc2626;
      --border: #e5e7eb;
      --shadow: 0 12px 30px rgba(15, 23, 42, 0.12);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: linear-gradient(135deg, #eef2ff, #fef3c7);
      color: var(--text);
      min-height: 100vh;
    }

    .page {
      max-width: 1100px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }

    .hero {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 16px;
      align-items: flex-start;
      margin-bottom: 24px;
    }

    h1 {
      margin: 0 0 8px;
      font-size: 36px;
    }

    .subtitle {
      color: var(--muted);
      margin: 0;
      line-height: 1.6;
    }

    .panel {
      background: rgba(255,255,255,0.86);
      border: 1px solid rgba(255,255,255,0.8);
      border-radius: 18px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
      padding: 20px;
    }

    .composer {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      margin-bottom: 24px;
    }

    input, textarea, button {
      font: inherit;
    }

    #new-todo {
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 16px;
      background: white;
      outline: none;
    }

    #new-todo:focus, .note textarea:focus {
      border-color: #93c5fd;
      box-shadow: 0 0 0 3px rgba(147, 197, 253, 0.35);
    }

    button {
      border: none;
      border-radius: 12px;
      padding: 12px 16px;
      cursor: pointer;
      transition: transform 0.15s ease, opacity 0.15s ease;
    }

    button:hover { transform: translateY(-1px); }
    button:disabled { cursor: wait; opacity: 0.6; transform: none; }

    .primary-btn {
      background: var(--primary);
      color: white;
      font-weight: 600;
    }

    .notes-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
      gap: 12px;
    }

    .muted { color: var(--muted); }

    .notes-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
      gap: 18px;
    }

    .note {
      background: var(--card);
      border-radius: 18px;
      padding: 16px;
      box-shadow: var(--shadow);
      min-height: 220px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      transform: rotate(-1deg);
    }

    .note:nth-child(2n) { transform: rotate(1deg); }
    .note.done {
      background: var(--card-done);
      opacity: 0.9;
    }

    .note-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    .note textarea {
      width: 100%;
      flex: 1;
      border: none;
      background: transparent;
      resize: none;
      min-height: 110px;
      font-size: 16px;
      line-height: 1.6;
      outline: none;
      color: var(--text);
    }

    .note.done textarea {
      text-decoration: line-through;
      color: #4b5563;
    }

    .note-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .actions {
      display: flex;
      gap: 8px;
    }

    .ghost-btn {
      background: rgba(255,255,255,0.7);
      color: #111827;
    }

    .danger-btn {
      background: rgba(220, 38, 38, 0.12);
      color: var(--danger);
      font-weight: 600;
    }

    .status {
      min-height: 24px;
      margin-bottom: 12px;
      color: var(--muted);
    }

    .empty {
      text-align: center;
      padding: 36px 18px;
      border: 2px dashed rgba(107, 114, 128, 0.22);
      border-radius: 18px;
      color: var(--muted);
      background: rgba(255,255,255,0.55);
    }

    @media (max-width: 640px) {
      .composer { grid-template-columns: 1fr; }
      h1 { font-size: 30px; }
    }
  </style>
</head>
<body>
  <main class="page">
    <section class="hero">
      <div>
        <h1>Todo 便利贴</h1>
        <p class="subtitle">支持新增、修改、删除和完成状态切换。现在打开页面就能直接像贴便利贴一样管理待办。</p>
      </div>
      <div class="panel muted">数据保存在 SQLite，本地目录挂载到 Docker 后可持续保存。</div>
    </section>

    <section class="panel">
      <div class="composer">
        <input id="new-todo" type="text" maxlength="200" placeholder="写下一条待办，例如：明天给项目加前端页面" />
        <button id="add-btn" class="primary-btn">新增便利贴</button>
      </div>
      <div id="status" class="status"></div>
      <div class="notes-header">
        <strong>我的便利贴</strong>
        <span id="summary" class="muted">加载中...</span>
      </div>
      <div id="notes"></div>
    </section>
  </main>

  <script>
    const notesEl = document.getElementById('notes');
    const statusEl = document.getElementById('status');
    const summaryEl = document.getElementById('summary');
    const newTodoEl = document.getElementById('new-todo');
    const addBtnEl = document.getElementById('add-btn');

    function setStatus(message, isError = false) {
      statusEl.textContent = message || '';
      statusEl.style.color = isError ? '#b91c1c' : '#6b7280';
    }

    async function api(path, options = {}) {
      const response = await fetch(path, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.error || '请求失败');
      }
      return payload;
    }

    function escapeHtml(value) {
      return value
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;');
    }

    function renderNotes(todos) {
      summaryEl.textContent = `共 ${todos.length} 条，完成 ${todos.filter(todo => todo.completed).length} 条`;
      if (!todos.length) {
        notesEl.innerHTML = '<div class="empty">还没有便利贴，先新增一条试试。</div>';
        return;
      }

      notesEl.innerHTML = `<div class="notes-grid">${todos.map(todo => `
        <article class="note ${todo.completed ? 'done' : ''}" data-id="${todo.id}">
          <div class="note-top">
            <label>
              <input type="checkbox" ${todo.completed ? 'checked' : ''} onchange="toggleTodo(${todo.id}, this.checked)">
              完成
            </label>
            <small class="muted">#${todo.id}</small>
          </div>
          <textarea aria-label="Todo 内容">${escapeHtml(todo.title)}</textarea>
          <div class="note-footer">
            <small class="muted">更新于 ${todo.updated_at}</small>
            <div class="actions">
              <button class="ghost-btn" onclick="saveTodo(${todo.id}, this)">保存</button>
              <button class="danger-btn" onclick="removeTodo(${todo.id}, this)">删除</button>
            </div>
          </div>
        </article>
      `).join('')}</div>`;
    }

    async function loadTodos() {
      try {
        const todos = await api('/todos');
        renderNotes(todos);
        setStatus('');
      } catch (error) {
        setStatus(error.message, true);
      }
    }

    async function createTodo() {
      const title = newTodoEl.value.trim();
      if (!title) {
        setStatus('请输入便利贴内容', true);
        newTodoEl.focus();
        return;
      }

      addBtnEl.disabled = true;
      try {
        await api('/todos', {
          method: 'POST',
          body: JSON.stringify({ title }),
        });
        newTodoEl.value = '';
        setStatus('新增成功');
        await loadTodos();
      } catch (error) {
        setStatus(error.message, true);
      } finally {
        addBtnEl.disabled = false;
      }
    }

    async function saveTodo(id, button) {
      const noteEl = button.closest('.note');
      const textarea = noteEl.querySelector('textarea');
      const checkbox = noteEl.querySelector('input[type="checkbox"]');
      const title = textarea.value.trim();
      if (!title) {
        setStatus('便利贴内容不能为空', true);
        textarea.focus();
        return;
      }

      button.disabled = true;
      try {
        await api(`/todos/${id}`, {
          method: 'PUT',
          body: JSON.stringify({ title, completed: checkbox.checked }),
        });
        setStatus(`便利贴 #${id} 已保存`);
        await loadTodos();
      } catch (error) {
        setStatus(error.message, true);
      } finally {
        button.disabled = false;
      }
    }

    async function toggleTodo(id, completed) {
      try {
        await api(`/todos/${id}`, {
          method: 'PUT',
          body: JSON.stringify({ completed }),
        });
        setStatus(`便利贴 #${id} 状态已更新`);
        await loadTodos();
      } catch (error) {
        setStatus(error.message, true);
      }
    }

    async function removeTodo(id, button) {
      if (!confirm(`确认删除便利贴 #${id} 吗？`)) {
        return;
      }
      button.disabled = true;
      try {
        await api(`/todos/${id}`, { method: 'DELETE' });
        setStatus(`便利贴 #${id} 已删除`);
        await loadTodos();
      } catch (error) {
        setStatus(error.message, true);
      } finally {
        button.disabled = false;
      }
    }

    addBtnEl.addEventListener('click', createTodo);
    newTodoEl.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        createTodo();
      }
    });

    loadTodos();
    window.saveTodo = saveTodo;
    window.removeTodo = removeTodo;
    window.toggleTodo = toggleTodo;
  </script>
</body>
</html>
"""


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

    @app.get("/health")
    def health_check():
        return jsonify({"status": "ok"})

    @app.get("/")
    def index():
        return render_template_string(INDEX_HTML)

    @app.get("/todos")
    def list_todos():
        rows = get_db().execute(
            "SELECT id, title, completed, created_at, updated_at FROM todos ORDER BY id DESC"
        ).fetchall()
        return jsonify([row_to_dict(row) for row in rows])

    @app.get("/todos/<int:todo_id>")
    def get_todo(todo_id: int):
        return jsonify(row_to_dict(fetch_todo_or_404(todo_id)))

    @app.post("/todos")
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

    @app.put("/todos/<int:todo_id>")
    def update_todo(todo_id: int):
        fetch_todo_or_404(todo_id)
        payload = request.get_json(silent=True) or {}

        title = payload.get("title")
        completed = payload.get("completed")

        updates: list[str] = []
        values: list[Any] = []

        if title is not None:
            title = str(title).strip()
            if not title:
                abort(400, description="title 不能为空")
            updates.append("title = ?")
            values.append(title)

        if completed is not None:
            updates.append("completed = ?")
            values.append(int(bool(completed)))

        if not updates:
            abort(400, description="至少提供一个可更新字段")

        updates.append("updated_at = CURRENT_TIMESTAMP")
        values.append(todo_id)

        db = get_db()
        db.execute(f"UPDATE todos SET {', '.join(updates)} WHERE id = ?", values)
        db.commit()
        return jsonify(row_to_dict(fetch_todo_or_404(todo_id)))

    @app.delete("/todos/<int:todo_id>")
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
