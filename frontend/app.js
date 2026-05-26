/* ─── Config ─── */
const API_BASE = "";
const DEBUG = true;
function log(...args) { if (DEBUG) console.log("[APP]", ...args); }
window.onerror = function (msg, url, line) { console.error("[GLOBAL ERROR]", msg, url, line); };

// ─── DOM refs: login ───
const loginScreen = document.getElementById("login-screen");
const registerSuccessScreen = document.getElementById("register-success-screen");
const loginUsername = document.getElementById("login-username");
const loginPassword = document.getElementById("login-password");
const loginBtn = document.getElementById("login-btn");
const loginError = document.getElementById("login-error");
const regUsername = document.getElementById("reg-username");
const regPassword = document.getElementById("reg-password");
const regPassword2 = document.getElementById("reg-password2");
const regBtn = document.getElementById("reg-btn");
const regError = document.getElementById("reg-error");
const tabs = document.querySelectorAll(".tab");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const gotoLoginBtn = document.getElementById("goto-login-btn");

// ─── DOM refs: main app ───
const mainApp = document.getElementById("main-app");
const sidebar = document.getElementById("sidebar");
const sidebarToggle = document.getElementById("sidebar-toggle");
const sidebarCloseBtn = document.getElementById("sidebar-close-btn");
const newChatBtn = document.getElementById("new-chat-btn");
const chatList = document.getElementById("chat-list");
const headerTitle = document.getElementById("current-chat-title");
const chat = document.getElementById("chat");
const input = document.getElementById("input");
const sendBtn = document.getElementById("send");
const profileBtn = document.getElementById("profile-btn");
const settingsBtn = document.getElementById("settings-btn");
const profileNavBtn = document.getElementById("profile-nav-btn");
const settingsNavBtn = document.getElementById("settings-nav-btn");
const logoutBtn = document.getElementById("logout-btn");

// ─── DOM refs: profile ───
const profileScreen = document.getElementById("profile-screen");
const profileBackBtn = document.getElementById("profile-back-btn");
const profileUsername = document.getElementById("profile-username");
const profileDisplayName = document.getElementById("profile-display-name");
const profileSaveBtn = document.getElementById("profile-save-btn");
const profileStatus = document.getElementById("profile-status");

// ─── DOM refs: settings ───
const settingsScreen = document.getElementById("settings-screen");
const settingsBackBtn = document.getElementById("settings-back-btn");
const settingsStatus = document.getElementById("settings-status");
const langOptions = document.getElementById("lang-options");
const styleOptions = document.getElementById("style-options");
const memoryToggle = document.getElementById("memory-toggle");
const memoryText = document.getElementById("memory-text");

// ─── State ───
let _activeSessionId = null;
let _cachedSettings = null;

// ─── UUID helper ───
function generateUUID() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
    var r = Math.random() * 16 | 0;
    return (c === "x" ? r : (r & 0x3 | 0x8)).toString(16);
  });
}

// ─── Auth helpers ───
function getAuth() {
  return {
    user_id: localStorage.getItem("user_id"),
    token: localStorage.getItem("auth_token"),
    session_id: localStorage.getItem("session_id") || "",
  };
}

function setAuth(user_id, token) {
  localStorage.setItem("user_id", user_id);
  localStorage.setItem("auth_token", token);
}

function clearAuth() {
  localStorage.removeItem("user_id");
  localStorage.removeItem("auth_token");
  localStorage.removeItem("active_session_id");
}

function showScreen(screen) {
  var arr = ["login-screen", "register-success-screen", "main-app", "profile-screen", "settings-screen"];
  arr.forEach(function (id) { document.getElementById(id).style.display = "none"; });
  if (screen === "login") loginScreen.style.display = "flex";
  else if (screen === "register-success") registerSuccessScreen.style.display = "flex";
  else if (screen === "main") mainApp.style.display = "flex";
  else if (screen === "profile") profileScreen.style.display = "flex";
  else if (screen === "settings") settingsScreen.style.display = "flex";
}

// ─── Input error styling ───
function clearInputErrors() {
  [loginUsername, loginPassword, regUsername, regPassword, regPassword2].forEach(function (el) {
    if (el) el.classList.remove("input-error");
  });
}
function setInputError(input) { if (input) input.classList.add("input-error"); }

