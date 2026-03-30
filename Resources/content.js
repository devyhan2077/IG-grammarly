// content.js — injected into instagram.com
// Detects DM text inputs, checks grammar via background, renders inline underlines + popup.

const DEBOUNCE_MS = 600;
const MIN_TEXT_LENGTH = 5;
const OVERLAY_CLASS = "ig-grammar-overlay";
const POPUP_ID = "ig-grammar-popup";

// ─── State ────────────────────────────────────────────────────────────────────

const state = {
  activeInput: null,       // currently monitored contenteditable
  overlay: null,           // highlight overlay element
  issues: [],              // [{start, end, original, suggestion, explanation_en, explanation_zh}]
  debounceTimer: null,
  lastText: "",
  lang: "en",              // "en" | "zh"
  isApplying: false
};

// ─── Storage helpers ─────────────────────────────────────────────────────────

async function getSettings() {
  return new Promise((resolve) => {
    chrome.storage.local.get(
      { provider: "claude", apiKey: "", lang: "en" },
      resolve
    );
  });
}

// ─── Chrome API compatibility ─────────────────────────────────────────────────
// Use chrome.* directly (Chrome extension environment)

// ─── Instagram DM input detection ─────────────────────────────────────────────

function isContentEditable(el) {
  const val = el.getAttribute("contenteditable");
  return val === "true" || val === "plaintext-only" || val === "";
}

function isDMInput(el) {
  if (!el || el.nodeType !== Node.ELEMENT_NODE) return false;

  // Check the element itself: role=textbox with contenteditable
  if (el.getAttribute("role") === "textbox" && isContentEditable(el)) {
    console.log("[IG-Grammar] Found DM input (role=textbox on element)", el);
    return true;
  }

  // Check contenteditable elements nested inside a textbox ancestor
  if (isContentEditable(el)) {
    let parent = el.parentElement;
    let depth = 0;
    while (parent && depth < 15) {
      if (parent.getAttribute("role") === "textbox") {
        console.log("[IG-Grammar] Found DM input (contenteditable inside role=textbox)", el);
        return true;
      }
      const label = (parent.getAttribute("aria-label") || "").toLowerCase();
      if (label.includes("message") || label.includes("消息")) {
        console.log("[IG-Grammar] Found DM input (aria-label match)", el);
        return true;
      }
      parent = parent.parentElement;
      depth++;
    }
  }

  return false;
}

function attachToInput(el) {
  if (el === state.activeInput) return;
  detachFromInput();

  console.log("[IG-Grammar] Attaching to input element:", el);
  state.activeInput = el;
  state.issues = [];
  state.lastText = "";

  createOverlay(el);

  el.addEventListener("input", onInput);
  el.addEventListener("keyup", onInput);
  el.addEventListener("click", onInputClick);
  el.addEventListener("blur", onBlur);
}

function detachFromInput() {
  if (!state.activeInput) return;
  state.activeInput.removeEventListener("input", onInput);
  state.activeInput.removeEventListener("keyup", onInput);
  state.activeInput.removeEventListener("click", onInputClick);
  state.activeInput.removeEventListener("blur", onBlur);
  state.activeInput = null;
  removeOverlay();
  hidePopup();
  state.issues = [];
  state.lastText = "";
}

// ─── MutationObserver ─────────────────────────────────────────────────────────

function scanForDMInput() {
  // Broad selector: any contenteditable or role=textbox element
  const selectors = [
    "[contenteditable='true']",
    "[contenteditable='plaintext-only']",
    "[contenteditable='']",
    "[role='textbox']"
  ];
  for (const sel of selectors) {
    for (const el of document.querySelectorAll(sel)) {
      if (isDMInput(el)) {
        attachToInput(el);
        return true;
      }
    }
  }
  return false;
}

const observer = new MutationObserver((mutations) => {
  for (const mutation of mutations) {
    // Check added nodes
    for (const node of mutation.addedNodes) {
      if (node.nodeType !== Node.ELEMENT_NODE) continue;
      if (isDMInput(node)) { attachToInput(node); return; }
      const selectors = "[contenteditable],[role='textbox']";
      for (const candidate of node.querySelectorAll(selectors)) {
        if (isDMInput(candidate)) { attachToInput(candidate); return; }
      }
    }
    // Check attribute changes (contenteditable added after node insertion)
    if (mutation.type === "attributes" && mutation.target.nodeType === Node.ELEMENT_NODE) {
      if (isDMInput(mutation.target)) { attachToInput(mutation.target); return; }
    }
  }
});

observer.observe(document.body, {
  childList: true,
  subtree: true,
  attributes: true,
  attributeFilter: ["contenteditable", "role", "aria-label"]
});

