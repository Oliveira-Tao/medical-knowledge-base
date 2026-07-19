const elements = {
  chatMessages: document.getElementById('chatMessages'),
  chatForm: document.getElementById('chatForm'),
  chatInput: document.getElementById('chatInput'),
  btnSend: document.getElementById('btnSend'),
  scenarioList: document.getElementById('scenarioList'),
  currentScenario: document.getElementById('currentScenario'),
  statusDot: document.getElementById('statusDot'),
  statusText: document.getElementById('statusText'),
  documentCount: document.getElementById('documentCount'),
  chunkCount: document.getElementById('chunkCount'),
  fileInput: document.getElementById('fileInput'),
  uploadArea: document.getElementById('uploadArea'),
  fileList: document.getElementById('fileList'),
  btnUpload: document.getElementById('btnUpload'),
  btnClear: document.getElementById('btnClear'),
  btnToken: document.getElementById('btnToken'),
  tokenState: document.getElementById('tokenState'),
  tokenDialog: document.getElementById('tokenDialog'),
  tokenForm: document.getElementById('tokenForm'),
  tokenInput: document.getElementById('tokenInput'),
  menuButton: document.getElementById('menuButton'),
  scrim: document.getElementById('scrim'),
  toast: document.getElementById('toast'),
};

let selectedFiles = [];
let currentScenario = 'general';
let querying = false;

function authHeaders(extra = {}) {
  const token = sessionStorage.getItem('accessToken');
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: authHeaders(options.headers || {}),
  });
  let payload = {};
  try { payload = await response.json(); } catch (_) { /* no response body */ }
  if (!response.ok) {
    if (response.status === 401 && !elements.tokenDialog.open) {
      elements.tokenDialog.showModal();
    }
    throw new Error(payload.detail || `请求失败 (${response.status})`);
  }
  return payload;
}

function showToast(message, error = false) {
  elements.toast.textContent = message;
  elements.toast.className = error ? 'toast error' : 'toast';
  elements.toast.hidden = false;
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => { elements.toast.hidden = true; }, 3200);
}

async function loadScenarios() {
  try {
    const data = await api('/api/scenarios');
    elements.scenarioList.replaceChildren(...data.items.map((scenario) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = `scenario-button${scenario.id === currentScenario ? ' active' : ''}`;
      button.dataset.scenario = scenario.id;
      const name = document.createElement('strong');
      name.textContent = scenario.name;
      const department = document.createElement('small');
      department.textContent = scenario.department;
      button.append(name, department);
      button.addEventListener('click', () => selectScenario(scenario.id, scenario.name));
      return button;
    }));
  } catch (error) {
    showToast(error.message, true);
  }
}

function selectScenario(id, name) {
  currentScenario = id;
  elements.currentScenario.textContent = name;
  document.querySelectorAll('.scenario-button').forEach((button) => {
    button.classList.toggle('active', button.dataset.scenario === id);
  });
  closeNavigation();
}

async function checkStatus() {
  try {
    const status = await api('/api/status');
    elements.statusDot.className = `status-dot${status.ready ? ' ready' : ''}`;
    elements.statusText.textContent = status.ready ? '知识库已就绪' : '等待导入资料';
    elements.documentCount.textContent = status.documents || 0;
    elements.chunkCount.textContent = status.chunks || 0;
  } catch (error) {
    elements.statusDot.className = 'status-dot error';
    elements.statusText.textContent = error.message;
  }
}

function setFiles(files) {
  selectedFiles = Array.from(files).filter((file) => /\.(pdf|txt|md)$/i.test(file.name));
  elements.fileList.replaceChildren(...selectedFiles.map((file) => {
    const item = document.createElement('div');
    item.className = 'file-item';
    item.textContent = `${file.name} · ${(file.size / 1024 / 1024).toFixed(1)} MB`;
    return item;
  }));
  elements.btnUpload.hidden = selectedFiles.length === 0;
}

elements.fileInput.addEventListener('change', () => setFiles(elements.fileInput.files));
elements.uploadArea.addEventListener('dragover', (event) => {
  event.preventDefault();
  elements.uploadArea.classList.add('dragging');
});
elements.uploadArea.addEventListener('dragleave', () => elements.uploadArea.classList.remove('dragging'));
elements.uploadArea.addEventListener('drop', (event) => {
  event.preventDefault();
  elements.uploadArea.classList.remove('dragging');
  setFiles(event.dataTransfer.files);
});

