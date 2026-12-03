"""Shalav figure library for Manim Community Edition (spec section 11.4).

Every Claude-written figure starts with ``from shalav import *`` and defines
``class Figure(ShalavScene)``. This module re-exports ManimCE, numpy and math
and adds a theme-aware palette, Hebrew-capable text, layout safety and helpers
for circuits, timing diagrams, automata and trees.

The rules followed here come from the vendored skills in ``.claude/skills/``
(manimce-best-practices, 3brown1blue, manim-video, manim-composer).
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
from manim import *  # noqa: F401,F403  (re-exported to figures)
from manim import (
    DOWN, LEFT, ORIGIN, RIGHT, UP, Arc, Arrow, Brace, Circle, Create, CurvedArrow,
    DashedLine, DiGraph, Dot, Graph, Line, ManimColor, MathTex, Mobject, Polygon,
    Rectangle, Scene, Square, Tex, Text, MarkupText, VGroup, VMobject, Write,
    LaggedStart, config,
)

# --------------------------------------------------------------------------- theme

THEME = os.environ.get("SHALAV_THEME", "dark").strip().lower()
if THEME not in ("light", "dark"):
    THEME = "dark"

_PALETTES = {
    "light": dict(BG="#FFFFFF", FG="#0F172A", MUTED="#94A3B8", PRIMARY="#4F46E5",
                  SECONDARY="#0D9488", ACCENT="#D97706", GOOD="#059669", BAD="#E11D48",
                  HIGHLIGHT="#CA8A04"),
    "dark": dict(BG="#0F172A", FG="#E2E8F0", MUTED="#64748B", PRIMARY="#818CF8",
                 SECONDARY="#2DD4BF", ACCENT="#FBBF24", GOOD="#34D399", BAD="#FB7185",
                 HIGHLIGHT="#FDE047"),
}
_p = {k: ManimColor(v) for k, v in _PALETTES[THEME].items()}
BG, FG, MUTED = _p["BG"], _p["FG"], _p["MUTED"]
PRIMARY, SECONDARY, ACCENT = _p["PRIMARY"], _p["SECONDARY"], _p["ACCENT"]
GOOD, BAD, HIGHLIGHT = _p["GOOD"], _p["BAD"], _p["HIGHLIGHT"]

FONT = "Heebo"
RLM = "\u200f"
MAX_TOTAL_SECONDS = 40.0
SAFE_X, SAFE_Y = 6.2, 3.4

# Bundled font: <runtime>/fonts/Heebo.ttf, or SHALAV_FONT_DIR in development.
_font_dirs = [Path(__file__).with_name("fonts"), Path(os.environ.get("SHALAV_FONT_DIR", "."))]
for _d in _font_dirs:
    _f = _d / "Heebo.ttf"
    if _f.is_file():
        import manimpango

        manimpango.register_font(str(_f))
        break

# Default colors so nothing is drawn white-on-white in the light theme.
for _cls in (Text, MarkupText, MathTex, Tex):
    _cls.set_default(color=FG)
for _cls in (Line, DashedLine, Arrow, Circle, Square, Rectangle, Polygon, Arc, Dot):
    _cls.set_default(color=FG)
VMobject.set_default(color=FG)


class FigureTooLong(Exception):
    """Total animation time exceeded MAX_TOTAL_SECONDS."""


class ShalavScene(Scene):
    """Base class of every figure: theme background and a total-time guard."""

    def setup(self):
        self.camera.background_color = BG

    def _check_time(self):
        if self.renderer.time > MAX_TOTAL_SECONDS:
            raise FigureTooLong(
                f"Total animation time {self.renderer.time:.1f}s exceeds {MAX_TOTAL_SECONDS:.0f}s"
            )

    def play(self, *args, **kwargs):
        super().play(*args, **kwargs)
        self._check_time()

    def wait(self, *args, **kwargs):
        super().wait(*args, **kwargs)
        self._check_time()


# --------------------------------------------------------------------------- text

def HText(text: str, size: float = 32, color=None, **kw) -> Text:
    """Prose in any language (Hebrew included), set in Heebo. Never use MathTex for Hebrew."""
    if any("\u0590" <= ch <= "\u05FF" for ch in text) and not text.startswith(RLM):
        text = RLM + text  # paragraph direction RTL even when the line starts with Latin/digits
    return Text(text, font=FONT, font_size=size, color=color or FG, **kw)


def math_label(tex: str, size: float = 36, color=None, **kw) -> MathTex:
    return MathTex(tex, font_size=size, color=color or FG, **kw)


def safe_frame(mob: Mobject, margin: float = 0.4) -> Mobject:
    """Scale down and shift ``mob`` so it lies inside the frame minus ``margin``."""
    max_w = config.frame_width - 2 * margin
    max_h = config.frame_height - 2 * margin
    if mob.width > max_w:
        mob.scale_to_fit_width(max_w)
    if mob.height > max_h:
        mob.scale_to_fit_height(max_h)
    half_w, half_h = max_w / 2, max_h / 2
    dx = dy = 0.0
    if mob.get_right()[0] > half_w:
        dx = half_w - mob.get_right()[0]
    elif mob.get_left()[0] < -half_w:
        dx = -half_w - mob.get_left()[0]
    if mob.get_top()[1] > half_h:
        dy = half_h - mob.get_top()[1]
    elif mob.get_bottom()[1] < -half_h:
        dy = -half_h - mob.get_bottom()[1]
    mob.shift(np.array([dx, dy, 0.0]))
    return mob


# --------------------------------------------------------------------------- crash-safe wrappers
# Adapted from the 3brown1blue skill's scripts/safe_manim.py gotchas.

def brace_label(mob: Mobject, tex: str, direction=DOWN, size: float = 32, color=None) -> VGroup:
    """Brace + label without Brace.get_text(font_size=...) (which crashes)."""
    brace = Brace(mob, direction=direction, color=color or MUTED)
    label = math_label(tex, size=size, color=color or FG)
    brace.put_at_tip(label)
    return VGroup(brace, label)


def safe_arrow(start, end, color=None, buff: float = 0.1, **kw) -> Arrow:
    """Arrow with a plain color (interpolated colors crash Arrow tips)."""
    return Arrow(start, end, color=color or FG, buff=buff, **kw)


def lagged_write(group, lag_ratio: float = 0.2, **kw) -> LaggedStart:
    """Use instead of LaggedStartMap(Write, group), which crashes."""
    return LaggedStart(*[Write(m) for m in group], lag_ratio=lag_ratio, **kw)


# --------------------------------------------------------------------------- circuits
# Components are drawn horizontally, centered at ORIGIN, 1.6 units long, and
# expose .terminals = (left_point, right_point). Rotate/move them as usual;
# call .get_terminals() after moving to read the current points.

_LEAD = 0.4


class Component(VGroup):
    def __init__(self, *parts, label: str | None = None, label_dir=UP, **kw):
        super().__init__(*parts, **kw)
        self._a = Dot(LEFT * 0.8, radius=0.001, fill_opacity=0, stroke_opacity=0)
        self._b = Dot(RIGHT * 0.8, radius=0.001, fill_opacity=0, stroke_opacity=0)
        self.add(self._a, self._b)
        if label:
            lab = math_label(label, size=30)
            lab.next_to(VGroup(*parts), label_dir, buff=0.15)
            self.add(lab)

    def get_terminals(self):
        return self._a.get_center(), self._b.get_center()

    @property
    def terminals(self):
        return self.get_terminals()


def _leads(inner_half: float):
    return [Line(LEFT * 0.8, LEFT * inner_half), Line(RIGHT * inner_half, RIGHT * 0.8)]


def resistor(label: str | None = None, color=None) -> Component:
    c = color or FG
    pts = [LEFT * 0.4]
    for i in range(6):
        pts.append(np.array([-0.4 + (i + 0.5) * (0.8 / 6), 0.18 * (1 if i % 2 == 0 else -1), 0]))
    pts.append(RIGHT * 0.4)
    zig = VMobject(color=c).set_points_as_corners(pts)
    return Component(*_leads(0.4), zig, label=label).set_color(c)


def capacitor(label: str | None = None, color=None) -> Component:
    c = color or FG
    plates = [Line(UP * 0.3 + LEFT * 0.08, DOWN * 0.3 + LEFT * 0.08),
              Line(UP * 0.3 + RIGHT * 0.08, DOWN * 0.3 + RIGHT * 0.08)]
    return Component(*_leads(0.08), *plates, label=label).set_color(c)


def inductor(label: str | None = None, color=None) -> Component:
    c = color or FG
    loops = [Arc(radius=0.1, start_angle=PI, angle=-PI).move_to(LEFT * 0.3 + RIGHT * 0.2 * i + UP * 0.05)
             for i in range(4)]
    return Component(*_leads(0.4), *loops, label=label).set_color(c)


def voltage_source(label: str | None = None, color=None) -> Component:
    c = color or FG
    circ = Circle(radius=0.3)
    plus = MathTex("+", font_size=28).move_to(LEFT * 0.14)
    minus = MathTex("-", font_size=28).move_to(RIGHT * 0.14)
    return Component(*_leads(0.3), circ, plus, minus, label=label).set_color(c)


def current_source(label: str | None = None, color=None) -> Component:
    c = color or FG
    circ = Circle(radius=0.3)
    arr = Arrow(LEFT * 0.2, RIGHT * 0.2, buff=0, stroke_width=3, max_tip_length_to_length_ratio=0.4)
    return Component(*_leads(0.3), circ, arr, label=label).set_color(c)


def switch(label: str | None = None, closed: bool = False, color=None) -> Component:
    c = color or FG
    blade = Line(LEFT * 0.3, RIGHT * 0.3 if closed else RIGHT * 0.25 + UP * 0.3)
    dots = [Dot(LEFT * 0.3, radius=0.04), Dot(RIGHT * 0.3, radius=0.04)]
    return Component(*_leads(0.3), blade, *dots, label=label).set_color(c)


def diode(label: str | None = None, color=None) -> Component:
    c = color or FG
    tri = Polygon(LEFT * 0.2 + UP * 0.2, LEFT * 0.2 + DOWN * 0.2, RIGHT * 0.15)
    bar = Line(RIGHT * 0.15 + UP * 0.2, RIGHT * 0.15 + DOWN * 0.2)
    return Component(Line(LEFT * 0.8, LEFT * 0.2), Line(RIGHT * 0.15, RIGHT * 0.8), tri, bar,
                     label=label).set_color(c)


def ground(color=None) -> VGroup:
    c = color or FG
    g = VGroup(Line(UP * 0.3, ORIGIN),
               Line(LEFT * 0.25, RIGHT * 0.25),
               Line(LEFT * 0.16 + DOWN * 0.08, RIGHT * 0.16 + DOWN * 0.08),
               Line(LEFT * 0.07 + DOWN * 0.16, RIGHT * 0.07 + DOWN * 0.16)).set_color(c)
    g.terminal = g[0].get_start
    return g


def node_dot(point, color=None) -> Dot:
    return Dot(point, radius=0.06, color=color or FG)


class OpAmp(VGroup):
    def __init__(self, color=None):
        c = color or FG
        tri = Polygon(LEFT * 0.6 + UP * 0.7, LEFT * 0.6 + DOWN * 0.7, RIGHT * 0.7).set_color(c)
        m = MathTex("-", font_size=28, color=c).move_to(LEFT * 0.4 + UP * 0.35)
        p = MathTex("+", font_size=28, color=c).move_to(LEFT * 0.4 + DOWN * 0.35)
        super().__init__(tri, m, p)
        self._minus = Dot(LEFT * 0.6 + UP * 0.35, radius=0.001, fill_opacity=0)
        self._plus = Dot(LEFT * 0.6 + DOWN * 0.35, radius=0.001, fill_opacity=0)
        self._out = Dot(RIGHT * 0.7, radius=0.001, fill_opacity=0)
        self.add(self._minus, self._plus, self._out)

    @property
    def minus(self):
        return self._minus.get_center()

    @property
    def plus(self):
        return self._plus.get_center()

    @property
    def out(self):
        return self._out.get_center()


def opamp(color=None) -> OpAmp:
    return OpAmp(color)


def wire(p, q, *via, color=None) -> VMobject:
    """Polyline p -> via... -> q. With no via points it routes orthogonally (horizontal first)."""
    p, q = np.array(p, dtype=float), np.array(q, dtype=float)
    pts = [p, *[np.array(v, dtype=float) for v in via], q]
    if not via and p[0] != q[0] and p[1] != q[1]:
        pts = [p, np.array([q[0], p[1], 0.0]), q]
    return VMobject(color=color or FG, stroke_width=3).set_points_as_corners(pts)


# --------------------------------------------------------------------------- timing diagrams

def timing_diagram(signals: dict, clock: bool = False, cell: float = 0.5,
                   bus_labels: dict | None = None, height: float = 0.4) -> VGroup:
    """WaveDrom-like rows. Wave chars: '0', '1', 'x' (unknown), '.' (repeat), '=' (bus value).

    bus_labels maps a signal name to the labels of its '=' cells, in order.
    With clock=True a 'clk' row (one period per cell) is drawn first.
    """
    rows = VGroup()
    items = list(signals.items())
    if clock:
        n = max((len(w) for _, w in items), default=4)
        items = [("clk", "P" * n)] + items
    bus_labels = bus_labels or {}
    for r, (name, wave) in enumerate(items):
        y = -r * (height + 0.45)
        row = VGroup()
        row.add(math_label(r"\mathrm{" + name + "}", size=34).move_to([-0.6, y + height / 2, 0]).align_to(
            [-0.3, 0, 0], RIGHT))
        level, x = None, 0.0
        labels = list(bus_labels.get(name, []))
        for ch in wave:
            if ch == ".":
                ch = level if level is not None else "x"
            x0, x1 = x, x + cell
            if ch == "P":
                pts = [[x0, y, 0], [x0, y + height, 0], [x0 + cell / 2, y + height, 0],
                       [x0 + cell / 2, y, 0], [x1, y, 0]]
                row.add(VMobject(color=FG, stroke_width=3).set_points_as_corners([np.array(p) for p in pts]))
            elif ch in "01":
                h = y + (height if ch == "1" else 0)
                if level in ("0", "1") and level != ch:
                    row.add(Line([x0, y, 0], [x0, y + height, 0], color=FG, stroke_width=3))
                row.add(Line([x0, h, 0], [x1, h, 0], color=FG, stroke_width=3))
            elif ch == "=":
                box = Polygon([x0 + 0.05, y + height / 2, 0], [x0 + 0.12, y + height, 0],
                              [x1 - 0.05, y + height, 0], [x1, y + height / 2, 0],
                              [x1 - 0.05, y, 0], [x0 + 0.12, y, 0], color=PRIMARY, stroke_width=3)
                row.add(box)
                if labels:
                    row.add(math_label(labels.pop(0), size=22).move_to(box))
            else:  # 'x'
                rect = Rectangle(width=cell, height=height, color=MUTED, stroke_width=2,
                                 fill_color=MUTED, fill_opacity=0.25).move_to([(x0 + x1) / 2, y + height / 2, 0])
                row.add(rect)
            level = ch if ch != "P" else level
            x = x1
        rows.add(row)
    rows.move_to(ORIGIN)
    return rows


# --------------------------------------------------------------------------- automata and trees

def _node(label, radius=0.38, size=32, double=False, color=None):
    c = color or FG
    g = VGroup(Circle(radius=radius, color=c, stroke_width=3, fill_color=BG, fill_opacity=1),
               math_label(str(label), size=size, color=c))
    if double:
        g.add(Circle(radius=radius * 0.8, color=c, stroke_width=3))
    return g


def _edge_between(a: Mobject, b: Mobject, radius: float, arrow: bool, color=None):
    p, q = a.get_center(), b.get_center()
    d = q - p
    n = np.linalg.norm(d)
    u = d / n if n else RIGHT
    start, end = p + u * radius, q - u * radius
    if arrow:
        return Arrow(start, end, buff=0, color=color or FG, stroke_width=3,
                     max_tip_length_to_length_ratio=0.12, tip_length=0.2)
    return Line(start, end, color=color or MUTED, stroke_width=3)


def tree(edges, root, labels=None, level_gap: float = 1.5, leaf_gap: float = 1.2,
         radius: float = 0.38) -> VGroup:
    """Rooted tree drawn top-down. Children keep the order of ``edges`` (left to right),
    so for a binary tree list the left child's edge before the right child's.
    Returns VGroup(edges_group, nodes_group); nodes_group.nodes maps vertex -> node."""
    children: dict = {}
    for a, b in edges:
        children.setdefault(a, []).append(b)
    labels = labels or {}
    pos: dict = {}
    next_x = [0.0]

    def place(v, depth):
        kids = children.get(v, [])
        for k in kids:
            place(k, depth + 1)
        if kids:
            x = (pos[kids[0]][0] + pos[kids[-1]][0]) / 2
        else:
            x = next_x[0]
            next_x[0] += leaf_gap
        pos[v] = np.array([x, -depth * level_gap, 0.0])

    place(root, 0)
    nodes = {v: _node(labels.get(v, v), radius).move_to(pos[v]) for v in pos}
    edge_group = VGroup(*[_edge_between(nodes[a], nodes[b], radius, arrow=False) for a, b in edges])
    node_group = VGroup(*nodes.values())
    node_group.nodes = nodes
    out = VGroup(edge_group, node_group)
    out.move_to(ORIGIN)
    return out


def automaton(states, start, accepting=(), transitions=None, positions=None,
              spacing: float = 3.0, radius: float = 0.45) -> VGroup:
    """Finite automaton. transitions: {(src, dst): "label"}; src == dst draws a self-loop above.
    States are placed left to right in the given order unless ``positions`` ({state: [x, y]})
    is given. A pair of opposite transitions is drawn as two arcs."""
    transitions = transitions or {}
    states = list(states)
    if positions is None:
        positions = {s: [i * spacing, 0] for i, s in enumerate(states)}
    nodes = {s: _node(s, radius, size=34, double=s in accepting).move_to([*positions[s], 0]) for s in states}
    parts = VGroup()
    for (a, b), lab in transitions.items():
        if a == b:
            v = nodes[a]
            top = v.get_center() + UP * radius
            loop = CurvedArrow(top + LEFT * 0.22, top + RIGHT * 0.22, angle=-1.6 * PI, color=FG,
                               stroke_width=3, tip_length=0.16)
            parts.add(loop, math_label(lab, size=30).next_to(loop, UP, buff=0.08))
            continue
        p, q = nodes[a].get_center(), nodes[b].get_center()
        u = (q - p) / np.linalg.norm(q - p)
        bend = 0.5 if (b, a) in transitions else 0.0
        if bend:
            normal = _rot(u, PI / 2)
            s_pt = p + _rot(u, 0.45) * radius
            e_pt = q + _rot(-u, -0.45) * radius
            edge = CurvedArrow(s_pt, e_pt, angle=-bend, color=FG, stroke_width=3, tip_length=0.18)
            lab_pt = edge.point_from_proportion(0.5) + normal * 0.3
        else:
            edge = _edge_between(nodes[a], nodes[b], radius, arrow=True)
            lab_pt = edge.get_center() + _rot(u, PI / 2) * 0.3
        parts.add(edge, math_label(lab, size=30).move_to(lab_pt))
    sv = nodes[start]
    parts.add(Arrow(sv.get_center() + LEFT * (radius + 1.0), sv.get_center() + LEFT * radius,
                    buff=0, color=FG, stroke_width=3, max_tip_length_to_length_ratio=0.25))
    out = VGroup(parts, *nodes.values())
    out.nodes = nodes
    out.move_to(ORIGIN)
    return out


def _rot(v, angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1], 0.0])


# Star-export everything public, including the re-exported manim names.
__all__ = [n for n in dir() if not n.startswith("_")]
