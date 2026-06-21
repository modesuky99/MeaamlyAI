// Particles Animation
function createParticles() {
  const container = document.querySelector('.particles');
  for (let i = 0; i < 50; i++) {
    const particle = document.createElement('div');
    particle.className = 'particle';
    particle.style.left = Math.random() * 100 + '%';
    particle.style.animationDuration = (Math.random() * 20 + 10) + 's';
    particle.style.animationDelay = (Math.random() * 20) + 's';
    particle.style.width = particle.style.height = (Math.random() * 4 + 1) + 'px';
    container.appendChild(particle);
  }
}
createParticles();

// Auto version check - reload if server version differs
(function checkVersion() {
  var currentVer = window.APP_VERSION;
  if (!currentVer) return;
  fetch('/api/status').then(function(r) { return r.json(); }).then(function(data) {
    if (data.version && data.version !== currentVer) {
      localStorage.setItem('_pending_update', data.version);
      window.location.reload(true);
    }
  })['catch'](function() {});
})();

// ==========================================
// Translation System (EN / AR)
// ==========================================
var currentLang = localStorage.getItem('lang') || document.documentElement.lang || 'ar';

var i18n = {
  ar: {
    login_subtitle: 'منصة الذكاء الاصطناعي المتطورة',
    email_label: 'البريد الإلكتروني',
    password_label: 'كلمة المرور',
    login_btn: 'تسجيل الدخول',
    no_account: 'ليس لديك حساب؟',
    contact_us: 'تواصل معنا',
    chat: 'المحادثة',
    new_chat: 'محادثة جديدة',
    models: 'الموديلات',
    admin: 'لوحة التحكم',
    settings: 'الإعدادات',
    lang_btn: 'English',
    select_model: 'اختر الموديل',
    connected: 'متصل',
    welcome_desc: 'أنا مساعدك الذكي <strong>meaamly AI</strong>، المدمج مع أحدث تقنيات AI. يمكنني مساعدتك في البرمجة، التحليل، الإجابة على أسئلتك، والمزيد!',
    admin_panel: '🛡️ لوحة التحكم',
    admin_desc: 'إدارة المستخدمين والنظام',
    settings_panel: '⚙️ الإعدادات الشخصية',
    settings_desc: 'تعديل بيانات حسابك',
    profile_name: 'الاسم الجديد',
    profile_email: 'البريد الإلكتروني الجديد',
    save_changes: '💾 حفظ التغييرات',
    change_password: '🔑 تغيير كلمة المرور',
    old_password: 'كلمة المرور القديمة',
    new_password: 'كلمة المرور الجديدة',
    version: '🔄 الإصدار',
    version_desc: 'الموقع يحدث نفسه تلقائياً عند توفر نسخة جديدة',
    send_placeholder: 'اكتب رسالتك هنا...',
    file_upload_title: 'إرفاق ملف',
    typing: 'يفكر...',
    login_error_empty: 'يرجى إدخال البريد الإلكتروني وكلمة المرور',
    login_processing: 'جاري تسجيل الدخول...',
    connected_ok: 'متصل',
  },
  en: {
    login_subtitle: 'Advanced AI Platform',
    email_label: 'Email',
    password_label: 'Password',
    login_btn: 'Sign In',
    no_account: "Don't have an account?",
    contact_us: 'Contact Us',
    chat: 'Chat',
    new_chat: 'New Chat',
    models: 'Models',
    admin: 'Admin Panel',
    settings: 'Settings',
    lang_btn: 'العربية',
    select_model: 'Select Model',
    connected: 'Connected',
    welcome_desc: 'I am your smart assistant <strong>meaamly AI</strong>, integrated with the latest AI technologies. I can help you with programming, analysis, answering questions, and more!',
    admin_panel: '🛡️ Admin Panel',
    admin_desc: 'User and system management',
    settings_panel: '⚙️ Personal Settings',
    settings_desc: 'Edit your account information',
    profile_name: 'New Name',
    profile_email: 'New Email',
    save_changes: '💾 Save Changes',
    change_password: '🔑 Change Password',
    old_password: 'Old Password',
    new_password: 'New Password',
    version: '🔄 Version',
    version_desc: 'The site updates automatically when a new version is available',
    send_placeholder: 'Type your message here...',
    file_upload_title: 'Attach file',
    typing: 'thinking...',
    login_error_empty: 'Please enter email and password',
    login_processing: 'Signing in...',
    connected_ok: 'Connected',
  }
};

