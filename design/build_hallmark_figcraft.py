#!/usr/bin/env python3
"""Generate Clippy's Hallmark-audited Console design archive: design-hallmark.figcraft."""

from __future__ import annotations

import json
import math
import struct
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "design-hallmark.figcraft"

# Console (graphite) OKLCH-derived palette — zero pure #000000 or #FFFFFF
PAPER = "#0F1216"       # oklch(17% 0.008 250)
PAPER_2 = "#171B21"     # oklch(21% 0.009 250)
PAPER_3 = "#090B0E"     # oklch(13.5% 0.007 250)
INK = "#ECEFF4"         # oklch(95% 0.005 250)
INK_2 = "#C4CAD4"       # oklch(83% 0.008 250)
MUTED = "#9CA4B0"       # oklch(71% 0.010 250)
RULE = "#2E343E"        # oklch(31% 0.010 250)
RULE_2 = "#4A5260"      # oklch(42% 0.012 250)
ACCENT = "#E5B34E"      # oklch(82% 0.15 80) — amber (person / operator / primary CTA)
ACCENT_INK = "#1C1508"  # oklch(18% 0.04 75)
ACCENT_SOFT = "#332919" # oklch(29% 0.05 80)
COOL = "#7DB5E8"        # oklch(77% 0.12 245) — cool blue (instrument / measured)
COOL_SOFT = "#1B2B3B"   # oklch(29% 0.05 245)
OK = "#5CC489"          # oklch(76% 0.15 150)
OK_SOFT = "#17271F"     # oklch(24.5% 0.03 150)
BAD = "#DE7163"         # oklch(70% 0.17 25)
BAD_SOFT = "#2B1A19"    # oklch(24.5% 0.035 25)
LIGHT_BAR = "#F2F4F7"   # tinted light preview strip (never #FFFFFF)
LIGHT_INK = "#1C2129"   # tinted dark ink on light strip (never #000000)

FONT_DISPLAY = "Host Grotesk"
FONT_MONO = "Atkinson Hyperlegible Mono"


def rgba(hex_str: str, alpha: float = 1.0) -> dict:
    h = hex_str.lstrip("#")
    return {
        "r": int(h[0:2], 16) / 255.0,
        "g": int(h[2:4], 16) / 255.0,
        "b": int(h[4:6], 16) / 255.0,
        "a": alpha,
    }


def solid_fill(hex_str: str, opacity: float = 1.0) -> dict:
    fill = {
        "type": "solid",
        "color": rgba(hex_str, 1.0),
        "opacity": opacity,
        "visible": True,
        "blend": "normal",
    }
    if opacity < 1.0:
        fill["colorAlpha"] = opacity
    return fill


def stroke_style(weight: float = 1.0, align: str = "inside", cap: str = "round", join: str = "round") -> dict:
    return {
        "weight": float(weight),
        "align": align,
        "sides": None,
        "cap_start": cap,
        "cap_end": cap,
        "join": join,
        "miter_limit": 4.0,
        "dashes": [],
    }


