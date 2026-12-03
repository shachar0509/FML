"""Sandboxed entry point for rendering one Claude-written figure (spec 11.4).

Usage:
    python -I -X utf8 shalav_runner.py <figure.py> --theme light|dark --out <dir>
    python -I -X utf8 shalav_runner.py --validate <figure.py>     # validate only
    python -I -X utf8 shalav_runner.py --selftest --out <dir>

Prints exactly one JSON line on stdout.

Security model: figure code is untrusted. It is (1) validated against an AST
allowlist, (2) rewritten so every attribute access goes through a guard that
refuses modules outside an allowlist and dangerous names, and (3) executed with
restricted builtins. The Rust caller adds process-level limits (timeout,
cleared environment, job directory as cwd).
"""

from __future__ import annotations

import argparse
import ast
import builtins
import contextlib
import io
import json
import math
import os
import re
import sys
import traceback
import types
from pathlib import Path

# -I (isolated mode) does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

MAX_CODE_CHARS = 12_000
MAX_STR_LITERAL = 2_000

ALLOWED_IMPORTS = {
    ("from", "shalav", "*"),
    ("import", "numpy", "np"),
    ("import", "math", None),
}

BLOCKED_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "hasattr", "input", "breakpoint", "help", "exit", "quit",
    "memoryview", "type", "super", "object", "classmethod", "staticmethod", "property",
    "config", "tempconfig", "ImageMobject", "SVGMobject", "Code", "VideoMobject",
    "add_sound", "os", "sys", "subprocess", "shutil", "pathlib", "Path", "io", "importlib",
    "builtins", "ctypes", "socket", "dir", "id", "format",
}

# Attribute names refused even when reached through allowed objects.
BLOCKED_ATTRS = {
    # file / process access
    "load", "loads", "save", "savez", "savez_compressed", "loadtxt", "savetxt", "genfromtxt",
    "fromfile", "tofile", "memmap", "fromregex", "dump", "dumps", "DataSource", "ctypeslib",
    "lib", "testing", "f2py", "distutils", "show_config", "add_sound", "save_image",
    "renderer", "file_writer", "camera", "render", "write_to_movie", "open", "system",
    "popen", "environ", "modules", "import_module", "config", "format", "format_map",
    "mro", "f_globals", "f_locals", "f_back", "gi_frame", "gi_code", "cr_frame", "co_code",
    "tb_frame", "func_globals",
}

ALLOWED_MODULES = {"math", "numpy", "numpy.linalg", "numpy.random", "numpy.fft",
                   "manim.utils.rate_functions"}

TEX_BLOCKLIST = re.compile(
    r"\\(input|include|InputIfFileExists|openin|openout|read|readline|write|immediate|"
    r"csname|catcode|def|edef|gdef|xdef|let|newcommand|renewcommand|providecommand|"
    r"usepackage|special|directlua|ShellEscape|jobname|endinput|scantokens)(?![A-Za-z])"
)

SAFE_BUILTINS = {
    name: getattr(builtins, name)
    for name in (
        "abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "float",
        "frozenset", "int", "isinstance", "len", "list", "map", "max", "min", "pow",
        "print", "range", "reversed", "round", "set", "slice", "sorted", "str", "sum",
        "tuple", "zip", "complex", "chr", "ord", "True", "False", "None",
        "Exception", "ValueError", "TypeError", "IndexError", "KeyError", "ZeroDivisionError",
        "ArithmeticError", "StopIteration", "__build_class__",
    )
    if hasattr(builtins, name)
}


class ValidationError(Exception):
    pass


# --------------------------------------------------------------------------- validation

