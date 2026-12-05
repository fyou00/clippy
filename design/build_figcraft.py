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
    # ARTBOARD 1: Menu Bar & System Tray Icons (1120 x 520)
    # ------------------------------------------------------------------
    ab1 = b.frame(
        1,
        "01 — Menu Bar & System Tray Icons",
        0,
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
        0,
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
        0,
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
        0,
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
        0,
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

    # 5 miniature artboard cards across thumbnail
    cards = [
        (28, 56, 108, 248, (20, 20, 29), (99, 102, 241)),
        (147, 56, 108, 248, (20, 20, 29), (56, 189, 248)),
        (266, 56, 108, 248, (20, 20, 29), (16, 185, 129)),
        (385, 56, 108, 248, (20, 20, 29), (245, 158, 11)),
        (504, 56, 108, 248, (20, 20, 29), (168, 85, 247)),
    ]
    for cx, cy, cw, ch, bg, acc in cards:
        fill_rect(cx, cy, cw, ch, *bg)
        fill_rect(cx + 12, cy + 16, 68, 8, 225, 228, 236)
        fill_rect(cx + 12, cy + 32, 84, 5, 110, 118, 134)
        fill_rect(cx + 12, cy + 54, 84, 124, 13, 13, 20)
        fill_rect(cx + 32, cy + 86, 44, 58, *acc)
        fill_rect(cx + 12, cy + 196, 84, 24, 34, 36, 48)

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