// ─── Sidebar ───
function toggleSidebar() { sidebar.classList.toggle("open"); }
function closeSidebar() { sidebar.classList.remove("open"); }

// ─── Toast notifications ───
function showToast(msg, type) {
  var el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.className = "toast " + (type || "error");
  el.style.display = "block";
  setTimeout(function () { el.style.display = "none"; }, 4000);
}

// ─── Inline markdown rendering ───
function renderInlineMarkdown(text) {
  // code first (avoid processing inside)
  text = text.replace(/`([^`]+)`/g, "<code>$1</code>");
  // bold
  text = text.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  // italic
  text = text.replace(/\*([^*]+)\*/g, "<em>$1</em>");
  return text;
}

// ─── Message formatting with markdown support ───
function formatMessageText(text) {
  var html = "";
  var lines = text.split("\n");
  var inList = false;
  var inCodeBlock = false;
  var codeBuffer = "";
  for (var i = 0; i < lines.length; i++) {
    var raw = lines[i];
    var line = raw.trim();
    // Code block
    if (line.startsWith("```")) {
      if (inCodeBlock) {
        html += "<pre><code>" + escapeHtml(codeBuffer) + "</code></pre>";
        codeBuffer = "";
        inCodeBlock = false;
      } else {
        if (inList) { html += "</ul>"; inList = false; }
        inCodeBlock = true;
      }
      continue;
    }
    if (inCodeBlock) {
      codeBuffer += (codeBuffer ? "\n" : "") + raw;
      continue;
    }
    // Empty line
    if (!line) {
      if (inList) { html += "</ul>"; inList = false; }
      continue;
    }
    // Header
    if (line.match(/^#{1,3}\s/)) {
      if (inList) { html += "</ul>"; inList = false; }
      var level = line.match(/^#+/)[0].length;
      var hContent = renderInlineMarkdown(escapeHtml(line.replace(/^#+\s/, "")));
      html += "<h" + level + ">" + hContent + "</h" + level + ">";
      continue;
    }
    // Bullet point
    if (line.match(/^[-*•]\s/)) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += "<li>" + renderInlineMarkdown(escapeHtml(line.replace(/^[-*•]\s/, ""))) + "</li>";
    } else if (line.match(/^\d+\.\s/)) {
      // Numbered list
      if (inList) { html += "</ul>"; inList = false; }
      html += "<p>" + renderInlineMarkdown(escapeHtml(line)) + "</p>";
    } else {
      if (inList) { html += "</ul>"; inList = false; }
      html += "<p>" + renderInlineMarkdown(escapeHtml(line)) + "</p>";
    }
  }
  if (inList) html += "</ul>";
  if (inCodeBlock) html += "<pre><code>" + escapeHtml(codeBuffer) + "</code></pre>";
  return html || escapeHtml(text);
}

function escapeHtml(str) {
  var div = document.createElement("div");
  div.appendChild(document.createTextNode(str));
  return div.innerHTML;
}

// ─── Chat rendering ───
function scrollBottom() { chat.scrollTop = chat.scrollHeight; }

function removeEmpty() {
  var el = chat.querySelector(".empty");
  if (el) el.remove();
}

function userMsg(text) {
  removeEmpty();
  var d = document.createElement("div");
  d.className = "msg user";
  d.innerHTML = formatMessageText(text);
  chat.appendChild(d);
  scrollBottom();
}

function aiMsg(text) {
  removeEmpty();
  var d = document.createElement("div");
  d.className = "msg ai";
  var badge = document.createElement("div");
  badge.className = "msg-ai-label";
  badge.textContent = "AI Assistant";
  d.appendChild(badge);
  var content = document.createElement("div");
  content.className = "msg-content";
  content.innerHTML = formatMessageText(text);
  d.appendChild(content);
  chat.appendChild(d);
  scrollBottom();
}

function thinkingOn() {
  var d = document.createElement("div");
  d.className = "thinking";
  d.id = "th";
  d.textContent = "AI думает...";
  chat.appendChild(d);
  scrollBottom();
}

function thinkingOff() {
  var el = document.getElementById("th");
  if (el) el.remove();
}

function createAiBubble() {
  var d = document.createElement("div");
  d.className = "msg ai streaming";
  var badge = document.createElement("div");
  badge.className = "msg-ai-label";
  badge.textContent = "AI Assistant";
  var content = document.createElement("div");
  content.className = "msg-content";
  var cursor = document.createElement("span");
  cursor.className = "cursor";
  cursor.textContent = "\u258D";
  d.appendChild(badge);
  d.appendChild(content);
  d.appendChild(cursor);
  chat.appendChild(d);
  scrollBottom();
  return { root: d, content: content, cursor: cursor };
}

function clearChat() {
  chat.innerHTML = '<div class="empty" style="text-align:center;color:var(--text-muted);margin-top:30px;font-size:14px;">Напишите сообщение, чтобы начать</div>';
}

// ─── Chat context menu (delete) ───
var _contextSessionId = null;
var _longPressTimer = null;

function showContextMenu(sessionId, x, y) {
  _contextSessionId = sessionId;
  var overlay = document.getElementById("chat-context-overlay");
  var menu = document.getElementById("chat-context-menu");
  overlay.style.display = "flex";
  // Position menu near click/tap
  var vw = Math.max(document.documentElement.clientWidth || 0, window.innerWidth || 0);
  var vh = Math.max(document.documentElement.clientHeight || 0, window.innerHeight || 0);
  var mx = Math.min(x, vw - 200);
  var my = Math.min(y, vh - 120);
  menu.style.left = Math.max(8, mx) + "px";
  menu.style.top = Math.max(8, my) + "px";
}

function dismissContextMenu() {
  document.getElementById("chat-context-overlay").style.display = "none";
  _contextSessionId = null;
}

async function deleteChatHandler() {
  if (!_contextSessionId) return;
  var auth = getAuth();
  try {
    var data = await apiFetch("/chats/delete", { user_id: auth.user_id, token: auth.token, session_id: _contextSessionId });
    if (data.status === "ok") {
      var items = chatList.querySelectorAll(".chat-list-item");
      items.forEach(function (item) {
        if (item.dataset.sessionId === _contextSessionId) {
          item.style.transition = "all .3s ease";
          item.style.opacity = "0";
          item.style.transform = "translateX(-20px)";
          setTimeout(function () { item.remove(); }, 300);
        }
      });
      if (_activeSessionId === _contextSessionId) {
        // Switch to first remaining chat or create new
        var remaining = chatList.querySelector(".chat-list-item");
        if (remaining) { switchChat(remaining.dataset.sessionId); }
        else { createNewChat(); }
      }
      dismissContextMenu();
    }
  } catch (err) { log("DELETE_CHAT_ERROR", err); dismissContextMenu(); }
}

document.getElementById("context-delete-btn").addEventListener("click", deleteChatHandler);
document.getElementById("context-cancel-btn").addEventListener("click", dismissContextMenu);

// ─── API ───
async function apiFetch(endpoint, body) {
  var res = await fetch(API_BASE + endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

// ─── Auth handlers ───
async function handleLogin() {
  clearInputErrors();
  loginError.textContent = "";
  var username = loginUsername.value.trim();
  var password = loginPassword.value.trim();
  if (!username || !password) {
    if (!username) setInputError(loginUsername);
    if (!password) setInputError(loginPassword);
    loginError.textContent = "Заполните все поля";
    return;
  }
  loginBtn.disabled = true;
  loginBtn.textContent = "Вход...";
  try {
    var data = await apiFetch("/auth/login", { username, password });
    if (data.status === "ok") {
      log("LOGIN_SUCCESS", username);
      setAuth(data.user_id, data.token);
      await enterMain();
    } else {
      loginError.textContent = data.detail || "Ошибка входа";
      if (data.detail === "Пользователь не найден") setInputError(loginUsername);
      else if (data.detail === "Неверный пароль") setInputError(loginPassword);
    }
  } catch (err) {
    loginError.textContent = "Ошибка соединения";
    log("LOGIN_ERROR", err);
  }
  loginBtn.disabled = false;
  loginBtn.textContent = "Войти";
}

async function handleRegister() {
  clearInputErrors();
  regError.textContent = "";
  var username = regUsername.value.trim();
  var password = regPassword.value.trim();
  var password2 = regPassword2.value.trim();
  if (!username || !password || !password2) {
    if (!username) setInputError(regUsername);
    if (!password) setInputError(regPassword);
    if (!password2) setInputError(regPassword2);
    regError.textContent = "Заполните все поля"; return;
  }
  if (username.length < 3) { setInputError(regUsername); regError.textContent = "Имя минимум 3 символа"; return; }
  if (password.length < 8) { setInputError(regPassword); regError.textContent = "Пароль должен содержать минимум 8 символов"; return; }
  if (password !== password2) { setInputError(regPassword2); regError.textContent = "Пароли не совпадают"; return; }
  regBtn.disabled = true;
  regBtn.textContent = "Регистрация...";
  try {
    var data = await apiFetch("/auth/register", { username, password });
    if (data.status === "ok") {
      log("REGISTER_SUCCESS", username);
      showScreen("register-success");
    } else {
      regError.textContent = data.detail || "Ошибка регистрации";
      if (data.detail === "Пользователь уже существует") setInputError(regUsername);
    }
  } catch (err) {
    regError.textContent = "Ошибка соединения";
    log("REGISTER_ERROR", err);
  }
  regBtn.disabled = false;
  regBtn.textContent = "Создать аккаунт";
}

async function validateAuth() {
  var auth = getAuth();
  if (!auth.user_id || !auth.token) return false;
  try {
    var data = await apiFetch("/auth/validate", { user_id: auth.user_id, token: auth.token });
    return data.status === "ok";
  } catch { return false; }
}

// ─── Profile / Settings ───
async function loadProfile() {
  var auth = getAuth();
  if (!auth.user_id || !auth.token) return;
  try {
    var data = await apiFetch("/profile/get", { user_id: auth.user_id, token: auth.token });
    if (data.status !== "ok") return;
    var p = data.profile || {};
    var s = data.settings || {};
    _cachedSettings = s;
    profileUsername.textContent = data.username || "—";
    profileDisplayName.value = p.display_name || "";
    // Avatar
    if (p.avatar_url) {
      document.getElementById("avatar-img").src = p.avatar_url;
      document.getElementById("avatar-img").style.display = "block";
      document.getElementById("avatar-placeholder").style.display = "none";
    } else {
      document.getElementById("avatar-img").style.display = "none";
      document.getElementById("avatar-placeholder").style.display = "inline-flex";
    }
    applySettingsToUI(s);
  } catch (err) { log("PROFILE_LOAD_ERROR", err); }
}

function applySettingsToUI(s) {
  var lang = s.language || "ru";
  langOptions.querySelectorAll(".option-btn").forEach(function (btn) {
    btn.classList.toggle("active", btn.dataset.value === lang);
  });
  var style = s.response_style || "normal";
  styleOptions.querySelectorAll(".option-btn").forEach(function (btn) {
    btn.classList.toggle("active", btn.dataset.value === style);
  });
  var mem = s.memory_enabled !== false;
  memoryToggle.checked = mem;
  memoryText.textContent = mem ? "Включено" : "Выключено";
}

async function saveProfile() {
  var auth = getAuth();
  var displayName = profileDisplayName.value.trim();
  profileSaveBtn.disabled = true;
  profileSaveBtn.textContent = "Сохранение...";
  try {
    var data = await apiFetch("/profile/update", { user_id: auth.user_id, token: auth.token, display_name: displayName });
    profileStatus.textContent = data.status === "ok" ? "Сохранено" : "Ошибка";
    profileStatus.className = "profile-status " + (data.status === "ok" ? "success" : "error");
  } catch (err) {
    profileStatus.textContent = "Ошибка соединения";
    profileStatus.className = "profile-status error";
  }
  profileSaveBtn.disabled = false;
  profileSaveBtn.textContent = "Сохранить";
  setTimeout(function () { profileStatus.textContent = ""; }, 2000);
}

async function saveSettings() {
  var auth = getAuth();
  var activeLang = langOptions.querySelector(".option-btn.active");
  var activeStyle = styleOptions.querySelector(".option-btn.active");
  var lang = activeLang ? activeLang.dataset.value : "ru";
  var style = activeStyle ? activeStyle.dataset.value : "normal";
  var mem = memoryToggle.checked;
  try {
    var data = await apiFetch("/settings/update", { user_id: auth.user_id, token: auth.token, language: lang, response_style: style, memory_enabled: mem });
    if (data.status === "ok") {
      settingsStatus.textContent = "Настройки сохранены";
      settingsStatus.className = "settings-status success";
      memoryText.textContent = mem ? "Включено" : "Выключено";
      _cachedSettings = { language: lang, response_style: style, memory_enabled: mem };
    } else {
      settingsStatus.textContent = "Ошибка";
      settingsStatus.className = "settings-status error";
    }
  } catch (err) {
    settingsStatus.textContent = "Ошибка соединения";
    settingsStatus.className = "settings-status error";
  }
  setTimeout(function () { settingsStatus.textContent = ""; }, 2000);
}

// ─── Chat list ───
async function loadChatList() {
  var auth = getAuth();
  try {
    var data = await apiFetch("/chats/list", { user_id: auth.user_id, token: auth.token });
    if (data.status !== "ok") return;
    renderChatList(data.chats || []);
  } catch (err) { log("CHAT_LIST_ERROR", err); }
}

function formatTime(iso) {
  if (!iso) return "";
  var d = new Date(iso);
  var now = new Date();
  var pad = function (n) { return n < 10 ? "0" + n : n; };
  if (d.toDateString() === now.toDateString()) {
    return pad(d.getHours()) + ":" + pad(d.getMinutes());
  }
  return pad(d.getDate()) + "." + pad(d.getMonth() + 1) + "." + d.getFullYear();
}

function renderChatList(chats) {
  chatList.innerHTML = "";
  if (chats.length === 0) {
    chatList.innerHTML = '<div class="chat-list-empty">Нет чатов</div>';
    return;
  }
  chats.forEach(function (c) {
    var d = document.createElement("div");
    d.className = "chat-list-item";
    d.dataset.sessionId = c.session_id;
    if (c.session_id === _activeSessionId) d.classList.add("active");
    var title = c.title || "Новый чат";
    var lastMsg = c.last_message || "";
    var time = formatTime(c.created_at);
    d.innerHTML =
      '<div class="chat-list-item-top">' +
        '<span class="chat-list-item-title">' + escapeHtml(title) + "</span>" +
        (time ? '<span class="chat-list-item-time">' + time + "</span>" : "") +
      "</div>" +
      (lastMsg ? '<div class="chat-list-item-preview">' + escapeHtml(lastMsg) + "</div>" : "");
    d.addEventListener("click", function () { switchChat(c.session_id); });
    // Right-click delete
    d.addEventListener("contextmenu", function (e) {
      e.preventDefault();
      showContextMenu(c.session_id, e.clientX, e.clientY);
    });
    // Long-press delete (mobile)
    d.addEventListener("touchstart", function (e) {
      _longPressTimer = setTimeout(function () {
        _longPressTimer = null;
        var touch = e.touches[0];
        showContextMenu(c.session_id, touch.clientX, touch.clientY);
      }, 500);
    });
    d.addEventListener("touchmove", function () {
      if (_longPressTimer) { clearTimeout(_longPressTimer); _longPressTimer = null; }
    });
    d.addEventListener("touchend", function () {
      if (_longPressTimer) { clearTimeout(_longPressTimer); _longPressTimer = null; }
    });
    chatList.appendChild(d);
  });
}

async function switchChat(sessionId) {
  if (sessionId === _activeSessionId) return;
  closeSidebar();
  _activeSessionId = sessionId;
  localStorage.setItem("active_session_id", sessionId);
  clearChat();
  await loadHistory(sessionId);
  loadChatList();
  // Update header title
  var item = chatList.querySelector('.chat-list-item.active');
  if (item) headerTitle.textContent = (item.querySelector(".chat-list-item-title") || item).textContent;
}

async function createNewChat() {
  var auth = getAuth();
  try {
    var data = await apiFetch("/chats/create", { user_id: auth.user_id, token: auth.token });
    if (data.status === "ok" && data.session_id) {
      closeSidebar();
      _activeSessionId = data.session_id;
      localStorage.setItem("active_session_id", data.session_id);
      clearChat();
      headerTitle.textContent = "Новый чат";
      await loadChatList();
    }
  } catch (err) { log("CREATE_CHAT_ERROR", err); }
}

// ─── Load history ───
async function loadHistory(sessionId) {
  if (!sessionId) return;
  try {
    var res = await fetch(API_BASE + "/history?session_id=" + encodeURIComponent(sessionId));
    if (!res.ok) return;
    var data = await res.json();
    log("HISTORY_LOADED", data.messages ? data.messages.length : 0, "messages");
    for (var i = 0; i < (data.messages || []).length; i++) {
      var msg = data.messages[i];
      if (msg.role === "user") userMsg(msg.content);
      else if (msg.role === "assistant") aiMsg(msg.content);
    }
    scrollBottom();
  } catch (e) {}
}

// ─── Enter main app ───
async function enterMain() {
  showScreen("main");
  // Load or create session
  var saved = localStorage.getItem("active_session_id");
  if (saved) {
    _activeSessionId = saved;
  } else {
    var auth = getAuth();
    var data = await apiFetch("/chats/create", { user_id: auth.user_id, token: auth.token });
    if (data.session_id) {
      _activeSessionId = data.session_id;
      localStorage.setItem("active_session_id", data.session_id);
    }
  }
  await loadChatList();
  clearChat();
  await loadHistory(_activeSessionId);
  // Set header title from chat list
  var activeItem = chatList.querySelector(".chat-list-item.active");
  if (activeItem) headerTitle.textContent = activeItem.querySelector(".chat-list-item-title").textContent;
}

// ─── Send message ───
async function sendMessage() {
  var text = input.value.trim();
  if (!text) return;
  log("BUTTON_CLICKED", text);
  sendBtn.disabled = true;
  input.disabled = true;
  userMsg(text);
  input.value = "";
  thinkingOn();
  var auth = getAuth();
  try {
    log("REQUEST_SENT", { user_id: auth.user_id, session_id: _activeSessionId, message: text });
    var res = await fetch(API_BASE + "/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: auth.user_id,
        token: auth.token,
        session_id: _activeSessionId,
        message: text,
      }),
    });
    if (res.status === 401) { clearAuth(); showScreen("login"); showToast("Сессия истекла, войдите снова"); throw new Error("Сессия истекла"); }
    if (!res.ok) throw new Error("HTTP " + res.status);
    log("RESPONSE_RECEIVED");
    thinkingOff();
    var bubble = createAiBubble();
    var reader = res.body.getReader();
    var dec = new TextDecoder();
    var buf = "", full = "";
    while (true) {
      var r = await reader.read();
      if (r.done) break;
      buf += dec.decode(r.value, { stream: true });
      var lines = buf.split("\n");
      buf = lines.pop() || "";
      for (var j = 0; j < lines.length; j++) {
        var line = lines[j];
        if (line.startsWith("TOOL:")) {
          // Ignore tool label — always show "AI Assistant"
        } else if (line.startsWith("DATA:")) {
          full += line.slice(5);
          bubble.content.innerHTML = formatMessageText(full);
          scrollBottom();
          await new Promise(function (r2) { setTimeout(r2, 0); });
        }
      }
    }
    bubble.cursor.remove();
    bubble.root.classList.remove("streaming");
    // Refresh chat list to get auto-generated title
    await loadChatList();
    var activeItem = chatList.querySelector(".chat-list-item.active");
    if (activeItem) headerTitle.textContent = (activeItem.querySelector(".chat-list-item-title") || activeItem).textContent;
  } catch (err) {
    log("ERROR", err.message);
    showToast("Ошибка: " + err.message);
    thinkingOff();
  }
  sendBtn.disabled = false;
  input.disabled = false;
}

// ─── Events: login ───
tabs.forEach(function (tab) {
  tab.addEventListener("click", function () {
    clearInputErrors();
    tabs.forEach(function (t) { t.classList.remove("active"); });
    tab.classList.add("active");
    var form = tab.dataset.tab === "login" ? loginForm : registerForm;
    var other = tab.dataset.tab === "login" ? registerForm : loginForm;
    form.style.display = "block";
    other.style.display = "none";
  });
});
loginBtn.addEventListener("click", handleLogin);
loginBtn.addEventListener("touchend", function (e) { e.preventDefault(); handleLogin(); });
regBtn.addEventListener("click", handleRegister);
regBtn.addEventListener("touchend", function (e) { e.preventDefault(); handleRegister(); });
loginPassword.addEventListener("keydown", function (e) { if (e.key === "Enter") handleLogin(); });
regPassword2.addEventListener("keydown", function (e) { if (e.key === "Enter") handleRegister(); });
gotoLoginBtn.addEventListener("click", function () {
  showScreen("login");
  tabs.forEach(function (t) { t.classList.remove("active"); });
  document.querySelector('.tab[data-tab="login"]').classList.add("active");
  loginForm.style.display = "block";
  registerForm.style.display = "none";
  loginUsername.value = regUsername.value;
  loginPassword.value = "";
});
gotoLoginBtn.addEventListener("touchend", function (e) { e.preventDefault(); gotoLoginBtn.click(); });

// ─── Events: sidebar ───
sidebarToggle.addEventListener("click", toggleSidebar);
sidebarCloseBtn.addEventListener("click", closeSidebar);
newChatBtn.addEventListener("click", createNewChat);

// ─── Events: chat ───
sendBtn.addEventListener("click", function (e) { e.preventDefault(); sendMessage(); });
sendBtn.addEventListener("touchend", function (e) { e.preventDefault(); sendMessage(); });
// NO auto-focus on input — only focus on explicit click/tap
input.addEventListener("click", function () { input.focus(); });
input.addEventListener("touchend", function (e) { input.focus(); });
input.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); } });