def validate(code: str) -> ast.Module:
    if len(code) > MAX_CODE_CHARS:
        raise ValidationError(f"Code is longer than {MAX_CODE_CHARS} characters")
    try:
        tree = ast.parse(code, filename="figure.py")
    except SyntaxError as e:
        raise ValidationError(f"SyntaxError: {e}") from None

    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    if len(classes) != 1 or classes[0].name != "Figure":
        raise ValidationError("Define exactly one class, named Figure")
    bases = classes[0].bases
    if len(bases) != 1 or not (isinstance(bases[0], ast.Name) and bases[0].id == "ShalavScene"):
        raise ValidationError("Figure must derive from ShalavScene only")
    if classes[0].keywords or classes[0].decorator_list:
        raise ValidationError("Figure may not use class keywords or decorators")

    has_shalav_import = False
    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.Import):
            for a in node.names:
                if ("import", a.name, a.asname) not in ALLOWED_IMPORTS:
                    raise ValidationError(f"line {line}: import {a.name} is not allowed")
        elif isinstance(node, ast.ImportFrom):
            names = [(a.name, a.asname) for a in node.names]
            if node.module != "shalav" or names != [("*", None)] or node.level:
                raise ValidationError(f"line {line}: only 'from shalav import *' is allowed")
            has_shalav_import = True
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            raise ValidationError(f"line {line}: global/nonlocal is not allowed")
        elif isinstance(node, (ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith, ast.Await,
                               ast.Yield, ast.YieldFrom)):
            raise ValidationError(f"line {line}: async code and generators are not allowed")
        elif isinstance(node, ast.Name):
            _check_ident(node.id, line)
        elif isinstance(node, ast.Attribute):
            _check_ident(node.attr, line)
            if node.attr in BLOCKED_ATTRS:
                raise ValidationError(f"line {line}: attribute '{node.attr}' is not allowed")
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            _check_ident(node.name, line)
            if isinstance(node, ast.FunctionDef) and node.decorator_list:
                raise ValidationError(f"line {line}: decorators are not allowed")
        elif isinstance(node, ast.arg):
            _check_ident(node.arg, line)
        elif isinstance(node, ast.keyword) and node.arg:
            _check_ident(node.arg, line)
        elif isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            if isinstance(node.value, bytes):
                raise ValidationError(f"line {line}: bytes literals are not allowed")
            if len(node.value) > MAX_STR_LITERAL:
                raise ValidationError(f"line {line}: string literal too long")
            if TEX_BLOCKLIST.search(node.value):
                raise ValidationError(f"line {line}: this TeX command is not allowed")
    if not has_shalav_import:
        raise ValidationError("The first line must be: from shalav import *")
    return tree


def _check_ident(name: str, line) -> None:
    if name.startswith("_"):
        raise ValidationError(f"line {line}: names starting with '_' are not allowed")
    if name in BLOCKED_NAMES:
        raise ValidationError(f"line {line}: '{name}' is not allowed")


# --------------------------------------------------------------------------- guarded execution

def _guard_get(obj, name):
    if name.startswith("_") or name in BLOCKED_ATTRS:
        raise AttributeError(f"attribute '{name}' is not allowed")
    value = getattr(obj, name)
    if isinstance(value, types.ModuleType) and value.__name__ not in ALLOWED_MODULES:
        raise AttributeError(f"module '{value.__name__}' is not available in figures")
    return value


def _guard_set(obj, name, value):
    if name.startswith("_") or name in BLOCKED_ATTRS or isinstance(obj, (type, types.ModuleType)):
        raise AttributeError(f"setting '{name}' is not allowed")
    setattr(obj, name, value)
    return value


class _GuardAttributes(ast.NodeTransformer):
    """obj.name (load) -> _sg(obj, 'name'). Stores stay as attribute stores but are checked
    statically (validate) and the object type is checked at runtime via _ss for plain
    assignments `a.b = v`."""

    def visit_Attribute(self, node):
        self.generic_visit(node)
        if isinstance(node.ctx, ast.Load):
            return ast.copy_location(
                ast.Call(ast.Name("_sg", ast.Load()), [node.value, ast.Constant(node.attr)], []), node)
        return node

    def visit_Assign(self, node):
        self.generic_visit(node)
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Attribute):
            t = node.targets[0]
            call = ast.Call(ast.Name("_ss", ast.Load()), [t.value, ast.Constant(t.attr), node.value], [])
            return ast.copy_location(ast.Expr(call), node)
        for t in node.targets:
            if _has_attr_store(t):
                raise ValidationError(f"line {node.lineno}: use a plain 'a.b = value' to set attributes")
        return node

    def visit_AugAssign(self, node):
        if isinstance(node.target, ast.Attribute):
            raise ValidationError(f"line {node.lineno}: augmented attribute assignment is not allowed")
        self.generic_visit(node)
        return node

    def visit_AnnAssign(self, node):
        raise ValidationError(f"line {node.lineno}: annotated assignment is not allowed")

    def visit_Delete(self, node):
        if any(isinstance(t, ast.Attribute) for t in node.targets):
            raise ValidationError(f"line {node.lineno}: deleting attributes is not allowed")
        return node


def _has_attr_store(t):
    if isinstance(t, ast.Attribute):
        return True
    if isinstance(t, (ast.Tuple, ast.List)):
        return any(_has_attr_store(e) for e in t.elts)
    return False


