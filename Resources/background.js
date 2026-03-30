// background.js — service worker
// Receives grammar check requests from content script, calls AI API, returns issues.

const CLAUDE_API_URL = "https://api.anthropic.com/v1/messages";
const OPENAI_API_URL = "https://api.openai.com/v1/chat/completions";

const GRAMMAR_SYSTEM_PROMPT = `You are a JSON-only grammar checker. You MUST respond with ONLY a JSON array. No words before or after. No markdown. No explanation outside the JSON.

Rules:
- Output MUST start with [ and end with ]
- If no errors found, output exactly: []
- Each object: {"start": int, "end": int, "original": "str", "suggestion": "str", "explanation_en": "str", "explanation_zh": "str"}
- "start"/"end" are 0-based character indices in the input text
- "original" is the exact substring from input[start:end]
- Only flag grammar errors (verb form, articles, prepositions, agreement). Do not flag style.

Example input: "I goes to school"
Example output: [{"start":2,"end":6,"original":"goes","suggestion":"go","explanation_en":"Use base form with subject I","explanation_zh":"主语I后用动词原形"}]`;

function buildClaudeRequest(text, apiKey) {
  return {
    url: CLAUDE_API_URL,
    options: {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
        "anthropic-dangerous-direct-browser-access": "true"
      },
      body: JSON.stringify({
        model: "claude-haiku-4-5",
        max_tokens: 1024,
        system: GRAMMAR_SYSTEM_PROMPT,
        messages: [{ role: "user", content: text }]
      })
    }
  };
}

function buildOpenAIRequest(text, apiKey) {
  return {
    url: OPENAI_API_URL,
    options: {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${apiKey}`
      },
      body: JSON.stringify({
        model: "gpt-4o-mini",
        messages: [
          { role: "system", content: GRAMMAR_SYSTEM_PROMPT },
          { role: "user", content: text }
        ],
        max_tokens: 1024
      })
    }
  };
}

function parseIssues(provider, responseData) {
  let rawText = "";
  if (provider === "claude") {
    rawText = responseData?.content?.[0]?.text ?? "";
  } else {
    rawText = responseData?.choices?.[0]?.message?.content ?? "";
  }

  console.log("[IG-Grammar] Raw model output:", rawText);

  // Strip markdown code fences
  rawText = rawText.replace(/```json\s*/gi, "").replace(/```\s*/gi, "").trim();

  // Extract the JSON array from mixed text — find first [ to last ]
  const firstBracket = rawText.indexOf("[");
  const lastBracket = rawText.lastIndexOf("]");
  if (firstBracket === -1 || lastBracket === -1 || lastBracket <= firstBracket) {
    console.warn("[IG-Grammar] No JSON array found in response");
    return [];
  }
  const jsonStr = rawText.slice(firstBracket, lastBracket + 1);

  let issues;
  try {
    issues = JSON.parse(jsonStr);
  } catch (e) {
    console.error("[IG-Grammar] JSON parse failed:", e.message, "\nExtracted:", jsonStr);
    return [];
  }

  if (!Array.isArray(issues)) return [];
  return issues.filter(
    (i) =>
      typeof i.start === "number" &&
      typeof i.end === "number" &&
      typeof i.original === "string" &&
      typeof i.suggestion === "string"
  );
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.action !== "checkGrammar") return false;

  const { text, provider, apiKey } = message;

  if (!text || !provider || !apiKey) {
    sendResponse({ success: false, error: "Missing text, provider, or apiKey" });
    return false;
  }

  const { url, options } =
    provider === "claude"
      ? buildClaudeRequest(text, apiKey)
      : buildOpenAIRequest(text, apiKey);

  fetch(url, options)
    .then((res) => {
      if (!res.ok) {
        return res.text().then((body) => {
          throw new Error(`HTTP ${res.status}: ${body.slice(0, 200)}`);
        });
      }
      return res.json();
    })
    .then((data) => {
      const issues = parseIssues(provider, data);
      sendResponse({ success: true, issues });
    })
    .catch((err) => {
      sendResponse({ success: false, error: err.message });
    });

  return true; // keep message channel open for async response
});