def transform_xy(x: float, y: float, angle_deg: float = 0.0) -> list[float]:
    if angle_deg == 0.0:
        return [1.0, 0.0, 0.0, 1.0, float(x), float(y)]
    rad = math.radians(angle_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    return [c, s, -s, c, float(x), float(y)]


class FigcraftBuilder:
    def __init__(self) -> None:
        self.nodes: dict[str, dict] = {}
        self.next_id = 2
        self.tokens: list[dict] = []

        self.nodes["1"] = {
            "id": 1,
            "name": "Clippy — Hallmark Console",
            "type": "page",
            "background": rgba(PAPER_3),
            "flows": [],
            "prototype": {
                "device": "None",
                "background": rgba(PAPER_3),
                "rotation": "portrait",
            },
            "children": [],
            "width": 0.0,
            "height": 0.0,
        }

    def alloc_id(self) -> int:
        nid = self.next_id
        self.next_id += 1
        return nid

    def add_token(self, idx: int, name: str, hex_str: str) -> str:
        vid = f"VariableID:{idx}"
        self.tokens.append(
            {
                "id": vid,
                "name": name,
                "collection": "VariableCollectionId:1",
                "resolvedType": "color",
                "values": {
                    "VariableCollectionId:1/mode1": {
                        "type": "color",
                        "value": rgba(hex_str, 1.0),
                    }
                },
                "description": "",
            }
        )
        return vid

    def _attach(self, parent_id: int, node: dict) -> int:
        nid = node["id"]
        self.nodes[str(nid)] = node
        self.nodes[str(parent_id)]["children"].append(nid)
        return nid

    def frame(
        self,
        parent_id: int,
        name: str,
        x: float,
        y: float,
        w: float,
        h: float,
        fills: list | None = None,
        strokes: list | None = None,
        stroke_w: float = 1.0,
        radius: float = 0.0,
        clip: bool = True,
        bound_fill: str | None = None,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "frame",
            "parent": parent_id,
            "children": [],
            "transform": transform_xy(x, y),
            "width": float(w),
            "height": float(h),
            "fills": fills or [],
            "clip": clip,
            "child_layout": {
                "sizing_h": "fixed",
                "sizing_v": "fixed",
                "absolute": True,
                "min_w": None,
                "max_w": None,
                "min_h": None,
                "max_h": None,
                "grid_column": None,
                "grid_row": None,
                "grid_column_span": 0,
                "grid_row_span": 0,
            },
        }
        if strokes:
            node["strokes"] = strokes
            node["stroke"] = stroke_style(stroke_w, align="inside")
        if radius > 0:
            node["corners"] = {"radii": [float(radius)] * 4, "smoothing": 0.0}
        if bound_fill:
            node["bound"] = {"fill": bound_fill}
        return self._attach(parent_id, node)

    def rect(
        self,
        parent_id: int,
        name: str,
        x: float,
        y: float,
        w: float,
        h: float,
        fills: list | None = None,
        strokes: list | None = None,
        stroke_w: float = 1.0,
        radius: float = 0.0,
        bound_fill: str | None = None,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "rectangle",
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y),
            "width": float(w),
            "height": float(h),
        }
        if fills:
            node["fills"] = fills
        if strokes:
            node["strokes"] = strokes
            node["stroke"] = stroke_style(stroke_w, align="inside")
        if radius > 0:
            node["corners"] = {"radii": [float(radius)] * 4, "smoothing": 0.0}
        if bound_fill:
            node["bound"] = {"fill": bound_fill}
        return self._attach(parent_id, node)

    def ellipse(
        self,
        parent_id: int,
        name: str,
        x: float,
        y: float,
        w: float,
        h: float,
        fills: list | None = None,
        strokes: list | None = None,
        stroke_w: float = 1.5,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "ellipse",
            "start": 0.0,
            "sweep": 2.0 * math.pi,
            "inner": 0.0,
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y),
            "width": float(w),
            "height": float(h),
        }
        if fills:
            node["fills"] = fills
        if strokes:
            node["strokes"] = strokes
            node["stroke"] = stroke_style(stroke_w, align="center")
        return self._attach(parent_id, node)

    def star(
        self,
        parent_id: int,
        name: str,
        x: float,
        y: float,
        size: float,
        fills: list,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "star",
            "count": 4,
            "inner_ratio": 0.28,
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y),
            "width": float(size),
            "height": float(size),
            "fills": fills,
        }
        return self._attach(parent_id, node)

    def vector(
        self,
        parent_id: int,
        name: str,
        x: float,
        y: float,
        w: float,
        h: float,
        points: list[tuple[float, float]],
        closed: bool = False,
        fills: list | None = None,
        strokes: list | None = None,
        stroke_w: float = 1.8,
    ) -> int:
        nid = self.alloc_id()
        vertices = [{"x": float(px), "y": float(py), "radius": 0.0} for px, py in points]
        segments = [{"a": i, "b": i + 1, "ta": [0.0, 0.0], "tb": [0.0, 0.0]} for i in range(len(points) - 1)]
        if closed and len(points) >= 3:
            segments.append({"a": len(points) - 1, "b": 0, "ta": [0.0, 0.0], "tb": [0.0, 0.0]})
        regions = [{"loops": [list(range(len(points)))], "winding": "nonZero"}] if closed else []

        node: dict = {
            "id": nid,
            "name": name,
            "type": "vector",
            "network": {"vertices": vertices, "segments": segments, "regions": regions},
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y),
            "width": float(w),
            "height": float(h),
        }
        if fills:
            node["fills"] = fills
        if strokes:
            node["strokes"] = strokes
            node["stroke"] = stroke_style(stroke_w, align="center", cap="round", join="round")
        return self._attach(parent_id, node)

    def text(
        self,
        parent_id: int,
        name: str,
        x: float,
        y: float,
        w: float,
        h: float,
        characters: str,
        size: float = 15.0,
        weight: str = "Regular",
        color: str = INK,
        align_h: str = "left",
        font_family: str = FONT_DISPLAY,
        letter_spacing_pct: float = 0.0,
        bound_fill: str | None = None,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "text",
            "characters": characters,
            "style": {
                "font_family": font_family,
                "font_style": weight,
                "font_size": float(size),
                "line_height": {"unit": "auto"},
                "letter_spacing": {"unit": "percent", "value": float(letter_spacing_pct)},
                "decoration": "none",
                "case": "original",
                "fills": None,
                "link": None,
            },
            "align_h": align_h,
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y),
            "width": float(w),
            "height": float(h),
            "fills": [solid_fill(color)],
            "child_layout": {
                "sizing_h": "fixed",
                "sizing_v": "fixed",
                "absolute": True,
                "min_w": None,
                "max_w": None,
                "min_h": None,
                "max_h": None,
                "grid_column": None,
                "grid_row": None,
                "grid_column_span": 0,
                "grid_row_span": 0,
            },
        }
        if bound_fill:
            node["bound"] = {"fill": bound_fill}
        return self._attach(parent_id, node)

    def rule_h(self, parent_id: int, name: str, x: float, y: float, w: float, color: str = RULE) -> int:
        return self.rect(parent_id, name, x, y, w, 1, fills=[solid_fill(color)])

    def rule_v(self, parent_id: int, name: str, x: float, y: float, h: float, color: str = RULE) -> int:
        return self.rect(parent_id, name, x, y, 1, h, fills=[solid_fill(color)])

    def build_document(self) -> dict:
        return {
            "format": "figcraft",
            "version": 1,
            "imageIndex": [],
            "name": "Clippy — Hallmark Console Edition",
            "pages": [1],
            "nodes": self.nodes,
            "next_id": self.next_id,
            "styles": [],
            "variables": {
                "collections": [
                    {
                        "id": "VariableCollectionId:1",
                        "name": "Hallmark Console — Graphite",
                        "modes": [{"id": "VariableCollectionId:1/mode1", "name": "Graphite"}],
                    }
                ],
                "variables": self.tokens,
            },
            "current_page": 1,
            "document_colors": [],
            "comments": [],
        }


def draw_tray_silhouette(b: FigcraftBuilder, parent_id: int, x: float, y: float, scale: float, color: str, variant: str) -> None:
    s = scale
    b.rect(parent_id, "Body", x + 4 * s, y + 5 * s, 24 * s, 23 * s, strokes=[solid_fill(color)], stroke_w=max(1.4, 2.2 * s), radius=5 * s)
    b.rect(parent_id, "Clasp", x + 11 * s, y + 2.5 * s, 10 * s, 4.5 * s, fills=[solid_fill(color)], radius=2.2 * s)
    b.rect(parent_id, "Bar 1", x + 9.5 * s, y + 13 * s, 13 * s, 2.2 * s, fills=[solid_fill(color)], radius=1.1 * s)
    b.rect(parent_id, "Bar 2", x + 9.5 * s, y + 18.5 * s, 9 * s, 2.2 * s, fills=[solid_fill(color)], radius=1.1 * s)
    if variant == "captured":
        b.star(parent_id, "Sparkle", x + 21 * s, y + 1 * s, 9.5 * s, fills=[solid_fill(color)])
    elif variant == "pinned":
        b.ellipse(parent_id, "Pin Dot", x + 20 * s, y + 19 * s, 9.5 * s, 9.5 * s, fills=[solid_fill(color)])


