# Hallmark Design Audit — `design.figcraft`

- **Target:** [`design.figcraft`](../design.figcraft) (7 artboards, 857 nodes)
- **Redesigned Output:** [`design-hallmark.figcraft`](../design-hallmark.figcraft) (5 artboards, built from [`build_hallmark_figcraft.py`](./build_hallmark_figcraft.py))
- **Hallmark Theme & Draw:** `Console` (`console: graphite`, dealt 1/3, seed `macos-clipboard-manager-desktop-7411·d5b58d33·2026-12-05·r0`) · `draw 1d4d80` (`shape: Map / Diagram · hero: Settled · nav: slab · footer: statement · job: try`)

---

## Before Read (4 Lines)

1. **Purpose:** Showcase and document **Clippy**, a native macOS clipboard manager built with Rust + Tauri v2, driving developers to download `Clippy.dmg` or inspect the source on GitHub.
2. **What works and stays:** Real keyboard shortcuts (`⇧⌘V`, `↑/↓`, `↵`, `Tab`, `⌘P`, `⌘⌫`, `⌘K`, `⌘,`, `Esc`), Rust/SQLite architecture (`400 ms` poll, `SHA-256` dedup, `200` unpinned cap), Privacy Guard patterns (`ghp_`, `sk_live_`, JWT, PEM), 3 theme variants, and `32×32 @2x` template tray icons.
3. **What reads as generated:** Centred stacked hero pushing the product visual down past `y = 454`, purple-to-indigo gradients, `Inter` as the display face, glowing blurred background orbs, tracked-caps eyebrows above every section/card, middle-dot meta strings, and nested cards inside cards.
4. **What is broken:** Hero visual misses the `1280×800` fold (`44b`), hand-drawn macOS menu bar chrome (`47a`), pure `#FFFFFF`/`#000000` literals (`7a`), and celebratory toast over an already-visible state (`16`).

---

## Audit Findings by Tier

### Floor (`FAIL` — Must Fix)

| Gate | Finding in `design.figcraft` | Exact Nodes / Locations | Fix in `design-hallmark.figcraft` |
| :--- | :--- | :--- | :--- |
| **2a** | Purple-to-blue gradients (`#6366F1 → #8B5CF6` / `#4F46E5`) | `Logo Emblem`, `Nav CTA`, `Hero CTA Primary`, `CTA Button`, `CTA Btn 1` | Solid Console amber (`#E5B34E`) with `#1C1508` ink on primary actions; zero gradients anywhere. |
| **4** | Cards nested inside cards | `Bento 4` → `Arch Card 0..2`, `Final CTA Banner` → `CTA Mini DMG`, `Card — tray-*` → `Inspection 96x96`, `Export Asset Checklist` → `Spec Card 0..2` | One hairline containment layer (`paper-2` `#171B21` + `1px` `#2E343E` rules) subdivided internally by `1px` rules. |
| **7a** | Pure `#FFFFFF` / `#000000` color literals | `#FFFFFF` text/strokes & `#000000` drop shadows across `ab0`–`ab5` | All fills/inks tinted to Console graphite (`#090B0E`, `#0F1216`, `#171B21`, `#ECEFF4`, `#C4CAD4`, `#9CA4B0`). |
| **44b** | Hero visual clipped at `1280×800` | `Hero Product Stage` starts at `y = 454` under 4 stacked text blocks | Settled split hero: headline + one sentence + actions on left (`x = 72`), instrument panel at `x = 592, y = 136` — all above fold. |
| **47a** | Hand-drawn macOS menu bar chrome | `macOS Menu Bar` (``, `File`, `Edit`, `View`, `Window`, `Help`) in `00B` | Removed fake OS chrome in `01 — Console App Screens`; app screens sit cleanly on `paper`. |
| **54** | Inert eyebrows announcing sections/cards | `MOTION PHYSICS`, `CLASSIFIER`, `SECURITY FIRST`, `ARCHITECTURE`, `KEYBOARD WORKFLOW`, `READY FOR MACOS`, `EXPORTED PACKAGING & REPO ASSETS` | Removed every eyebrow; sections open directly with `44px` `Host Grotesk Medium` heads and `1px`-ruled instrument panels. |
| **58** | Hero stacks 4 text/pill blocks above actions | `Hero Pill` + `Hero Headline` + `Hero Subtitle` + `Hero Meta` | Reduced to `Hero Headline` + one `17px` sentence + action pair + one quiet caption beneath. |
| **63 & 67** | Middle-dot joined strings, decorative dots & tracked caps <= `15px` | `Rust + Tauri v2 · Native macOS`, `Apple Silicon & Intel · Local SQLite · Offline-first`, `↑↓ Navigate • ↵ Copy • ...`, `Tab Dot`, `Cap Dot` | Replaced middle dots with columns/hairlines; removed decorative dots; all labels in sentence case `Host Grotesk Medium`. |

### Reflex (`REFLEX` — Settled by Console + Draw `1d4d80`)

| Gate | Finding in `design.figcraft` | Fix in `design-hallmark.figcraft` |
| :--- | :--- | :--- |
| **1** | `Inter` used as display face throughout | Replaced with `Host Grotesk` (`Medium` 500 display/labels, `Regular` 400 body) and `Atkinson Hyperlegible Mono` for measured values/code. |
| **3 / F5** | Equal-width theme/tray cards & colored icon coins | Replaced with a single `1px`-ruled Console surface (`Map / Diagram`, `Diff`, `Ledger`) with zero colored icon coins. |
| **6b / 44c** | Every hero element stacked on one centred axis | Left-aligned Settled split hero (`x = 72`) balanced against the `776 × 510` Clippy Instrument Panel (`x = 592`). |
| **8 / 9 / 42** | AI landing template (`pill nav → centred hero → 4-card bento → 3 cards → CTA → 4-col footer`) | Rebuilt to `draw 1d4d80`: `slab` nav → `Settled` split hero → `Map / Diagram` pipeline → `Before / After Diff` → `Keyboard Ledger` → `statement` footer. |
| **16** | Celebratory `"✓ Copied to clipboard"` toast badge over visible state | Removed redundant toast badge from the product showcase. |
| **29** | Blurred radial glow orbs & heavy `dropShadow` cards | Zero glow ellipses, zero `dropShadow` effects; elevation via Console's 3 graphite steps (`#090B0E`, `#0F1216`, `#171B21`) and `1px` rules. |
| **74 & 78** | Raw Tailwind stock swatches (`#6366F1`, `#10B981`, `#38BDF8`, `#F59E0B`) & `34px` `h2` heads | Replaced with Console OKLCH tokens (`#E5B34E` amber, `#7DB5E8` cool, `#5CC489` ok, `#DE7163` bad) and `44px` section `h2` heads. |

---

## Hallmark Picks Block

- **Mode** · `redesign` (`full` depth from `design.figcraft` → `design-hallmark.figcraft`, keeping `design.figcraft` untouched)
- **Theme** · `Console` (`console: graphite`, dealt 1/3 · graphite ground in 3 steps, `Host Grotesk` 500/400, `Atkinson Hyperlegible Mono` measured, amber `#E5B34E` for operator/actions, cool `#7DB5E8` for instruments)
- **Shape & Draw** · `draw 1d4d80` · `Map / Diagram` · `hero: Settled` · `nav: slab` · `footer: statement` · `job: try`
- **Pre-emit Critique** · `P5 H5 E5 S5 R5 V5` — cut all hero pills, eyebrows, radial glow orbs, nested bento boxes, middle dots, and fake OS window chrome so Clippy reads like a precision macOS instrument.
