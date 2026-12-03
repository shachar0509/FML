# Shalav — notes for Claude Code

The product spec is `Shalav — Product & Technical Specification v1.md` (single source of truth).

## Figures = Manim (ManimCE)

All figures in Shalav are Manim Community Edition scenes (spec section 11.3–11.6).
Mermaid, function-plot, JSXGraph, WaveDrom and inline SVG are not used anywhere.

Vendored open-source skills in `.claude/skills/` (see `THIRD_PARTY.md`) apply to all
Manim work in this repo:

- `manim-composer`: plan a figure or explainer before coding (narrative, scene list).
- `3brown1blue` (skill name `manim`) and `manim-video`: 3Blue1Brown visual conventions,
  pacing, layout, crash gotchas, scene planning, audit/render scripts.
- `manimce-best-practices`: ManimCE API rules (scenes, mobjects, animations, LaTeX, axes).

Shalav-specific rules override the skills where they conflict:

1. Use ManimCE only (`from manim import *`), never ManimGL (`manimlib`), even though
   some skill files show ManimGL examples.
2. Figure code that the app renders must follow the `{{FIGURE_RULES}}` contract in
   spec 11.6: `from shalav import *`, exactly one `class Figure(ShalavScene)`, palette
   names (`FG`, `MUTED`, `PRIMARY`, …) instead of hex/`BLUE`, `HText` for all prose
   (Hebrew included), no files/sound/config/camera, ≤ 30 s of animation.
3. No voiceover, Remotion, ManimGL interactivity or multi-scene concatenation in the
   app; those parts of the skills are for standalone videos only.
4. When you change `manim-runtime/shalav.py` or `shalav_runner.py`, keep spec 11.4 in
   sync and run the golden tests:

   ```bash
   pytest manim-runtime/test_runner.py                         # validator only
   SHALAV_RENDER_TESTS=1 SHALAV_FONT_DIR=<dir with Heebo.ttf> \
     pytest manim-runtime/test_runner.py                       # also renders, both themes
   ```

5. Look at rendered output before calling a figure done (extract the poster PNG and
   view it): check overlap, frame edges, right-to-left Hebrew, and both themes.
6. Do not edit vendored skill files; update them from upstream and bump the commit in
   `.claude/skills/THIRD_PARTY.md`.