function translatePage(lang) {
  currentLang = lang;
  localStorage.setItem('lang', lang);
  document.cookie = 'lang=' + lang + ';path=/;max-age=31536000';
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  var t = i18n[lang] || i18n.ar;
  document.querySelectorAll('[data-i18n]').forEach(function(el) {
    var key = el.getAttribute('data-i18n');
    if (t[key]) {
      el.innerHTML = t[key];
    }
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(function(el) {
    var key = el.getAttribute('data-i18n-placeholder');
    if (t[key]) {
      el.placeholder = t[key];
    }
  });
  // Update placeholders
  var input = document.getElementById('chatInput');
  if (input) input.placeholder = t.send_placeholder || input.placeholder;
  // Update login button text if not logging in
  var loginBtn = document.querySelector('.login-btn');
  if (loginBtn && loginBtn.textContent.indexOf('جاري') === -1 && loginBtn.textContent.indexOf('Signing') === -1) {
    loginBtn.textContent = t.login_btn;
  }
  // Update file upload title
  var fileBtn = document.getElementById('fileUploadBtn');
  if (fileBtn) fileBtn.title = t.file_upload_title;
  // Update status text
  var statusEl = document.querySelector('.status span:last-child');
  if (statusEl) statusEl.textContent = t.connected_ok;
}

// Initial translation from saved language
translatePage(currentLang);

// Language toggle
document.getElementById('langToggleBtn')?.addEventListener('click', function() {
  var newLang = currentLang === 'ar' ? 'en' : 'ar';
  translatePage(newLang);
  // Reload to apply backend language
  window.location.reload();
});
let currentUserRole = 'user';

// Toggle Password
document.querySelector('.toggle-password')?.addEventListener('click', function() {
  const input = document.getElementById('password');
  input.type = input.type === 'password' ? 'text' : 'password';
  this.textContent = input.type === 'password' ? '👁' : '🙈';
});

// Login
document.getElementById('loginForm')?.addEventListener('submit', async function(e) {
  e.preventDefault();
  const email = document.getElementById('email').value;
  const password = document.getElementById('password').value;
  const errorEl = document.getElementById('loginError');
  const btn = this.querySelector('.login-btn');
  btn.textContent = i18n[currentLang].login_processing;
  btn.disabled = true;
  errorEl.classList.remove('show');
  try {
    const response = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    const data = await response.json();
    if (response.ok) {
      localStorage.setItem('token', data.token);
      localStorage.setItem('userName', data.name || email.split('@')[0]);
      localStorage.setItem('userEmail', email);
      localStorage.setItem('model', data.model || 'meaamly');
      localStorage.setItem('role', data.role || 'user');
      localStorage.setItem('userId', data.user_id || '');
      currentUserId = data.user_id;
      currentUserRole = data.role;
      showDashboard();
    } else {
      errorEl.textContent = data.error || (currentLang === 'en' ? 'Invalid login credentials' : 'بيانات الدخول غير صحيحة');
      errorEl.classList.add('show');
    }
  } catch (err) {
    errorEl.textContent = currentLang === 'en' ? 'Connection error' : 'حدث خطأ في الاتصال';
    errorEl.classList.add('show');
  } finally {
    btn.textContent = 'تسجيل الدخول';
    btn.disabled = false;
  }
});

// Show Dashboard
function showDashboard() {
  document.getElementById('loginPage').style.display = 'none';
  document.getElementById('dashboard').classList.add('active');
  const userName = localStorage.getItem('userName') || 'مستخدم';
  const userEmail = localStorage.getItem('userEmail') || '';
  const userRole = localStorage.getItem('role') || 'user';
  currentUserRole = userRole;
  document.getElementById('userName').textContent = userName;
  document.getElementById('userEmailDisplay').textContent = userEmail;
  document.getElementById('userAvatar').textContent = userName.charAt(0).toUpperCase();

  // Show admin nav if admin
  if (userRole === 'admin') {
    document.getElementById('adminNavBtn').style.display = 'flex';
  }

  loadModelList();
  loadCurrentModel();
  addWelcomeMessage();
}

if (localStorage.getItem('token')) {
  currentUserRole = localStorage.getItem('role') || 'user';
  showDashboard();
}

// Logout
document.getElementById('logoutBtn')?.addEventListener('click', async function() {
  const token = localStorage.getItem('token');
  if (token) {
    try {
      await fetch('/api/logout', {
        method: 'POST',
        headers: { 'Authorization': 'Bearer ' + token }
      });
    } catch (e) { /* network issue, proceed with local cleanup anyway */ }
  }
  localStorage.removeItem('token');
  localStorage.removeItem('userName');
  localStorage.removeItem('userEmail');
  localStorage.removeItem('model');
  localStorage.removeItem('role');
  localStorage.removeItem('userId');
  document.getElementById('dashboard').classList.remove('active');
  document.getElementById('loginPage').style.display = 'flex';
  document.getElementById('chatMessages').innerHTML = '';
  document.getElementById('adminPanel').classList.remove('active');
  const sp = document.getElementById('settingsPanel');
  if (sp) sp.classList.remove('active');
});

// ==========================================
// Model Selector
// ==========================================
const selectorBtn = document.getElementById('modelSelectorBtn');
const modelDropdown = document.getElementById('modelDropdown');
const modelList = document.getElementById('modelList');
const modelSelectorIcon = document.getElementById('modelSelectorIcon');
const modelSelectorName = document.getElementById('modelSelectorName');

selectorBtn?.addEventListener('click', function(e) {
  e.stopPropagation();
  modelDropdown.classList.toggle('show');
});

document.addEventListener('click', function() {
  modelDropdown?.classList.remove('show');
});

async function loadModelList() {
  try {
    const response = await fetch('/api/models');
    const data = await response.json();
    renderModelList(data.models);
  } catch (e) {
    modelList.innerHTML = '<div class="model-loading" style="color:#f5576c">' + (currentLang === 'en' ? 'Error loading models' : 'خطأ في تحميل الموديلات') + '</div>';
  }
}

function renderModelList(models) {
  const currentModel = localStorage.getItem('model') || 'meaamly';
  modelList.innerHTML = models.map(m => `
    <div class="model-item ${m.key === currentModel ? 'active' : ''}" data-key="${m.key}">
      <div class="model-item-icon">${m.icon}</div>
      <div class="model-item-info">
        <div class="model-item-name">${m.name}</div>
        <div class="model-item-desc">${m.description}</div>
      </div>
      <div class="model-item-badge ${m.free ? 'free' : 'paid'}">${m.free ? 'مجاني' : 'مدفوع'}</div>
    </div>
  `).join('');

  document.querySelectorAll('.model-item').forEach(item => {
    item.addEventListener('click', async function() {
      const key = this.dataset.key;
      await selectModel(key);
    });
  });
}

async function loadCurrentModel() {
  try {
    const response = await fetch('/api/model/current');
    const data = await response.json();
    updateModelUI(data.key, data.name, data.icon);
  } catch (e) {}
}

async function selectModel(key) {
  try {
    const response = await fetch('/api/model/select', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + localStorage.getItem('token')
      },
      body: JSON.stringify({ model: key })
    });
    const data = await response.json();
    if (response.ok) {
      localStorage.setItem('model', key);
      updateModelUI(data.model, data.name, data.icon);
      modelDropdown.classList.remove('show');
      document.querySelectorAll('.model-item').forEach(el => {
        el.classList.toggle('active', el.dataset.key === key);
      });
    }
  } catch (e) {}
}