// Initial scan
console.log("[IG-Grammar] Content script loaded on:", window.location.href);
scanForDMInput();

// Periodic rescan — Instagram SPA navigates without page reload
setInterval(() => {
  if (!state.activeInput || !state.activeInput.isConnected) {
    state.activeInput = null;
    scanForDMInput();
  }
}, 2000);

// ─── Input event handlers ──────────────────────────────────────────────────────

function onInput() {
  if (state.isApplying) return;
  clearTimeout(state.debounceTimer);
  const text = state.activeInput?.innerText || state.activeInput?.textContent || "";
  console.log("[IG-Grammar] Input detected, text:", JSON.stringify(text.slice(0, 80)));
  state.debounceTimer = setTimeout(runGrammarCheck, DEBOUNCE_MS);
  // Keep overlay in sync with text even before check completes
  syncOverlayText();
}

function onBlur() {
  // Keep overlay but hide popup
  hidePopup();
}

async function runGrammarCheck() {
  console.log("[IG-Grammar] Debounce fired, running grammar check");
  const el = state.activeInput;
  if (!el) {
    console.log("[IG-Grammar] Skip: no active input");
    return;
  }

  const rawText = el.innerText || el.textContent || "";
  // Normalize: trim trailing newlines that contenteditable adds
  const text = rawText.replace(/\n+$/, "");
  console.log("[IG-Grammar] Text to check:", JSON.stringify(text), "lastText:", JSON.stringify(state.lastText));
  if (text === state.lastText) {
    console.log("[IG-Grammar] Skip: unchanged text");
    return;
  }
  if (text.trim().length < MIN_TEXT_LENGTH) {
    console.log("[IG-Grammar] Skip: text too short (" + text.trim().length + " chars, need " + MIN_TEXT_LENGTH + ")");
    state.issues = [];
    renderOverlay([]);
    return;
  }
  state.lastText = text;

  let settings;
  try {
    settings = await getSettings();
  } catch (e) {
    console.error("[IG-Grammar] Skip: getSettings() failed:", e);
    return;
  }
  const { provider, apiKey, lang } = settings;
  console.log("[IG-Grammar] Settings loaded:", { provider, hasKey: !!apiKey, lang });
  state.lang = lang;

  if (!apiKey) {
    console.log("[IG-Grammar] Skip: no API key configured");
    return;
  }

  console.log("[IG-Grammar] Sending to API:", { provider, textLength: text.length });
  chrome.runtime.sendMessage(
    { action: "checkGrammar", text, provider, apiKey },
    (response) => {
      if (chrome.runtime.lastError) {
        console.error("[IG-Grammar] Runtime error:", chrome.runtime.lastError.message);
        return;
      }
      if (response?.success) {
        console.log("[IG-Grammar] Issues found:", response.issues.length, response.issues);
        state.issues = response.issues;
        renderOverlay(response.issues);
      } else {
        console.error("[IG-Grammar] API error:", response?.error);
      }
    }
  );
}

// ─── Overlay rendering ────────────────────────────────────────────────────────

function createOverlay(inputEl) {
  removeOverlay();

  const overlay = document.createElement("div");
  overlay.className = OVERLAY_CLASS;

  // Position overlay to exactly cover the input
  positionOverlay(overlay, inputEl);

  document.body.appendChild(overlay);
  state.overlay = overlay;

  // Keep overlay positioned on scroll/resize
  window.addEventListener("scroll", updateOverlayPosition, { passive: true });
  window.addEventListener("resize", updateOverlayPosition, { passive: true });
}

function positionOverlay(overlay, inputEl) {
  const rect = inputEl.getBoundingClientRect();
  const scrollTop = window.scrollY;
  const scrollLeft = window.scrollX;
  const style = window.getComputedStyle(inputEl);

  overlay.style.position = "absolute";
  overlay.style.top = `${rect.top + scrollTop}px`;
  overlay.style.left = `${rect.left + scrollLeft}px`;
  overlay.style.width = `${rect.width}px`;
  overlay.style.minHeight = `${rect.height}px`;
  overlay.style.padding = style.padding;
  overlay.style.fontSize = style.fontSize;
  overlay.style.fontFamily = style.fontFamily;
  overlay.style.fontWeight = style.fontWeight;
  overlay.style.lineHeight = style.lineHeight;
  overlay.style.letterSpacing = style.letterSpacing;
  overlay.style.wordBreak = style.wordBreak;
  overlay.style.whiteSpace = "pre-wrap";
  overlay.style.overflowWrap = "break-word";
  overlay.style.pointerEvents = "none";
  overlay.style.zIndex = "2147483640";
  overlay.style.color = "transparent";
  overlay.style.background = "transparent";
  overlay.style.boxSizing = "border-box";
}

