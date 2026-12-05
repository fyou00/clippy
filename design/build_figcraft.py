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

    # 3 miniature artboard cards across thumbnail
    cards = [
        (36, 46, 176, 268, (20, 20, 29), (99, 102, 241)),
        (232, 46, 176, 268, (20, 20, 29), (56, 189, 248)),
        (428, 46, 176, 268, (20, 20, 29), (16, 185, 129)),
    ]
    for cx, cy, cw, ch, bg, acc in cards:
        fill_rect(cx, cy, cw, ch, *bg)
        fill_rect(cx + 16, cy + 18, 96, 10, 225, 228, 236)
        fill_rect(cx + 16, cy + 36, 144, 6, 110, 118, 134)
        fill_rect(cx + 16, cy + 62, 144, 142, 13, 13, 20)
        fill_rect(cx + 58, cy + 98, 60, 68, *acc)
        fill_rect(cx + 16, cy + 222, 66, 22, 34, 36, 48)
        fill_rect(cx + 94, cy + 222, 66, 22, 34, 36, 48)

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