function updateModelUI(key, name, icon) {
  modelSelectorIcon.textContent = icon || '🧠';
  modelSelectorName.textContent = name || key;
}

// ==========================================
// Chat
// ==========================================
const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const welcomeScreen = document.getElementById('welcomeScreen');
const adminPanel = document.getElementById('adminPanel');
const mainTitle = document.getElementById('mainTitle');

let currentConvId = null;

function addWelcomeMessage() {
  chatMessages.innerHTML = '';
  welcomeScreen.style.display = 'flex';
  chatMessages.style.display = 'flex';
  if (adminPanel) adminPanel.classList.remove('active');
}

function addCopyButtons() {
  document.querySelectorAll('.message-content pre').forEach(pre => {
    if (pre.querySelector('.copy-btn')) return;
    const btn = document.createElement('button');
    btn.className = 'copy-btn';
    btn.textContent = '📋 نسخ';
    pre.style.position = 'relative';
    pre.prepend(btn);
    btn.addEventListener('click', function(e) {
      e.stopPropagation();
      const code = pre.querySelector('code')?.textContent || pre.textContent.replace('📋 نسخ', '').trim();
      navigator.clipboard.writeText(code).then(() => {
        btn.textContent = '✅ تم';
        btn.classList.add('copied');
        setTimeout(() => {
          btn.textContent = '📋 نسخ';
          btn.classList.remove('copied');
        }, 2000);
      }).catch(() => {
        btn.textContent = '❌ خطأ';
        setTimeout(() => btn.textContent = '📋 نسخ', 2000);
      });
    });
  });
}