function updateOverlayPosition() {
  if (!state.overlay || !state.activeInput) return;
  positionOverlay(state.overlay, state.activeInput);
}

function removeOverlay() {
  if (state.overlay) {
    state.overlay.remove();
    state.overlay = null;
  }
  window.removeEventListener("scroll", updateOverlayPosition);
  window.removeEventListener("resize", updateOverlayPosition);
}

function syncOverlayText() {
  if (!state.overlay || !state.activeInput) return;
  const text = state.activeInput.innerText || state.activeInput.textContent || "";
  renderOverlay(state.issues, text);
}

function renderOverlay(issues, rawText) {
  if (!state.overlay || !state.activeInput) return;

  const text = rawText ?? (state.activeInput.innerText || state.activeInput.textContent || "");

  if (!issues.length) {
    state.overlay.textContent = text;
    return;
  }

  // Build HTML with error spans
  const fragment = document.createDocumentFragment();
  let cursor = 0;

  const sorted = [...issues].sort((a, b) => a.start - b.start);

  for (const issue of sorted) {
    const start = Math.max(cursor, issue.start);
    const end = Math.min(text.length, issue.end);
    if (start >= end) continue;

    // Text before error
    if (start > cursor) {
      fragment.appendChild(document.createTextNode(text.slice(cursor, start)));
    }

    // Error span
    const mark = document.createElement("mark");
    mark.className = "ig-grammar-error";
    mark.dataset.start = issue.start;
    mark.dataset.end = issue.end;
    mark.textContent = text.slice(start, end);
    fragment.appendChild(mark);

    cursor = end;
  }

  // Remaining text
  if (cursor < text.length) {
    fragment.appendChild(document.createTextNode(text.slice(cursor)));
  }

  state.overlay.replaceChildren(fragment);
  updateOverlayPosition();
}

// ─── Click detection on input → find nearest error ───────────────────────────

function onInputClick(event) {
  if (!state.issues.length) return;

  const caretIndex = getCaretCharOffset(state.activeInput, event);
  if (caretIndex === null) return;

  const hit = state.issues.find(
    (i) => caretIndex >= i.start && caretIndex <= i.end
  );
  if (hit) {
    showPopup(hit, event.clientX, event.clientY);
  } else {
    hidePopup();
  }
}

function getCaretCharOffset(el, event) {
  // Use caretRangeFromPoint or caretPositionFromPoint
  let range = null;
  if (document.caretRangeFromPoint) {
    range = document.caretRangeFromPoint(event.clientX, event.clientY);
  } else if (document.caretPositionFromPoint) {
    const pos = document.caretPositionFromPoint(event.clientX, event.clientY);
    if (!pos) return null;
    range = document.createRange();
    range.setStart(pos.offsetNode, pos.offset);
  }
  if (!range) return null;

  // Measure char offset relative to el's text content
  const preRange = document.createRange();
  preRange.selectNodeContents(el);
  preRange.setEnd(range.startContainer, range.startOffset);
  return preRange.toString().length;
}

// ─── Popup ────────────────────────────────────────────────────────────────────

function showPopup(issue, x, y) {
  hidePopup();

  const popup = document.createElement("div");
  popup.id = POPUP_ID;

  const explanation =
    state.lang === "zh" ? issue.explanation_zh : issue.explanation_en;

  popup.innerHTML = `
    <div class="ig-popup-header">
      <span class="ig-popup-icon">✏️</span>
      <span class="ig-popup-label">${state.lang === "zh" ? "建议" : "Suggestion"}</span>
    </div>
    <div class="ig-popup-body">
      <span class="ig-popup-original">${escapeHtml(issue.original)}</span>
      <span class="ig-popup-arrow">→</span>
      <span class="ig-popup-suggestion">${escapeHtml(issue.suggestion)}</span>
    </div>
    <div class="ig-popup-explanation">${escapeHtml(explanation || "")}</div>
    <div class="ig-popup-actions">
      <button class="ig-popup-accept">${state.lang === "zh" ? "接受" : "Accept"}</button>
      <button class="ig-popup-dismiss">${state.lang === "zh" ? "忽略" : "Dismiss"}</button>
    </div>
  `;

  // Position popup near click
  const viewportW = window.innerWidth;
  const viewportH = window.innerHeight;
  let left = x + window.scrollX + 8;
  let top = y + window.scrollY + 8;

  document.body.appendChild(popup);

  // Adjust if popup would overflow right/bottom edge
  const popupRect = popup.getBoundingClientRect();
  if (left + popupRect.width > viewportW + window.scrollX - 8) {
    left = x + window.scrollX - popupRect.width - 8;
  }
  if (top + popupRect.height > viewportH + window.scrollY - 8) {
    top = y + window.scrollY - popupRect.height - 8;
  }

  popup.style.left = `${left}px`;
  popup.style.top = `${top}px`;

  const acceptBtn = popup.querySelector(".ig-popup-accept");
  const dismissBtn = popup.querySelector(".ig-popup-dismiss");
  console.log("[IG-Grammar] Accept button created:", !!acceptBtn, "Dismiss:", !!dismissBtn);

  // Use mousedown + capture phase — Instagram's click handlers on document
  // call stopImmediatePropagation() in the capture phase, killing bubbling-phase
  // click listeners on our injected elements.
  acceptBtn.addEventListener("mousedown", (e) => {
    e.stopPropagation();
    e.preventDefault();
    console.log("[IG-Grammar] Accept mousedown fired");
    applyFix(issue);
    hidePopup();
  }, true);

  dismissBtn.addEventListener("mousedown", (e) => {
    e.stopPropagation();
    e.preventDefault();
    state.issues = state.issues.filter((i) => i !== issue);
    renderOverlay(state.issues);
    hidePopup();
  }, true);

  // Close popup on outside mousedown
  setTimeout(() => {
    document.addEventListener("mousedown", (e) => {
      const p = document.getElementById(POPUP_ID);
      if (p && !p.contains(e.target)) hidePopup();
    }, { once: true, capture: true });
  }, 200);
}

