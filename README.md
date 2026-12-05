<p align="center">
  <img src="./design/github-banner.png" alt="Clippy — Tactile macOS Clipboard Manager" width="100%" />
</p>

# Clippy

A fast, tactile macOS clipboard manager & quick launcher built with **Rust + Tauri v2 + React + Tailwind CSS v4 + Motion**.

Clippy lives quietly in your menu bar, captures text, code snippets, links, colors, and screenshots in a local SQLite store, and pops open anywhere via **`⇧⌘V`** with native glass vibrancy and spring-physics animations.

---

## Highlights

- **Tactile Motion Physics**: Spring pop-in window, sliding selection highlight (`layoutId`), sliding filter pill tabs, layered animated SVG empty states, and instant copy feedback.
- **Rust + SQLite Core**: Background clipboard watcher with SHA-256 deduplication, automatic image resizing, and fast search stored locally in `clippy.db`.
- **Smart Auto-Detection**: Automatically classifies **Text**, **Code**, **Links**, **Colors** (`#HEX` & `rgb(...)` with swatch + copy chips), and **Images** (PNG screenshots).
- **Privacy Guard**: Automatically ignores sensitive clipboard items such as API keys (`ghp_`, `sk-`, `sk_live_`, `AKIA`, `xoxb-`), JWTs, and PEM private keys.
- **3 Live Themes**: Switch instantly between **Obsidian Glass**, **Frost Light**, and **Midnight OLED** in Preferences (`⌘,`).
- **macOS Menu Bar Template Icons**: Monochrome `@2x` tray icons (`idle`, `captured` sparkle flash, `pinned`) that adapt automatically to Dark & Light macOS menu bars.

---

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `⇧⌘V` (`Ctrl+Shift+V`) | Summon or hide Clippy globally |
| `↑` / `↓` | Navigate clipboard history |
| `↵` | Copy selected item & hide window |
| `Tab` / `Shift+Tab` | Switch category filter tabs |
| `⌘P` | Pin or unpin selected clip |
| `⌘⌫` | Delete selected clip |
| `⌘K` | Focus search input |
| `⌘,` | Open Preferences modal |
| `Esc` | Close modal / clear search / hide window |

---

## Development

```bash
# Install frontend dependencies
npm install

# Run Clippy in desktop dev mode
npm run tauri dev

# Build production macOS bundle (.app & .dmg)
npm run tauri build
```

### Testing & Verification

```bash
# Typecheck + production frontend build
npm run build

# Rust backend unit tests (classifier, sqlite store, tray icons, settings & privacy guard)
cd src-tauri && cargo test
```

---

## Design System & Assets

All visual assets live in [`design.figcraft`](./design.figcraft) (**7 artboards**: Full Product Landing Page, Full App UI Screens in macOS Desktop Context, Menu Bar Icons, Empty State Illustrations, Category Badges, Themes/Settings/Onboarding, and Packaging/Showcase) alongside rendered packaging assets:

- [`design/dmg-background.png`](./design/dmg-background.png) (`660×400`) & [`design/dmg-background@2x.png`](./design/dmg-background@2x.png) (`1320×800`) — wired into `bundle.macOS.dmg` in [`src-tauri/tauri.conf.json`](./src-tauri/tauri.conf.json).
- [`design/github-banner.png`](./design/github-banner.png) (`1280×640`) — repository showcase banner.
- [`design/build_figcraft.py`](./design/build_figcraft.py) & [`design/render_showcase_pngs.swift`](./design/render_showcase_pngs.swift) — reproducible asset generators.
