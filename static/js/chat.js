// ============================================================
// Chat Logic - Knowledge Base Q&A
// ============================================================

const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const btnSend = document.getElementById('btnSend');
const kbStatus = document.getElementById('kbStatus');
const fileInput = document.getElementById('fileInput');
const uploadArea = document.getElementById('uploadArea');
const fileListEl = document.getElementById('fileList');
const btnUpload = document.getElementById('btnUpload');
const btnClear = document.getElementById('btnClear');

let selectedFiles = [];
let isQuerying = false;

// ============================================================
// Knowledge Base Status
// ============================================================
async function checkStatus() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    updateStatusBadge(data.ready);
  } catch (e) {
    updateStatusBadge(false);
  }
}

function updateStatusBadge(ready) {
  if (ready) {
    kbStatus.className = 'status-badge';
    kbStatus.innerHTML = '<span class="dot"></span> 知识库已就绪';
  } else {
    kbStatus.className = 'status-badge off';
    kbStatus.innerHTML = '<span class="dot" style="background:#7a8a9a"></span> 知识库为空';
  }
}

// ============================================================
// File Upload
// ============================================================
uploadArea.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', () => {
  selectedFiles = Array.from(fileInput.files);
  renderFileList();
});

uploadArea.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadArea.style.borderColor = 'var(--accent2)';
});
uploadArea.addEventListener('dragleave', () => {
  uploadArea.style.borderColor = 'var(--border)';
});
uploadArea.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadArea.style.borderColor = 'var(--border)';
  selectedFiles = Array.from(e.dataTransfer.files).filter(
    f => f.name.match(/\.(pdf|txt|md)$/i)
  );
  renderFileList();
});

function renderFileList() {
  if (selectedFiles.length === 0) {
    fileListEl.innerHTML = '';
    btnUpload.style.display = 'none';
    return;
  }
  fileListEl.innerHTML = selectedFiles.map(f =>
    `<div class="file-item">📎 ${f.name} (${formatSize(f.size)})</div>`
  ).join('');
  btnUpload.style.display = 'block';
}

function formatSize(bytes) {
  return bytes < 1024 ? bytes + ' B' :
    bytes < 1048576 ? (bytes / 1024).toFixed(1) + ' KB' :
    (bytes / 1048576).toFixed(1) + ' MB';
}

btnUpload.addEventListener('click', async () => {
  if (selectedFiles.length === 0) return;
  btnUpload.disabled = true;
  btnUpload.textContent = '导入中...';

  const form = new FormData();
  for (const f of selectedFiles) form.append('files', f);

  try {
    const res = await fetch('/api/upload', { method: 'POST', body: form });
    const data = await res.json();
    if (data.ok) {
      showToast(`成功导入 ${data.count} 个文档`, 'success');
      selectedFiles = [];
      fileListEl.innerHTML = '';
      btnUpload.style.display = 'none';
      fileInput.value = '';
      checkStatus();
    } else {
      showToast('导入失败', 'error');
    }
  } catch (e) {
    showToast('导入失败: ' + e.message, 'error');
  } finally {
    btnUpload.disabled = false;
    btnUpload.textContent = '导入到知识库';
  }
});

// ============================================================
// Clear KB
// ============================================================
btnClear.addEventListener('click', async () => {
  if (!confirm('确定要清空所有知识库数据吗？')) return;
  try {
    await fetch('/api/clear', { method: 'POST' });
    showToast('知识库已清空', 'success');
    checkStatus();
  } catch (e) {
    showToast('清空失败', 'error');
  }
});

// ============================================================
// Chat
// ============================================================
btnSend.addEventListener('click', sendMessage);
chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

// Enter/Shift+Enter handling
chatInput.addEventListener('input', () => {
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
});

async function sendMessage() {
  const question = chatInput.value.trim();
  if (!question || isQuerying) return;

  isQuerying = true;
  btnSend.disabled = true;
  chatInput.value = '';
  chatInput.style.height = '48px';

  // Add user message
  appendMessage('user', question);

  // Show loading
  const loadEl = document.createElement('div');
  loadEl.className = 'loading-indicator';
  loadEl.innerHTML = '<span></span><span></span><span></span>';
  loadEl.id = 'loadingEl';
  chatMessages.appendChild(loadEl);
  chatMessages.scrollTop = chatMessages.scrollHeight;

  // Avatar: listening -> thinking
  if (window.setAvatarState) window.setAvatarState('listening');
  setTimeout(() => {
    if (window.setAvatarState) window.setAvatarState('thinking');
  }, 400);

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || '查询失败');
    }

    const data = await res.json();

    // Remove loading
    document.getElementById('loadingEl')?.remove();

    // Avatar: speaking
    if (window.setAvatarState) window.setAvatarState('speaking');

    // Add AI response
    appendMessage('ai', data.answer, data.sources || []);

    // Reset avatar after a delay
    setTimeout(() => {
      if (window.setAvatarState) window.setAvatarState('idle');
    }, 2000);

  } catch (e) {
    document.getElementById('loadingEl')?.remove();
    appendMessage('ai', '❌ 查询出错：' + e.message, []);
    if (window.setAvatarState) window.setAvatarState('idle');
  } finally {
    isQuerying = false;
    btnSend.disabled = false;
    chatInput.focus();
  }
}

function appendMessage(role, content, sources = []) {
  const div = document.createElement('div');
  div.className = `msg ${role}`;

  // Convert newlines to <br>
  const html = content.replace(/\n/g, '<br>');
  div.innerHTML = html;

  // Sources
  if (sources.length > 0) {
    const toggle = document.createElement('div');
    toggle.className = 'sources-toggle';
    toggle.textContent = `📎 查看 ${sources.length} 个引用来源`;
    const panel = document.createElement('div');
    panel.className = 'sources-panel';
    panel.innerHTML = sources.map((s, i) =>
      `<div style="margin-bottom:6px"><b>[${i+1}] ${s.source}</b></div>${s.snippet}`
    ).join('<div style="margin:8px 0;border-top:1px solid rgba(255,255,255,0.05)"></div>');

    toggle.addEventListener('click', () => {
      panel.classList.toggle('open');
      toggle.textContent = panel.classList.contains('open')
        ? '📎 收起引用来源'
        : `📎 查看 ${sources.length} 个引用来源`;
      chatMessages.scrollTop = chatMessages.scrollHeight;
    });

    div.appendChild(toggle);
    div.appendChild(panel);
  }

  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ============================================================
// Toast
// ============================================================
function showToast(msg, type) {
  const existing = document.querySelector('.toast');
  if (existing) existing.remove();

  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

// ============================================================
// Init
// ============================================================
checkStatus();
setInterval(checkStatus, 30000);
chatInput.focus();