function hidePopupOnOutsideClick(event) {
  const popup = document.getElementById(POPUP_ID);
  if (popup && !popup.contains(event.target)) hidePopup();
}

function hidePopup() {
  document.getElementById(POPUP_ID)?.remove();
}

// ─── Apply fix to contenteditable ────────────────────────────────────────────

function findTextNodeAtOffset(root, targetOffset) {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let offset = 0;
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const len = node.textContent.length;
    if (offset + len >= targetOffset) {
      return { node, offset: targetOffset - offset };
    }
    offset += len;
  }
  return null;
}

function applyFix(issue) {
  if (state.isApplying) return;
  state.isApplying = true;
  console.log("[IG-Grammar] Accept clicked, isApplying = true");

  const el = state.activeInput;
  if (!el) {
    console.error("[IG-Grammar] Apply failed: no active input");
    state.isApplying = false;
    return;
  }

  const textBefore = (el.innerText || el.textContent || "").replace(/\n+$/, "");
  console.log("[IG-Grammar] Full text before:", JSON.stringify(textBefore));

  el.focus();

  // Find the exact text nodes for the error range
  const startInfo = findTextNodeAtOffset(el, issue.start);
  const endInfo = findTextNodeAtOffset(el, issue.end);

  if (!startInfo || !endInfo) {
    console.error("[IG-Grammar] Could not find text nodes for range", issue.start, issue.end);
    state.isApplying = false;
    return;
  }

  // Select ONLY the error text (e.g., "goes")
  const sel = window.getSelection();
  const range = document.createRange();
  range.setStart(startInfo.node, startInfo.offset);
  range.setEnd(endInfo.node, endInfo.offset);
  sel.removeAllRanges();
  sel.addRange(range);

  console.log("[IG-Grammar] Selected text:", JSON.stringify(sel.toString()));

  // Use execCommand to replace the selection — Lexical listens for beforeinput events
  // triggered by execCommand and updates its internal state accordingly
  const ok = document.execCommand("insertText", false, issue.suggestion);
  console.log("[IG-Grammar] execCommand result:", ok);

  // If execCommand failed, try dispatching InputEvent directly as fallback
  if (!ok) {
    console.log("[IG-Grammar] execCommand failed, trying InputEvent fallback");
    // Delete the selected range first
    range.deleteContents();
    range.insertNode(document.createTextNode(issue.suggestion));
    el.dispatchEvent(new InputEvent("beforeinput", {
      inputType: "insertText",
      data: issue.suggestion,
      bubbles: true,
      cancelable: true,
      composed: true
    }));
    el.dispatchEvent(new InputEvent("input", {
      inputType: "insertText",
      data: issue.suggestion,
      bubbles: true,
      composed: true
    }));
  }

  const textAfter = (el.innerText || el.textContent || "").replace(/\n+$/, "");
  console.log("[IG-Grammar] Visible text after:", JSON.stringify(textAfter));

  // Remove fixed issue and update overlay
  state.issues = state.issues.filter((i) => i !== issue);
  state.lastText = textAfter;
  renderOverlay(state.issues, textAfter);

  state.isApplying = false;
  console.log("[IG-Grammar] isApplying = false");
}

// ─── Utility ──────────────────────────────────────────────────────────────────

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
