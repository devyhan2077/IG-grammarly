# Xcode Setup Guide

All web extension files are ready in `Resources/`. Follow these steps to wire them into Xcode.

## 1. Create the Xcode project

1. Open Xcode → File → New → Project
2. Choose **iOS** tab → **Safari Extension App**
3. Set:
   - Product Name: `ig-grammarly`
   - Bundle Identifier: `com.devyhan.ig-grammarly`
   - Team: your Apple ID (free account works for personal use)
   - Language: Swift
   - ✅ Include macOS (creates multiplatform targets automatically)
4. Save into this folder (`/Users/devyhan/Desktop/ig_grammarly`)

Xcode creates 4 targets:
- `ig-grammarly` (iOS app)
- `ig-grammarly macOS` (macOS app)
- `ig-grammarly Extension` (iOS extension)
- `ig-grammarly Extension macOS` (macOS extension)

## 2. Replace generated extension resources

Xcode generates placeholder JS/HTML inside the extension target's Resources folder.
Replace them with the files from this repo's `Resources/` directory:

1. In Xcode's project navigator, expand `ig-grammarly Extension` → `Resources`
2. Delete all generated files (background.js, content.js, popup.html, etc.)
3. Drag in ALL files from `Resources/` as a **folder reference** (not a group):
   - `manifest.json`
   - `background.js`
   - `content.js`
   - `content.css`
   - `options.html`, `options.js`, `options.css`
   - `_locales/` folder
   - `icons/` folder

## 3. Replace Swift files

1. In the iOS and macOS extension targets, replace the generated
   `SafariWebExtensionHandler.swift` with `Swift/SafariWebExtensionHandler.swift`
2. Replace `ContentView.swift` in both app targets with `Swift/ContentView.swift`

## 4. Share Resources between iOS and macOS extension targets

The macOS extension target needs the same Resources:
1. Select `ig-grammarly Extension macOS` target
2. Build Phases → Copy Bundle Resources
3. Add the same `Resources/` folder reference (it can be shared)

## 5. Build & run

### iOS Simulator
1. Select `ig-grammarly` scheme + any iPhone simulator
2. Cmd+R to build and run
3. In the simulator: Settings → Safari → Extensions → enable ig-grammarly
4. Open Safari → instagram.com → DMs

### macOS
1. Select `ig-grammarly macOS` scheme
2. Cmd+R to build and run
3. Safari → Preferences → Extensions → enable ig-grammarly
4. Navigate to instagram.com → DMs

## 6. Enter your API key

1. Click the extension icon in Safari's toolbar
2. Select your provider (Claude or OpenAI)
3. Paste your API key
4. Click Save, then Test Connection

## Troubleshooting

- **Extension not appearing**: Make sure the bundle ID of the extension contains the app bundle ID
- **Grammar not triggering**: Instagram must be on the DM thread page; type at least 5 characters and pause
- **API error 401**: Check your API key is correct for the selected provider
- **iOS service worker**: If background.js stops responding, navigate away and back to instagram.com to re-trigger
