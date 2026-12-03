# manim-runtime

Reference implementation of the Shalav figure runtime (spec 11.4–11.5).

- `shalav.py` — imported by every figure: `ShalavScene`, theme palette, `HText`
  (Hebrew, right-to-left), `math_label`, `safe_frame`, circuit helpers, `timing_diagram`,
  `automaton`, `tree`, crash-safe wrappers.
- `shalav_runner.py` — the only entry point the app runs: AST allowlist, guarded
  attribute access, restricted built-ins, fixed render settings, one JSON line of output.
- `golden/ok/` — scenes that must validate and render in both themes.
- `golden/reject/` — one file per forbidden construct; each must fail validation
  without running.
- `test_runner.py` — pytest suite over the golden files.

## Local development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -U pip setuptools wheel && pip install manim pytest
# Linux also needs: libpango1.0-dev pkg-config and a TeX distribution (texlive-latex-extra, dvisvgm)
mkdir -p fonts && curl -L -o fonts/Heebo.ttf \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/heebo/Heebo%5Bwght%5D.ttf"

pytest manim-runtime/test_runner.py
SHALAV_RENDER_TESTS=1 SHALAV_FONT_DIR=$PWD/fonts pytest manim-runtime/test_runner.py

# Render one figure
python -I -X utf8 manim-runtime/shalav_runner.py manim-runtime/golden/ok/rc_circuit.py \
  --theme light --out /tmp/fig
```

`fonts/` is not committed; the runtime pack build (CI, spec 17.2) downloads Heebo
(SIL Open Font License) into the pack.
