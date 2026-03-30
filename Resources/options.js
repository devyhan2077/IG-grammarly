// options.js — settings page logic

const STRINGS = {
  en: {
    title: "IG Grammarly",
    subtitle: "Grammar checker for Instagram DMs",
    labelProvider: "AI Provider",
    labelApiKey: "API Key",
    labelLang: "Display Language",
    hintStorage: "Stored locally on this device only.",
    save: "Save",
    test: "Test Connection",
    saved: "Settings saved.",
    testOk: "✓ Connection successful!",
    testFail: (msg) => `✗ ${msg}`,
    noKey: "Please enter an API key first."
  },
  zh: {
    title: "IG 语法检查器",
    subtitle: "Instagram 私信语法检查",
    labelProvider: "AI 服务商",
    labelApiKey: "API 密钥",
    labelLang: "显示语言",
    hintStorage: "仅存储在本设备上。",
    save: "保存",
    test: "测试连接",
    saved: "设置已保存。",
    testOk: "✓ 连接成功！",
    testFail: (msg) => `✗ ${msg}`,
    noKey: "请先输入 API 密钥。"
  }
};

const TEST_SENTENCE = "I goes to school yesterday and I seen my friend.";

let currentLang = "en";

function t(key, ...args) {
  const s = STRINGS[currentLang]?.[key] ?? STRINGS.en[key];
  return typeof s === "function" ? s(...args) : s;
}

function applyI18n() {
  document.getElementById("title").textContent = t("title");
  document.getElementById("subtitle").textContent = t("subtitle");
  document.getElementById("label-provider").textContent = t("labelProvider");
  document.getElementById("label-apikey").textContent = t("labelApiKey");
  document.getElementById("label-lang").textContent = t("labelLang");
  document.getElementById("hint-storage").textContent = t("hintStorage");
  document.getElementById("saveBtn").textContent = t("save");
  document.getElementById("testBtn").textContent = t("test");
}

function showStatus(msg, type) {
  const el = document.getElementById("status");
  el.textContent = msg;
  el.className = `status ${type}`;
  setTimeout(() => { el.className = "status hidden"; }, 3000);
}

// ─── Load saved settings ──────────────────────────────────────────────────────

chrome.storage.local.get({ provider: "claude", apiKey: "", lang: "en" }, (items) => {
  document.querySelector(`input[name="provider"][value="${items.provider}"]`).checked = true;
  document.getElementById("apiKey").value = items.apiKey;
  document.querySelector(`input[name="lang"][value="${items.lang}"]`).checked = true;
  currentLang = items.lang;
  applyI18n();
});

// ─── Save ─────────────────────────────────────────────────────────────────────

document.getElementById("saveBtn").addEventListener("click", () => {
  const provider = document.querySelector('input[name="provider"]:checked')?.value ?? "claude";
  const apiKey = document.getElementById("apiKey").value.trim();
  const lang = document.querySelector('input[name="lang"]:checked')?.value ?? "en";

  chrome.storage.local.set({ provider, apiKey, lang }, () => {
    currentLang = lang;
    applyI18n();
    showStatus(t("saved"), "success");
  });
});

// ─── Language change re-renders UI ───────────────────────────────────────────

document.querySelectorAll('input[name="lang"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    currentLang = radio.value;
    applyI18n();
  });
});

// ─── Toggle API key visibility ────────────────────────────────────────────────

document.getElementById("toggleKey").addEventListener("click", () => {
  const input = document.getElementById("apiKey");
  input.type = input.type === "password" ? "text" : "password";
});

// ─── Test connection ──────────────────────────────────────────────────────────

document.getElementById("testBtn").addEventListener("click", () => {
  const provider = document.querySelector('input[name="provider"]:checked')?.value ?? "claude";
  const apiKey = document.getElementById("apiKey").value.trim();

  if (!apiKey) {
    showStatus(t("noKey"), "error");
    return;
  }

  document.getElementById("testBtn").disabled = true;

  chrome.runtime.sendMessage(
    { action: "checkGrammar", text: TEST_SENTENCE, provider, apiKey },
    (response) => {
      document.getElementById("testBtn").disabled = false;
      if (chrome.runtime.lastError || !response?.success) {
        const msg = response?.error ?? chrome.runtime.lastError?.message ?? "Unknown error";
        showStatus(t("testFail", msg), "error");
      } else {
        showStatus(t("testOk"), "success");
      }
    }
  );
});