elements.btnUpload.addEventListener('click', async () => {
  if (!selectedFiles.length) return;
  elements.btnUpload.disabled = true;
  elements.btnUpload.textContent = '正在解析并建立索引';
  const body = new FormData();
  selectedFiles.forEach((file) => body.append('files', file));
  try {
    const result = await api('/api/upload', { method: 'POST', body });
    showToast(`已导入 ${result.count} 份文档，生成 ${result.chunks} 个知识片段`);
    setFiles([]);
    elements.fileInput.value = '';
    await checkStatus();
  } catch (error) {
    showToast(error.message, true);
  } finally {
    elements.btnUpload.disabled = false;
    elements.btnUpload.textContent = '导入知识库';
  }
});

elements.btnClear.addEventListener('click', async () => {
  if (!window.confirm('确定清空所有已上传资料和索引吗？')) return;
  try {
    await api('/api/clear', { method: 'POST' });
    showToast('知识库已清空');
    await checkStatus();
  } catch (error) {
    showToast(error.message, true);
  }
});

function appendMessage(role, content, sources = []) {
  document.getElementById('welcomePanel')?.remove();
  const article = document.createElement('article');
  article.className = `message ${role}`;
  const label = document.createElement('span');
  label.className = 'message-label';
  label.textContent = role === 'user' ? '你' : '检智台';
  const body = document.createElement('div');
  body.className = 'message-body';
  body.textContent = content;
  article.append(label, body);

  if (sources.length) {
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'source-toggle';
    toggle.textContent = `查看 ${sources.length} 条引用依据`;
    const list = document.createElement('div');
    list.className = 'source-list';
    list.hidden = true;
    sources.forEach((source, index) => {
      const item = document.createElement('div');
      item.className = 'source-item';
      const title = document.createElement('strong');
      const page = Number.isInteger(source.page) ? ` · 第 ${source.page + 1} 页` : '';
      title.textContent = `[${index + 1}] ${source.source}${page}`;
      const snippet = document.createElement('span');
      snippet.textContent = source.snippet;
      item.append(title, snippet);
      list.appendChild(item);
    });
    toggle.addEventListener('click', () => {
      list.hidden = !list.hidden;
      toggle.textContent = list.hidden ? `查看 ${sources.length} 条引用依据` : '收起引用依据';
    });
    article.append(toggle, list);
  }

  elements.chatMessages.appendChild(article);
  elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

async function sendMessage() {
  const question = elements.chatInput.value.trim();
  if (!question || querying) return;
  querying = true;
  elements.btnSend.disabled = true;
  elements.chatInput.value = '';
  elements.chatInput.style.height = '48px';
  appendMessage('user', question);

  const loading = document.createElement('div');
  loading.className = 'loading';
  loading.textContent = '正在检索企业资料并生成回答...';
  elements.chatMessages.appendChild(loading);
  try {
    const result = await api('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, scenario: currentScenario }),
    });
    loading.remove();
    appendMessage('assistant', result.answer, result.sources || []);
  } catch (error) {
    loading.remove();
    appendMessage('assistant', `请求未完成：${error.message}`);
  } finally {
    querying = false;
    elements.btnSend.disabled = false;
    elements.chatInput.focus();
  }
}

elements.chatForm.addEventListener('submit', (event) => {
  event.preventDefault();
  sendMessage();
});
elements.chatInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});
elements.chatInput.addEventListener('input', () => {
  elements.chatInput.style.height = 'auto';
  elements.chatInput.style.height = `${Math.min(elements.chatInput.scrollHeight, 140)}px`;
});
document.querySelectorAll('#promptGrid button').forEach((button) => {
  button.addEventListener('click', () => {
    elements.chatInput.value = button.textContent;
    elements.chatInput.focus();
  });
});

elements.btnToken.addEventListener('click', () => {
  elements.tokenInput.value = sessionStorage.getItem('accessToken') || '';
  elements.tokenDialog.showModal();
});
elements.tokenForm.addEventListener('submit', (event) => {
  if (event.submitter?.value === 'cancel') return;
  event.preventDefault();
  const token = elements.tokenInput.value.trim();
  if (token) sessionStorage.setItem('accessToken', token);
  else sessionStorage.removeItem('accessToken');
  elements.tokenState.textContent = token ? '已设置' : '未设置';
  elements.tokenDialog.close();
  loadScenarios();
  checkStatus();
});

function closeNavigation() { document.body.classList.remove('nav-open'); }
elements.menuButton.addEventListener('click', () => document.body.classList.add('nav-open'));
elements.scrim.addEventListener('click', closeNavigation);

elements.tokenState.textContent = sessionStorage.getItem('accessToken') ? '已设置' : '未设置';
loadScenarios();
checkStatus();
elements.chatInput.focus();
