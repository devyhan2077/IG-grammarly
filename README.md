# IG Grammarly

Real-time grammar checker for Instagram DMs, powered by AI.

Designed for non-native English speakers who want inline grammar corrections while chatting on Instagram — like Grammarly, but for DMs.

## Features

- Detects grammar errors in Instagram Direct Message text input
- Inline red underlines on errors with click-to-fix popup
- Suggestions with explanations in English and Simplified Chinese
- Supports Claude (Anthropic) and OpenAI as AI providers
- Uses your own API key — stored locally on your device only

## How It Works

1. Type a message in any Instagram DM thread
2. After a short pause (600ms), the extension checks your text for grammar errors
3. Errors are underlined in red
4. Click an underline to see the suggestion and explanation
5. Click **Accept** to apply the fix, or **Dismiss** to ignore it

## Installation

### From Chrome Web Store

Install from the [Chrome Web Store listing](#) and skip to [Setup](#setup).

### Load Unpacked (Developer)

1. Clone or download this repository
2. Open Chrome and go to `chrome://extensions`
3. Enable **Developer mode** (toggle in top right)
4. Click **Load unpacked** and select the `Resources/` folder
5. The extension icon appears in your toolbar

## Setup

1. Click the extension icon in the Chrome toolbar
2. Select your AI provider: **Claude** or **OpenAI**
3. Paste your API key
4. Choose your display language: English or Chinese
5. Click **Save**, then **Test Connection** to verify

## Project Structure

```
Resources/
  manifest.json       Chrome Extension Manifest V3
  background.js       Service worker — handles AI API calls
  content.js          Content script — input detection, overlay, popup, text replacement
  content.css         Styles for underlines and suggestion popup
  options.html/js/css Settings popup UI
  _locales/           i18n strings (en, zh_CN)
  icons/              Extension icons (16, 32, 48, 128px)
```

## Requirements

- Google Chrome
- An API key from [Anthropic](https://console.anthropic.com/) or [OpenAI](https://platform.openai.com/)

## Privacy

- Your API key is stored locally in Chrome's extension storage and never sent anywhere except the AI provider you selected
- Text is sent only to the API you configured (Anthropic or OpenAI) for grammar checking
- No analytics, no tracking, no third-party services

## License

MIT
