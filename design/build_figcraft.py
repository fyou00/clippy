#!/usr/bin/env python3
"""Generate Clippy's Figcraft v1 design archive (design.figcraft) and 32x32@2x macOS template tray PNGs."""

from __future__ import annotations

import json
import math
import os
import struct
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIGCRAFT_PATH = ROOT / "design.figcraft"
ICONS_DIR = ROOT / "src-tauri" / "icons"


def rgba(hex_str: str, alpha: float = 1.0) -> dict:
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return {"r": r, "g": g, "b": b, "a": alpha}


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


def linear_gradient(stops: list[tuple[float, str, float]], start=(0.0, 0.0), end=(1.0, 1.0)) -> dict:
    return {
        "type": "gradient",
        "kind": "linear",
        "stops": [
            {"position": pos, "color": rgba(col, a)}
            for pos, col, a in stops
        ],
        "from": list(start),
        "to": list(end),
        "width": [0.0, 1.0],
        "opacity": 1.0,
        "visible": True,
        "blend": "normal",
    }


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


def drop_shadow(hex_str: str = "#000000", alpha: float = 0.45, offset=(0.0, 12.0), radius: float = 28.0) -> dict:
    return {
        "type": "dropShadow",
        "color": rgba(hex_str, alpha),
        "offset": [float(offset[0]), float(offset[1])],
        "radius": float(radius),
        "spread": 0.0,
        "blend": "normal",
        "show_behind": False,
        "visible": True,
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
            "name": "Clippy Assets",
            "type": "page",
            "background": rgba("#09090D"),
            "flows": [],
            "prototype": {
                "device": "None",
                "background": rgba("#09090D"),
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

    def add_color_token(self, idx: int, name: str, hex_str: str, alpha: float = 1.0) -> str:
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
                        "value": rgba(hex_str, alpha),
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
        effects: list | None = None,
        clip: bool = True,
        angle_deg: float = 0.0,
        bound_fill: str | None = None,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "frame",
            "parent": parent_id,
            "children": [],
            "transform": transform_xy(x, y, angle_deg),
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
            node["corners"] = {"radii": [float(radius)] * 4, "smoothing": 0.6}
        if effects:
            node["effects"] = effects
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
        angle_deg: float = 0.0,
        bound_fill: str | None = None,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "rectangle",
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y, angle_deg),
            "width": float(w),
            "height": float(h),
        }
        if fills:
            node["fills"] = fills
        if strokes:
            node["strokes"] = strokes
            node["stroke"] = stroke_style(stroke_w, align="inside")
        if radius > 0:
            node["corners"] = {"radii": [float(radius)] * 4, "smoothing": 0.6}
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
        count: int = 4,
        inner_ratio: float = 0.28,
        bound_fill: str | None = None,
    ) -> int:
        nid = self.alloc_id()
        node: dict = {
            "id": nid,
            "name": name,
            "type": "star",
            "count": count,
            "inner_ratio": inner_ratio,
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y),
            "width": float(size),
            "height": float(size),
            "fills": fills,
        }
        if bound_fill:
            node["bound"] = {"fill": bound_fill}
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
        stroke_w: float = 2.0,
        angle_deg: float = 0.0,
    ) -> int:
        nid = self.alloc_id()
        vertices = [{"x": float(px), "y": float(py), "radius": 0.0} for px, py in points]
        segments = []
        for i in range(len(points) - 1):
            segments.append({"a": i, "b": i + 1, "ta": [0.0, 0.0], "tb": [0.0, 0.0]})
        if closed and len(points) >= 3:
            segments.append({"a": len(points) - 1, "b": 0, "ta": [0.0, 0.0], "tb": [0.0, 0.0]})
        regions = [{"loops": [list(range(len(points)))], "winding": "nonZero"}] if closed else []

        node: dict = {
            "id": nid,
            "name": name,
            "type": "vector",
            "network": {
                "vertices": vertices,
                "segments": segments,
                "regions": regions,
            },
            "parent": parent_id,
            "blend": "normal",
            "transform": transform_xy(x, y, angle_deg),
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
        size: float = 14.0,
        weight: str = "Regular",
        color: str = "#F5F5F7",
        opacity: float = 1.0,
        align_h: str = "left",
        font_family: str = "Inter",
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
                "letter_spacing": {"unit": "percent", "value": 0.0},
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
            "fills": [solid_fill(color, opacity)],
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

    def build_document(self) -> dict:
        return {
            "format": "figcraft",
            "version": 1,
            "imageIndex": [],
            "name": "Clippy Design Assets",
            "pages": [1],
            "nodes": self.nodes,
            "next_id": self.next_id,
            "styles": [],
            "variables": {
                "collections": [
                    {
                        "id": "VariableCollectionId:1",
                        "name": "Clippy Design Tokens",
                        "modes": [
                            {"id": "VariableCollectionId:1/mode1", "name": "Obsidian Glass"}
                        ],
                    }
                ],
                "variables": self.tokens,
            },
            "current_page": 1,
            "document_colors": [],
            "comments": [],
        }


def draw_clipboard_glyph(
    b: FigcraftBuilder,
    parent_id: int,
    x: float,
    y: float,
    scale: float,
    color: str,
    variant: str,
) -> None:
    s = scale
    b.rect(
        parent_id,
        "Clipboard Body",
        x + 4 * s,
        y + 5 * s,
        24 * s,
        23 * s,
        strokes=[solid_fill(color, 1.0)],
        stroke_w=max(1.5, 2.2 * s),
        radius=5 * s,
    )
    b.rect(
        parent_id,
        "Clipboard Clasp",
        x + 11 * s,
        y + 2.5 * s,
        10 * s,
        4.5 * s,
        fills=[solid_fill(color, 1.0)],
        radius=2.2 * s,
    )
    b.rect(
        parent_id,
        "Line 1",
        x + 9.5 * s,
        y + 13 * s,
        13 * s,
        2.3 * s,
        fills=[solid_fill(color, 0.9)],
        radius=1.15 * s,
    )
    b.rect(
        parent_id,
        "Line 2",
        x + 9.5 * s,
        y + 18.5 * s,
        9 * s,
        2.3 * s,
        fills=[solid_fill(color, 0.72)],
        radius=1.15 * s,
    )
    if variant == "captured":
        b.star(
            parent_id,
            "Captured Sparkle",
            x + 21 * s,
            y + 1 * s,
            10 * s,
            fills=[solid_fill(color, 1.0)],
        )
    elif variant == "pinned":
        b.ellipse(
            parent_id,
            "Pin Badge",
            x + 20 * s,
            y + 19 * s,
            10 * s,
            10 * s,
            fills=[solid_fill(color, 1.0)],
        )


def build_landing_page_artboard(b: FigcraftBuilder, tok_obsidian: str, tok_ink: str, tok_muted: str) -> int:
    """Build Artboard 00 — Clippy Product Landing Page (1440 x 4040 at x=0, y=0)."""
    ab0 = b.frame(
        1,
        "00 — Clippy Product Landing Page",
        0,
        0,
        1440,
        4040,
        fills=[solid_fill("#08090E")],
        strokes=[solid_fill("#FFFFFF", 0.08)],
        radius=24,
        bound_fill=tok_obsidian,
    )

    # Ambient background orbs & subtle grid
    b.ellipse(ab0, "Hero Glow Indigo", 260, -120, 920, 620, fills=[solid_fill("#6366F1", 0.14)])
    b.ellipse(ab0, "Hero Glow Sky", 780, 140, 520, 460, fills=[solid_fill("#38BDF8", 0.09)])
    b.ellipse(ab0, "Hero Glow Emerald", 120, 320, 460, 420, fills=[solid_fill("#10B981", 0.07)])
    for gx in range(120, 1340, 120):
        b.rect(ab0, f"Grid V {gx}", gx, 0, 1, 980, fills=[solid_fill("#FFFFFF", 0.025)])
    for gy in range(120, 960, 120):
        b.rect(ab0, f"Grid H {gy}", 0, gy, 1440, 1, fills=[solid_fill("#FFFFFF", 0.025)])

    # 1. Floating Glass Navbar (y=24..88)
    nav = b.frame(
        ab0,
        "Navbar — Floating Glass",
        120,
        24,
        1200,
        64,
        fills=[solid_fill("#12131C", 0.86)],
        strokes=[solid_fill("#FFFFFF", 0.12)],
        radius=999,
        effects=[drop_shadow("#000000", 0.35, (0, 12), 28)],
    )
    b.rect(nav, "Logo Emblem", 16, 14, 36, 36, fills=[linear_gradient([(0.0, "#6366F1", 1.0), (1.0, "#8B5CF6", 1.0)])], strokes=[solid_fill("#FFFFFF", 0.25)], radius=10)
    draw_clipboard_glyph(b, nav, 22, 20, 0.75, "#FFFFFF", "captured")
    b.text(nav, "Wordmark", 64, 21, 110, 22, "Clippy", 17, "Bold", "#FFFFFF")

    for i, item_lbl in enumerate(["Features", "Motion", "Privacy", "Themes", "Shortcuts"]):
        b.text(nav, f"Nav — {item_lbl}", 340 + i * 96, 23, 84, 18, item_lbl, 13, "Medium", "#9CA3AF", align_h="center")

    b.text(nav, "Nav — GitHub", 928, 23, 72, 18, "GitHub", 13, "Medium", "#E5E7EB", align_h="center")
    b.rect(nav, "Nav CTA", 1018, 12, 166, 40, fills=[linear_gradient([(0.0, "#6366F1", 1.0), (1.0, "#4F46E5", 1.0)])], strokes=[solid_fill("#A5B4FC", 0.4)], radius=999)
    b.text(nav, "Nav CTA Label", 1018, 22, 166, 20, "Download .dmg", 13, "SemiBold", "#FFFFFF", align_h="center")

    # 2. Hero Section (y=110..950)
    b.rect(ab0, "Hero Pill", 570, 124, 300, 30, fills=[solid_fill("#6366F1", 0.14)], strokes=[solid_fill("#818CF8", 0.35)], radius=999)
    b.text(ab0, "Hero Pill Text", 570, 131, 300, 16, "Rust + Tauri v2  ·  Native macOS", 11.5, "SemiBold", "#A5B4FC", align_h="center")

    b.text(ab0, "Hero Headline", 220, 174, 1000, 118, "Clipboard history\nthat feels alive.", 56, "Bold", "#FFFFFF", align_h="center", bound_fill=tok_ink)
    b.text(
        ab0,
        "Hero Subtitle",
        350,
        304,
        740,
        46,
        "A tactile macOS command palette powered by Rust, local SQLite, native glass vibrancy, and 120fps spring physics.",
        17,
        "Regular",
        "#9CA3AF",
        align_h="center",
        bound_fill=tok_muted,
    )

    # Hero CTAs
    b.rect(ab0, "Hero CTA Primary", 502, 366, 228, 44, fills=[linear_gradient([(0.0, "#6366F1", 1.0), (1.0, "#4F46E5", 1.0)])], strokes=[solid_fill("#A5B4FC", 0.45)], radius=12)
    b.text(ab0, "Hero CTA Primary Txt", 502, 378, 228, 20, "Download for macOS (.dmg)", 13.5, "SemiBold", "#FFFFFF", align_h="center")
    b.rect(ab0, "Hero CTA Secondary", 746, 366, 192, 44, fills=[solid_fill("#FFFFFF", 0.05)], strokes=[solid_fill("#FFFFFF", 0.14)], radius=12)
    b.text(ab0, "Hero CTA Secondary Txt", 746, 378, 192, 20, "View on GitHub", 13.5, "Medium", "#E5E7EB", align_h="center")
    b.text(ab0, "Hero Meta", 420, 420, 600, 18, "Apple Silicon & Intel  ·  Local SQLite  ·  Offline-first", 11.5, "Regular", "#6B7280", align_h="center")

    # Hero Product Stage (820 x 470 at x=310, y=454)
    stage = b.frame(
        ab0,
        "Hero Product Stage — Clippy Window",
        310,
        454,
        820,
        470,
        fills=[solid_fill("#0E0F16", 0.94)],
        strokes=[solid_fill("#FFFFFF", 0.16)],
        radius=18,
        effects=[drop_shadow("#000000", 0.65, (0, 26), 58)],
    )
    # Search header
    b.rect(stage, "Header Divider", 0, 52, 820, 1, fills=[solid_fill("#FFFFFF", 0.08)])
    b.rect(stage, "Search Badge", 18, 13, 26, 26, fills=[solid_fill("#6366F1", 0.2)], strokes=[solid_fill("#818CF8", 0.35)], radius=8)
    b.ellipse(stage, "Live Watcher Dot", 38, 11, 8, 8, fills=[solid_fill("#34D399")])
    b.text(stage, "Search Input", 56, 17, 420, 20, "Search clipboard history, #hex, links, snippets...", 13.5, "Regular", "#6B7280")
    b.rect(stage, "Pin Window Pill", 632, 13, 66, 26, fills=[solid_fill("#F59E0B", 0.18)], strokes=[solid_fill("#F59E0B", 0.4)], radius=8)
    b.text(stage, "Pin Txt", 632, 18, 66, 16, "Pinned", 11, "SemiBold", "#FCD34D", align_h="center")
    b.rect(stage, "Gear Pill", 706, 13, 28, 26, fills=[solid_fill("#FFFFFF", 0.06)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=8)
    b.rect(stage, "Shortcut Badge", 742, 13, 60, 26, fills=[solid_fill("#FFFFFF", 0.06)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=8)
    b.text(stage, "Shortcut Txt", 742, 18, 60, 16, "⇧⌘V", 11, "SemiBold", "#9CA3AF", align_h="center")

    # Filter Tabs Row
    b.rect(stage, "Tabs Divider", 0, 96, 820, 1, fills=[solid_fill("#FFFFFF", 0.07)])
    for t_i, (t_lbl, t_cnt, t_acc) in enumerate([
        ("All", "12", "#818CF8"),
        ("Pinned", "2", "#FBBF24"),
        ("Text", "3", "#CBD5E1"),
        ("Code", "2", "#C084FC"),
        ("Link", "2", "#38BDF8"),
        ("Color", "2", "#FB7185"),
        ("Image", "1", "#34D399"),
    ]):
        tx = 16 + t_i * 94
        act = t_i == 0
        b.rect(stage, f"Tab — {t_lbl}", tx, 61, 86, 26, fills=[solid_fill("#FFFFFF", 0.12 if act else 0.02)], strokes=[solid_fill("#FFFFFF", 0.16 if act else 0.04)], radius=8)
        b.ellipse(stage, "Tab Dot", tx + 10, 69, 10, 10, fills=[solid_fill(t_acc, 0.95 if act else 0.5)])
        b.text(stage, "Tab Text", tx + 24, 66, 42, 16, t_lbl, 11, "SemiBold" if act else "Regular", "#FFFFFF" if act else "#9CA3AF")
        b.text(stage, "Tab Count", tx + 62, 67, 18, 14, t_cnt, 9.5, "Medium", "#CBD5E1" if act else "#6B7280", align_h="center")

    # Split Pane Divider
    b.rect(stage, "Split Divider", 332, 97, 1, 332, fills=[solid_fill("#FFFFFF", 0.08)])
    b.rect(stage, "Footer Divider", 0, 429, 820, 1, fills=[solid_fill("#FFFFFF", 0.08)])

    # Left Clip List (5 detailed items)
    hero_clips = [
        ("#6366F1", "Color  •  Just now", "#6366F1", True, True),
        ("https://v2.tauri.app/start/", "Link  •  2m ago", "#38BDF8", False, False),
        ("fn spring_pop(scale: f32) -> f32", "Code  •  8m ago", "#A855F7", False, False),
        ("PNG Screenshot (1280×720)", "Image  •  14m ago", "#10B981", False, False),
        ("Welcome to Clippy! Press ⇧⌘V anytime", "Text  •  Pinned", "#94A3B8", False, True),
    ]
    for r_i, (r_title, r_meta, r_col, is_sel, is_pin) in enumerate(hero_clips):
        ry = 108 + r_i * 60
        if is_sel:
            b.rect(stage, "Selected Row Highlight", 12, ry, 308, 52, fills=[solid_fill("#FFFFFF", 0.11)], strokes=[solid_fill("#FFFFFF", 0.16)], radius=12)
        b.rect(stage, f"Row Badge {r_i}", 22, ry + 10, 32, 32, fills=[solid_fill(r_col, 1.0 if r_i == 0 else 0.2)], strokes=[solid_fill(r_col, 0.45)], radius=9)
        b.text(stage, f"Row Title {r_i}", 64, ry + 10, 212, 16, r_title, 12.5, "SemiBold" if is_sel else "Medium", "#FFFFFF" if is_sel else "#D1D5DB")
        b.text(stage, f"Row Meta {r_i}", 64, ry + 28, 180, 14, r_meta, 10.5, "Regular", "#6B7280")
        if is_pin:
            b.rect(stage, f"Pin Tag {r_i}", 278, ry + 16, 18, 18, fills=[solid_fill("#F59E0B", 0.18)], radius=5)
        if is_sel:
            b.rect(stage, "Enter Hint", 298, ry + 16, 16, 18, fills=[solid_fill("#FFFFFF", 0.1)], radius=5)
            b.text(stage, "Enter Gly", 298, ry + 17, 16, 16, "↵", 10, "Bold", "#D1D5DB", align_h="center")

    # Right Color Preview Pane
    b.rect(stage, "Color Canvas", 354, 114, 444, 166, fills=[solid_fill("#6366F1")], strokes=[solid_fill("#FFFFFF", 0.2)], radius=16)
    b.rect(stage, "Color Canvas Chip", 370, 232, 96, 32, fills=[solid_fill("#000000", 0.45)], strokes=[solid_fill("#FFFFFF", 0.18)], radius=10)
    b.text(stage, "Color Canvas Hex", 370, 240, 96, 16, "#6366F1", 12.5, "Bold", "#FFFFFF", align_h="center")

    b.rect(stage, "HEX Card", 354, 294, 216, 56, fills=[solid_fill("#FFFFFF", 0.05)], strokes=[solid_fill("#FFFFFF", 0.09)], radius=12)
    b.text(stage, "HEX Lbl", 368, 304, 80, 14, "HEX", 10, "SemiBold", "#6B7280")
    b.text(stage, "HEX Val", 368, 320, 140, 18, "#6366F1", 13, "SemiBold", "#F5F5F7")

    b.rect(stage, "RGB Card", 582, 294, 216, 56, fills=[solid_fill("#FFFFFF", 0.05)], strokes=[solid_fill("#FFFFFF", 0.09)], radius=12)
    b.text(stage, "RGB Lbl", 596, 304, 80, 14, "RGB", 10, "SemiBold", "#6B7280")
    b.text(stage, "RGB Val", 596, 320, 170, 18, "rgb(99, 102, 241)", 12.5, "SemiBold", "#F5F5F7")

    # Preview Action Bar & Floating Toast
    b.text(stage, "Preview Meta", 354, 392, 210, 16, "Color  •  Just now  •  7 chars", 11, "Regular", "#6B7280")
    b.rect(stage, "Btn Pin", 602, 384, 62, 30, fills=[solid_fill("#F59E0B", 0.2)], strokes=[solid_fill("#F59E0B", 0.35)], radius=8)
    b.text(stage, "Btn Pin Txt", 602, 391, 62, 16, "Unpin", 11.5, "Medium", "#FCD34D", align_h="center")
    b.rect(stage, "Btn Del", 672, 384, 32, 30, fills=[solid_fill("#FFFFFF", 0.05)], strokes=[solid_fill("#FFFFFF", 0.09)], radius=8)
    b.rect(stage, "Btn Copy", 712, 384, 86, 30, fills=[solid_fill("#6366F1")], strokes=[solid_fill("#818CF8", 0.45)], radius=8)
    b.text(stage, "Btn Copy Txt", 712, 391, 86, 16, "Copy ↵", 11.5, "SemiBold", "#FFFFFF", align_h="center")

    b.rect(stage, "Copied Toast", 648, 344, 152, 30, fills=[solid_fill("#10B981", 0.92)], radius=999)
    b.text(stage, "Copied Toast Txt", 648, 351, 152, 16, "✓ Copied to clipboard", 11, "Bold", "#052E16", align_h="center")

    b.text(stage, "Stage Footer", 18, 442, 620, 16, "↑↓ Navigate   •   ↵ Copy   •   Tab Filter   •   ⌘P Pin   •   ⌘, Settings   •   Esc Hide", 11, "Regular", "#6B7280")
    b.text(stage, "Stage Count", 726, 442, 76, 16, "12 items", 11, "Medium", "#6B7280", align_h="right")

    # 3. Bento Feature Grid (y=1000..1760)
    b.text(ab0, "Bento H2", 120, 1004, 1200, 42, "Crafted for speed and tactile feel.", 34, "Bold", "#FFFFFF", align_h="center")
    b.text(ab0, "Bento Sub", 320, 1052, 800, 24, "Every interaction pairs native Rust performance with fluid Motion physics.", 15, "Regular", "#9CA3AF", align_h="center")

    # Bento Card 1: Tactile Spring Physics (720 x 296 at x=120, y=1108)
    b1 = b.frame(ab0, "Bento 1 — Tactile Spring Physics", 120, 1108, 720, 296, fills=[solid_fill("#11121B", 0.96)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=22)
    b.ellipse(b1, "B1 Glow", 420, -40, 280, 280, fills=[solid_fill("#6366F1", 0.16)])
    b.text(b1, "B1 Eyebrow", 32, 28, 220, 16, "MOTION PHYSICS", 11, "Bold", "#818CF8")
    b.text(b1, "B1 Title", 32, 50, 400, 30, "Tactile Spring Animations", 22, "Bold", "#FFFFFF")
    b.text(b1, "B1 Desc", 32, 86, 380, 44, "Sliding layoutId selection highlights, bouncy window entrance, and responsive press physics at 60–120fps.", 13.5, "Regular", "#9CA3AF")
    for p_i, (p_lbl, p_col) in enumerate([("stiffness: 460", "#818CF8"), ("damping: 34", "#34D399"), ("layoutId glide", "#38BDF8")]):
        b.rect(b1, f"Spring Pill {p_i}", 32 + p_i * 124, 152, 114, 28, fills=[solid_fill(p_col, 0.14)], strokes=[solid_fill(p_col, 0.35)], radius=8)
        b.text(b1, f"Spring Txt {p_i}", 32 + p_i * 124, 158, 114, 16, p_lbl, 11, "SemiBold", p_col, align_h="center")
    # Mini sliding highlight visual on right
    b.rect(b1, "Slide Box", 442, 42, 246, 212, fills=[solid_fill("#0A0B10")], strokes=[solid_fill("#FFFFFF", 0.1)], radius=14)
    b.rect(b1, "Slide Row 1", 458, 62, 214, 46, fills=[solid_fill("#FFFFFF", 0.04)], radius=10)
    b.rect(b1, "Slide Row 2 Active", 458, 120, 214, 52, fills=[solid_fill("#6366F1", 0.24)], strokes=[solid_fill("#818CF8", 0.55)], radius=10)
    b.rect(b1, "Slide Row 3", 458, 184, 214, 46, fills=[solid_fill("#FFFFFF", 0.04)], radius=10)

    # Bento Card 2: Smart Auto-Detection (456 x 296 at x=864, y=1108)
    b2 = b.frame(ab0, "Bento 2 — Smart Auto-Detection", 864, 1108, 456, 296, fills=[solid_fill("#11121B", 0.96)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=22)
    b.text(b2, "B2 Eyebrow", 28, 28, 220, 16, "CLASSIFIER", 11, "Bold", "#38BDF8")
    b.text(b2, "B2 Title", 28, 50, 360, 30, "Smart Auto-Detection", 22, "Bold", "#FFFFFF")
    b.text(b2, "B2 Desc", 28, 86, 390, 40, "Automatically classifies colors, code, links, images & plain text.", 13, "Regular", "#9CA3AF")
    for c_i, (c_lbl, c_col) in enumerate([("Color", "#FB7185"), ("Code", "#C084FC"), ("Link", "#38BDF8"), ("Image", "#34D399"), ("Text", "#CBD5E1")]):
        bx0 = 28 + (c_i % 3) * 134
        by0 = 152 + (c_i // 3) * 56
        b.rect(b2, f"Cat Chip {c_lbl}", bx0, by0, 122, 42, fills=[solid_fill(c_col, 0.14)], strokes=[solid_fill(c_col, 0.32)], radius=11)
        b.ellipse(b2, f"Cat Dot {c_lbl}", bx0 + 12, by0 + 14, 14, 14, fills=[solid_fill(c_col)])
        b.text(b2, f"Cat Txt {c_lbl}", bx0 + 34, by0 + 13, 76, 16, c_lbl, 12, "SemiBold", "#F5F5F7")

    # Bento Card 3: Privacy Guard Built-In (456 x 296 at x=120, y=1428)
    b3 = b.frame(ab0, "Bento 3 — Privacy Guard", 120, 1428, 456, 296, fills=[solid_fill("#11121B", 0.96)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=22)
    b.text(b3, "B3 Eyebrow", 28, 28, 220, 16, "SECURITY FIRST", 11, "Bold", "#34D399")
    b.text(b3, "B3 Title", 28, 50, 360, 30, "Privacy Guard Built-In", 22, "Bold", "#FFFFFF")
    b.text(b3, "B3 Desc", 28, 86, 390, 40, "Sensitive tokens & keys are automatically skipped before touching SQLite.", 13, "Regular", "#9CA3AF")
    for s_i, sec_lbl in enumerate(["ghp_••••••••••••  (GitHub Token)", "sk_live_••••••••  (API Key)", "eyJ••••••••.••••  (JWT Bearer)"]):
        sy = 146 + s_i * 42
        b.rect(b3, f"Sec Row {s_i}", 28, sy, 400, 34, fills=[solid_fill("#0A0B10")], strokes=[solid_fill("#10B981", 0.25)], radius=9)
        b.text(b3, f"Sec Txt {s_i}", 42, sy + 9, 270, 16, sec_lbl, 11.5, "Medium", "#D1D5DB")
        b.rect(b3, f"Sec Badge {s_i}", 342, sy + 6, 74, 22, fills=[solid_fill("#10B981", 0.18)], radius=999)
        b.text(b3, f"Sec Skip {s_i}", 342, sy + 9, 74, 16, "Skipped", 10, "Bold", "#34D399", align_h="center")

    # Bento Card 4: Rust + SQLite Core (720 x 296 at x=600, y=1428)
    b4 = b.frame(ab0, "Bento 4 — Rust + SQLite Core", 600, 1428, 720, 296, fills=[solid_fill("#11121B", 0.96)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=22)
    b.text(b4, "B4 Eyebrow", 32, 28, 220, 16, "ARCHITECTURE", 11, "Bold", "#F59E0B")
    b.text(b4, "B4 Title", 32, 50, 480, 30, "Rust + SQLite Local Engine", 22, "Bold", "#FFFFFF")
    b.text(b4, "B4 Desc", 32, 86, 620, 24, "Zero Electron bloat. Sub-millisecond SQLite search, SHA-256 deduplication & native macOS tray.", 13.5, "Regular", "#9CA3AF")
    for m_i, (m_val, m_lbl, m_col) in enumerate([
        ("400 ms", "Background Clipboard Watcher", "#6366F1"),
        ("SHA-256", "Deduplication + Pin Protection", "#38BDF8"),
        ("32×32 @2x", "macOS Template Menu Bar Tray", "#10B981"),
    ]):
        mx = 32 + m_i * 224
        b.rect(b4, f"Arch Card {m_i}", mx, 142, 208, 122, fills=[solid_fill("#0A0B10")], strokes=[solid_fill(m_col, 0.25)], radius=14)
        b.text(b4, f"Arch Val {m_i}", mx + 18, 166, 172, 28, m_val, 22, "Bold", m_col)
        b.text(b4, f"Arch Lbl {m_i}", mx + 18, 204, 172, 36, m_lbl, 12, "Regular", "#9CA3AF")

    # 4. Three Live Themes Showcase (y=1810..2470)
    b.text(ab0, "Themes H2", 120, 1814, 1200, 42, "Three crafted surfaces.", 34, "Bold", "#FFFFFF", align_h="center")
    b.text(ab0, "Themes Sub", 320, 1862, 800, 24, "Switch live anytime via ⌘, — persisted locally in settings.json.", 15, "Regular", "#9CA3AF", align_h="center")

    lp_themes = [
        ("Obsidian Glass", "Dark translucent blur", "#101016", "#FFFFFF", "#F5F5F7", "#9CA3AF", "#6366F1"),
        ("Frost Light", "Luminous frosted glass", "#F4F7FB", "#0F172A", "#0F172A", "#64748B", "#4F46E5"),
        ("Midnight OLED", "Deep pure black contrast", "#030306", "#FFFFFF", "#FAFAFA", "#71717A", "#818CF8"),
    ]
    for idx, (t_name, t_desc, bg_hex, fg_hex, ink_hex, muted_hex, acc_hex) in enumerate(lp_themes):
        tx = 120 + idx * 408
        tcard = b.frame(
            ab0,
            f"Landing Theme — {t_name}",
            tx,
            1920,
            384,
            490,
            fills=[solid_fill(bg_hex, 0.97)],
            strokes=[solid_fill(fg_hex, 0.14)],
            radius=22,
            effects=[drop_shadow("#000000", 0.45, (0, 18), 36)],
        )
        b.text(tcard, "Theme Title", 24, 24, 240, 24, t_name, 17, "Bold", ink_hex)
        b.text(tcard, "Theme Desc", 24, 48, 260, 18, t_desc, 12, "Regular", muted_hex)
        b.rect(tcard, "Divider 1", 0, 82, 384, 1, fills=[solid_fill(fg_hex, 0.08)])
        # Mini search + tabs inside card
        b.rect(tcard, "Mini Search", 20, 100, 344, 40, fills=[solid_fill(fg_hex, 0.05)], strokes=[solid_fill(fg_hex, 0.1)], radius=10)
        b.text(tcard, "Mini Search Txt", 36, 112, 220, 16, "Search clipboard history…", 11.5, "Regular", muted_hex)
        for p_i, p_lbl in enumerate(["All", "Pinned", "Code", "Color"]):
            b.rect(tcard, f"T Pill {p_i}", 20 + p_i * 88, 154, 80, 26, fills=[solid_fill(fg_hex, 0.12 if p_i == 0 else 0.04)], radius=8)
            b.text(tcard, f"T Pill Txt {p_i}", 20 + p_i * 88, 159, 80, 16, p_lbl, 10.5, "SemiBold" if p_i == 0 else "Regular", ink_hex if p_i == 0 else muted_hex, align_h="center")
        # Rows
        b.rect(tcard, "T Row 1", 20, 198, 344, 58, fills=[solid_fill(fg_hex, 0.1)], strokes=[solid_fill(fg_hex, 0.16)], radius=12)
        b.rect(tcard, "T Swatch", 32, 211, 32, 32, fills=[solid_fill(acc_hex)], radius=9)
        b.text(tcard, "T Row 1 Txt", 76, 210, 240, 16, "#6366F1 — Accent Indigo", 12, "SemiBold", ink_hex)
        b.text(tcard, "T Row 1 Sub", 76, 229, 200, 14, "Color  •  Just now", 10.5, "Regular", muted_hex)

        b.rect(tcard, "T Row 2", 20, 268, 344, 54, fills=[solid_fill(fg_hex, 0.03)], radius=12)
        b.rect(tcard, "T Badge 2", 32, 279, 32, 32, fills=[solid_fill("#10B981", 0.2)], radius=9)
        b.text(tcard, "T Row 2 Txt", 76, 279, 240, 16, "https://v2.tauri.app", 12, "Medium", ink_hex)
        b.text(tcard, "T Row 2 Sub", 76, 297, 200, 14, "Link  •  4m ago", 10.5, "Regular", muted_hex)

        b.rect(tcard, "T Preview", 20, 340, 344, 122, fills=[solid_fill(acc_hex, 0.14)], strokes=[solid_fill(acc_hex, 0.35)], radius=14)
        b.text(tcard, "T Preview H", 38, 362, 240, 18, "Live Preview Card", 13, "SemiBold", ink_hex)
        b.text(tcard, "T Preview Sub", 38, 386, 300, 40, "Semantic CSS variables adapt surfaces, hairlines, code blocks & checkerboards cleanly.", 11.5, "Regular", muted_hex)

    # 5. Keyboard-First Workflow & Shortcut Matrix (y=2520..3210)
    b.text(ab0, "KB Eyebrow", 120, 2530, 260, 18, "KEYBOARD WORKFLOW", 11.5, "Bold", "#818CF8")
    b.text(ab0, "KB H2", 120, 2556, 480, 96, "Never leave\nyour keyboard.", 40, "Bold", "#FFFFFF")
    b.text(ab0, "KB Sub", 120, 2658, 460, 48, "Summon, filter, preview, pin, and paste in under a second without touching the mouse.", 14.5, "Regular", "#9CA3AF")

    for w_i, (w_num, w_title, w_desc, w_col) in enumerate([
        ("01", "Copy anything anywhere", "Text, code, links, colors, or PNG screenshots.", "#6366F1"),
        ("02", "Summon with ⇧⌘V", "Pops open with spring physics & instant search focus.", "#38BDF8"),
        ("03", "Press ↵ to paste & hide", "Copies to clipboard and dismisses automatically.", "#10B981"),
    ]):
        wy = 2734 + w_i * 124
        wcard = b.frame(ab0, f"Workflow Step {w_num}", 120, wy, 480, 104, fills=[solid_fill("#11121B", 0.95)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=16)
        b.rect(wcard, "Num Pill", 20, 26, 44, 44, fills=[solid_fill(w_col, 0.18)], strokes=[solid_fill(w_col, 0.4)], radius=12)
        b.text(wcard, "Num Txt", 20, 38, 44, 20, w_num, 14, "Bold", w_col, align_h="center")
        b.text(wcard, "Step Title", 80, 28, 360, 20, w_title, 15, "SemiBold", "#FFFFFF")
        b.text(wcard, "Step Desc", 80, 52, 370, 32, w_desc, 12.5, "Regular", "#9CA3AF")

    # Right Shortcut Matrix Card (660 x 560 at x=660, y=2530)
    kb_card = b.frame(ab0, "Shortcut Matrix Card", 660, 2530, 660, 556, fills=[solid_fill("#11121B", 0.96)], strokes=[solid_fill("#FFFFFF", 0.12)], radius=22)
    b.text(kb_card, "KB Matrix Title", 32, 28, 320, 24, "Complete Keyboard Map", 17, "Bold", "#FFFFFF")
    b.text(kb_card, "KB Matrix Sub", 32, 54, 380, 18, "Every command reachable from the home row", 12, "Regular", "#9CA3AF")

    shortcuts = [
        ("⇧⌘V", "Global toggle (open / hide anywhere)"),
        ("↑ / ↓", "Glide selection through history list"),
        ("↵", "Copy selected clip & auto-hide"),
        ("Tab", "Cycle category tabs with sliding pill"),
        ("⌘P", "Pin or unpin selected clip"),
        ("⌘⌫", "Delete selected clip"),
        ("⌘K", "Focus & select search input"),
        ("⌘,", "Open Preferences & Theme Switcher"),
        ("Esc", "Close modal / clear query / hide window"),
    ]
    for k_i, (k_key, k_desc) in enumerate(shortcuts):
        ky = 92 + k_i * 49
        b.rect(kb_card, f"Key Row {k_i}", 28, ky, 604, 40, fills=[solid_fill("#FFFFFF", 0.035)], strokes=[solid_fill("#FFFFFF", 0.07)], radius=10)
        b.rect(kb_card, f"Keycap {k_i}", 40, ky + 7, 74, 26, fills=[solid_fill("#FFFFFF", 0.09)], strokes=[solid_fill("#FFFFFF", 0.16)], radius=7)
        b.text(kb_card, f"Key Txt {k_i}", 40, ky + 12, 74, 16, k_key, 11.5, "Bold", "#F5F5F7", align_h="center")
        b.text(kb_card, f"Key Desc {k_i}", 132, ky + 11, 470, 18, k_desc, 13, "Regular", "#D1D5DB")

    # 6. Final Download CTA + Footer (y=3260..4040)
    cta = b.frame(ab0, "Final CTA Banner", 120, 3240, 1200, 350, fills=[linear_gradient([(0.0, "#121322", 1.0), (1.0, "#0D0E17", 1.0)])], strokes=[solid_fill("#818CF8", 0.3)], radius=26)
    b.ellipse(cta, "CTA Glow", 40, -60, 420, 420, fills=[solid_fill("#6366F1", 0.22)])
    b.text(cta, "CTA Eyebrow", 56, 56, 220, 18, "READY FOR MACOS", 11.5, "Bold", "#A5B4FC")
    b.text(cta, "CTA H2", 56, 84, 560, 88, "Upgrade your\nclipboard today.", 38, "Bold", "#FFFFFF")
    b.text(cta, "CTA Copy", 56, 184, 520, 44, "Lightweight, local-first, and designed to feel great every time you press ⇧⌘V.", 14.5, "Regular", "#9CA3AF")
    b.rect(cta, "CTA Btn 1", 56, 248, 210, 44, fills=[solid_fill("#6366F1")], strokes=[solid_fill("#A5B4FC", 0.45)], radius=12)
    b.text(cta, "CTA Btn 1 Txt", 56, 260, 210, 20, "Download Clippy.dmg", 13.5, "SemiBold", "#FFFFFF", align_h="center")
    b.rect(cta, "CTA Btn 2", 282, 248, 184, 44, fills=[solid_fill("#FFFFFF", 0.06)], strokes=[solid_fill("#FFFFFF", 0.14)], radius=12)
    b.text(cta, "CTA Btn 2 Txt", 282, 260, 184, 20, "View on GitHub", 13.5, "Medium", "#E5E7EB", align_h="center")

    # Mini DMG drag preview inside CTA right side
    dmg_mini = b.frame(cta, "CTA Mini DMG", 680, 56, 464, 238, fills=[solid_fill("#090A10", 0.94)], strokes=[solid_fill("#FFFFFF", 0.12)], radius=18)
    b.text(dmg_mini, "DMG H", 0, 22, 464, 20, "Install Clippy", 14, "Bold", "#F5F5F7", align_h="center")
    b.rect(dmg_mini, "Drop App", 74, 72, 102, 102, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#818CF8", 0.45)], radius=22)
    b.rect(dmg_mini, "Drop Apps", 288, 72, 102, 102, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#34D399", 0.4)], radius=22)
    b.vector(dmg_mini, "DMG Arrow", 204, 114, 56, 18, [(0, 9), (48, 9), (38, 0), (48, 9), (38, 18)], strokes=[solid_fill("#A5B4FC")], stroke_w=2.6)
    b.text(dmg_mini, "Lbl App", 74, 186, 102, 16, "Clippy.app", 11, "SemiBold", "#E5E7EB", align_h="center")
    b.text(dmg_mini, "Lbl Apps", 288, 186, 102, 16, "Applications", 11, "SemiBold", "#E5E7EB", align_h="center")

    # Footer (y=3660..3980)
    b.rect(ab0, "Footer Rule", 120, 3668, 1200, 1, fills=[solid_fill("#FFFFFF", 0.08)])
    b.rect(ab0, "Footer Logo", 120, 3720, 34, 34, fills=[solid_fill("#6366F1")], radius=9)
    b.text(ab0, "Footer Brand", 166, 3726, 120, 22, "Clippy", 17, "Bold", "#FFFFFF")
    b.text(ab0, "Footer Tagline", 120, 3768, 320, 42, "Tactile macOS clipboard manager.\nLocal SQLite · Native Glass · Zero Telemetry.", 12.5, "Regular", "#6B7280")

    for col_i, (col_head, col_links) in enumerate([
        ("Features", ["Spring Physics", "Smart Classifier", "Privacy Guard", "3 Live Themes"]),
        ("Design Assets", ["Menu Bar Tray", "Empty States", "Category Badges", "DMG & Banner"]),
        ("Built With", ["Rust + Tauri v2", "React + TypeScript", "Tailwind CSS v4", "Motion + SQLite"]),
    ]):
        fx = 600 + col_i * 250
        b.text(ab0, f"F Col {col_i}", fx, 3724, 180, 18, col_head, 12.5, "SemiBold", "#FFFFFF")
        for l_i, link_txt in enumerate(col_links):
            b.text(ab0, f"F Link {col_i}-{l_i}", fx, 3758 + l_i * 28, 180, 18, link_txt, 12.5, "Regular", "#9CA3AF")

    b.text(ab0, "Footer Copy", 120, 3944, 480, 18, "© 2026 Clippy — github.com/fyou00/clippy", 12, "Regular", "#4B5563")
    return ab0


def add_app_screens_artboard(b: FigcraftBuilder, tok_obsidian: str) -> int:
    """Build Artboard 00B — Clippy Full App UI Screens in macOS Desktop Context (1440 x 940 at x=0, y=4120)."""
    ab0b = b.frame(
        1,
        "00B — Clippy Full App UI Screens (macOS Desktop)",
        0,
        4120,
        1440,
        940,
        fills=[solid_fill("#090A10")],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=24,
        bound_fill=tok_obsidian,
    )

    # Ambient desktop wallpaper glows
    b.ellipse(ab0b, "Desktop Glow 1", 120, 100, 620, 620, fills=[solid_fill("#6366F1", 0.16)])
    b.ellipse(ab0b, "Desktop Glow 2", 760, 160, 560, 560, fills=[solid_fill("#38BDF8", 0.11)])

    # Simulated macOS Top Menu Bar (y=0..34)
    mbar = b.frame(ab0b, "macOS Menu Bar", 0, 0, 1440, 34, fills=[solid_fill("#12131B", 0.88)], strokes=[solid_fill("#FFFFFF", 0.08)])
    b.text(mbar, "Apple", 20, 8, 20, 18, "", 14, "Bold", "#FFFFFF")
    for i, menu_lbl in enumerate(["Clippy", "File", "Edit", "View", "Window", "Help"]):
        b.text(mbar, f"Menu {menu_lbl}", 52 + i * 58, 9, 54, 16, menu_lbl, 12, "Bold" if i == 0 else "Medium", "#FFFFFF" if i == 0 else "#D1D5DB")
    # Highlighted Clippy tray icon in menu bar
    b.rect(mbar, "Tray Highlight", 1270, 4, 28, 26, fills=[solid_fill("#6366F1", 0.28)], strokes=[solid_fill("#818CF8", 0.45)], radius=6)
    draw_clipboard_glyph(b, mbar, 1275, 8, 0.56, "#FFFFFF", "captured")
    b.text(mbar, "Menu Clock", 1312, 9, 110, 16, "Sat 00:23", 12, "SemiBold", "#FFFFFF", align_h="right")

    b.text(ab0b, "Desktop Title", 46, 56, 700, 28, "00B — Full App UI Screens (macOS Desktop Context)", 20, "Bold", "#F5F5F7")
    b.text(ab0b, "Desktop Sub", 46, 86, 820, 20, "Full-scale production screens: Code Snippet Inspector (left) & Preferences Modal ⌘, (right)", 12.5, "Regular", "#9CA3AF")

    # Left Screen: Code Snippet Preview State (660 x 480 at x=46, y=132)
    win_l = b.frame(
        ab0b,
        "App Screen — Code Snippet Inspector",
        46,
        132,
        660,
        480,
        fills=[solid_fill("#0D0E14", 0.94)],
        strokes=[solid_fill("#FFFFFF", 0.15)],
        radius=16,
        effects=[drop_shadow("#000000", 0.6, (0, 22), 48)],
    )
    b.rect(win_l, "L Header Div", 0, 50, 660, 1, fills=[solid_fill("#FFFFFF", 0.08)])
    b.rect(win_l, "L Tabs Div", 0, 92, 660, 1, fills=[solid_fill("#FFFFFF", 0.08)])
    b.rect(win_l, "L Split Div", 272, 93, 1, 350, fills=[solid_fill("#FFFFFF", 0.08)])
    b.rect(win_l, "L Footer Div", 0, 443, 660, 1, fills=[solid_fill("#FFFFFF", 0.08)])

    b.text(win_l, "L Search", 48, 16, 360, 18, "spring_pop", 13, "Regular", "#F5F5F7")
    b.rect(win_l, "L Shortcut", 596, 13, 48, 24, fills=[solid_fill("#FFFFFF", 0.06)], radius=7)
    b.text(win_l, "L Shortcut Txt", 596, 17, 48, 16, "⇧⌘V", 10.5, "SemiBold", "#9CA3AF", align_h="center")

    for t_i, t_lbl in enumerate(["All", "Pinned", "Text", "Code", "Link", "Color"]):
        act = t_lbl == "Code"
        b.rect(win_l, f"L Tab {t_lbl}", 14 + t_i * 80, 58, 72, 24, fills=[solid_fill("#FFFFFF", 0.12 if act else 0.03)], radius=7)
        b.text(win_l, f"L Tab Txt {t_lbl}", 14 + t_i * 80, 62, 72, 16, t_lbl, 10.5, "SemiBold" if act else "Regular", "#FFFFFF" if act else "#9CA3AF", align_h="center")

    # Left list highlighting Code item
    b.rect(win_l, "L Sel Row", 10, 104, 252, 52, fills=[solid_fill("#FFFFFF", 0.11)], strokes=[solid_fill("#FFFFFF", 0.16)], radius=11)
    b.rect(win_l, "L Code Icon", 20, 114, 32, 32, fills=[solid_fill("#A855F7", 0.25)], strokes=[solid_fill("#A855F7", 0.45)], radius=9)
    b.text(win_l, "L Item 1", 62, 113, 186, 16, "fn spring_pop(scale: f32)", 11.5, "SemiBold", "#FFFFFF")
    b.text(win_l, "L Meta 1", 62, 131, 160, 14, "Code  •  Just now", 10, "Regular", "#9CA3AF")

    b.rect(win_l, "L Code Icon 2", 20, 172, 32, 32, fills=[solid_fill("#A855F7", 0.16)], radius=9)
    b.text(win_l, "L Item 2", 62, 171, 186, 16, "const highlightSpring = {…}", 11.5, "Medium", "#D1D5DB")
    b.text(win_l, "L Meta 2", 62, 189, 160, 14, "Code  •  12m ago", 10, "Regular", "#6B7280")

    # Right Code Preview Card
    code_box = b.frame(win_l, "Code Snippet Card", 290, 110, 352, 246, fills=[solid_fill("#06070B")], strokes=[solid_fill("#FFFFFF", 0.1)], radius=14)
    b.rect(code_box, "Code Head Div", 0, 34, 352, 1, fills=[solid_fill("#FFFFFF", 0.08)])
    b.text(code_box, "Code Label", 16, 9, 100, 16, "snippet", 11, "Medium", "#9CA3AF")
    b.text(code_box, "Code Lines", 268, 9, 68, 16, "4 lines", 11, "Regular", "#6B7280", align_h="right")
    for l_i, code_line in enumerate([
        "1   fn spring_pop(scale: f32) -> f32 {",
        "2       let stiffness = 460.0;",
        "3       scale * stiffness.sqrt()",
        "4   }",
    ]):
        b.text(code_box, f"Line {l_i}", 16, 48 + l_i * 24, 320, 18, code_line, 11.5, "Regular", "#E0E7FF")

    b.rect(win_l, "L Copy Btn", 554, 396, 88, 32, fills=[solid_fill("#6366F1")], radius=9)
    b.text(win_l, "L Copy Txt", 554, 404, 88, 16, "Copy ↵", 11.5, "SemiBold", "#FFFFFF", align_h="center")
    b.text(win_l, "L Footer", 16, 455, 420, 16, "↑↓ Navigate   •   ↵ Copy   •   ⌘P Pin   •   ⌘, Settings", 10.5, "Regular", "#6B7280")

    # Right Screen: Preferences Modal Open (660 x 480 at x=734, y=132)
    win_r = b.frame(
        ab0b,
        "App Screen — Preferences Modal Open",
        734,
        132,
        660,
        480,
        fills=[solid_fill("#0D0E14", 0.94)],
        strokes=[solid_fill("#FFFFFF", 0.15)],
        radius=16,
        effects=[drop_shadow("#000000", 0.6, (0, 22), 48)],
    )
    b.rect(win_r, "Backdrop Scrim", 0, 0, 660, 480, fills=[solid_fill("#000000", 0.45)])
    modal = b.frame(win_r, "Modal Panel", 80, 44, 500, 392, fills=[solid_fill("#141520", 0.98)], strokes=[solid_fill("#FFFFFF", 0.16)], radius=18, effects=[drop_shadow("#000000", 0.55, (0, 18), 38)])
    b.text(modal, "M Title", 24, 20, 220, 22, "Clippy Preferences", 15.5, "Bold", "#F5F5F7")
    b.text(modal, "M Sub", 24, 42, 320, 16, "Theme appearance, history limits & privacy guard", 11, "Regular", "#9CA3AF")
    b.rect(modal, "M Head Div", 0, 72, 500, 1, fills=[solid_fill("#FFFFFF", 0.08)])

    for t_i, (t_lbl, sw_bg, sw_acc) in enumerate([("Obsidian", "#11121A", "#6366F1"), ("Frost", "#F1F5F9", "#4F46E5"), ("Midnight", "#030306", "#818CF8")]):
        mx = 24 + t_i * 154
        act = t_i == 0
        b.rect(modal, f"M Theme {t_lbl}", mx, 96, 144, 62, fills=[solid_fill(sw_bg)], strokes=[solid_fill(sw_acc if act else "#FFFFFF", 0.9 if act else 0.12)], stroke_w=2.0 if act else 1.0, radius=12)
        b.ellipse(modal, f"M Dot {t_lbl}", mx + 12, 112, 12, 12, fills=[solid_fill(sw_acc)])
        b.text(modal, f"M Lbl {t_lbl}", mx + 32, 110, 100, 16, t_lbl, 11.5, "SemiBold", "#0F172A" if t_lbl == "Frost" else "#F5F5F7")

    for c_i, cap in enumerate(["50 items", "100 items", "200 items", "500 items"]):
        act = cap == "200 items"
        b.rect(modal, f"M Cap {cap}", 24 + c_i * 115, 178, 106, 30, fills=[solid_fill("#6366F1" if act else "#FFFFFF", 0.24 if act else 0.05)], strokes=[solid_fill("#818CF8" if act else "#FFFFFF", 0.45 if act else 0.1)], radius=9)
        b.text(modal, f"M Cap Txt {cap}", 24 + c_i * 115, 184, 106, 16, cap, 11, "SemiBold" if act else "Regular", "#FFFFFF" if act else "#9CA3AF", align_h="center")

    b.rect(modal, "M Guard Row", 24, 228, 452, 50, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#FFFFFF", 0.08)], radius=12)
    b.text(modal, "M Guard T", 40, 237, 240, 16, "Privacy Guard", 12, "SemiBold", "#F5F5F7")
    b.text(modal, "M Guard D", 40, 255, 320, 14, "Skip API keys, JWTs & PEM private keys", 10, "Regular", "#9CA3AF")
    b.rect(modal, "M Switch 1", 422, 242, 40, 22, fills=[solid_fill("#10B981")], radius=999)
    b.ellipse(modal, "M Knob 1", 442, 245, 16, 16, fills=[solid_fill("#FFFFFF")])

    b.rect(modal, "M Pin Row", 24, 290, 452, 50, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#FFFFFF", 0.08)], radius=12)
    b.text(modal, "M Pin T", 40, 299, 240, 16, "Keep Window Open", 12, "SemiBold", "#F5F5F7")
    b.text(modal, "M Pin D", 40, 317, 320, 14, "Stay visible when clicking outside Clippy", 10, "Regular", "#9CA3AF")
    b.rect(modal, "M Switch 2", 422, 304, 40, 22, fills=[solid_fill("#FFFFFF", 0.14)], radius=999)
    b.ellipse(modal, "M Knob 2", 425, 307, 16, 16, fills=[solid_fill("#FFFFFF")])

    b.rect(modal, "M Replay Btn", 24, 352, 160, 28, fills=[solid_fill("#FFFFFF", 0.06)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=8)
    b.text(modal, "M Replay Txt", 24, 358, 160, 16, "Replay Welcome Tour", 11, "Medium", "#E5E7EB", align_h="center")

    # Caption cards below both desktop screens
    for c_i, (c_title, c_desc, c_acc) in enumerate([
        ("State 01 — Split Command Palette & Code Inspector", "Live search + sliding category tabs + numbered monospace code viewer + instant copy feedback.", "#A855F7"),
        ("State 02 — Preferences & Theme Switcher Modal (⌘,)", "Switch between Obsidian Glass, Frost Light, and Midnight OLED, configure history cap & Privacy Guard.", "#6366F1"),
    ]):
        cx = 46 + c_i * 688
        cap_card = b.frame(ab0b, f"Screen Caption {c_i}", cx, 650, 660, 160, fills=[solid_fill("#12131C", 0.94)], strokes=[solid_fill(c_acc, 0.25)], radius=18)
        b.ellipse(cap_card, "Cap Dot", 28, 32, 12, 12, fills=[solid_fill(c_acc)])
        b.text(cap_card, "Cap Title", 52, 28, 560, 22, c_title, 15.5, "Bold", "#F5F5F7")
        b.text(cap_card, "Cap Desc", 52, 60, 570, 52, c_desc, 13, "Regular", "#9CA3AF")
        b.rect(cap_card, "Cap Tag", 52, 114, 140, 24, fills=[solid_fill(c_acc, 0.15)], strokes=[solid_fill(c_acc, 0.35)], radius=999)
        b.text(cap_card, "Cap Tag Txt", 52, 118, 140, 16, "60–120fps Motion", 10.5, "SemiBold", c_acc, align_h="center")

    return ab0b


def build_clippy_figcraft() -> dict:
    b = FigcraftBuilder()

    tok_obsidian = b.add_color_token(1, "surface/obsidian", "#0B0B10")
    tok_glass = b.add_color_token(2, "surface/glass", "#15151E", 0.85)
    b.add_color_token(3, "border/hairline", "#FFFFFF", 0.12)
    tok_indigo = b.add_color_token(4, "accent/indigo", "#6366F1")
    tok_emerald = b.add_color_token(5, "accent/emerald", "#10B981")
    tok_amber = b.add_color_token(6, "accent/amber", "#F59E0B")
    tok_sky = b.add_color_token(7, "accent/sky", "#38BDF8")
    tok_violet = b.add_color_token(8, "accent/violet", "#A855F7")
    tok_rose = b.add_color_token(9, "accent/rose", "#F43F5E")
    tok_ink = b.add_color_token(10, "ink/primary", "#F5F5F7")
    tok_muted = b.add_color_token(11, "ink/muted", "#9CA3AF")
    tok_frost = b.add_color_token(12, "surface/frost", "#F8FAFC", 0.88)
    tok_midnight = b.add_color_token(13, "surface/midnight", "#030306", 0.96)
    tok_frost_ink = b.add_color_token(14, "ink/frost-primary", "#0F172A")
    tok_frost_muted = b.add_color_token(15, "ink/frost-muted", "#64748B")

    # ------------------------------------------------------------------
    # ARTBOARD 00 & 00B: Full Product Landing Page & Desktop App Screens
    # ------------------------------------------------------------------
    build_landing_page_artboard(b, tok_obsidian, tok_ink, tok_muted)
    add_app_screens_artboard(b, tok_obsidian)

    # ------------------------------------------------------------------
    # ARTBOARD 1: Menu Bar & System Tray Icons (1120 x 520 at x=1560)
    # ------------------------------------------------------------------
    ab1 = b.frame(
        1,
        "01 — Menu Bar & System Tray Icons",
        1560,
        0,
        1120,
        520,
        fills=[solid_fill("#0B0B10")],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=24,
        bound_fill=tok_obsidian,
    )
    b.text(ab1, "Title", 44, 34, 640, 32, "01 — Menu Bar & System Tray Icons", 22, "Bold", "#F5F5F7", bound_fill=tok_ink)
    b.text(
        ab1,
        "Subtitle",
        44,
        68,
        820,
        22,
        "macOS Template Icons (32×32 @2x monochrome) — auto-adapts to Dark & Light Menu Bars",
        13,
        "Regular",
        "#9CA3AF",
        bound_fill=tok_muted,
    )

    tray_specs = [
        ("tray-idle", "Idle State", "Default menu bar silhouette", "idle", "#A5B4FC"),
        ("tray-captured", "Captured Flash", "1.5s sparkle on new clip copy", "captured", "#34D399"),
        ("tray-pinned", "Window Pinned", "Active when Float/Pin mode is on", "pinned", "#FBBF24"),
    ]

    for idx, (slug, title, desc, variant, accent) in enumerate(tray_specs):
        cx = 44 + idx * 352
        card = b.frame(
            ab1,
            f"Card — {slug}",
            cx,
            116,
            328,
            360,
            fills=[solid_fill("#14141D", 0.92)],
            strokes=[solid_fill("#FFFFFF", 0.1)],
            radius=20,
            effects=[drop_shadow("#000000", 0.4, (0, 14), 30)],
            bound_fill=tok_glass,
        )
        b.text(card, "Card Title", 22, 20, 220, 24, title, 15, "SemiBold", "#F5F5F7")
        b.text(card, "Card Desc", 22, 44, 280, 18, desc, 11.5, "Regular", "#9CA3AF")

        # Tag pill
        b.rect(card, "Tag Pill", 224, 18, 82, 24, fills=[solid_fill(accent, 0.16)], strokes=[solid_fill(accent, 0.35)], radius=999)
        b.text(card, "Tag Text", 224, 22, 82, 16, slug, 10.5, "SemiBold", accent, align_h="center")

        # 96x96 inspection artboard
        insp = b.frame(
            card,
            f"Inspection 96x96 ({slug})",
            116,
            82,
            96,
            96,
            fills=[solid_fill("#0B0B10")],
            strokes=[solid_fill("#FFFFFF", 0.12)],
            radius=20,
        )
        draw_clipboard_glyph(b, insp, 16, 16, 2.0, "#F5F5F7", variant)

        # Dark menu bar strip
        dark_bar = b.frame(
            card,
            "Dark Menu Bar Preview",
            22,
            204,
            284,
            56,
            fills=[solid_fill("#1B1C24")],
            strokes=[solid_fill("#FFFFFF", 0.1)],
            radius=12,
        )
        b.text(dark_bar, "Label", 14, 19, 130, 18, "Dark Menu Bar", 11.5, "Medium", "#9CA3AF")
        draw_clipboard_glyph(b, dark_bar, 194, 18, 0.625, "#FFFFFF", variant)
        b.text(dark_bar, "Clock", 224, 18, 48, 18, "23:50", 12, "SemiBold", "#FFFFFF", align_h="right")

        # Light menu bar strip
        light_bar = b.frame(
            card,
            "Light Menu Bar Preview",
            22,
            276,
            284,
            56,
            fills=[solid_fill("#E5E9F0")],
            strokes=[solid_fill("#000000", 0.08)],
            radius=12,
        )
        b.text(light_bar, "Label", 14, 19, 130, 18, "Light Menu Bar", 11.5, "Medium", "#4B5563")
        draw_clipboard_glyph(b, light_bar, 194, 18, 0.625, "#111827", variant)
        b.text(light_bar, "Clock", 224, 18, 48, 18, "23:50", 12, "SemiBold", "#111827", align_h="right")

    # ------------------------------------------------------------------
    # ARTBOARD 2: Empty State Illustrations (1120 x 540)
    # ------------------------------------------------------------------
    ab2 = b.frame(
        1,
        "02 — Empty State Illustrations",
        1560,
        580,
        1120,
        540,
        fills=[solid_fill("#0B0B10")],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=24,
        bound_fill=tok_obsidian,
    )
    b.text(ab2, "Title", 44, 34, 640, 32, "02 — Empty State Illustrations", 22, "Bold", "#F5F5F7")
    b.text(
        ab2,
        "Subtitle",
        44,
        68,
        820,
        22,
        "Layered dark-glass illustrations built with separated groups for Motion floating & twinkle animations",
        13,
        "Regular",
        "#9CA3AF",
    )

    empty_specs = [
        ("empty-clipboard", "Clipboard Empty", "Waiting for your first copy", "#6366F1", tok_indigo),
        ("empty-search", "No Search Match", "Try another query or tab", "#38BDF8", tok_sky),
        ("empty-pinned", "No Pinned Clips", "Press ⌘P on important clips", "#F59E0B", tok_amber),
        ("empty-images", "No Screenshots", "Copy an image or screenshot", "#10B981", tok_emerald),
    ]

    for idx, (slug, title, subtitle, accent, accent_tok) in enumerate(empty_specs):
        cx = 44 + idx * 264
        card = b.frame(
            ab2,
            f"Empty Card — {slug}",
            cx,
            116,
            244,
            380,
            fills=[solid_fill("#14141D", 0.92)],
            strokes=[solid_fill("#FFFFFF", 0.1)],
            radius=20,
            effects=[drop_shadow("#000000", 0.4, (0, 14), 30)],
        )
        canvas = b.frame(
            card,
            f"Illustration — {slug}",
            22,
            24,
            200,
            220,
            fills=[solid_fill("#0D0D14")],
            strokes=[solid_fill("#FFFFFF", 0.08)],
            radius=16,
        )
        # Ambient radial glow orb
        b.ellipse(canvas, "Ambient Glow", 40, 50, 120, 120, fills=[solid_fill(accent, 0.16)])

        if slug == "empty-clipboard":
            b.rect(
                canvas,
                "Back Card Layer",
                62,
                52,
                84,
                104,
                fills=[solid_fill("#FFFFFF", 0.04)],
                strokes=[solid_fill("#FFFFFF", 0.09)],
                radius=14,
                angle_deg=-7,
            )
            front = b.frame(
                canvas,
                "Front Clipboard Layer",
                56,
                58,
                88,
                108,
                fills=[solid_fill("#1B1C28", 0.95)],
                strokes=[solid_fill("#FFFFFF", 0.18)],
                radius=14,
            )
            b.rect(front, "Clasp", 26, -6, 36, 12, fills=[solid_fill(accent, 0.9)], radius=6, bound_fill=accent_tok)
            b.rect(front, "Bar 1", 16, 28, 56, 8, fills=[solid_fill("#FFFFFF", 0.25)], radius=4)
            b.rect(front, "Bar 2", 16, 46, 40, 8, fills=[solid_fill("#FFFFFF", 0.14)], radius=4)
            b.rect(front, "Bar 3", 16, 64, 48, 8, fills=[solid_fill(accent, 0.45)], radius=4)
            b.star(canvas, "Sparkle Primary", 148, 38, 16, fills=[solid_fill("#34D399")])
            b.star(canvas, "Sparkle Secondary", 34, 152, 11, fills=[solid_fill("#A5B4FC")])

        elif slug == "empty-search":
            doc = b.frame(
                canvas,
                "Doc Layer",
                52,
                52,
                86,
                104,
                fills=[solid_fill("#1B1C28", 0.92)],
                strokes=[solid_fill("#FFFFFF", 0.14)],
                radius=14,
                angle_deg=-4,
            )
            b.rect(doc, "Line 1", 14, 24, 54, 7, fills=[solid_fill("#FFFFFF", 0.22)], radius=3.5)
            b.rect(doc, "Line 2", 14, 40, 42, 7, fills=[solid_fill("#FFFFFF", 0.13)], radius=3.5)
            b.rect(doc, "Line 3", 14, 56, 48, 7, fills=[solid_fill("#FFFFFF", 0.13)], radius=3.5)
            b.ellipse(
                canvas,
                "Magnifier Lens",
                88,
                74,
                64,
                64,
                fills=[solid_fill(accent, 0.18)],
                strokes=[solid_fill(accent, 0.95)],
                stroke_w=3.0,
            )
            b.vector(
                canvas,
                "Magnifier Handle",
                140,
                128,
                24,
                24,
                [(0, 0), (20, 20)],
                strokes=[solid_fill(accent, 0.95)],
                stroke_w=5.0,
            )
            b.star(canvas, "Sparkle", 42, 42, 12, fills=[solid_fill("#38BDF8")])

        elif slug == "empty-pinned":
            b.rect(
                canvas,
                "Pin Card",
                52,
                68,
                96,
                92,
                fills=[solid_fill("#1B1C28", 0.94)],
                strokes=[solid_fill(accent, 0.35)],
                radius=16,
            )
            b.ellipse(canvas, "Shadow Pill", 78, 128, 44, 10, fills=[solid_fill("#000000", 0.45)])
            pin_grp = b.frame(
                canvas,
                "Thumbtack Group",
                76,
                42,
                48,
                72,
                fills=[],
                clip=False,
                angle_deg=-25,
            )
            b.rect(pin_grp, "Pin Head", 10, 4, 28, 14, fills=[solid_fill(accent)], radius=7)
            b.rect(pin_grp, "Pin Collar", 6, 18, 36, 12, fills=[solid_fill("#FCD34D")], radius=6)
            b.vector(pin_grp, "Pin Needle", 24, 30, 2, 24, [(0, 0), (0, 22)], strokes=[solid_fill("#E5E7EB")], stroke_w=3.0)
            b.star(canvas, "Sparkle", 146, 48, 14, fills=[solid_fill("#FBBF24")])

        elif slug == "empty-images":
            photo = b.frame(
                canvas,
                "Photo Frame",
                46,
                56,
                108,
                96,
                fills=[solid_fill("#1B1C28", 0.95)],
                strokes=[solid_fill("#FFFFFF", 0.16)],
                radius=14,
            )
            b.ellipse(photo, "Sun", 72, 20, 18, 18, fills=[solid_fill("#FBBF24", 0.85)])
            b.vector(
                photo,
                "Mountain Ridge",
                12,
                44,
                84,
                38,
                [(0, 38), (26, 12), (48, 28), (66, 6), (84, 38)],
                closed=True,
                fills=[linear_gradient([(0.0, "#10B981", 0.75), (1.0, "#065F46", 0.3)])],
            )
            # 4 Crop corners
            for cname, cx0, cy0, pts in [
                ("Crop TL", 38, 48, [(12, 0), (0, 0), (0, 12)]),
                ("Crop TR", 150, 48, [(0, 0), (12, 0), (12, 12)]),
                ("Crop BL", 38, 148, [(0, 0), (0, 12), (12, 12)]),
                ("Crop BR", 150, 148, [(12, 0), (12, 12), (0, 12)]),
            ]:
                b.vector(canvas, cname, cx0, cy0, 12, 12, pts, strokes=[solid_fill(accent, 0.9)], stroke_w=2.5)

        b.text(card, "Empty Title", 22, 264, 200, 24, title, 15, "SemiBold", "#F5F5F7", align_h="center")
        b.text(card, "Empty Sub", 22, 292, 200, 36, subtitle, 12, "Regular", "#9CA3AF", align_h="center")
        b.rect(card, "Token Pill", 62, 336, 120, 24, fills=[solid_fill(accent, 0.15)], strokes=[solid_fill(accent, 0.35)], radius=999)
        b.text(card, "Token Label", 62, 340, 120, 16, slug, 10.5, "SemiBold", accent, align_h="center")

    # ------------------------------------------------------------------
    # ARTBOARD 3: Custom Category Badges & Micro-Icons (1120 x 500)
    # ------------------------------------------------------------------
    ab3 = b.frame(
        1,
        "03 — Custom Category Badges & Micro-Icons",
        1560,
        1180,
        1120,
        500,
        fills=[solid_fill("#0B0B10")],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=24,
        bound_fill=tok_obsidian,
    )
    b.text(ab3, "Title", 44, 34, 680, 32, "03 — Custom Category Badges & Micro-Icons", 22, "Bold", "#F5F5F7")
    b.text(
        ab3,
        "Subtitle",
        44,
        68,
        820,
        22,
        "Duotone glass squircles (32×32 list badges) & 16×16 tab strip micro-icons",
        13,
        "Regular",
        "#9CA3AF",
    )

    badges = [
        ("All", "#6366F1", tok_indigo),
        ("Pinned", "#F59E0B", tok_amber),
        ("Text", "#94A3B8", tok_muted),
        ("Code", "#A855F7", tok_violet),
        ("Link", "#38BDF8", tok_sky),
        ("Color", "#F43F5E", tok_rose),
        ("Image", "#10B981", tok_emerald),
    ]

    for idx, (label, accent, _tok) in enumerate(badges):
        bx = 44 + idx * 149
        tile = b.frame(
            ab3,
            f"Badge Tile — {label}",
            bx,
            118,
            135,
            210,
            fills=[solid_fill("#14141D", 0.92)],
            strokes=[solid_fill("#FFFFFF", 0.1)],
            radius=18,
        )
        # 64x64 Hero Squircle
        sq = b.frame(
            tile,
            f"Squircle 64 — {label}",
            35.5,
            26,
            64,
            64,
            fills=[linear_gradient([(0.0, accent, 0.30), (1.0, accent, 0.08)])],
            strokes=[solid_fill(accent, 0.45)],
            radius=18,
        )
        # Inner glyph hint
        if label == "All":
            b.rect(sq, "Layer Back", 18, 16, 28, 22, fills=[solid_fill(accent, 0.4)], radius=5)
            b.rect(sq, "Layer Front", 18, 26, 28, 22, fills=[solid_fill("#FFFFFF", 0.9)], radius=5)
        elif label == "Pinned":
            b.ellipse(sq, "Pin Head", 22, 18, 20, 20, fills=[solid_fill(accent, 0.95)])
            b.vector(sq, "Pin Stem", 32, 38, 2, 12, [(0, 0), (0, 12)], strokes=[solid_fill("#FFFFFF")], stroke_w=3.0)
        elif label == "Text":
            b.rect(sq, "L1", 16, 20, 32, 4, fills=[solid_fill("#F5F5F7", 0.9)], radius=2)
            b.rect(sq, "L2", 16, 30, 26, 4, fills=[solid_fill("#F5F5F7", 0.7)], radius=2)
            b.rect(sq, "L3", 16, 40, 20, 4, fills=[solid_fill("#F5F5F7", 0.45)], radius=2)
        elif label == "Code":
            b.vector(sq, "Left Chevron", 16, 22, 10, 20, [(10, 0), (0, 10), (10, 20)], strokes=[solid_fill("#E9D5FF")], stroke_w=3.0)
            b.vector(sq, "Right Chevron", 38, 22, 10, 20, [(0, 0), (10, 10), (0, 20)], strokes=[solid_fill(accent)], stroke_w=3.0)
        elif label == "Link":
            b.rect(sq, "Link 1", 14, 24, 22, 14, strokes=[solid_fill("#BAE6FD")], stroke_w=3.0, radius=7, angle_deg=-25)
            b.rect(sq, "Link 2", 28, 26, 22, 14, strokes=[solid_fill(accent)], stroke_w=3.0, radius=7, angle_deg=-25)
        elif label == "Color":
            b.ellipse(sq, "Drop", 18, 18, 28, 28, fills=[linear_gradient([(0.0, "#FB7185", 1.0), (1.0, "#6366F1", 1.0)])])
        elif label == "Image":
            b.rect(sq, "Frame", 15, 17, 34, 30, fills=[solid_fill(accent, 0.25)], strokes=[solid_fill("#A7F3D0")], stroke_w=2.2, radius=7)
            b.ellipse(sq, "Sun", 22, 23, 7, 7, fills=[solid_fill("#FDE68A")])

        # 32x32 List size preview
        b.frame(
            tile,
            f"Squircle 32 — {label}",
            51.5,
            114,
            32,
            32,
            fills=[linear_gradient([(0.0, accent, 0.26), (1.0, accent, 0.08)])],
            strokes=[solid_fill(accent, 0.4)],
            radius=10,
        )
        b.text(tile, "Name", 12, 162, 111, 20, label, 13, "SemiBold", "#F5F5F7", align_h="center")
        b.text(tile, "Accent Hex", 12, 183, 111, 16, accent, 10.5, "Regular", accent, align_h="center")

    # Tab Strip Mockup at bottom of Artboard 3
    tab_bar = b.frame(
        ab3,
        "Clippy Filter Tab Bar Mockup",
        44,
        366,
        1032,
        88,
        fills=[solid_fill("#14141D", 0.95)],
        strokes=[solid_fill("#FFFFFF", 0.12)],
        radius=18,
    )
    b.text(tab_bar, "Mockup Label", 22, 14, 240, 16, "ACTIVE TAB STRIP PREVIEW", 10, "SemiBold", "#9CA3AF")
    for idx, (label, accent, _) in enumerate(badges):
        tx = 22 + idx * 140
        active = idx == 0
        pill = b.frame(
            tab_bar,
            f"Tab Pill — {label}",
            tx,
            38,
            128,
            36,
            fills=[solid_fill("#FFFFFF", 0.12) if active else solid_fill("#FFFFFF", 0.03)],
            strokes=[solid_fill("#FFFFFF", 0.16) if active else solid_fill("#FFFFFF", 0.05)],
            radius=10,
        )
        b.ellipse(pill, "Micro Dot", 12, 12, 12, 12, fills=[solid_fill(accent, 0.95 if active else 0.55)])
        b.text(pill, "Tab Label", 30, 9, 86, 18, label, 12, "SemiBold" if active else "Regular", "#FFFFFF" if active else "#9CA3AF")

    # ------------------------------------------------------------------
    # ARTBOARD 4: UI Themes, Settings & Onboarding (1120 x 780)
    # ------------------------------------------------------------------
    ab4 = b.frame(
        1,
        "04 — UI Themes, Settings & Onboarding",
        1560,
        1740,
        1120,
        780,
        fills=[solid_fill("#0B0B10")],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=24,
        bound_fill=tok_obsidian,
    )
    b.text(ab4, "Title", 44, 34, 680, 32, "04 — UI Themes, Settings & Onboarding", 22, "Bold", "#F5F5F7", bound_fill=tok_ink)
    b.text(
        ab4,
        "Subtitle",
        44,
        68,
        880,
        22,
        "3 live theme variants (Obsidian Glass, Frost Light, Midnight OLED), Preferences panel, and First-Launch Onboarding",
        13,
        "Regular",
        "#9CA3AF",
        bound_fill=tok_muted,
    )

    theme_previews = [
        ("Obsidian Glass", "obsidian", "#101016", "#FFFFFF", 0.11, "#F5F5F7", "#9CA3AF", "#6366F1", tok_obsidian),
        ("Frost Light", "frost", "#F4F7FB", "#0F172A", 0.10, "#0F172A", "#64748B", "#4F46E5", tok_frost),
        ("Midnight OLED", "midnight", "#030306", "#FFFFFF", 0.08, "#FAFAFA", "#71717A", "#818CF8", tok_midnight),
    ]

    for idx, (t_name, t_slug, bg_hex, fg_hex, row_a, ink_hex, muted_hex, acc_hex, bg_tok) in enumerate(theme_previews):
        tx = 44 + idx * 352
        t_win = b.frame(
            ab4,
            f"Theme Preview — {t_name}",
            tx,
            116,
            328,
            232,
            fills=[solid_fill(bg_hex, 0.96)],
            strokes=[solid_fill(fg_hex, 0.14)],
            radius=18,
            effects=[drop_shadow("#000000", 0.35, (0, 12), 26)],
            bound_fill=bg_tok,
        )
        # Search row
        b.rect(t_win, "Search Divider", 0, 44, 328, 1, fills=[solid_fill(fg_hex, 0.09)])
        b.ellipse(t_win, "Search Icon", 16, 14, 16, 16, fills=[solid_fill(acc_hex, 0.25)], strokes=[solid_fill(acc_hex, 0.9)], stroke_w=1.4)
        b.text(t_win, "Search Query", 40, 14, 180, 16, "Search clipboard…", 11.5, "Regular", muted_hex)
        b.rect(t_win, "Shortcut Pill", 268, 12, 44, 20, fills=[solid_fill(fg_hex, 0.07)], radius=6)
        b.text(t_win, "Shortcut", 268, 14, 44, 16, "⇧⌘V", 9.5, "SemiBold", muted_hex, align_h="center")

        # Filter pills
        for p_i, p_label in enumerate(["All", "Pinned", "Code", "Color"]):
            px = 14 + p_i * 68
            p_act = p_i == 0
            b.rect(
                t_win,
                f"Pill — {p_label}",
                px,
                54,
                62,
                22,
                fills=[solid_fill(fg_hex, 0.13 if p_act else 0.03)],
                radius=7,
            )
            b.text(t_win, p_label, px, 57, 62, 16, p_label, 10, "SemiBold" if p_act else "Regular", ink_hex if p_act else muted_hex, align_h="center")

        # Selected & secondary rows
        b.rect(t_win, "Selected Highlight", 14, 90, 300, 44, fills=[solid_fill(fg_hex, row_a)], strokes=[solid_fill(fg_hex, 0.16)], radius=10)
        b.rect(t_win, "Color Swatch", 24, 98, 28, 28, fills=[solid_fill(acc_hex)], radius=8)
        b.text(t_win, "Clip 1", 62, 97, 190, 16, "#6366F1 — Accent Indigo", 11.5, "SemiBold", ink_hex)
        b.text(t_win, "Clip 1 Meta", 62, 114, 150, 14, "Color • Just now", 9.5, "Regular", muted_hex)

        b.rect(t_win, "Row 2 Badge", 24, 148, 28, 28, fills=[solid_fill("#10B981", 0.2)], strokes=[solid_fill("#10B981", 0.4)], radius=8)
        b.text(t_win, "Clip 2", 62, 147, 210, 16, "https://v2.tauri.app", 11.5, "Medium", ink_hex)
        b.text(t_win, "Clip 2 Meta", 62, 164, 150, 14, "Link • 4m ago", 9.5, "Regular", muted_hex)

        # Theme footer tag
        b.rect(t_win, "Footer Divider", 0, 190, 328, 1, fills=[solid_fill(fg_hex, 0.08)])
        b.text(t_win, "Theme Name", 16, 201, 180, 18, t_name, 12, "SemiBold", ink_hex)
        b.rect(t_win, "Theme Badge", 242, 199, 70, 22, fills=[solid_fill(acc_hex, 0.18)], radius=999)
        b.text(t_win, "Theme Id", 242, 202, 70, 16, t_slug, 10, "SemiBold", acc_hex, align_h="center")

    # Bottom-left: Settings & Preferences Panel (504 x 364)
    settings_card = b.frame(
        ab4,
        "Settings & Preferences Modal",
        44,
        380,
        504,
        364,
        fills=[solid_fill("#13141D", 0.96)],
        strokes=[solid_fill("#FFFFFF", 0.12)],
        radius=20,
        effects=[drop_shadow("#000000", 0.45, (0, 16), 34)],
    )
    b.text(settings_card, "Header", 24, 20, 240, 24, "Clippy Preferences", 16, "Bold", "#F5F5F7")
    b.text(settings_card, "Sub", 24, 44, 340, 16, "Theme, history retention & privacy guard", 11.5, "Regular", "#9CA3AF")

    b.text(settings_card, "Lbl Theme", 24, 78, 140, 16, "Appearance", 11.5, "SemiBold", "#E5E7EB")
    for t_i, (lbl, sw_bg, sw_acc) in enumerate([("Obsidian", "#14141E", "#6366F1"), ("Frost", "#F1F5F9", "#4F46E5"), ("Midnight", "#030306", "#818CF8")]):
        sx = 24 + t_i * 154
        act = t_i == 0
        b.rect(settings_card, f"Theme Opt — {lbl}", sx, 100, 142, 56, fills=[solid_fill(sw_bg)], strokes=[solid_fill(sw_acc if act else "#FFFFFF", 0.85 if act else 0.14)], stroke_w=2.0 if act else 1.0, radius=12)
        b.ellipse(settings_card, "Dot", sx + 12, 114, 12, 12, fills=[solid_fill(sw_acc)])
        b.text(settings_card, "Opt Text", sx + 32, 112, 96, 16, lbl, 11.5, "SemiBold", "#0F172A" if lbl == "Frost" else "#F5F5F7")

    b.text(settings_card, "Lbl Cap", 24, 174, 180, 16, "Max Unpinned History", 11.5, "SemiBold", "#E5E7EB")
    for c_i, cap_lbl in enumerate(["50", "100", "200", "500"]):
        cx0 = 24 + c_i * 115
        act = cap_lbl == "200"
        b.rect(settings_card, f"Cap — {cap_lbl}", cx0, 196, 106, 30, fills=[solid_fill("#6366F1" if act else "#FFFFFF", 0.24 if act else 0.05)], strokes=[solid_fill("#818CF8" if act else "#FFFFFF", 0.45 if act else 0.09)], radius=9)
        b.text(settings_card, "Cap Txt", cx0, 202, 106, 18, f"{cap_lbl} items", 11, "SemiBold" if act else "Regular", "#FFFFFF" if act else "#9CA3AF", align_h="center")

    # Privacy Guard Toggle row
    b.rect(settings_card, "Privacy Row", 24, 244, 456, 48, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#FFFFFF", 0.08)], radius=12)
    b.text(settings_card, "Privacy Title", 38, 253, 280, 16, "Privacy Guard (Skip Secrets)", 12, "SemiBold", "#F5F5F7")
    b.text(settings_card, "Privacy Sub", 38, 270, 320, 14, "Ignores API keys, JWTs & PEM private keys", 10, "Regular", "#9CA3AF")
    b.rect(settings_card, "Switch Track", 424, 257, 40, 22, fills=[solid_fill("#10B981", 0.85)], radius=999)
    b.ellipse(settings_card, "Switch Knob", 444, 260, 16, 16, fills=[solid_fill("#FFFFFF")])

    b.rect(settings_card, "Replay Tour Btn", 24, 308, 170, 34, fills=[solid_fill("#FFFFFF", 0.06)], strokes=[solid_fill("#FFFFFF", 0.1)], radius=10)
    b.text(settings_card, "Replay Txt", 24, 316, 170, 18, "Replay Welcome Tour", 11.5, "Medium", "#E5E7EB", align_h="center")

    # Bottom-right: First-Launch Onboarding Card (504 x 364)
    onb_card = b.frame(
        ab4,
        "First-Launch Onboarding Card",
        572,
        380,
        504,
        364,
        fills=[solid_fill("#13141D", 0.96)],
        strokes=[solid_fill("#FFFFFF", 0.12)],
        radius=20,
        effects=[drop_shadow("#000000", 0.45, (0, 16), 34)],
    )
    b.ellipse(onb_card, "Hero Glow", 202, 16, 100, 100, fills=[solid_fill("#6366F1", 0.22)])
    b.rect(onb_card, "Emblem", 224, 28, 56, 56, fills=[linear_gradient([(0.0, "#6366F1", 0.9), (1.0, "#8B5CF6", 0.9)])], strokes=[solid_fill("#FFFFFF", 0.28)], radius=16)
    draw_clipboard_glyph(b, onb_card, 236, 40, 1.0, "#FFFFFF", "captured")
    b.text(onb_card, "Onb Title", 42, 96, 420, 24, "Welcome to Clippy", 18, "Bold", "#F5F5F7", align_h="center")
    b.text(onb_card, "Onb Sub", 42, 122, 420, 18, "Your tactile macOS clipboard palette", 12, "Regular", "#9CA3AF", align_h="center")

    for r_i, (r_title, r_desc, r_col) in enumerate([
        ("⇧⌘V Instant Summon", "Pop open anywhere with spring physics", "#6366F1"),
        ("Smart Auto-Detection", "Rich previews for colors, code, links & images", "#38BDF8"),
        ("Privacy Guard Built-in", "Automatically skips API tokens & private keys", "#10B981"),
    ]):
        ry = 156 + r_i * 46
        b.rect(onb_card, f"Onb Row {r_i}", 32, ry, 440, 38, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#FFFFFF", 0.07)], radius=10)
        b.ellipse(onb_card, "Row Dot", 46, ry + 13, 12, 12, fills=[solid_fill(r_col)])
        b.text(onb_card, "Row Title", 68, ry + 6, 360, 14, r_title, 11.5, "SemiBold", "#F5F5F7")
        b.text(onb_card, "Row Desc", 68, ry + 20, 380, 14, r_desc, 10, "Regular", "#9CA3AF")

    b.rect(onb_card, "CTA Button", 142, 304, 220, 38, fills=[linear_gradient([(0.0, "#6366F1", 1.0), (1.0, "#4F46E5", 1.0)])], strokes=[solid_fill("#A5B4FC", 0.4)], radius=11)
    b.text(onb_card, "CTA Label", 142, 314, 220, 18, "Start Using Clippy", 12.5, "SemiBold", "#FFFFFF", align_h="center")

    # ------------------------------------------------------------------
    # ARTBOARD 5: Packaging & Showcase Assets (1120 x 680)
    # ------------------------------------------------------------------
    ab5 = b.frame(
        1,
        "05 — Packaging & Showcase Assets",
        1560,
        2580,
        1120,
        680,
        fills=[solid_fill("#0B0B10")],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=24,
        bound_fill=tok_obsidian,
    )
    b.text(ab5, "Title", 44, 34, 680, 32, "05 — Packaging & Showcase Assets", 22, "Bold", "#F5F5F7", bound_fill=tok_ink)
    b.text(
        ab5,
        "Subtitle",
        44,
        68,
        860,
        22,
        "macOS .dmg Installer Background (660×400 @2x) and GitHub README Hero Banner (1280×640)",
        13,
        "Regular",
        "#9CA3AF",
        bound_fill=tok_muted,
    )

    # DMG Installer Preview (left)
    dmg_box = b.frame(
        ab5,
        "macOS DMG Installer Preview (660x400)",
        44,
        116,
        495,
        300,
        fills=[linear_gradient([(0.0, "#0D0E16", 1.0), (1.0, "#121320", 1.0)])],
        strokes=[solid_fill("#FFFFFF", 0.14)],
        radius=18,
        effects=[drop_shadow("#000000", 0.45, (0, 14), 30)],
    )
    b.ellipse(dmg_box, "DMG Glow Left", 64, 80, 140, 140, fills=[solid_fill("#6366F1", 0.16)])
    b.ellipse(dmg_box, "DMG Glow Right", 290, 80, 140, 140, fills=[solid_fill("#10B981", 0.14)])
    b.text(dmg_box, "DMG Title", 20, 20, 455, 22, "Install Clippy", 15, "Bold", "#F5F5F7", align_h="center")
    b.text(dmg_box, "DMG Sub", 20, 44, 455, 16, "Drag Clippy into Applications to install", 11, "Regular", "#9CA3AF", align_h="center")
    b.rect(dmg_box, "App Drop Slot", 78, 92, 112, 112, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#818CF8", 0.45)], radius=24)
    b.rect(dmg_box, "Apps Drop Slot", 305, 92, 112, 112, fills=[solid_fill("#FFFFFF", 0.04)], strokes=[solid_fill("#34D399", 0.4)], radius=24)
    b.vector(dmg_box, "Install Arrow", 216, 148, 62, 20, [(0, 10), (54, 10), (42, 0), (54, 10), (42, 20)], strokes=[solid_fill("#A5B4FC")], stroke_w=2.8)
    b.text(dmg_box, "App Lbl", 78, 214, 112, 16, "Clippy.app", 11, "SemiBold", "#E5E7EB", align_h="center")
    b.text(dmg_box, "Apps Lbl", 305, 214, 112, 16, "Applications", 11, "SemiBold", "#E5E7EB", align_h="center")

    # GitHub Hero Banner Preview (right + wide)
    banner_box = b.frame(
        ab5,
        "GitHub README Banner Preview (1280x640)",
        563,
        116,
        513,
        300,
        fills=[linear_gradient([(0.0, "#0A0B12", 1.0), (1.0, "#121324", 1.0)])],
        strokes=[solid_fill("#FFFFFF", 0.14)],
        radius=18,
        effects=[drop_shadow("#000000", 0.45, (0, 14), 30)],
    )
    b.ellipse(banner_box, "Banner Glow", 280, -30, 260, 260, fills=[solid_fill("#6366F1", 0.24)])
    b.text(banner_box, "Badge", 28, 36, 150, 18, "RUST + TAURI V2", 10, "Bold", "#818CF8")
    b.text(banner_box, "Hero H1", 28, 60, 210, 54, "Clippy", 28, "Bold", "#FFFFFF")
    b.text(banner_box, "Hero Copy", 28, 98, 200, 48, "Tactile macOS clipboard manager with spring physics.", 11.5, "Regular", "#9CA3AF")
    for f_i, f_txt in enumerate(["⇧⌘V", "SQLite", "Privacy Guard"]):
        b.rect(banner_box, f"Tag {f_i}", 28 + f_i * 64, 160, 58, 22, fills=[solid_fill("#FFFFFF", 0.07)], strokes=[solid_fill("#FFFFFF", 0.12)], radius=7)
        b.text(banner_box, f"TagTxt {f_i}", 28 + f_i * 64, 164, 58, 14, f_txt, 9.5, "Medium", "#E5E7EB", align_h="center")
    # Floating app mockup inside banner
    b.rect(banner_box, "Mock Window", 242, 46, 242, 206, fills=[solid_fill("#141520", 0.96)], strokes=[solid_fill("#FFFFFF", 0.18)], radius=14)
    b.rect(banner_box, "Mock Highlight", 254, 102, 218, 34, fills=[solid_fill("#6366F1", 0.25)], strokes=[solid_fill("#818CF8", 0.45)], radius=8)
    b.rect(banner_box, "Mock Row 2", 254, 144, 218, 30, fills=[solid_fill("#FFFFFF", 0.04)], radius=8)
    b.rect(banner_box, "Mock Row 3", 254, 182, 218, 30, fills=[solid_fill("#FFFFFF", 0.04)], radius=8)

    # Spec strip at bottom of Artboard 5
    spec_strip = b.frame(
        ab5,
        "Export Asset Checklist",
        44,
        444,
        1032,
        192,
        fills=[solid_fill("#14141D", 0.92)],
        strokes=[solid_fill("#FFFFFF", 0.1)],
        radius=18,
    )
    b.text(spec_strip, "Spec Header", 24, 20, 320, 20, "EXPORTED PACKAGING & REPO ASSETS", 11, "SemiBold", "#9CA3AF")
    for s_i, (s_file, s_dim, s_desc, s_acc) in enumerate([
        ("design/dmg-background.png", "660 × 400 px", "Bundled in tauri.conf.json → bundle.macOS.dmg", "#6366F1"),
        ("design/dmg-background@2x.png", "1320 × 800 px", "Retina @2x macOS DMG installer backdrop", "#38BDF8"),
        ("design/github-banner.png", "1280 × 640 px", "Hero showcase banner embedded in README.md", "#10B981"),
    ]):
        sx = 24 + s_i * 336
        b.rect(spec_strip, f"Spec Card {s_i}", sx, 56, 312, 112, fills=[solid_fill("#0D0D14")], strokes=[solid_fill(s_acc, 0.28)], radius=14)
        b.text(spec_strip, "File", sx + 18, 74, 276, 18, s_file, 12.5, "SemiBold", "#F5F5F7")
        b.text(spec_strip, "Dim", sx + 18, 98, 160, 16, s_dim, 11.5, "Bold", s_acc)
        b.text(spec_strip, "Desc", sx + 18, 122, 276, 32, s_desc, 11, "Regular", "#9CA3AF")

    return b.build_document()


# ---------------------------------------------------------------------------
# Pure-Python PNG encoder + 4x supersampled monochrome macOS tray icons
# ---------------------------------------------------------------------------

def encode_rgba_png(width: int, height: int, pixels: bytearray) -> bytes:
    """Encode raw RGBA bytearray (row-major) into a valid PNG."""
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        start = y * stride
        raw.extend(pixels[start : start + stride])

    compressed = zlib.compress(bytes(raw), level=9)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )


def dist_point_to_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def sdf_rounded_box(px: float, py: float, cx: float, cy: float, half_w: float, half_h: float, r: float) -> float:
    qx = abs(px - cx) - (half_w - r)
    qy = abs(py - cy) - (half_h - r)
    outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
    inside = min(max(qx, qy), 0.0)
    return outside + inside - r


def render_tray_icon_png(variant: str) -> bytes:
    """Render 32x32@2x monochrome black-alpha template PNG with 4x supersampling."""
    out_size = 32
    ss = 4
    hi_size = out_size * ss  # 128x128 virtual space mapped to 32x32 coordinates
    alpha_grid = [[0.0] * hi_size for _ in range(hi_size)]

    for sy in range(hi_size):
        y = (sy + 0.5) / ss
        for sx in range(hi_size):
            x = (sx + 0.5) / ss

            # Clipboard rounded rectangle outline: center (15.5, 17.5), half (9.5, 10.5), r=3.4
            d_box = sdf_rounded_box(x, y, 15.5, 17.5, 9.5, 10.5, 3.4)
            # Leave opening at top clasp area
            in_clasp_gap = (10.2 <= x <= 20.8) and (y < 9.6)
            on_outline = (abs(d_box) <= 1.25) and not in_clasp_gap

            # Clasp pill at top: center (15.5, 6.8), half (4.7, 2.1), r=1.8
            d_clasp = sdf_rounded_box(x, y, 15.5, 6.8, 4.7, 2.1, 1.8)
            on_clasp = d_clasp <= 0.0

            # Two crisp inner lines
            d_line1 = sdf_rounded_box(x, y, 15.5, 15.0, 4.6, 1.05, 1.0)
            d_line2 = sdf_rounded_box(x, y, 14.0, 20.2, 3.1, 1.05, 1.0)
            on_lines = (d_line1 <= 0.0) or (d_line2 <= 0.0)

            on_icon = on_outline or on_clasp or on_lines

            if variant == "captured":
                # Clean circular halo cutout around top-right sparkle at (24.5, 7.2)
                d_spark_center = math.hypot(x - 24.5, y - 7.2)
                if d_spark_center < 5.6:
                    on_icon = False
                # 4-point diamond star SDF approximation around (24.5, 7.2)
                dx = abs(x - 24.5)
                dy = abs(y - 7.2)
                star_val = (dx ** 0.55) + (dy ** 0.55)
                if star_val <= (4.3 ** 0.55):
                    on_icon = True

            elif variant == "pinned":
                # Cutout around bottom-right pin badge at (24.2, 24.2)
                d_pin_center = math.hypot(x - 24.2, y - 24.2)
                if d_pin_center < 5.6:
                    on_icon = False
                # Solid pin head circle + angled needle
                if d_pin_center <= 3.7:
                    on_icon = True
                if dist_point_to_segment(x, y, 22.0, 26.4, 19.2, 29.2) <= 1.05:
                    on_icon = True

            alpha_grid[sy][sx] = 1.0 if on_icon else 0.0

    pixels = bytearray(out_size * out_size * 4)
    for oy in range(out_size):
        for ox in range(out_size):
            total = 0.0
            for dy in range(ss):
                row = alpha_grid[oy * ss + dy]
                for dx in range(ss):
                    total += row[ox * ss + dx]
            a = int(round((total / (ss * ss)) * 255.0))
            idx = (oy * out_size + ox) * 4
            # Pure black RGB with alpha (Apple HIG macOS Template image)
            pixels[idx] = 0
            pixels[idx + 1] = 0
            pixels[idx + 2] = 0
            pixels[idx + 3] = max(0, min(255, a))

    return encode_rgba_png(out_size, out_size, pixels)


def render_figcraft_thumbnail() -> bytes:
    """Render a clean 640x360 dark-obsidian thumbnail preview for design.figcraft."""
    w, h = 640, 360
    pixels = bytearray(w * h * 4)

    # Background #09090D
    for i in range(0, len(pixels), 4):
        pixels[i] = 9
        pixels[i + 1] = 9
        pixels[i + 2] = 13
        pixels[i + 3] = 255

    def fill_rect(x0: int, y0: int, rw: int, rh: int, r: int, g: int, b: int) -> None:
        for y in range(max(0, y0), min(h, y0 + rh)):
            for x in range(max(0, x0), min(w, x0 + rw)):
                idx = (y * w + x) * 4
                pixels[idx] = r
                pixels[idx + 1] = g
                pixels[idx + 2] = b
                pixels[idx + 3] = 255

    # Left column: Landing Page + Full Desktop App Screens
    fill_rect(28, 22, 310, 240, 16, 17, 26)
    fill_rect(54, 34, 258, 12, 34, 36, 52)
    fill_rect(108, 60, 150, 22, 235, 238, 245)
    fill_rect(74, 98, 218, 92, 99, 102, 241)
    fill_rect(54, 204, 124, 44, 24, 26, 38)
    fill_rect(190, 204, 122, 44, 16, 185, 129)

    fill_rect(28, 274, 310, 66, 14, 15, 24)
    fill_rect(44, 288, 132, 42, 99, 102, 241)
    fill_rect(190, 288, 132, 42, 56, 189, 248)

    # Right column: 5 Design System & Asset Artboards
    cards = [
        (360, 22, 252, 54, (20, 20, 29), (99, 102, 241)),
        (360, 86, 252, 54, (20, 20, 29), (56, 189, 248)),
        (360, 150, 252, 54, (20, 20, 29), (16, 185, 129)),
        (360, 214, 252, 62, (20, 20, 29), (245, 158, 11)),
        (360, 286, 252, 54, (20, 20, 29), (168, 85, 247)),
    ]
    for cx, cy, cw, ch, bg, acc in cards:
        fill_rect(cx, cy, cw, ch, *bg)
        fill_rect(cx + 12, cy + 12, 112, 8, 225, 228, 236)
        fill_rect(cx + 12, cy + 28, 168, 6, 110, 118, 134)
        fill_rect(cx + cw - 42, cy + 12, 28, 28, *acc)

    return encode_rgba_png(w, h, pixels)


def main() -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    for variant in ("idle", "captured", "pinned"):
        png_path = ICONS_DIR / f"tray-{variant}.png"
        png_path.write_bytes(render_tray_icon_png(variant))
        print(f"Wrote {png_path}")

    doc = build_clippy_figcraft()
    thumb = render_figcraft_thumbnail()

    with zipfile.ZipFile(FIGCRAFT_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("document.json", json.dumps(doc, indent=2))
        zf.writestr("thumbnail.png", thumb)

    print(f"Wrote {FIGCRAFT_PATH} ({FIGCRAFT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