def build_console_landing_artboard(b: FigcraftBuilder, t: dict[str, str]) -> int:
    """Artboard 00: Console theme landing page (1440 x 3560 at x=0, y=0)."""
    ab = b.frame(
        1,
        "00 — Clippy Landing Page (Hallmark Console)",
        0,
        0,
        1440,
        3560,
        fills=[solid_fill(PAPER)],
        strokes=[solid_fill(RULE)],
        radius=10,
        bound_fill=t["paper"],
    )

    # 1. Slab Nav (y=0..64) — Console surface + 1px bottom rule
    nav = b.frame(ab, "Slab Nav", 0, 0, 1440, 64, fills=[solid_fill(PAPER_2)], bound_fill=t["paper-2"])
    b.rule_h(nav, "Nav Bottom Rule", 0, 63, 1440, RULE)
    b.text(nav, "Brand Wordmark", 72, 20, 120, 24, "Clippy", 18, "Medium", INK, letter_spacing_pct=-2.0, bound_fill=t["ink"])

    for idx, link_lbl in enumerate(["The record", "Moments", "Privacy", "Shortcuts", "Install"]):
        b.text(nav, f"Nav Link — {link_lbl}", 236 + idx * 104, 22, 92, 20, link_lbl, 14, "Medium", MUTED, bound_fill=t["muted"])

    b.rect(nav, "Nav Action Outline", 1264, 14, 104, 36, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE_2)], radius=6)
    b.text(nav, "Nav Action Label", 1264, 22, 104, 20, "GitHub", 14, "Medium", INK, align_h="center")

    # 2. Settled Split Hero (y=64..820) — Headline, one sentence, control pair, and instrument panel
    b.text(
        ab,
        "Hero Headline",
        72,
        176,
        480,
        174,
        "Everything you copied,\none keystroke away.",
        54,
        "Medium",
        INK,
        letter_spacing_pct=-3.0,
        bound_fill=t["ink"],
    )
    b.text(
        ab,
        "Hero Lede",
        72,
        366,
        464,
        78,
        "Clippy watches your macOS clipboard in Rust, stores every record locally in SQLite, and answers ⇧⌘V without leaving the keyboard.",
        17,
        "Regular",
        INK_2,
        bound_fill=t["ink-2"],
    )

    # Console Control Pair (amber primary + rule-2 outline, 6px radius, 44px height)
    b.rect(ab, "Primary Download Button", 72, 470, 206, 44, fills=[solid_fill(ACCENT)], radius=6, bound_fill=t["accent"])
    b.text(ab, "Primary Download Label", 72, 482, 206, 20, "Download Clippy.dmg", 14, "Medium", ACCENT_INK, align_h="center", bound_fill=t["accent-ink"])

    b.rect(ab, "Secondary Source Button", 290, 470, 174, 44, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE_2)], radius=6)
    b.text(ab, "Secondary Source Label", 290, 482, 174, 20, "Source on GitHub", 14, "Medium", INK, align_h="center")

    b.text(ab, "Hero Requirement Note", 72, 532, 460, 20, "macOS 13 or newer on Apple Silicon and Intel", 13, "Regular", MUTED)

    # Signature Instrument Panel (x=592, y=136, 776 x 510) — one ruled surface, zero nested cards
    inst = b.frame(
        ab,
        "Hero Instrument Panel",
        592,
        136,
        776,
        510,
        fills=[solid_fill(PAPER_2)],
        strokes=[solid_fill(RULE)],
        radius=10,
        bound_fill=t["paper-2"],
    )
    # Top search row on paper-3
    b.rect(inst, "Search Strip", 0, 0, 776, 54, fills=[solid_fill(PAPER_3)], bound_fill=t["paper-3"])
    b.rule_h(inst, "Search Bottom Rule", 0, 54, 776, RULE)
    b.text(inst, "Search Prompt", 24, 17, 460, 20, "spring_pop", 15, "Regular", INK)
    b.rect(inst, "Shortcut Chip", 696, 13, 60, 28, fills=[solid_fill(COOL_SOFT)], strokes=[solid_fill(RULE_2)], radius=4)
    b.text(inst, "Shortcut Chip Txt", 696, 18, 60, 18, "⇧⌘V", 13, "Medium", COOL, align_h="center", font_family=FONT_MONO)

    # Filter strip (sentence case, active tab on cool-soft 4px state chip)
    b.rule_h(inst, "Tabs Bottom Rule", 0, 98, 776, RULE)
    for t_i, t_lbl in enumerate(["All", "Pinned", "Text", "Code", "Link", "Color", "Image"]):
        tx = 20 + t_i * 84
        is_act = t_lbl == "Code"
        if is_act:
            b.rect(inst, "Active Filter Chip", tx, 64, 74, 26, fills=[solid_fill(COOL_SOFT)], strokes=[solid_fill(RULE_2)], radius=4)
        b.text(inst, f"Tab — {t_lbl}", tx, 68, 74, 18, t_lbl, 13, "Medium", COOL if is_act else MUTED, align_h="center")

    # Vertical divider between record table and inspection pane
    b.rule_v(inst, "Instrument Split Rule", 316, 99, 366, RULE)
    b.rule_h(inst, "Instrument Footer Rule", 0, 465, 776, RULE)

    records = [
        ("fn spring_pop(scale: f32)", "Code", "00:21", True),
        ("https://v2.tauri.app", "Link", "00:18", False),
        ("#e5b34e", "Color", "00:12", False),
        ("Screenshot 1280×720", "Image", "00:05", False),
        ("Local SQLite clippy.db", "Text", "Pinned", False),
    ]
    for r_i, (r_val, r_kind, r_time, r_sel) in enumerate(records):
        ry = 99 + r_i * 73
        if r_sel:
            b.rect(inst, "Selected Record Row", 1, ry, 315, 73, fills=[solid_fill(PAPER_3)])
            b.rect(inst, "Selected Spine", 1, ry, 3, 73, fills=[solid_fill(RULE_2)])
        b.rule_h(inst, f"Row Rule {r_i}", 0, ry + 72, 316, RULE)
        b.text(inst, f"Rec Val {r_i}", 20, ry + 16, 276, 18, r_val, 13.5, "Medium", INK if r_sel else INK_2, font_family=FONT_MONO)
        b.text(inst, f"Rec Kind {r_i}", 20, ry + 41, 120, 16, r_kind, 12.5, "Regular", MUTED)
        b.text(inst, f"Rec Time {r_i}", 206, ry + 41, 90, 16, r_time, 12.5, "Regular", COOL if r_sel else MUTED, align_h="right", font_family=FONT_MONO)

    # Right Inspection Pane — Code reading on paper-3
    b.text(inst, "Inspector Title", 342, 118, 240, 20, "Code record 04", 15, "Medium", INK)
    b.text(inst, "Inspector Stamp", 632, 119, 120, 18, "89 bytes", 13, "Regular", COOL, align_h="right", font_family=FONT_MONO)
    b.rect(inst, "Code Well", 342, 152, 410, 232, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
    for l_i, line in enumerate([
        "1  fn spring_pop(scale: f32) -> f32 {",
        "2      let stiffness = 460.0;",
        "3      scale * stiffness.sqrt()",
        "4  }",
    ]):
        b.text(inst, f"Code Line {l_i}", 362, 174 + l_i * 28, 370, 20, line, 13.5, "Regular", INK_2, font_family=FONT_MONO)

    b.text(inst, "Inspector Reason", 342, 404, 210, 18, "Stored locally in clippy.db", 13, "Regular", MUTED)
    b.rect(inst, "Inspector Pin Btn", 588, 404, 72, 34, fills=[solid_fill(ACCENT_SOFT)], strokes=[solid_fill(RULE_2)], radius=6)
    b.text(inst, "Inspector Pin Txt", 588, 412, 72, 18, "Pin", 13.5, "Medium", ACCENT, align_h="center")
    b.rect(inst, "Inspector Copy Btn", 672, 404, 80, 34, fills=[solid_fill(ACCENT)], radius=6)
    b.text(inst, "Inspector Copy Txt", 672, 412, 80, 18, "Copy", 13.5, "Medium", ACCENT_INK, align_h="center")

    b.text(inst, "Instrument Footer Left", 20, 478, 520, 18, "Arrow keys select  |  Return copies  |  Tab filters  |  Command comma opens settings", 12.5, "Regular", MUTED)
    b.text(inst, "Instrument Footer Right", 640, 478, 114, 18, "200 limit", 12.5, "Regular", COOL, align_h="right", font_family=FONT_MONO)

    # 3. Section 1 — System Map / Diagram (y=940..1580, h2 = 44px Host Grotesk Medium)
    b.text(ab, "Map Heading", 72, 940, 820, 52, "How a copy becomes a record.", 44, "Medium", INK, letter_spacing_pct=-3.0)
    b.text(ab, "Map Lede", 72, 1002, 620, 24, "Four deterministic stages run locally in Rust before a clip ever hits disk.", 16, "Regular", INK_2)

    map_panel = b.frame(ab, "System Map Surface", 72, 1054, 1296, 420, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    stages = [
        ("01", "Clipboard poll", "400 ms", "Reads text and RGBA images via arboard without waking the WebView."),
        ("02", "Privacy gate", "4 rules", "Skips GitHub tokens, Stripe keys, JWT bearers, and PEM private keys."),
        ("03", "Classifier and hash", "Sha-256", "Tags text, code, link, color, or image and bumps existing duplicates."),
        ("04", "Local SQLite", "200 cap", "Writes clippy.db on disk and keeps pinned items exempt from pruning."),
    ]
    for s_i, (s_num, s_title, s_metric, s_desc) in enumerate(stages):
        sx = s_i * 324
        if s_i > 0:
            b.rule_v(map_panel, f"Stage Rule {s_i}", sx, 0, 420, RULE)
        b.text(map_panel, f"Stage Num {s_i}", sx + 28, 28, 60, 20, s_num, 14, "Medium", COOL, font_family=FONT_MONO)
        b.text(map_panel, f"Stage Title {s_i}", sx + 28, 62, 268, 28, s_title, 20, "Medium", INK)
        b.text(map_panel, f"Stage Metric {s_i}", sx + 28, 108, 268, 42, s_metric, 34, "Regular", COOL if s_i != 1 else ACCENT, font_family=FONT_MONO, letter_spacing_pct=-4.0)
        b.rule_h(map_panel, f"Stage Inner Rule {s_i}", sx + 28, 174, 268, RULE)
        b.text(map_panel, f"Stage Desc {s_i}", sx + 28, 196, 268, 72, s_desc, 15, "Regular", MUTED)

        # Stage-specific mini ledger lines at bottom
        if s_i == 1:
            b.rect(map_panel, "Gate Bad Row", sx + 28, 294, 268, 38, fills=[solid_fill(BAD_SOFT)], radius=4)
            b.text(map_panel, "Gate Bad Txt", sx + 40, 304, 244, 18, "- ghp_ / sk_live_ / eyJ", 13, "Regular", BAD, font_family=FONT_MONO)
            b.rect(map_panel, "Gate Ok Row", sx + 28, 342, 268, 38, fills=[solid_fill(OK_SOFT)], radius=4)
            b.text(map_panel, "Gate Ok Txt", sx + 40, 352, 244, 18, "+ safe text and png", 13, "Regular", OK, font_family=FONT_MONO)
        else:
            b.rect(map_panel, f"Stage Footer Well {s_i}", sx + 28, 326, 268, 54, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
            sub_mono = ["arboard::Clipboard", "classify_text(&str)", "clippy.db (bundled)"][0 if s_i == 0 else (1 if s_i == 2 else 2)]
            b.text(map_panel, f"Stage Mono {s_i}", sx + 42, 344, 240, 18, sub_mono, 13, "Regular", INK_2, font_family=FONT_MONO)

    # 4. Section 2 — Before & After Diff Panel (y=1640..2300, h2 = 44px)
    b.text(ab, "Diff Heading", 72, 1640, 760, 52, "What changes on your Mac.", 44, "Medium", INK, letter_spacing_pct=-3.0)
    b.text(ab, "Diff Lede", 72, 1702, 580, 24, "Every copy is preserved locally without sacrificing speed or secrets.", 16, "Regular", INK_2)

    # Switcher chips aligned right
    for ch_i, ch_lbl in enumerate(["Comparison", "Themes", "Privacy"]):
        cx = 1054 + ch_i * 108
        act = ch_i == 0
        b.rect(ab, f"Diff Chip {ch_lbl}", cx, 1696, 98, 30, fills=[solid_fill(COOL_SOFT if act else PAPER_2)], strokes=[solid_fill(RULE_2 if act else RULE)], radius=4)
        b.text(ab, f"Diff Chip Txt {ch_lbl}", cx, 1702, 98, 18, ch_lbl, 13, "Medium", COOL if act else MUTED, align_h="center")

    diff_panel = b.frame(ab, "Diff Comparison Surface", 72, 1756, 1296, 460, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    b.rect(diff_panel, "Diff Header", 0, 0, 1296, 48, fills=[solid_fill(PAPER_3)])
    b.rule_h(diff_panel, "Diff Header Rule", 0, 48, 1296, RULE)
    b.rule_v(diff_panel, "Diff Col Rule", 580, 0, 460, RULE)
    b.text(diff_panel, "Diff Col 1", 28, 15, 220, 18, "Default clipboard", 13.5, "Medium", MUTED)
    b.text(diff_panel, "Diff Col 2", 608, 15, 260, 18, "Clippy local store", 13.5, "Medium", INK)
    b.text(diff_panel, "Diff Meta", 1110, 15, 160, 18, "Three rows", 13, "Regular", COOL, align_h="right", font_family=FONT_MONO)

    diff_rows = [
        ("Memory", "- Single item overwritten on next copy", "+ 200 searchable records plus unlimited pins"),
        ("Secrets", "- Cloud sync sends tokens off device", "+ Privacy Guard skips API keys and JWTs"),
        ("Runtime", "- Electron shell idles in hundreds of MB", "+ Rust and Tauri v2 native WebView + tray"),
    ]
    for d_i, (d_topic, d_minus, d_plus) in enumerate(diff_rows):
        dy = 49 + d_i * 137
        b.rule_h(diff_panel, f"Diff Row Rule {d_i}", 0, dy + 136, 1296, RULE)
        b.text(diff_panel, f"Diff Topic {d_i}", 28, dy + 22, 200, 22, d_topic, 16, "Medium", INK)
        b.rect(diff_panel, f"Diff Minus Well {d_i}", 28, dy + 58, 524, 48, fills=[solid_fill(BAD_SOFT)], radius=4)
        b.text(diff_panel, f"Diff Minus {d_i}", 44, dy + 72, 492, 20, d_minus, 14, "Regular", BAD, font_family=FONT_MONO)

        b.text(diff_panel, f"Diff Plus Label {d_i}", 608, dy + 22, 220, 22, "With Clippy", 14, "Medium", MUTED)
        b.rect(diff_panel, f"Diff Plus Well {d_i}", 608, dy + 58, 660, 48, fills=[solid_fill(OK_SOFT)], radius=4)
        b.text(diff_panel, f"Diff Plus {d_i}", 624, dy + 72, 628, 20, d_plus, 14, "Regular", OK, font_family=FONT_MONO)

    # 5. Section 3 — Keyboard Ledger & Requirements (y=2370..3040, h2 = 44px)
    b.text(ab, "Ledger Heading", 72, 2370, 820, 52, "Every command from the keyboard.", 44, "Medium", INK, letter_spacing_pct=-3.0)
    b.text(ab, "Ledger Lede", 72, 2432, 620, 24, "Complete shortcut map paired with native macOS packaging specs.", 16, "Regular", INK_2)

    ledger = b.frame(ab, "Keyboard and Platform Ledger", 72, 2484, 1296, 488, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    b.rule_v(ledger, "Ledger Split", 820, 0, 488, RULE)
    b.rect(ledger, "Ledger Head", 0, 0, 1296, 48, fills=[solid_fill(PAPER_3)])
    b.rule_h(ledger, "Ledger Head Rule", 0, 48, 1296, RULE)
    b.text(ledger, "Shortcuts Head", 28, 15, 240, 18, "Keyboard shortcuts", 14, "Medium", INK)
    b.text(ledger, "Platform Head", 848, 15, 260, 18, "Platform and storage", 14, "Medium", INK)

    shortcuts = [
        ("⇧⌘V", "Summon or hide Clippy from any application"),
        ("↑ / ↓", "Move selection through recorded history"),
        ("Return", "Write selected record to clipboard and hide"),
        ("Tab", "Cycle category filters"),
        ("⌘P", "Pin or unpin the active record"),
        ("⌘Backspace", "Delete the selected record"),
        ("⌘K", "Focus and select the search field"),
        ("⌘,", "Open Preferences and theme selector"),
        ("Esc", "Close modal, clear filter, or hide window"),
    ]
    for k_i, (k_key, k_desc) in enumerate(shortcuts):
        ky = 49 + k_i * 48
        if k_i < len(shortcuts) - 1:
            b.rule_h(ledger, f"Key Rule {k_i}", 0, ky + 48, 820, RULE)
        b.text(ledger, f"Key {k_i}", 28, ky + 14, 150, 20, k_key, 14, "Medium", COOL, font_family=FONT_MONO)
        b.text(ledger, f"Key Desc {k_i}", 200, ky + 14, 580, 20, k_desc, 14.5, "Regular", INK_2)

    specs = [
        ("Operating system", "macOS 13 Ventura or newer"),
        ("Architectures", "Apple Silicon and Intel"),
        ("Database", "SQLite in clippy.db"),
        ("Preferences", "settings.json"),
        ("Themes", "Obsidian, Frost, Midnight"),
        ("Menu bar", "32×32 template PNG"),
    ]
    for sp_i, (sp_k, sp_v) in enumerate(specs):
        sy = 49 + sp_i * 72
        if sp_i < len(specs) - 1:
            b.rule_h(ledger, f"Spec Rule {sp_i}", 821, sy + 72, 475, RULE)
        b.text(ledger, f"Spec K {sp_i}", 848, sy + 14, 240, 18, sp_k, 13, "Medium", MUTED)
        b.text(ledger, f"Spec V {sp_i}", 848, sy + 36, 410, 20, sp_v, 14.5, "Regular", INK, font_family=FONT_MONO)

    # 6. Statement Footer (y=3130..3560) — Console paper-3 full band
    footer = b.frame(ab, "Statement Footer", 0, 3130, 1440, 430, fills=[solid_fill(PAPER_3)], bound_fill=t["paper-3"])
    b.rule_h(footer, "Footer Top Rule", 0, 0, 1440, RULE)
    b.text(footer, "Footer Statement", 72, 86, 760, 54, "Keep your clipboard local.", 44, "Medium", INK, letter_spacing_pct=-3.0)
    b.text(footer, "Footer Sub", 72, 154, 620, 26, "Open source, offline by default, and built with Rust and Tauri v2.", 17, "Regular", INK_2)

    b.rect(footer, "Footer CTA Primary", 974, 102, 206, 44, fills=[solid_fill(ACCENT)], radius=6)
    b.text(footer, "Footer CTA Primary Txt", 974, 114, 206, 20, "Download Clippy.dmg", 14, "Medium", ACCENT_INK, align_h="center")
    b.rect(footer, "Footer CTA Secondary", 1194, 102, 174, 44, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE_2)], radius=6)
    b.text(footer, "Footer CTA Secondary Txt", 1194, 114, 174, 20, "Inspect source", 14, "Medium", INK, align_h="center")

    b.rule_h(footer, "Footer Bottom Rule", 72, 296, 1296, RULE)
    b.text(footer, "Footer Brand", 72, 326, 260, 20, "Clippy for macOS", 14, "Medium", INK)
    b.text(footer, "Footer Repo", 1048, 326, 320, 20, "github.com/fyou00/clippy", 14, "Regular", COOL, align_h="right", font_family=FONT_MONO)

    return ab


def build_console_screens_artboard(b: FigcraftBuilder, t: dict[str, str]) -> int:
    """Artboard 01: Console App Screens without fake OS chrome (1440 x 720 at x=0, y=3680)."""
    ab = b.frame(
        1,
        "01 — Console App Screens (Main & Preferences)",
        0,
        3680,
        1440,
        720,
        fills=[solid_fill(PAPER)],
        strokes=[solid_fill(RULE)],
        radius=10,
        bound_fill=t["paper"],
    )
    b.text(ab, "Screens Title", 72, 44, 720, 44, "Application screens", 36, "Medium", INK, letter_spacing_pct=-3.0)
    b.text(ab, "Screens Lede", 72, 94, 760, 22, "Color inspection palette and preferences panel rendered on Console graphite.", 15, "Regular", MUTED)

    # Screen 1: Main Palette — Color Reading (628 x 444 at x=72, y=148)
    s1 = b.frame(ab, "Screen — Main Palette", 72, 148, 628, 444, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    b.rect(s1, "S1 Search", 0, 0, 628, 48, fills=[solid_fill(PAPER_3)])
    b.rule_h(s1, "S1 Search Rule", 0, 48, 628, RULE)
    b.rule_h(s1, "S1 Tabs Rule", 0, 88, 628, RULE)
    b.rule_v(s1, "S1 Split Rule", 260, 89, 315, RULE)
    b.rule_h(s1, "S1 Foot Rule", 0, 404, 628, RULE)

    b.text(s1, "S1 Query", 20, 15, 280, 18, "Search records…", 14, "Regular", MUTED)
    b.text(s1, "S1 Shortcut", 548, 15, 60, 18, "⇧⌘V", 13, "Medium", COOL, align_h="right", font_family=FONT_MONO)

    for i, lbl in enumerate(["All", "Pinned", "Text", "Code", "Link", "Color"]):
        act = lbl == "Color"
        if act:
            b.rect(s1, "S1 Act Chip", 16 + i * 74, 56, 66, 24, fills=[solid_fill(COOL_SOFT)], strokes=[solid_fill(RULE_2)], radius=4)
        b.text(s1, f"S1 Tab {lbl}", 16 + i * 74, 60, 66, 16, lbl, 12.5, "Medium", COOL if act else MUTED, align_h="center")

    b.rect(s1, "S1 Sel Row", 1, 89, 259, 64, fills=[solid_fill(PAPER_3)])
    b.rect(s1, "S1 Spine", 1, 89, 3, 64, fills=[solid_fill(RULE_2)])
    b.rect(s1, "S1 Swatch Mini", 16, 105, 32, 32, fills=[solid_fill(ACCENT)], radius=6)
    b.text(s1, "S1 Item 1", 60, 104, 180, 18, "#e5b34e", 13.5, "Medium", INK, font_family=FONT_MONO)
    b.text(s1, "S1 Meta 1", 60, 124, 160, 16, "Color, pinned", 12, "Regular", MUTED)
    b.rule_h(s1, "S1 Row Rule 1", 0, 153, 260, RULE)

    b.rect(s1, "S1 Swatch 2", 16, 169, 32, 32, fills=[solid_fill(COOL)], radius=6)
    b.text(s1, "S1 Item 2", 60, 168, 180, 18, "#7db5e8", 13.5, "Regular", INK_2, font_family=FONT_MONO)
    b.text(s1, "S1 Meta 2", 60, 188, 160, 16, "Color, 4m ago", 12, "Regular", MUTED)

    b.rect(s1, "S1 Swatch Hero", 284, 112, 320, 136, fills=[solid_fill(ACCENT)], strokes=[solid_fill(RULE_2)], radius=6)
    b.rect(s1, "S1 Hex Well", 284, 264, 154, 52, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
    b.text(s1, "S1 Hex Lbl", 298, 272, 80, 14, "Hexadecimal", 11.5, "Medium", MUTED)
    b.text(s1, "S1 Hex Val", 298, 290, 120, 16, "#e5b34e", 13, "Regular", INK, font_family=FONT_MONO)
    b.rect(s1, "S1 Rgb Well", 450, 264, 154, 52, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
    b.text(s1, "S1 Rgb Lbl", 464, 272, 80, 14, "Rgb value", 11.5, "Medium", MUTED)
    b.text(s1, "S1 Rgb Val", 464, 290, 132, 16, "rgb(229,179,78)", 12, "Regular", INK, font_family=FONT_MONO)

    b.rect(s1, "S1 Copy Btn", 524, 348, 80, 34, fills=[solid_fill(ACCENT)], radius=6)
    b.text(s1, "S1 Copy Txt", 524, 356, 80, 18, "Copy", 13, "Medium", ACCENT_INK, align_h="center")
    b.text(s1, "S1 Foot Txt", 20, 415, 420, 16, "Return copies  |  Command P pins  |  Esc hides", 12, "Regular", MUTED)

    # Screen 2: Preferences Panel (628 x 444 at x=740, y=148)
    s2 = b.frame(ab, "Screen — Preferences Panel", 740, 148, 628, 444, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    b.rect(s2, "S2 Head", 0, 0, 628, 56, fills=[solid_fill(PAPER_3)])
    b.rule_h(s2, "S2 Head Rule", 0, 56, 628, RULE)
    b.text(s2, "S2 Title", 24, 18, 260, 20, "Clippy preferences", 16, "Medium", INK)
    b.text(s2, "S2 Shortcut", 544, 19, 60, 18, "⌘,", 13, "Medium", COOL, align_h="right", font_family=FONT_MONO)

    b.text(s2, "S2 Theme Lbl", 24, 78, 160, 18, "Appearance", 13.5, "Medium", INK_2)
    b.rule_h(s2, "S2 Row 1 Rule", 0, 164, 628, RULE)
    for idx, (t_lbl, t_bg, t_act) in enumerate([("Obsidian", PAPER_3, True), ("Frost", LIGHT_BAR, False), ("Midnight", PAPER, False)]):
        tx = 24 + idx * 196
        b.rect(s2, f"S2 Theme {t_lbl}", tx, 104, 184, 42, fills=[solid_fill(t_bg)], strokes=[solid_fill(ACCENT if t_act else RULE_2)], stroke_w=2.0 if t_act else 1.0, radius=6)
        b.text(s2, f"S2 Theme Txt {t_lbl}", tx, 116, 184, 18, t_lbl, 13, "Medium", LIGHT_INK if t_lbl == "Frost" else INK, align_h="center")

    b.text(s2, "S2 Cap Lbl", 24, 186, 220, 18, "Max unpinned history", 13.5, "Medium", INK_2)
    b.rule_h(s2, "S2 Row 2 Rule", 0, 264, 628, RULE)
    for idx, cap in enumerate(["20", "50", "100", "200"]):
        cx = 24 + idx * 146
        act = cap == "200"
        b.rect(s2, f"S2 Cap {cap}", cx, 212, 134, 34, fills=[solid_fill(COOL_SOFT if act else PAPER_3)], strokes=[solid_fill(RULE_2 if act else RULE)], radius=4)
        b.text(s2, f"S2 Cap Txt {cap}", cx, 220, 134, 18, f"{cap} items", 13, "Medium", COOL if act else MUTED, align_h="center", font_family=FONT_MONO)

    b.text(s2, "S2 Guard T", 24, 286, 240, 18, "Privacy guard", 14, "Medium", INK)
    b.text(s2, "S2 Guard D", 24, 308, 420, 18, "Ignore API keys, bearer tokens, and private keys", 12.5, "Regular", MUTED)
    b.rect(s2, "S2 Guard Chip", 522, 294, 82, 26, fills=[solid_fill(OK_SOFT)], strokes=[solid_fill(RULE_2)], radius=4)
    b.text(s2, "S2 Guard State", 522, 298, 82, 18, "Enabled", 12.5, "Medium", OK, align_h="center")
    b.rule_h(s2, "S2 Row 3 Rule", 0, 348, 628, RULE)

    b.text(s2, "S2 Pin T", 24, 370, 240, 18, "Keep window open", 14, "Medium", INK)
    b.text(s2, "S2 Pin D", 24, 392, 420, 18, "Stay visible when focus moves elsewhere", 12.5, "Regular", MUTED)
    b.rect(s2, "S2 Pin Chip", 522, 378, 82, 26, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=4)
    b.text(s2, "S2 Pin State", 522, 382, 82, 18, "Auto-hide", 12.5, "Medium", MUTED, align_h="center")

    b.text(ab, "S1 Caption", 72, 616, 628, 22, "Color inspection palette with hexadecimal and rgb chips", 14, "Medium", INK_2)
    b.text(ab, "S2 Caption", 740, 616, 628, 22, "Preferences modal wired to settings.json and sqlite pruning", 14, "Medium", INK_2)
    return ab


def build_console_asset_artboards(b: FigcraftBuilder, t: dict[str, str]) -> None:
    """Artboards 02-04 on right-hand System column (x=1560), Console-ruled with zero nested cards."""
    # Artboard 02: Menu Bar Template Icons (1120 x 460 at x=1560, y=0)
    ab2 = b.frame(1, "02 — Template Tray Icons", 1560, 0, 1120, 460, fills=[solid_fill(PAPER)], strokes=[solid_fill(RULE)], radius=10, bound_fill=t["paper"])
    b.text(ab2, "T Title", 40, 32, 600, 34, "Template tray icons", 26, "Medium", INK, letter_spacing_pct=-2.0)
    b.text(ab2, "T Sub", 40, 70, 720, 20, "Monochrome 32×32 @2x macOS template PNGs evaluated against dark and light bars", 14, "Regular", MUTED)

    panel2 = b.frame(ab2, "Tray Ruled Panel", 40, 116, 1040, 304, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    for i, (slug, lbl, variant) in enumerate([("tray-idle", "Idle state", "idle"), ("tray-captured", "Captured flash (1.5 s)", "captured"), ("tray-pinned", "Window pinned", "pinned")]):
        cx = i * 346
        if i > 0:
            b.rule_v(panel2, f"Tray Col {i}", cx, 0, 304, RULE)
        b.text(panel2, f"Tray H {i}", cx + 24, 20, 220, 20, lbl, 15, "Medium", INK)
        b.text(panel2, f"Tray Slug {i}", cx + 230, 21, 96, 18, slug, 12.5, "Regular", COOL, align_h="right", font_family=FONT_MONO)
        b.rect(panel2, f"Tray Insp {i}", cx + 124, 58, 96, 96, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
        draw_tray_silhouette(b, panel2, cx + 140, 74, 2.0, INK, variant)

        b.rect(panel2, f"Dark Bar {i}", cx + 24, 176, 298, 46, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
        b.text(panel2, f"Dark Lbl {i}", cx + 38, 190, 140, 18, "Dark menu bar", 12.5, "Regular", MUTED)
        draw_tray_silhouette(b, panel2, cx + 224, 189, 0.625, INK, variant)
        b.text(panel2, f"Dark Time {i}", cx + 256, 190, 52, 18, "00:32", 12.5, "Medium", INK, align_h="right", font_family=FONT_MONO)

        b.rect(panel2, f"Light Bar {i}", cx + 24, 236, 298, 46, fills=[solid_fill(LIGHT_BAR)], strokes=[solid_fill(RULE)], radius=6)
        b.text(panel2, f"Light Lbl {i}", cx + 38, 250, 140, 18, "Light menu bar", 12.5, "Regular", LIGHT_INK)
        draw_tray_silhouette(b, panel2, cx + 224, 249, 0.625, LIGHT_INK, variant)
        b.text(panel2, f"Light Time {i}", cx + 256, 250, 52, 18, "00:32", 12.5, "Medium", LIGHT_INK, align_h="right", font_family=FONT_MONO)

    # Artboard 03: Category Glyphs & Console Token Ledger (1120 x 540 at x=1560, y=520)
    ab3 = b.frame(1, "03 — Category Glyphs & Console Token Ledger", 1560, 520, 1120, 540, fills=[solid_fill(PAPER)], strokes=[solid_fill(RULE)], radius=10, bound_fill=t["paper"])
    b.text(ab3, "G Title", 40, 32, 660, 34, "Category glyphs and Console tokens", 26, "Medium", INK, letter_spacing_pct=-2.0)
    b.text(ab3, "G Sub", 40, 70, 740, 20, "OKLCH-stepped graphite grounds with amber operator and cool instrument signals", 14, "Regular", MUTED)

    tok_panel = b.frame(ab3, "Token Ledger Surface", 40, 114, 1040, 386, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    b.rule_v(tok_panel, "Tok Split", 520, 0, 386, RULE)
    cats = ["All", "Pinned", "Text", "Code", "Link", "Color", "Image"]
    for i, c_lbl in enumerate(cats):
        ry = i * 55
        if i > 0:
            b.rule_h(tok_panel, f"Cat Rule {i}", 0, ry, 520, RULE)
        col = ACCENT if c_lbl == "Pinned" else (COOL if c_lbl in ("Code", "Link") else INK_2)
        b.rect(tok_panel, f"Cat Swatch {i}", 24, ry + 13, 28, 28, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE_2)], radius=6)
        b.ellipse(tok_panel, f"Cat Mark {i}", 33, ry + 22, 10, 10, fills=[solid_fill(col)])
        b.text(tok_panel, f"Cat Name {i}", 68, ry + 18, 180, 18, c_lbl, 14, "Medium", INK)
        b.text(tok_panel, f"Cat Kind {i}", 340, ry + 18, 152, 18, f"kind: {c_lbl.lower()}", 13, "Regular", MUTED, align_h="right", font_family=FONT_MONO)

    tok_rows = [
        ("color/paper", PAPER, "oklch(17% 0.008 250)"),
        ("color/paper-2", PAPER_2, "oklch(21% 0.009 250)"),
        ("color/paper-3", PAPER_3, "oklch(13.5% 0.007 250)"),
        ("color/ink", INK, "oklch(95% 0.005 250)"),
        ("color/accent", ACCENT, "oklch(82% 0.15 80)"),
        ("color/cool", COOL, "oklch(77% 0.12 245)"),
        ("color/ok", OK, "oklch(76% 0.15 150)"),
        ("color/bad", BAD, "oklch(70% 0.17 25)"),
    ]
    for i, (tk_name, tk_hex, tk_oklch) in enumerate(tok_rows):
        ry = i * 48
        if i > 0:
            b.rule_h(tok_panel, f"Tok Rule {i}", 521, ry, 519, RULE)
        b.rect(tok_panel, f"Tok Chip {i}", 544, ry + 11, 26, 26, fills=[solid_fill(tk_hex)], strokes=[solid_fill(RULE_2)], radius=4)
        b.text(tok_panel, f"Tok Name {i}", 586, ry + 15, 160, 18, tk_name, 13, "Medium", INK, font_family=FONT_MONO)
        b.text(tok_panel, f"Tok Val {i}", 816, ry + 15, 200, 18, tk_oklch, 12.5, "Regular", COOL, align_h="right", font_family=FONT_MONO)

    # Artboard 04: Packaging & Banner Specs (1120 x 520 at x=1560, y=1120)
    ab4 = b.frame(1, "04 — Packaging & Banner Specs", 1560, 1120, 1120, 520, fills=[solid_fill(PAPER)], strokes=[solid_fill(RULE)], radius=10, bound_fill=t["paper"])
    b.text(ab4, "P Title", 40, 32, 660, 34, "Packaging and showcase specs", 26, "Medium", INK, letter_spacing_pct=-2.0)
    b.text(ab4, "P Sub", 40, 70, 740, 20, "Measured dimensions and file targets for the macOS dmg installer and repository banner", 14, "Regular", MUTED)

    pkg = b.frame(ab4, "Packaging Ruled Panel", 40, 114, 1040, 366, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(RULE)], radius=10)
    b.rule_v(pkg, "Pkg Split", 520, 0, 366, RULE)
    b.text(pkg, "Dmg Lbl", 28, 24, 240, 20, "Installer window geometry", 15, "Medium", INK)
    b.rect(pkg, "Dmg Frame", 28, 60, 464, 276, fills=[solid_fill(PAPER_3)], strokes=[solid_fill(RULE)], radius=6)
    b.rect(pkg, "Dmg App", 88, 140, 108, 108, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(ACCENT)], radius=10)
    b.rect(pkg, "Dmg Apps", 324, 140, 108, 108, fills=[solid_fill(PAPER_2)], strokes=[solid_fill(COOL)], radius=10)
    b.vector(pkg, "Dmg Vector", 222, 185, 76, 18, [(0, 9), (68, 9), (58, 0), (68, 9), (58, 18)], strokes=[solid_fill(INK_2)], stroke_w=2.0)
    b.text(pkg, "Dmg App Txt", 88, 260, 108, 16, "Clippy.app", 12, "Medium", INK_2, align_h="center", font_family=FONT_MONO)
    b.text(pkg, "Dmg Apps Txt", 324, 260, 108, 16, "Applications", 12, "Medium", INK_2, align_h="center", font_family=FONT_MONO)

    spec_items = [
        ("design/dmg-background.png", "660 × 400 px", "tauri.conf.json bundle.macOS.dmg"),
        ("design/dmg-background@2x.png", "1320 × 800 px", "Retina installer asset"),
        ("design/github-banner.png", "1280 × 640 px", "Repository readme showcase"),
        ("design-hallmark.figcraft", "5 artboards", "Hallmark Console redesign"),
    ]
    for i, (f_path, f_dim, f_note) in enumerate(spec_items):
        sy = i * 91
        if i > 0:
            b.rule_h(pkg, f"Pkg Row Rule {i}", 521, sy, 519, RULE)
        b.text(pkg, f"Pkg File {i}", 548, sy + 18, 280, 18, f_path, 13.5, "Medium", INK, font_family=FONT_MONO)
        b.text(pkg, f"Pkg Dim {i}", 896, sy + 18, 118, 18, f_dim, 13, "Medium", COOL, align_h="right", font_family=FONT_MONO)
        b.text(pkg, f"Pkg Note {i}", 548, sy + 46, 440, 18, f_note, 13, "Regular", MUTED)


def encode_rgba_png(width: int, height: int, pixels: bytearray) -> bytes:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(pixels[start : start + stride])
    compressed = zlib.compress(bytes(raw), level=9)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")


def render_thumbnail() -> bytes:
    w, h = 640, 360
    pixels = bytearray(w * h * 4)
    for i in range(0, len(pixels), 4):
        pixels[i], pixels[i + 1], pixels[i + 2], pixels[i + 3] = 9, 11, 14, 255

    def fill_rect(x0: int, y0: int, rw: int, rh: int, r: int, g: int, b: int) -> None:
        for y in range(max(0, y0), min(h, y0 + rh)):
            for x in range(max(0, x0), min(w, x0 + rw)):
                idx = (y * w + x) * 4
                pixels[idx], pixels[idx + 1], pixels[idx + 2], pixels[idx + 3] = r, g, b, 255

    # Left column: Console Landing Page & App Screens
    fill_rect(28, 22, 310, 244, 15, 18, 22)
    fill_rect(28, 22, 310, 16, 23, 27, 33)
    fill_rect(44, 54, 116, 24, 236, 239, 244)
    fill_rect(44, 88, 72, 16, 229, 179, 78)
    fill_rect(172, 48, 150, 98, 23, 27, 33)
    fill_rect(44, 160, 278, 86, 23, 27, 33)
    fill_rect(28, 276, 310, 64, 15, 18, 22)
    fill_rect(44, 288, 134, 42, 23, 27, 33)
    fill_rect(188, 288, 134, 42, 23, 27, 33)

    # Right column: Asset artboards
    for cy, acc in [(22, (229, 179, 78)), (128, (125, 181, 232)), (236, (92, 196, 137))]:
        fill_rect(358, cy, 254, 96, 23, 27, 33)
        fill_rect(374, cy + 16, 128, 10, 236, 239, 244)
        fill_rect(374, cy + 36, 164, 6, 156, 164, 176)
        fill_rect(564, cy + 20, 32, 32, *acc)

    return encode_rgba_png(w, h, pixels)


def main() -> None:
    b = FigcraftBuilder()
    tokens = {
        "paper": b.add_token(1, "color/paper", PAPER),
        "paper-2": b.add_token(2, "color/paper-2", PAPER_2),
        "paper-3": b.add_token(3, "color/paper-3", PAPER_3),
        "ink": b.add_token(4, "color/ink", INK),
        "ink-2": b.add_token(5, "color/ink-2", INK_2),
        "muted": b.add_token(6, "color/muted", MUTED),
        "rule": b.add_token(7, "color/rule", RULE),
        "rule-2": b.add_token(8, "color/rule-2", RULE_2),
        "accent": b.add_token(9, "color/accent", ACCENT),
        "accent-ink": b.add_token(10, "color/accent-ink", ACCENT_INK),
        "accent-soft": b.add_token(11, "color/accent-soft", ACCENT_SOFT),
        "cool": b.add_token(12, "color/cool", COOL),
        "cool-soft": b.add_token(13, "color/cool-soft", COOL_SOFT),
        "ok": b.add_token(14, "color/ok", OK),
        "bad": b.add_token(15, "color/bad", BAD),
    }

    build_console_landing_artboard(b, tokens)
    build_console_screens_artboard(b, tokens)
    build_console_asset_artboards(b, tokens)

    doc = b.build_document()
    thumb = render_thumbnail()

    with zipfile.ZipFile(OUT_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("document.json", json.dumps(doc, indent=2))
        zf.writestr("thumbnail.png", thumb)

    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