function addMessage(content, type) {
  welcomeScreen.style.display = 'none';
  chatMessages.style.display = 'flex';
  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${type}`;
  const now = new Date();
  const timeStr = now.getHours().toString().padStart(2, '0') + ':' + now.getMinutes().toString().padStart(2, '0');
  const avatar = type === 'ai' ? '<img src="/static/images/meaamly.png" style="width:36px;height:36px;border-radius:50%">' : '👤';
  const parsedContent = marked ? marked.parse(content) : content;
  messageDiv.innerHTML = `
    <div class="message-avatar">${avatar}</div>
    <div class="message-content">
      ${parsedContent}
      <div class="message-time">${timeStr}</div>
    </div>
  `;
  chatMessages.appendChild(messageDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  addCopyButtons();
}

function addTypingIndicator() {
  welcomeScreen.style.display = 'none';
  chatMessages.style.display = 'flex';
  const div = document.createElement('div');
  div.className = 'message ai';
  div.id = 'typingIndicator';
  const modelName = modelSelectorName.textContent || 'meaamly AI';
  div.innerHTML = `
    <div class="message-avatar"><img src="/static/images/meaamly.png" style="width:36px;height:36px;border-radius:50%"></div>
    <div class="message-content">
      <div style="display:flex;align-items:center;gap:10px">
        <div class="typing-indicator" style="display:flex;gap:4px;padding:0">
          <span></span><span></span><span></span>
        </div>
        <span style="font-size:12px;color:rgba(255,255,255,0.4)">${modelName} ${i18n[currentLang].typing}</span>
      </div>
    </div>
  `;
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTypingIndicator() {
  const el = document.getElementById('typingIndicator');
  if (el) el.remove();
}

async function sendMessage() {
  const message = chatInput.value.trim();
  if (!message && !selectedFile) return;
  chatInput.value = '';
  chatInput.style.height = '52px';

  let fullMessage = message;
  let fileContent = null;

  if (selectedFile) {
    try {
      var fileData = await uploadFile(selectedFile);
      fileContent = fileData.content;
      var fileInfo = '📎 **الملف المرفق:** `' + fileData.filename + '` (' + (fileData.size / 1024).toFixed(1) + ' KB)\n\n```\n' + fileData.content.substring(0, 3000) + '\n```';
      fullMessage = message
        ? message + '\n\n' + fileInfo
        : 'حلل هذا الملف وأعطني ملخصاً عنه:\n\n' + fileInfo;
      addMessage('📎 تم إرفاق: **' + fileData.filename + '** (' + (fileData.size / 1024).toFixed(1) + ' KB)', 'user');
      selectedFile = null;
      document.getElementById('fileInput').value = '';
      document.getElementById('fileInfo').style.display = 'none';
    } catch (err) {
      addMessage('❌ خطأ في رفع الملف: ' + err.message, 'ai');
      return;
    }
  }

  addMessage(message || '📎 طلب تحليل الملف المرفق', 'user');
  addTypingIndicator();
  try {
    const modelKey = localStorage.getItem('model') || 'meaamly';
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + localStorage.getItem('token')
      },
      body: JSON.stringify({ message: fullMessage, model: modelKey, conversation_id: currentConvId })
    });
    removeTypingIndicator();
    if (response.ok) {
      const data = await response.json();
      currentConvId = data.conversation_id;
      addMessage(data.response, 'ai');
      if (data.model && data.model_name) {
        updateModelUI(data.model, data.model_name, modelSelectorIcon.textContent);
      }
    } else {
      addMessage(currentLang === 'en' ? 'Sorry, an error occurred processing your request.' : 'عذراً، حدث خطأ في معالجة طلبك.', 'ai');
    }
  } catch (err) {
    removeTypingIndicator();
    addMessage(currentLang === 'en' ? 'Sorry, a connection error occurred.' : 'عذراً، حدث خطأ في الاتصال بالخادم.', 'ai');
  }
}

sendBtn?.addEventListener('click', sendMessage);
chatInput?.addEventListener('keydown', function(e) {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
});
chatInput?.addEventListener('input', function() {
  this.style.height = '52px';
  this.style.height = Math.min(this.scrollHeight, 150) + 'px';
});

document.querySelectorAll('.suggestion-chip').forEach(chip => {
  chip.addEventListener('click', function() {
    chatInput.value = this.textContent;
    sendMessage();
  });
});

// New Chat
document.getElementById('newChatBtn')?.addEventListener('click', async function() {
  currentConvId = null;
  chatMessages.innerHTML = '';
  welcomeScreen.style.display = 'flex';
  chatMessages.style.display = 'flex';
  if (adminPanel) adminPanel.classList.remove('active');
  try {
    await fetch('/api/chat/reset', {
      method: 'POST',
      headers: { 'Authorization': 'Bearer ' + localStorage.getItem('token') }
    });
  } catch (e) {}
});

// ==========================================
// Navigation
// ==========================================
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', function() {
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    this.classList.add('active');
  });
});

document.getElementById('chatNavBtn')?.addEventListener('click', function() {
  hideAllPanels();
  chatMessages.style.display = 'flex';
  document.querySelector('.chat-input-area').style.display = 'flex';
  if (welcomeScreen.style.display !== 'none') welcomeScreen.style.display = 'flex';
  mainTitle.textContent = '🧠 المحادثة مع ✦ ᴍᴇᴀᴀᴍʟʏ ᴀɪ ✦';
});

document.getElementById('adminNavBtn')?.addEventListener('click', function() {
  if (adminPanel) {
    hideAllPanels();
    adminPanel.classList.add('active');
    mainTitle.textContent = '🛡️ لوحة التحكم';
    loadAdminPanel();
  }
});

document.getElementById('settingsNavBtn')?.addEventListener('click', function() {
  const settingsPanel = document.getElementById('settingsPanel');
  if (settingsPanel) {
    hideAllPanels();
    settingsPanel.classList.add('active');
    mainTitle.textContent = '⚙️ الإعدادات الشخصية';
    document.getElementById('profileName').value = localStorage.getItem('userName') || '';
    document.getElementById('profileEmail').value = localStorage.getItem('userEmail') || '';
  }
});

document.getElementById('modelsNavBtn')?.addEventListener('click', function() {
  modelDropdown.classList.toggle('show');
});

function hideAllPanels() {
  chatMessages.style.display = 'none';
  welcomeScreen.style.display = 'none';
  document.querySelector('.chat-input-area').style.display = 'none';
  if (adminPanel) adminPanel.classList.remove('active');
  const sp = document.getElementById('settingsPanel');
  if (sp) sp.classList.remove('active');
}

// ==========================================
// Admin Panel
// ==========================================
async function loadAdminPanel() {
  await loadAdminStats();
  await loadAdminUsers();
}

async function loadAdminStats() {
  try {
    const response = await fetch('/api/admin/stats', {
      headers: { 'Authorization': 'Bearer ' + localStorage.getItem('token') }
    });
    if (response.ok) {
      const data = await response.json();
      document.getElementById('statUsers').textContent = data.total_users;
      document.getElementById('statAdmins').textContent = data.admin_count;
      document.getElementById('statRegular').textContent = data.user_count;
    }
  } catch (e) {}
}

async function loadAdminUsers() {
  try {
    const response = await fetch('/api/admin/users', {
      headers: { 'Authorization': 'Bearer ' + localStorage.getItem('token') }
    });
    if (response.ok) {
      const data = await response.json();
      renderAdminUsers(data.users);
    }
  } catch (e) {}
}

function renderAdminUsers(users) {
  const tbody = document.getElementById('adminUsersBody');
  const currentUserId = localStorage.getItem('userId');
  tbody.innerHTML = users.map((u, i) => `
    <tr>
      <td>${i + 1}</td>
      <td>${u.email}</td>
      <td>${u.name}</td>
      <td><span class="role-badge ${u.role}">${u.role === 'admin' ? 'مشرف' : 'مستخدم'}</span></td>
      <td style="font-size:12px;color:rgba(255,255,255,0.5)">${u.model || 'meaamly'}</td>
      <td class="${u.is_active ? 'user-active' : 'user-inactive'}">${u.is_active ? '✓ نشط' : '✗ غير نشط'}</td>
      <td>
        ${String(u.id) !== String(currentUserId)
          ? `<button class="delete-user-btn" data-id="${u.id}" data-email="${u.email}">🗑️ حذف</button>`
          : `<span style="font-size:12px;color:rgba(255,255,255,0.3)">—</span>`}
      </td>
    </tr>
  `).join('');

  document.querySelectorAll('.delete-user-btn').forEach(btn => {
    btn.addEventListener('click', async function() {
      if (confirm(`هل أنت متأكد من حذف المستخدم "${this.dataset.email}"؟`)) {
        await deleteUser(this.dataset.id);
      }
    });
  });
}

async function deleteUser(userId) {
  try {
    const response = await fetch('/api/admin/users/' + userId, {
      method: 'DELETE',
      headers: { 'Authorization': 'Bearer ' + localStorage.getItem('token') }
    });
    if (response.ok) {
      showAdminMessage('success', '✅ تم حذف المستخدم بنجاح');
      loadAdminUsers();
      loadAdminStats();
    } else {
      const data = await response.json();
      showAdminMessage('error', '❌ ' + (data.error || 'فشل الحذف'));
    }
  } catch (e) {
    showAdminMessage('error', '❌ خطأ في الاتصال');
  }
}

document.getElementById('adminAddUserBtn')?.addEventListener('click', async function() {
  const email = document.getElementById('adminNewEmail').value.trim();
  const name = document.getElementById('adminNewName').value.trim();
  const password = document.getElementById('adminNewPassword').value;
  if (!email || !name || !password) {
    showAdminMessage('error', '❌ جميع الحقول مطلوبة');
    return;
  }
  try {
    const response = await fetch('/api/admin/users', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + localStorage.getItem('token')
      },
      body: JSON.stringify({ email, name, password, role: 'user' })
    });
    if (response.ok) {
      showAdminMessage('success', '✅ تم إضافة المستخدم بنجاح');
      document.getElementById('adminNewEmail').value = '';
      document.getElementById('adminNewName').value = '';
      document.getElementById('adminNewPassword').value = '';
      loadAdminUsers();
      loadAdminStats();
    } else {
      const data = await response.json();
      showAdminMessage('error', '❌ ' + (data.error || 'فشل الإضافة'));
    }
  } catch (e) {
    showAdminMessage('error', '❌ خطأ في الاتصال');
  }
});

function showAdminMessage(type, text) {
  const container = document.getElementById('adminMessages');
  const div = document.createElement('div');
  div.className = type === 'success' ? 'admin-success' : 'admin-error';
  div.textContent = text;
  container.appendChild(div);
  setTimeout(() => div.remove(), 4000);
}

// ==========================================
// Profile / Settings
// ==========================================
document.getElementById('saveProfileBtn')?.addEventListener('click', async function() {
  const name = document.getElementById('profileName').value.trim();
  const email = document.getElementById('profileEmail').value.trim();
  const msgEl = document.getElementById('settingsMessages');
  if (!name && !email) {
    msgEl.innerHTML = '<div class="admin-error">❌ أدخل اسماً أو بريداً إلكترونياً جديداً</div>';
    setTimeout(() => msgEl.innerHTML = '', 3000);
    return;
  }
  try {
    const response = await fetch('/api/account/profile', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + localStorage.getItem('token')
      },
      body: JSON.stringify({ name: name || undefined, email: email || undefined })
    });
    const data = await response.json();
    if (response.ok) {
      if (data.name) {
        localStorage.setItem('userName', data.name);
        document.getElementById('userName').textContent = data.name;
        document.getElementById('userAvatar').textContent = data.name.charAt(0).toUpperCase();
      }
      if (data.email) {
        localStorage.setItem('userEmail', data.email);
        document.getElementById('userEmailDisplay').textContent = data.email;
      }
      msgEl.innerHTML = '<div class="admin-success">✅ تم حفظ التغييرات بنجاح</div>';
      setTimeout(() => msgEl.innerHTML = '', 3000);
    } else {
      msgEl.innerHTML = '<div class="admin-error">❌ ' + (data.error || 'فشل الحفظ') + '</div>';
      setTimeout(() => msgEl.innerHTML = '', 3000);
    }
  } catch (e) {
    msgEl.innerHTML = '<div class="admin-error">❌ خطأ في الاتصال</div>';
    setTimeout(() => msgEl.innerHTML = '', 3000);
  }
});

document.getElementById('settingsChangePwdBtn')?.addEventListener('click', async function() {
  const oldPwd = document.getElementById('settingsOldPwd').value;
  const newPwd = document.getElementById('settingsNewPwd').value;
  const msgEl = document.getElementById('settingsPwdMsg');
  if (!oldPwd || !newPwd) {
    msgEl.textContent = '❌ جميع الحقول مطلوبة';
    msgEl.style.color = '#f5576c';
    return;
  }
  if (newPwd.length < 6) {
    msgEl.textContent = '❌ كلمة المرور الجديدة 6 أحرف على الأقل';
    msgEl.style.color = '#f5576c';
    return;
  }
  try {
    const response = await fetch('/api/account/password', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + localStorage.getItem('token')
      },
      body: JSON.stringify({ old_password: oldPwd, new_password: newPwd })
    });
    const data = await response.json();
    if (response.ok) {
      msgEl.textContent = '✅ ' + (data.message || 'تم التغيير');
      msgEl.style.color = '#4caf50';
      document.getElementById('settingsOldPwd').value = '';
      document.getElementById('settingsNewPwd').value = '';
    } else {
      msgEl.textContent = '❌ ' + (data.error || 'فشل التغيير');
      msgEl.style.color = '#f5576c';
    }
  } catch (e) {
    msgEl.textContent = '❌ خطأ في الاتصال';
    msgEl.style.color = '#f5576c';
  }
});

// ==========================================
// Password Change (Admin)
// ==========================================
document.getElementById('changePwdBtn')?.addEventListener('click', async function() {
  const oldPwd = document.getElementById('oldPassword').value;
  const newPwd = document.getElementById('newPassword').value;
  const msgEl = document.getElementById('pwdChangeMsg');
  if (!oldPwd || !newPwd) {
    msgEl.textContent = '❌ جميع الحقول مطلوبة';
    msgEl.style.color = '#f5576c';
    return;
  }
  if (newPwd.length < 6) {
    msgEl.textContent = '❌ كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل';
    msgEl.style.color = '#f5576c';
    return;
  }
  try {
    const response = await fetch('/api/account/password', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + localStorage.getItem('token')
      },
      body: JSON.stringify({ old_password: oldPwd, new_password: newPwd })
    });
    const data = await response.json();
    if (response.ok) {
      msgEl.textContent = '✅ ' + (data.message || 'تم تغيير كلمة المرور بنجاح');
      msgEl.style.color = '#4caf50';
      document.getElementById('oldPassword').value = '';
      document.getElementById('newPassword').value = '';
    } else {
      msgEl.textContent = '❌ ' + (data.error || 'فشل تغيير كلمة المرور');
      msgEl.style.color = '#f5576c';
    }
  } catch (e) {
    msgEl.textContent = '❌ خطأ في الاتصال';
    msgEl.style.color = '#f5576c';
  }
});

// ==========================================
// Service Worker registration (only if browser supports)
// ==========================================
var APP_SW_VERSION = window.APP_VERSION || '4.2.0';
var versionEl = document.getElementById('appVersionNum');
if (versionEl) versionEl.textContent = APP_SW_VERSION;

// Show pending update notification if reloaded
if (localStorage.getItem('_pending_update')) {
  var pendingVer = localStorage.getItem('_pending_update');
  if (pendingVer !== APP_SW_VERSION) {
    document.getElementById('updateNotification').style.display = 'flex';
    document.getElementById('updateNotification').querySelector('span').textContent = '📦 تم التحديث إلى ' + pendingVer;
  }
  localStorage.removeItem('_pending_update');
}

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js', { scope: '/' }).then(function(reg) {
    // Check for SW updates every 30 seconds
    setInterval(function() { reg.update(); }, 30000);
    reg.addEventListener('updatefound', function() {
      var newSW = reg.installing;
      newSW.addEventListener('statechange', function() {
        if (newSW.state === 'installed' && navigator.serviceWorker.controller) {
          document.getElementById('updateNotification').style.display = 'flex';
        }
      });
    });
  })['catch'](function() {});
}

document.getElementById('updateBtn')?.addEventListener('click', function() {
  if (navigator.serviceWorker.controller) {
    navigator.serviceWorker.controller.postMessage('skipWaiting');
  }
  window.location.reload(true);
});

// ==========================================
// File Upload
// ==========================================
var selectedFile = null;

document.getElementById('fileUploadBtn')?.addEventListener('click', function() {
  document.getElementById('fileInput').click();
});

document.getElementById('fileInput')?.addEventListener('change', function(e) {
  var file = e.target.files[0];
  if (!file) return;
  selectedFile = file;
  document.getElementById('fileName').textContent = '📄 ' + file.name + ' (' + (file.size / 1024).toFixed(1) + ' KB)';
  document.getElementById('fileInfo').style.display = 'flex';
});

document.getElementById('removeFileBtn')?.addEventListener('click', function() {
  selectedFile = null;
  document.getElementById('fileInput').value = '';
  document.getElementById('fileInfo').style.display = 'none';
});

async function uploadFile(file) {
  var formData = new FormData();
  formData.append('file', file);
  var response = await fetch('/api/upload', {
    method: 'POST',
    headers: { 'Authorization': 'Bearer ' + localStorage.getItem('token') },
    body: formData
  });
  if (!response.ok) {
    var errData = await response.json();
    throw new Error(errData.error || 'فشل رفع الملف');
  }
  return await response.json();
}
