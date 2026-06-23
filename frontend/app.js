const API_BASE = '/api';

const notesEl = document.getElementById('notes');
const statusEl = document.getElementById('status');
const summaryEl = document.getElementById('summary');
const newTodoEl = document.getElementById('new-todo');
const addBtnEl = document.getElementById('add-btn');
const apiOriginEl = document.getElementById('api-origin');
const frontendOriginEl = document.getElementById('frontend-origin');

apiOriginEl.textContent = `${window.location.origin}${API_BASE}`;
frontendOriginEl.textContent = window.location.origin;

function setStatus(message, isError = false) {
  statusEl.textContent = message || '';
  statusEl.style.color = isError ? '#b91c1c' : '#6b7280';
}

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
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
    const todos = await api('/todos/list');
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
    await api('/todos/create', {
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
    await api(`/todos/${id}/content`, {
      method: 'PUT',
      body: JSON.stringify({ title }),
    });
    await api(`/todos/${id}/status`, {
      method: 'PUT',
      body: JSON.stringify({ completed: checkbox.checked }),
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
    await api(`/todos/${id}/status`, {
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
    await api(`/todos/${id}/delete`, { method: 'DELETE' });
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
