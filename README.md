<p align="center">
  <img src="./design/github-banner.png" alt="Clippy — macOS Menu Bar Clipboard Manager" width="100%" />
</p>

# Clippy

A lightweight, tactile macOS menu-bar clipboard manager.

Clippy runs quietly in your menu bar (no Dock icon), saves copied text, code snippets, links, colors, and screenshots locally in SQLite, and pops open anywhere via a customizable global shortcut (default **`⇧⌘V`**). Includes quick-copy **`⌘1`–`⌘9`**, optional **Direct Paste** to the active app, **Privacy Guard** for secrets/tokens, **Launch at Login**, and customizable themes & accent colors.

## Tech Stack

- **Desktop & Core**: Rust, Tauri v2, macOS CoreGraphics / LaunchAgent
- **Storage**: SQLite (`rusqlite`)
- **Frontend**: React, TypeScript, Tailwind CSS v4, Motion (`motion/react`)