// ─── Events: nav ───
profileBtn.addEventListener("click", function () { showScreen("profile"); loadProfile(); });
profileNavBtn.addEventListener("click", function () { closeSidebar(); showScreen("profile"); loadProfile(); });
settingsNavBtn.addEventListener("click", function () { closeSidebar(); showScreen("settings"); loadProfile(); });
profileBackBtn.addEventListener("click", function () { showScreen("main"); });
settingsBackBtn.addEventListener("click", function () { showScreen("main"); });

// ─── Avatar upload ───
document.getElementById("avatar-upload-area").addEventListener("click", function () {
  document.getElementById("avatar-input").click();
});
document.getElementById("avatar-input").addEventListener("change", async function (e) {
  var file = e.target.files[0];
  if (!file) return;
  // Preview instantly
  var reader = new FileReader();
  reader.onload = function (ev) {
    document.getElementById("avatar-img").src = ev.target.result;
    document.getElementById("avatar-img").style.display = "block";
    document.getElementById("avatar-placeholder").style.display = "none";
  };
  reader.readAsDataURL(file);
  // Upload to backend
  var overlay = document.querySelector(".avatar-overlay");
  if (overlay) overlay.textContent = "Сохранение...";
  var auth = getAuth();
  var formData = new FormData();
  formData.append("user_id", auth.user_id);
  formData.append("token", auth.token);
  formData.append("avatar", file);
  try {
    var res = await fetch(API_BASE + "/profile/avatar", { method: "POST", body: formData });
    var data = await res.json();
    if (data.status === "ok") {
      log("AVATAR_UPLOADED", data.avatar_url);
      if (overlay) overlay.textContent = "Сохранено";
      setTimeout(function () { if (overlay) overlay.textContent = "Сменить фото"; }, 2000);
    } else {
      if (overlay) overlay.textContent = "Ошибка";
      setTimeout(function () { if (overlay) overlay.textContent = "Сменить фото"; }, 2000);
    }
  } catch (err) {
    log("AVATAR_UPLOAD_ERROR", err);
    if (overlay) overlay.textContent = "Ошибка";
    setTimeout(function () { if (overlay) overlay.textContent = "Сменить фото"; }, 2000);
  }
});

// ─── Events: profile ───
profileSaveBtn.addEventListener("click", saveProfile);

// ─── Events: settings ───
langOptions.querySelectorAll(".option-btn").forEach(function (btn) {
  btn.addEventListener("click", function () {
    langOptions.querySelectorAll(".option-btn").forEach(function (b) { b.classList.remove("active"); });
    btn.classList.add("active");
    saveSettings();
  });
});
styleOptions.querySelectorAll(".option-btn").forEach(function (btn) {
  btn.addEventListener("click", function () {
    styleOptions.querySelectorAll(".option-btn").forEach(function (b) { b.classList.remove("active"); });
    btn.classList.add("active");
    saveSettings();
  });
});
memoryToggle.addEventListener("change", saveSettings);

// ─── Events: logout ───
logoutBtn.addEventListener("click", function () {
  clearAuth();
  localStorage.removeItem("active_session_id");
  clearChat();
  showScreen("login");
});

// ─── Init ───
(async function init() {
  log("APP_START");
  var valid = await validateAuth();
  if (valid) {
    log("AUTH_VALID", getAuth().user_id);
    showScreen("main");
    await loadProfile();
    await enterMain();
  } else {
    clearAuth();
    showScreen("login");
  }
})();