def build_namespace():
    import shalav  # noqa: F401  (registers fonts, sets theme)

    ns = {}
    for k in shalav.__all__:
        v = getattr(shalav, k)
        if isinstance(v, types.ModuleType) and v.__name__ not in ALLOWED_MODULES:
            continue
        if k in BLOCKED_NAMES:
            continue
        ns[k] = v
    import numpy

    ns["np"] = numpy
    ns["math"] = math
    ns["__builtins__"] = dict(SAFE_BUILTINS)
    ns["__name__"] = "figure"
    ns["_sg"] = _guard_get
    ns["_ss"] = _guard_set
    return ns


def compile_figure(code: str):
    tree = validate(code)
    # Imports are satisfied by the prepared namespace; drop them.
    tree.body = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            raise ValidationError("imports must be at the top level")
    tree = _GuardAttributes().visit(tree)
    ast.fix_missing_locations(tree)
    return compile(tree, "figure.py", "exec")


def has_play(code: str) -> bool:
    tree = ast.parse(code)
    return any(isinstance(n, ast.Attribute) and n.attr == "play" for n in ast.walk(tree))


# --------------------------------------------------------------------------- rendering

def render(code: str, theme: str, out_dir: Path) -> dict:
    os.environ["SHALAV_THEME"] = theme
    try:
        compiled = compile_figure(code)
    except ValidationError as e:
        return {"ok": False, "stage": "validate", "error": str(e), "traceback": ""}

    still = not has_play(code)
    out_dir.mkdir(parents=True, exist_ok=True)
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            from manim import config, tempconfig

            ns = build_namespace()
            exec(compiled, ns)  # defines Figure (validated + guarded)
            figure_cls = ns["Figure"]
            settings = {
                "pixel_width": 1280, "pixel_height": 720, "frame_rate": 30,
                "media_dir": str(out_dir / "media"), "output_file": "figure",
                "disable_caching": True, "preview": False, "write_to_movie": not still,
                "save_last_frame": still, "format": "png" if still else "mp4",
                "verbosity": "ERROR", "progress_bar": "none",
            }
            with tempconfig(settings):
                scene = figure_cls()
                scene.render()
                duration = float(scene.renderer.time)
    except Exception as e:  # noqa: BLE001 - every failure is reported to the repair loop
        tb = traceback.format_exc().splitlines()[-40:]
        stage = "run"
        return {"ok": False, "stage": stage, "error": f"{type(e).__name__}: {e}",
                "traceback": "\n".join(tb)}

    files = []
    media = out_dir / "media"
    if still:
        pngs = sorted(media.rglob("*.png"), key=lambda p: p.stat().st_mtime)
        if not pngs:
            return {"ok": False, "stage": "render", "error": "No image was produced", "traceback": ""}
        poster = out_dir / "poster.png"
        pngs[-1].replace(poster)
        files.append(str(poster))
    else:
        mp4s = [p for p in media.rglob("*.mp4") if "partial_movie_files" not in p.parts]
        if not mp4s:
            return {"ok": False, "stage": "render", "error": "No video was produced", "traceback": ""}
        mp4 = out_dir / "figure.mp4"
        mp4s[0].replace(mp4)
        files.append(str(mp4))
        poster = out_dir / "poster.png"
        _extract_last_frame(mp4, poster)
        if poster.exists():
            files.append(str(poster))
    return {"ok": True, "kind": "still" if still else "animation",
            "durationSec": round(duration, 3), "files": files}


def _extract_last_frame(mp4: Path, png: Path) -> None:
    import av
    from PIL import Image  # noqa: F401  (pulled in by manim)

    last = None
    with av.open(str(mp4)) as c:
        for frame in c.decode(video=0):
            last = frame
    if last is not None:
        last.to_image().save(png)


SELFTEST = r'''from shalav import *

class Figure(ShalavScene):
    def construct(self):
        title = HText("בדיקה עצמית", size=40).to_edge(UP)
        eq = math_label(r"\int_0^1 x^2\,dx = \frac{1}{3}")
        r = resistor(label="R")
        row = VGroup(eq, r).arrange(RIGHT, buff=1)
        self.add(title, row)
'''


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("figure", nargs="?")
    ap.add_argument("--theme", default="dark", choices=["light", "dark"])
    ap.add_argument("--out", default=".")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        code = SELFTEST
    else:
        if not a.figure:
            print(json.dumps({"ok": False, "stage": "validate", "error": "no figure file"}))
            return 2
        code = Path(a.figure).read_text(encoding="utf-8")

    if a.validate:
        try:
            compile_figure(code)
            result = {"ok": True}
        except ValidationError as e:
            result = {"ok": False, "stage": "validate", "error": str(e), "traceback": ""}
    else:
        result = render(code, a.theme, Path(a.out))
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
