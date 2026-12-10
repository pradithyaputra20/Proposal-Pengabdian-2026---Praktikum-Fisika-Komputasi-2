"""Generate a publication-grade Microsoft Word (.docx) version of the PKM 2026 proposal.

Reads the live LaTeX sources (`sections/*.tex` and `appendices/*.tex`), renders all
TikZ diagrams at 300 DPI via `pdflatex` (`standalone`) + `pdftoppm`, converts all
numbered equations in Lampiran B to native Word OMML (`<m:oMath>`), and writes a
strictly valid OOXML `.docx` matching the A4 layout, typography, headers/footers,
tables, figures, and framed UI/UX trees of the compiled PDF.

Zero third-party Python dependencies beyond Pillow (already present in standard Linux
images) or pure-stdlib image dimension parsing.
"""

from __future__ import annotations

import os
import re
import struct
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

BASE_DIR = Path(__file__).resolve().parent
BUILD_DIR = BASE_DIR / "Build"
TIKZ_DIR = BUILD_DIR / "docx_figs"
OUTPUT_DOCX = BASE_DIR / "Proposal_Smart_Integrated_Power_Grid_Bug_Preventer.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"

# A4 geometry matching \usepackage[a4paper,top=2.5cm,bottom=2.5cm,left=2.5cm,right=2.5cm]{geometry}
PAGE_W_TWIPS = 11906  # 210 mm
PAGE_H_TWIPS = 16838  # 297 mm
MARGIN_TWIPS = 1417   # 25 mm (2.5 cm)
CONTENT_W_TWIPS = PAGE_W_TWIPS - 2 * MARGIN_TWIPS  # 9072 twips (16.0 cm)
TWIPS_PER_CM = 566.929133858
EMU_PER_CM = 360000
CONTENT_W_CM = 16.0


def cm_to_twips(cm: float) -> int:
    return int(round(cm * TWIPS_PER_CM))


def cm_to_emu(cm: float) -> int:
    return int(round(cm * EMU_PER_CM))


def get_image_size(path: Path) -> tuple[int, int]:
    """Read pixel width & height of PNG or JPEG using PIL if available, else stdlib."""
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as im:
            return im.size
    except Exception:
        data = path.read_bytes()
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", data[16:24])
            return int(w), int(h)
        # JPEG fallback
        idx = 2
        while idx < len(data):
            while idx < len(data) and data[idx] != 0xFF:
                idx += 1
            while idx < len(data) and data[idx] == 0xFF:
                idx += 1
            if idx >= len(data):
                break
            marker = data[idx]
            idx += 1
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack(">HH", data[idx + 3 : idx + 7])
                return int(w), int(h)
            if idx + 2 > len(data):
                break
            seg_len = struct.unpack(">H", data[idx : idx + 2])[0]
            idx += seg_len
        raise ValueError(f"Unsupported image format: {path}")


def extract_brace_group(text: str, start: int) -> tuple[str, int]:
    """Given text[start] == '{', return (inner_content, index_after_closing_brace)."""
    if start >= len(text) or text[start] != "{":
        raise ValueError(f"Expected '{{' at index {start}")
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
        i += 1
    raise ValueError(f"Unclosed '{{' starting at {start}")


def extract_opt_bracket(text: str, start: int) -> tuple[str, int]:
    """Given text[start] == '[', return (inner, index_after_closing_bracket) respecting nested {...}."""
    if start >= len(text) or text[start] != "[":
        return "", start
    depth_brace = 0
    depth_brack = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            i += 2
            continue
        if ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace = max(0, depth_brace - 1)
        elif ch == "[" and depth_brace == 0:
            depth_brack += 1
        elif ch == "]" and depth_brace == 0:
            depth_brack -= 1
            if depth_brack == 0:
                return text[start + 1 : i], i + 1
        i += 1
    return "", start


def strip_tex_comments(text: str) -> str:
    """Remove unescaped % comments while preserving \\%."""
    out_lines = []
    for line in text.splitlines():
        res = []
        i = 0
        while i < len(line):
            if line[i] == "\\" and i + 1 < len(line):
                res.append(line[i : i + 2])
                i += 2
            elif line[i] == "%":
                break
            else:
                res.append(line[i])
                i += 1
        out_lines.append("".join(res))
    return "\n".join(out_lines)


def render_tikz_to_png(tikz_code: str, name: str) -> Path:
    """Compile a TikZ picture via LaTeX standalone + pdftoppm at 300 DPI."""
    TIKZ_DIR.mkdir(parents=True, exist_ok=True)
    tex_path = TIKZ_DIR / f"{name}.tex"
    pdf_path = TIKZ_DIR / f"{name}.pdf"
    png_prefix = TIKZ_DIR / name
    png_path = TIKZ_DIR / f"{name}.png"

    standalone_src = (
        r"\documentclass[tikz,border=8pt]{standalone}" "\n"
        r"\usepackage[T1]{fontenc}" "\n"
        r"\usepackage[utf8]{inputenc}" "\n"
        r"\usepackage{mathptmx}" "\n"
        r"\usepackage{amsmath,amssymb}" "\n"
        r"\usepackage{xcolor}" "\n"
        r"\usetikzlibrary{arrows.meta,positioning,shapes.geometric,fit,calc,backgrounds,matrix}" "\n"
        r"\begin{document}" "\n"
        f"{tikz_code}\n"
        r"\end{document}" "\n"
    )
    tex_path.write_text(standalone_src, encoding="utf-8")

    res = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", f"-output-directory={TIKZ_DIR}", str(tex_path)],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Failed to compile TikZ '{name}':\n{res.stdout[-1200:]}")

    res2 = subprocess.run(
        ["pdftoppm", "-png", "-r", "300", "-singlefile", str(pdf_path), str(png_prefix)],
        capture_output=True,
        text=True,
    )
    if res2.returncode != 0 or not png_path.exists():
        raise RuntimeError(f"Failed to rasterize TikZ '{name}': {res2.stderr}")
    return png_path


# ---------------------------------------------------------------------------
# LaTeX math -> Unicode / OMML helpers
# ---------------------------------------------------------------------------

MATH_SYMBOLS = {
    r"\times": "\u00d7",
    r"\approx": "\u2248",
    r"\ge": "\u2265",
    r"\geq": "\u2265",
    r"\le": "\u2264",
    r"\leq": "\u2264",
    r"\to": "\u2192",
    r"\rightarrow": "\u2192",
    r"\pm": "\u00b1",
    r"\cdot": "\u00b7",
    r"\Omega": "\u03a9",
    r"\Delta": "\u0394",
    r"\beta": "\u03b2",
    r"\eta": "\u03b7",
    r"\rho": "\u03c1",
    r"\circ": "\u00b0",
    r"\sim": "~",
    r"\min": "min",
    r"\bullet": "\u2022",
    r"\vert": "|",
    r"\dots": "\u2026",
}


def _m_run(text: str, italic: bool = False) -> str:
    """Create an OMML <m:r> element with Times New Roman / Cambria Math."""
    if not text:
        return ""
    nor = "" if italic else '<m:rPr><m:nor/></m:rPr>'
    rpr = '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/><w:sz w:val="22"/></w:rPr>'
    return f'<m:r>{nor}{rpr}<m:t xml:space="preserve">{xml_escape(text)}</m:t></m:r>'


def latex_math_to_omml(expr: str) -> str:
    """Convert a LaTeX display equation body into native Word OMML (<m:oMath>)."""
    expr = expr.strip()
    # Normalize spacing commands
    expr = re.sub(r"\\[,;:!]|\\\s", " ", expr)
    expr = expr.replace(r"\%", "%").replace(r"\$", "$").replace(r"\_", "_")

    def parse_seq(s: str, i: int = 0, stop_char: str | None = None) -> tuple[str, int]:
        parts: list[str] = []
        n = len(s)
        while i < n:
            ch = s[i]
            if stop_char and ch == stop_char:
                return "".join(parts), i + 1

            # Handle \left[ ... \right]
            if s.startswith(r"\left[", i):
                end_idx = s.find(r"\right]", i + 6)
                if end_idx != -1:
                    inner_omml, _ = parse_seq(s[i + 6 : end_idx], 0)
                    parts.append(
                        '<m:d><m:dPr><m:begChr m:val="["/><m:endChr m:val="]"/></m:dPr>'
                        f"<m:e>{inner_omml}</m:e></m:d>"
                    )
                    i = end_idx + 7
                    continue

            # Handle \frac{num}{den}
            if s.startswith(r"\frac", i):
                j = i + 5
                while j < n and s[j].isspace():
                    j += 1
                num_s, j = extract_brace_group(s, j)
                while j < n and s[j].isspace():
                    j += 1
                den_s, j = extract_brace_group(s, j)
                num_omml, _ = parse_seq(num_s, 0)
                den_omml, _ = parse_seq(den_s, 0)
                parts.append(f"<m:f><m:num>{num_omml}</m:num><m:den>{den_omml}</m:den></m:f>")
                i = j
                continue

            # Handle \text{...} or \mathrm{...}
            m_txt = re.match(r"\\(text|mathrm)\s*\{", s[i:])
            if m_txt:
                inner, j = extract_brace_group(s, i + m_txt.end() - 1)
                parts.append(_m_run(inner, italic=False))
                i = j
                continue

            # Handle subscript/superscript attached to previous atom
            if ch in ("_", "^") and parts:
                base = parts.pop()
                j = i + 1
                while j < n and s[j].isspace():
                    j += 1
                if j < n and s[j] == "{":
                    arg, j = extract_brace_group(s, j)
                elif j < n and s[j] == "\\":
                    m_cmd = re.match(r"\\[a-zA-Z]+", s[j:])
                    arg = m_cmd.group(0) if m_cmd else s[j]
                    j += len(arg)
                else:
                    arg = s[j] if j < n else ""
                    j += 1
                arg_omml, _ = parse_seq(arg, 0)
                if ch == "_":
                    parts.append(f"<m:sSub><m:e>{base}</m:e><m:sub>{arg_omml}</m:sub></m:sSub>")
                else:
                    parts.append(f"<m:sSup><m:e>{base}</m:e><m:sup>{arg_omml}</m:sup></m:sSup>")
                i = j
                continue

            # Handle backslash symbol
            if ch == "\\":
                m_cmd = re.match(r"\\[a-zA-Z]+", s[i:])
                if m_cmd:
                    cmd = m_cmd.group(0)
                    sym = MATH_SYMBOLS.get(cmd, cmd[1:])
                    parts.append(_m_run(sym, italic=(cmd in (r"\beta", r"\eta", r"\rho"))))
                    i += len(cmd)
                    continue
                i += 1
                continue

            # Handle numbers/punctuation/operators vs variables
            if ch.isdigit() or ch in ".,%+-=()|[]/ ":
                j = i + 1
                while j < n and (s[j].isdigit() or s[j] in ".,%"):
                    j += 1
                token = s[i:j]
                if token in ("=", "+", "-"):
                    parts.append(_m_run(f" {token} ", italic=False))
                elif token == " ":
                    if parts and not parts[-1].endswith(" </m:t></m:r>"):
                        parts.append(_m_run(" ", italic=False))
                else:
                    parts.append(_m_run(token, italic=False))
                i = j
                continue

            if ch.isalpha():
                parts.append(_m_run(ch, italic=True))
                i += 1
                continue

            parts.append(_m_run(ch, italic=False))
            i += 1

        return "".join(parts), i

    inner_xml, _ = parse_seq(expr, 0)
    return f"<m:oMath>{inner_xml}</m:oMath>"


# ---------------------------------------------------------------------------
# Inline LaTeX -> Word Runs (<w:r>)
# ---------------------------------------------------------------------------

@dataclass
class RunSpec:
    text: str
    bold: bool = False
    italic: bool = False
    mono: bool = False
    size_half_pt: int | None = None
    color: str | None = None
    vert_align: str | None = None  # "superscript" | "subscript"


def _render_inline_math(math_str: str, base_spec: dict) -> list[RunSpec]:
    """Convert inline $...$ LaTeX math into clean formatted Word runs (with sub/superscripts)."""
    s = math_str.strip()
    s = re.sub(r"\\[,;:!]|\\\s", " ", s)
    s = s.replace(r"\%", "%").replace(r"\$", "$").replace(r"\_", "_")
    runs: list[RunSpec] = []
    i = 0
    n = len(s)

    def push(txt: str, italic: bool = False, vert: str | None = None) -> None:
        if not txt:
            return
        runs.append(
            RunSpec(
                text=txt,
                bold=base_spec["bold"],
                italic=italic or base_spec["italic"],
                mono=base_spec["mono"],
                size_half_pt=base_spec["size"],
                color=base_spec["color"],
                vert_align=vert,
            )
        )

    while i < n:
        ch = s[i]
        m_txt = re.match(r"\\(text|mathrm)\s*\{", s[i:])
        if m_txt:
            inner, j = extract_brace_group(s, i + m_txt.end() - 1)
            push(inner, italic=False)
            i = j
            continue
        if ch in ("_", "^"):
            vert = "subscript" if ch == "_" else "superscript"
            j = i + 1
            if j < n and s[j] == "{":
                inner, j = extract_brace_group(s, j)
                inner = re.sub(r"\\(?:text|mathrm)\{([^}]*)\}", r"\1", inner)
                for k, v in MATH_SYMBOLS.items():
                    inner = inner.replace(k, v)
                if inner == "\u00b0":
                    push("\u00b0", italic=False)
                else:
                    push(inner, italic=False, vert=vert)
            elif j < n and s[j] == "\\":
                m_cmd = re.match(r"\\[a-zA-Z]+", s[j:])
                cmd = m_cmd.group(0) if m_cmd else s[j]
                sym = MATH_SYMBOLS.get(cmd, cmd[1:])
                if sym == "\u00b0":
                    push("\u00b0", italic=False)
                else:
                    push(sym, italic=False, vert=vert)
                j += len(cmd)
            elif j < n:
                push(s[j], italic=False, vert=vert)
                j += 1
            i = j
            continue
        if ch == "\\":
            m_cmd = re.match(r"\\[a-zA-Z]+", s[i:])
            if m_cmd:
                cmd = m_cmd.group(0)
                sym = MATH_SYMBOLS.get(cmd, cmd[1:])
                if cmd in (r"\times", r"\approx", r"\ge", r"\geq", r"\le", r"\leq", r"\to", r"\pm"):
                    push(f" {sym} ", italic=False)
                else:
                    push(sym, italic=(cmd in (r"\beta", r"\eta", r"\rho")))
                i += len(cmd)
                continue
            i += 1
            continue
        if ch in "{}":
            i += 1
            continue
        if ch.isalpha():
            # Single-letter variable -> italic, multi-letter sequence like 'kWh' -> upright
            j = i
            while j < n and s[j].isalpha():
                j += 1
            word = s[i:j]
            push(word, italic=(len(word) == 1))
            i = j
            continue
        push(ch, italic=False)
        i += 1

    # Normalize duplicate spaces inside math runs
    cleaned: list[RunSpec] = []
    for r in runs:
        t = re.sub(r" {2,}", " ", r.text)
        if cleaned and cleaned[-1].text.endswith(" ") and t.startswith(" "):
            t = t[1:]
        if t:
            r.text = t
            cleaned.append(r)
    return cleaned


def parse_inline_tex(
    text: str,
    refs: dict[str, str],
    bold: bool = False,
    italic: bool = False,
    mono: bool = False,
    size_half_pt: int | None = None,
    color: str | None = None,
) -> list[RunSpec]:
    """Parse inline LaTeX markup into a flat list of Word RunSpecs."""
    # Pre-normalize simple LaTeX escapes and refs
    text = text.replace(r"\allowbreak", "")
    text = re.sub(r"\\ref\{([^}]+)\}", lambda m: refs.get(m.group(1), m.group(1)), text)
    text = text.replace("~", " ")
    text = text.replace("--", "\u2013")
    text = text.replace(r"\&", "&").replace(r"\%", "%").replace(r"\_", "_").replace(r"\$", "$")
    text = re.sub(r"\\dots+", "\u2026", text)
    text = re.sub(r"\\quad\b", "    ", text)
    text = re.sub(r"\\noindent\b", "", text)

    runs: list[RunSpec] = []
    i = 0
    n = len(text)
    buf: list[str] = []

    def flush() -> None:
        if buf:
            s = "".join(buf)
            buf.clear()
            if s:
                runs.append(
                    RunSpec(
                        text=s,
                        bold=bold,
                        italic=italic,
                        mono=mono,
                        size_half_pt=size_half_pt,
                        color=color,
                    )
                )

    while i < n:
        ch = text[i]

        # Inline math $...$
        if ch == "$":
            end = text.find("$", i + 1)
            if end != -1:
                prev_char = buf[-1] if buf else (runs[-1].text[-1] if runs and runs[-1].text else "")
                flush()
                m_runs = _render_inline_math(
                    text[i + 1 : end],
                    {"bold": bold, "italic": italic, "mono": mono, "size": size_half_pt, "color": color},
                )
                if m_runs and prev_char in ("(", "[", " ", ""):
                    m_runs[0].text = m_runs[0].text.lstrip(" ")
                runs.extend(m_runs)
                i = end + 1
                continue

        # Explicit line break \\ or \newline
        if text.startswith(r"\\", i):
            flush()
            runs.append(RunSpec(text="\n", bold=bold, italic=italic, mono=mono, size_half_pt=size_half_pt, color=color))
            i += 2
            m_opt = re.match(r"\[[^\]]*\]", text[i:])
            if m_opt:
                i += m_opt.end()
            while i < n and text[i] == " ":
                i += 1
            continue

        if text.startswith(r"\newline", i):
            flush()
            runs.append(RunSpec(text="\n", bold=bold, italic=italic, mono=mono, size_half_pt=size_half_pt, color=color))
            i += 8
            while i < n and text[i] == " ":
                i += 1
            continue

        # Commands with brace argument
        if ch == "\\":
            m_cmd = re.match(r"\\([a-zA-Z]+)", text[i:])
            if m_cmd:
                cmd = m_cmd.group(1)
                j = i + len(cmd) + 1

                # Style declarations without braces (\small, \footnotesize, \scriptsize, \bfseries, \large)
                size_map = {"scriptsize": 16, "footnotesize": 18, "small": 20, "large": 28, "Large": 32}
                if cmd in size_map:
                    flush()
                    size_half_pt = size_map[cmd]
                    while j < n and text[j] == " ":
                        j += 1
                    i = j
                    continue
                if cmd == "bfseries":
                    flush()
                    bold = True
                    while j < n and text[j] == " ":
                        j += 1
                    i = j
                    continue
                if cmd == "itshape":
                    flush()
                    italic = True
                    while j < n and text[j] == " ":
                        j += 1
                    i = j
                    continue

                if j < n and text[j] == "{":
                    inner, after = extract_brace_group(text, j)
                    if cmd == "textbf":
                        flush()
                        runs.extend(parse_inline_tex(inner, refs, True, italic, mono, size_half_pt, color))
                        i = after
                        continue
                    if cmd in ("textit", "emph"):
                        flush()
                        runs.extend(parse_inline_tex(inner, refs, bold, True, mono, size_half_pt, color))
                        i = after
                        continue
                    if cmd == "texttt":
                        flush()
                        runs.extend(parse_inline_tex(inner, refs, bold, italic, True, size_half_pt, color))
                        i = after
                        continue
                    if cmd == "url":
                        flush()
                        runs.extend(parse_inline_tex(inner, refs, bold, italic, False, size_half_pt, "0000CC"))
                        i = after
                        continue
                    if cmd in ("label", "addcontentsline", "vspace", "hspace", "fontsize"):
                        # Skip argument(s)
                        i = after
                        if cmd == "fontsize" and i < n and text[i] == "{":
                            _, i = extract_brace_group(text, i)
                        continue
                    # Unknown braced command: render its content
                    flush()
                    runs.extend(parse_inline_tex(inner, refs, bold, italic, mono, size_half_pt, color))
                    i = after
                    continue

                if cmd in ("selectfont", "centering", "raggedright", "sloppy", "hfill"):
                    i = j
                    continue
                if cmd in (" ",):
                    buf.append(" ")
                    i = j
                    continue
                # Fallback: skip unknown bare command
                i = j
                continue

            if i + 1 < n and text[i + 1] == " ":
                buf.append(" ")
                i += 2
                continue
            i += 1
            continue

        # Brace group {...}
        if ch == "{":
            inner, after = extract_brace_group(text, i)
            flush()
            runs.extend(parse_inline_tex(inner, refs, bold, italic, mono, size_half_pt, color))
            i = after
            continue

        buf.append(ch)
        i += 1

    flush()
    return runs


def runs_to_xml(runs: list[RunSpec], default_size: int = 24) -> str:
    """Serialize RunSpecs into WordprocessingML <w:r> elements."""
    out: list[str] = []
    for r in runs:
        if r.text == "\n":
            out.append("<w:r><w:br/></w:r>")
            continue
        sz = r.size_half_pt if r.size_half_pt is not None else default_size
        font = "Consolas" if r.mono else "Times New Roman"
        rpr_parts = [
            f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>',
            f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>',
        ]
        if r.bold:
            rpr_parts.append("<w:b/><w:bCs/>")
        if r.italic:
            rpr_parts.append("<w:i/><w:iCs/>")
        if r.color:
            rpr_parts.append(f'<w:color w:val="{r.color}"/>')
        if r.vert_align:
            rpr_parts.append(f'<w:vertAlign w:val="{r.vert_align}"/>')
        # Handle embedded newlines if any
        segs = r.text.split("\n")
        for idx, seg in enumerate(segs):
            if idx > 0:
                out.append("<w:r><w:br/></w:r>")
            if seg:
                out.append(
                    f'<w:r><w:rPr>{"".join(rpr_parts)}</w:rPr>'
                    f'<w:t xml:space="preserve">{xml_escape(seg)}</w:t></w:r>'
                )
    return "".join(out)


# ---------------------------------------------------------------------------
# OOXML Document Builder
# ---------------------------------------------------------------------------

@dataclass
class DocxBuilder:
    body_elements: list[str] = field(default_factory=list)
    media: list[tuple[str, str, bytes]] = field(default_factory=list)  # (rid, filename, bytes)
    next_rid: int = 10
    next_docpr_id: int = 1

    def add_image_media(self, path: Path) -> tuple[str, int, int]:
        ext = path.suffix.lower().lstrip(".")
        if ext == "jpeg":
            ext = "jpg"
        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        media_name = f"image{len(self.media) + 1}.{ext}"
        self.media.append((rid, media_name, path.read_bytes()))
        w_px, h_px = get_image_size(path)
        return rid, w_px, h_px

    def make_drawing_run(self, rid: str, w_emu: int, h_emu: int, name: str) -> str:
        doc_id = self.next_docpr_id
        self.next_docpr_id += 1
        safe_name = xml_escape(name)
        return (
            "<w:r><w:drawing>"
            '<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{w_emu}" cy="{h_emu}"/>'
            '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{doc_id}" name="{safe_name}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            "<a:graphic>"
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            "<pic:pic>"
            "<pic:nvPicPr>"
            f'<pic:cNvPr id="{doc_id}" name="{safe_name}"/>'
            "<pic:cNvPicPr/>"
            "</pic:nvPicPr>"
            "<pic:blipFill>"
            f'<a:blip r:embed="{rid}"/>'
            "<a:stretch><a:fillRect/></a:stretch>"
            "</pic:blipFill>"
            "<pic:spPr>"
            f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{w_emu}" cy="{h_emu}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            "</pic:spPr>"
            "</pic:pic>"
            "</a:graphicData>"
            "</a:graphic>"
            "</wp:inline>"
            "</w:drawing></w:r>"
        )

    def add_paragraph(
        self,
        runs: list[RunSpec],
        align: str = "both",
        space_before: int = 0,
        space_after: int = 120,
        line: int = 276,
        keep_next: bool = False,
        left_indent: int = 0,
        hanging: int = 0,
        border_bottom: tuple[str, int] | None = None,
        default_size: int = 24,
        page_break_before: bool = False,
    ) -> None:
        ppr = []
        if keep_next:
            ppr.append("<w:keepNext/>")
        if page_break_before:
            ppr.append("<w:pageBreakBefore/>")
        if border_bottom:
            col, sz_eighth = border_bottom
            ppr.append(f'<w:pBdr><w:bottom w:val="single" w:sz="{sz_eighth}" w:space="4" w:color="{col}"/></w:pBdr>')
        ppr.append(f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line}" w:lineRule="auto"/>')
        if left_indent or hanging:
            ind_attrs = f'w:left="{left_indent}"'
            if hanging:
                ind_attrs += f' w:hanging="{hanging}"'
            ppr.append(f"<w:ind {ind_attrs}/>")
        ppr.append(f'<w:jc w:val="{align}"/>')
        self.body_elements.append(f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{runs_to_xml(runs, default_size)}</w:p>')

    def add_page_break(self) -> None:
        self.body_elements.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def add_rule(self, thickness_eighth: int = 8, space_before: int = 60, space_after: int = 80) -> None:
        self.body_elements.append(
            "<w:p><w:pPr>"
            f'<w:pBdr><w:bottom w:val="single" w:sz="{thickness_eighth}" w:space="1" w:color="000000"/></w:pBdr>'
            f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="40" w:lineRule="exact"/>'
            "</w:pPr></w:p>"
        )

    def add_section_break_after_cover(self) -> None:
        """End cover page section (no header/footer) and start main body section at page 1."""
        self.body_elements.append(
            "<w:p><w:pPr><w:sectPr>"
            f'<w:pgSz w:w="{PAGE_W_TWIPS}" w:h="{PAGE_H_TWIPS}"/>'
            f'<w:pgMar w:top="{MARGIN_TWIPS}" w:right="{MARGIN_TWIPS}" w:bottom="{MARGIN_TWIPS}" '
            f'w:left="{MARGIN_TWIPS}" w:header="708" w:footer="708" w:gutter="0"/>'
            "</w:sectPr></w:pPr></w:p>"
        )

    def add_heading(self, text: str, level: int, refs: dict[str, str]) -> None:
        sizes = {1: 28, 2: 26, 3: 24}
        before = {1: 200, 2: 180, 3: 140}
        after = {1: 120, 2: 100, 3: 80}
        runs = parse_inline_tex(text, refs, bold=True, size_half_pt=sizes[level])
        self.add_paragraph(
            runs,
            align="left",
            space_before=before[level],
            space_after=after[level],
            line=260,
            keep_next=True,
            default_size=sizes[level],
        )

    def add_figure(
        self,
        image_path: Path,
        caption: str,
        fig_num: int,
        refs: dict[str, str],
        width_frac: float = 0.92,
        max_height_cm: float = 18.5,
    ) -> None:
        rid, w_px, h_px = self.add_image_media(image_path)
        target_w_cm = CONTENT_W_CM * width_frac
        target_h_cm = target_w_cm * (h_px / w_px)
        if target_h_cm > max_height_cm:
            target_h_cm = max_height_cm
            target_w_cm = target_h_cm * (w_px / h_px)
        w_emu = cm_to_emu(target_w_cm)
        h_emu = cm_to_emu(target_h_cm)

        drawing = self.make_drawing_run(rid, w_emu, h_emu, image_path.name)
        self.body_elements.append(
            "<w:p><w:pPr><w:keepNext/>"
            '<w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/>'
            '<w:jc w:val="center"/></w:pPr>'
            f"{drawing}</w:p>"
        )
        cap_runs = [RunSpec(text=f"Gambar {fig_num}: ", bold=True, size_half_pt=21)]
        cap_runs.extend(parse_inline_tex(caption, refs, size_half_pt=21))
        self.add_paragraph(
            cap_runs,
            align="center",
            space_before=40,
            space_after=160,
            line=252,
            default_size=21,
        )

    def add_equation(self, latex_eq: str, eq_num: int) -> None:
        """Render a native Word OMML equation centered with right-aligned equation number."""
        omml = latex_math_to_omml(latex_eq)
        w_eq = int(CONTENT_W_TWIPS * 0.90)
        w_num = CONTENT_W_TWIPS - w_eq
        self.body_elements.append(
            "<w:tbl><w:tblPr>"
            f'<w:tblW w:w="{CONTENT_W_TWIPS}" w:type="dxa"/>'
            '<w:tblBorders>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
            '<w:tblCellMar><w:top w:w="20" w:type="dxa"/><w:bottom w:w="20" w:type="dxa"/>'
            '<w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
            "</w:tblPr>"
            f'<w:tblGrid><w:gridCol w:w="{w_eq}"/><w:gridCol w:w="{w_num}"/></w:tblGrid>'
            "<w:tr><w:trPr><w:cantSplit/></w:trPr>"
            f'<w:tc><w:tcPr><w:tcW w:w="{w_eq}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
            '<w:p><w:pPr><w:spacing w:before="40" w:after="40"/><w:jc w:val="center"/></w:pPr>'
            f"<m:oMathPara>{omml}</m:oMathPara></w:p></w:tc>"
            f'<w:tc><w:tcPr><w:tcW w:w="{w_num}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
            '<w:p><w:pPr><w:spacing w:before="40" w:after="40"/><w:jc w:val="right"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="22"/></w:rPr>'
            f"<w:t>({eq_num})</w:t></w:r></w:p></w:tc>"
            "</w:tr></w:tbl>"
        )

    def add_verbatim_box(self, lines: list[str], border_color: str = "1E3A8A") -> None:
        """Render a framed monospace box matching LaTeX fancyvrb Verbatim."""
        p_xmls = []
        for idx, line in enumerate(lines):
            after = 0 if idx < len(lines) - 1 else 20
            p_xmls.append(
                '<w:p><w:pPr>'
                f'<w:spacing w:before="0" w:after="{after}" w:line="215" w:lineRule="auto"/>'
                '<w:jc w:val="left"/></w:pPr>'
                '<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
                '<w:sz w:val="15"/><w:szCs w:val="15"/><w:color w:val="111827"/></w:rPr>'
                f'<w:t xml:space="preserve">{xml_escape(line)}</w:t></w:r></w:p>'
            )
        self.body_elements.append(
            "<w:tbl><w:tblPr>"
            f'<w:tblW w:w="{CONTENT_W_TWIPS}" w:type="dxa"/>'
            "<w:tblBorders>"
            f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{border_color}"/>'
            f'<w:left w:val="single" w:sz="8" w:space="0" w:color="{border_color}"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{border_color}"/>'
            f'<w:right w:val="single" w:sz="8" w:space="0" w:color="{border_color}"/>'
            "</w:tblBorders>"
            '<w:tblCellMar><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/>'
            '<w:left w:w="140" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tblCellMar>'
            "</w:tblPr>"
            f'<w:tblGrid><w:gridCol w:w="{CONTENT_W_TWIPS}"/></w:tblGrid>'
            "<w:tr><w:trPr><w:cantSplit/></w:trPr>"
            f'<w:tc><w:tcPr><w:tcW w:w="{CONTENT_W_TWIPS}" w:type="dxa"/>'
            '<w:shd w:val="clear" w:color="auto" w:fill="F8FAFC"/></w:tcPr>'
            f'{"".join(p_xmls)}</w:tc></w:tr></w:tbl>'
        )

    def add_table(
        self,
        rows: list[list[tuple[str, int, str]]],  # [(cell_tex, colspan, align)]
        col_widths_twips: list[int],
        refs: dict[str, str],
        header_rows: int = 1,
        default_size: int = 19,
        bordered: bool = True,
        caption: str | None = None,
        tbl_num: int | None = None,
    ) -> None:
        if caption and tbl_num is not None:
            cap_runs = [RunSpec(text=f"Tabel {tbl_num}: ", bold=True, size_half_pt=21)]
            cap_runs.extend(parse_inline_tex(caption, refs, size_half_pt=21))
            self.add_paragraph(
                cap_runs,
                align="center",
                space_before=120,
                space_after=60,
                line=252,
                keep_next=True,
                default_size=21,
            )

        total_w = sum(col_widths_twips)
        if bordered:
            borders = (
                "<w:tblBorders>"
                '<w:top w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
                '<w:left w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
                '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
                '<w:right w:val="single" w:sz="6" w:space="0" w:color="333333"/>'
                '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="555555"/>'
                '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="555555"/>'
                "</w:tblBorders>"
            )
            pad_lr = 85
            pad_tb = 55
        else:
            borders = (
                "<w:tblBorders>"
                '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
                '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
                "</w:tblBorders>"
            )
            pad_lr = 40
            pad_tb = 30

        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths_twips)
        tr_xmls: list[str] = []

        for r_idx, row in enumerate(rows):
            is_header = r_idx < header_rows and bordered
            is_banner = len(row) == 1 and row[0][1] > 1 and bordered
            is_subtotal = any(
                k in row[0][0].lower() for k in ("subtotal", "total keseluruhan")
            )
            trpr = "<w:cantSplit/>"
            if is_header:
                trpr += "<w:tblHeader/>"

            tc_xmls: list[str] = []
            col_cursor = 0
            for cell_tex, span, align in row:
                span_w = sum(col_widths_twips[col_cursor : col_cursor + span])
                col_cursor += span
                tcpr = [f'<w:tcW w:w="{span_w}" w:type="dxa"/>']
                if span > 1:
                    tcpr.append(f'<w:gridSpan w:val="{span}"/>')
                tcpr.append('<w:vAlign w:val="center"/>')
                if is_header or is_banner:
                    tcpr.append('<w:shd w:val="clear" w:color="auto" w:fill="EEF2F7"/>')
                elif is_subtotal:
                    tcpr.append('<w:shd w:val="clear" w:color="auto" w:fill="F5F7FA"/>')

                runs = parse_inline_tex(cell_tex.strip(), refs, size_half_pt=default_size)
                jc = {"l": "left", "c": "center", "r": "right", "j": "both"}.get(align, "left")
                cell_p = (
                    '<w:p><w:pPr>'
                    '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                    f'<w:jc w:val="{jc}"/></w:pPr>'
                    f"{runs_to_xml(runs, default_size)}</w:p>"
                )
                tc_xmls.append(f'<w:tc><w:tcPr>{"".join(tcpr)}</w:tcPr>{cell_p}</w:tc>')
            tr_xmls.append(f'<w:tr><w:trPr>{trpr}</w:trPr>{"".join(tc_xmls)}</w:tr>')

        self.body_elements.append(
            "<w:tbl><w:tblPr>"
            f'<w:tblW w:w="{total_w}" w:type="dxa"/>'
            '<w:jc w:val="center"/>'
            f"{borders}"
            f'<w:tblCellMar><w:top w:w="{pad_tb}" w:type="dxa"/><w:bottom w:w="{pad_tb}" w:type="dxa"/>'
            f'<w:left w:w="{pad_lr}" w:type="dxa"/><w:right w:w="{pad_lr}" w:type="dxa"/></w:tblCellMar>'
            '<w:tblLayout w:type="fixed"/>'
            "</w:tblPr>"
            f"<w:tblGrid>{grid}</w:tblGrid>"
            f'{"".join(tr_xmls)}</w:tbl>'
        )
        # Small spacer after table
        self.body_elements.append(
            '<w:p><w:pPr><w:spacing w:before="0" w:after="80" w:line="80" w:lineRule="exact"/></w:pPr></w:p>'
        )

    def write(self, output_path: Path) -> None:
        """Package all OOXML parts into a valid .docx archive."""
        # Relationships for document.xml
        doc_rels = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>',
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>',
        ]
        for rid, mname, _ in self.media:
            doc_rels.append(
                f'<Relationship Id="{rid}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="media/{mname}"/>'
            )

        document_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:m="{M_NS}" '
            f'xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
            "<w:body>"
            f'{"".join(self.body_elements)}'
            "<w:sectPr>"
            '<w:headerReference w:type="default" r:id="rId2"/>'
            '<w:footerReference w:type="default" r:id="rId3"/>'
            f'<w:pgSz w:w="{PAGE_W_TWIPS}" w:h="{PAGE_H_TWIPS}"/>'
            f'<w:pgMar w:top="{MARGIN_TWIPS}" w:right="{MARGIN_TWIPS}" w:bottom="{MARGIN_TWIPS}" '
            f'w:left="{MARGIN_TWIPS}" w:header="708" w:footer="708" w:gutter="0"/>'
            '<w:pgNumType w:start="1"/>'
            "</w:sectPr>"
            "</w:body></w:document>"
        )

        # Running header matching fancyhdr: italic left & right + 0.4pt bottom border
        half_w = CONTENT_W_TWIPS // 2
        header_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:hdr xmlns:w="{W_NS}">'
            "<w:tbl><w:tblPr>"
            f'<w:tblW w:w="{CONTENT_W_TWIPS}" w:type="dxa"/>'
            "<w:tblBorders>"
            '<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
            '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="333333"/>'
            "</w:tblBorders>"
            '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/>'
            '<w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
            "</w:tblPr>"
            f'<w:tblGrid><w:gridCol w:w="{half_w}"/><w:gridCol w:w="{CONTENT_W_TWIPS - half_w}"/></w:tblGrid>'
            "<w:tr>"
            f'<w:tc><w:tcPr><w:tcW w:w="{half_w}" w:type="dxa"/></w:tcPr>'
            '<w:p><w:pPr><w:spacing w:before="0" w:after="0"/><w:jc w:val="left"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:sz w:val="20"/></w:rPr>'
            "<w:t>Smart Integrated Power Grid dan Bug Preventer</w:t></w:r></w:p></w:tc>"
            f'<w:tc><w:tcPr><w:tcW w:w="{CONTENT_W_TWIPS - half_w}" w:type="dxa"/></w:tcPr>'
            '<w:p><w:pPr><w:spacing w:before="0" w:after="0"/><w:jc w:val="right"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:i/><w:sz w:val="20"/></w:rPr>'
            "<w:t>PKM Universitas Airlangga 2026</w:t></w:r></w:p></w:tc>"
            "</w:tr></w:tbl>"
            "</w:hdr>"
        )

        # Running footer matching fancyhdr: 0.4pt top border + centered PAGE number
        footer_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:ftr xmlns:w="{W_NS}">'
            "<w:p><w:pPr>"
            '<w:pBdr><w:top w:val="single" w:sz="4" w:space="4" w:color="333333"/></w:pBdr>'
            '<w:spacing w:before="60" w:after="0"/><w:jc w:val="center"/>'
            "</w:pPr>"
            '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="22"/></w:rPr>'
            '<w:fldChar w:fldCharType="begin"/></w:r>'
            '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="22"/></w:rPr>'
            "<w:t>1</w:t></w:r>"
            '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
            "</w:p></w:ftr>"
        )

        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:styles xmlns:w="{W_NS}">'
            "<w:docDefaults><w:rPrDefault><w:rPr>"
            '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
            '<w:sz w:val="24"/><w:szCs w:val="24"/>'
            '<w:lang w:val="id-ID"/>'
            "</w:rPr></w:rPrDefault>"
            "<w:pPrDefault><w:pPr>"
            '<w:spacing w:after="120" w:line="276" w:lineRule="auto"/>'
            "</w:pPr></w:pPrDefault></w:docDefaults>"
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
            '<w:name w:val="Normal"/><w:qFormat/>'
            "</w:style>"
            "</w:styles>"
        )

        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="jpg" ContentType="image/jpeg"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
            "</Types>"
        )

        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
            "</Relationships>"
        )

        doc_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(doc_rels)}'
            "</Relationships>"
        )

        core_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            "<dc:title>Proposal Pengabdian Masyarakat - Smart Integrated Power Grid dan Bug Preventer</dc:title>"
            "<dc:creator>Pradithya Putra Galang Islami, Hendra Maulana</dc:creator>"
            "<dc:subject>PKM Universitas Airlangga 2026 - Desa Sekarputih, Kec. Bagor, Kab. Nganjuk</dc:subject>"
            "</cp:coreProperties>"
        )

        app_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
            "<Application>PKM 2026 LaTeX-to-DOCX Generator</Application>"
            "</Properties>"
        )

        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("docProps/core.xml", core_xml)
            zf.writestr("docProps/app.xml", app_xml)
            zf.writestr("word/document.xml", document_xml)
            zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
            zf.writestr("word/styles.xml", styles_xml)
            zf.writestr("word/header1.xml", header_xml)
            zf.writestr("word/footer1.xml", footer_xml)
            for _, mname, data in self.media:
                zf.writestr(f"word/media/{mname}", data)


# ---------------------------------------------------------------------------
# LaTeX Table Parser
# ---------------------------------------------------------------------------

def parse_col_spec(spec: str) -> tuple[list[int], list[str]]:
    """Parse LaTeX tabularx/longtable column spec into (widths_twips, aligns)."""
    # Strip >{...} modifiers
    clean = re.sub(r">\{[^}]*\}", "", spec)
    cols: list[tuple[str, float | None]] = []  # (align, fixed_cm_or_None)
    i = 0
    while i < len(clean):
        ch = clean[i]
        if ch in "| ":
            i += 1
            continue
        if ch == "p" and i + 1 < len(clean) and clean[i + 1] == "{":
            arg, j = extract_brace_group(clean, i + 1)
            m_cm = re.search(r"([\d.]+)\s*cm", arg)
            cols.append(("l", float(m_cm.group(1)) if m_cm else 3.0))
            i = j
            continue
        if ch == "X":
            cols.append(("l", None))
            i += 1
            continue
        if ch in ("c", "l", "r"):
            cols.append((ch, None))
            i += 1
            continue
        i += 1

    # Compute widths summing exactly to CONTENT_W_TWIPS
    fixed_map: list[int | None] = []
    aligns: list[str] = []
    for al, cm_val in cols:
        aligns.append(al)
        if cm_val is not None:
            fixed_map.append(cm_to_twips(cm_val))
        else:
            fixed_map.append(None)

    # Give sensible default widths to non-X narrow columns (c/r) when X is present
    has_x = any(c == ("l", None) for c in cols)
    if has_x:
        for idx, (al, cm_val) in enumerate(cols):
            if cm_val is None and al == "c":
                # Narrow index / Qty / Satuan / S / O / D / RPN / Persentase
                fixed_map[idx] = cm_to_twips(0.95)
            elif cm_val is None and al == "r":
                fixed_map[idx] = cm_to_twips(2.2)

    fixed_sum = sum(w for w in fixed_map if w is not None)
    flex_idxs = [idx for idx, w in enumerate(fixed_map) if w is None]
    if flex_idxs:
        rem = max(CONTENT_W_TWIPS - fixed_sum, len(flex_idxs) * cm_to_twips(1.5))
        per = rem // len(flex_idxs)
        widths = [w if w is not None else per for w in fixed_map]
    else:
        widths = [w or cm_to_twips(2.0) for w in fixed_map]

    # Scale cleanly to CONTENT_W_TWIPS
    cur = sum(widths)
    if cur != CONTENT_W_TWIPS and cur > 0:
        scale = CONTENT_W_TWIPS / cur
        widths = [int(round(w * scale)) for w in widths]
        widths[-1] += CONTENT_W_TWIPS - sum(widths)
    return widths, aligns


def split_tex_cells(row_str: str) -> list[str]:
    """Split a table row on unescaped '&'."""
    cells: list[str] = []
    buf: list[str] = []
    i = 0
    depth = 0
    while i < len(row_str):
        ch = row_str[i]
        if ch == "\\" and i + 1 < len(row_str):
            buf.append(row_str[i : i + 2])
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
        elif ch == "&" and depth == 0:
            cells.append("".join(buf).strip())
            buf.clear()
            i += 1
            continue
        buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def parse_tabular_body(body: str, aligns: list[str]) -> list[list[tuple[str, int, str]]]:
    """Parse LaTeX tabularx/longtable body into rows of (cell_tex, colspan, align)."""
    # Strip longtable head/foot directives cleanly
    body = re.sub(r"\\caption\{[^}]*\}\s*(?:\\label\{[^}]*\})?\s*\\\\", "", body)
    # Keep only the firsthead + actual body (remove repeated \endhead and \endfoot blocks)
    if r"\endfirsthead" in body and r"\endlastfoot" in body:
        before_fh, rest = body.split(r"\endfirsthead", 1)
        _, after_lf = rest.split(r"\endlastfoot", 1)
        body = before_fh + "\n" + after_lf

    body = re.sub(r"\\hline\b", "", body)
    # Split rows by \\ (not inside braces)
    raw_rows: list[str] = []
    buf: list[str] = []
    i = 0
    depth = 0
    while i < len(body):
        if body[i] == "{":
            depth += 1
            buf.append("{")
            i += 1
        elif body[i] == "}":
            depth = max(0, depth - 1)
            buf.append("}")
            i += 1
        elif depth == 0 and body.startswith(r"\\", i):
            raw_rows.append("".join(buf).strip())
            buf.clear()
            i += 2
            m_opt = re.match(r"\[[^\]]*\]", body[i:])
            if m_opt:
                i += m_opt.end()
        else:
            buf.append(body[i])
            i += 1
    if "".join(buf).strip():
        raw_rows.append("".join(buf).strip())

    parsed_rows: list[list[tuple[str, int, str]]] = []
    for rr in raw_rows:
        rr = rr.strip()
        if not rr:
            continue
        cells = split_tex_cells(rr)
        out_row: list[tuple[str, int, str]] = []
        col_idx = 0
        for cell in cells:
            m_mc = re.match(r"\\multicolumn\{(\d+)\}\{([^}]*)\}\{(.*)\}$", cell, re.S)
            if m_mc:
                span = int(m_mc.group(1))
                al_spec = m_mc.group(2)
                al = "c" if "c" in al_spec else ("r" if "r" in al_spec else "l")
                out_row.append((m_mc.group(3).strip(), span, al))
                col_idx += span
            else:
                al = aligns[col_idx] if col_idx < len(aligns) else "l"
                out_row.append((cell, 1, al))
                col_idx += 1
        parsed_rows.append(out_row)
    return parsed_rows


# ---------------------------------------------------------------------------
# High-level Section & Appendix Compiler
# ---------------------------------------------------------------------------

def collect_labels(files: list[Path]) -> dict[str, str]:
    """Pre-scan all .tex files to resolve \\label -> exact Figure/Table/Appendix number."""
    refs: dict[str, str] = {}
    fig_num = 0
    tbl_num = 0
    app_idx = 0
    for fpath in files:
        txt = strip_tex_comments(fpath.read_text(encoding="utf-8"))
        # Appendix section labels
        if "appendices" in fpath.parts:
            m_sec = re.search(r"\\section\{[^}]+\}\s*\\label\{([^}]+)\}", txt)
            if m_sec:
                refs[m_sec.group(1)] = chr(ord("A") + app_idx)
            app_idx += 1
        # Figures and tables in order
        for m in re.finditer(r"\\begin\{(figure|table|longtable)\}([\s\S]*?)\\end\{\1\}", txt):
            kind = m.group(1)
            block = m.group(2)
            m_lbl = re.search(r"\\label\{([^}]+)\}", block)
            if kind == "figure":
                fig_num += 1
                if m_lbl:
                    refs[m_lbl.group(1)] = str(fig_num)
            else:
                tbl_num += 1
                if m_lbl:
                    refs[m_lbl.group(1)] = str(tbl_num)
    return refs


def build_cover_page(doc: DocxBuilder) -> None:
    """Build exact 1-page formal cover matching sections/00_sampul.tex."""
    doc.add_paragraph(
        [RunSpec("PROPOSAL PENGABDIAN KEPADA MASYARAKAT", bold=True, size_half_pt=28)],
        align="center",
        space_before=120,
        space_after=80,
        line=280,
    )
    doc.add_paragraph(
        [RunSpec("SKEMA PROGRAM KEMITRAAN MASYARAKAT", bold=True, size_half_pt=24)],
        align="center",
        space_before=0,
        space_after=240,
        line=260,
    )
    doc.add_rule(thickness_eighth=12, space_before=40, space_after=140)
    doc.add_paragraph(
        [
            RunSpec(
                "PENGEMBANGAN SMART INTEGRATED POWER GRID DAN BUG PREVENTER "
                "BERBASIS ENERGI SURYA DAN INTERNET OF THINGS UNTUK MENDUKUNG KEGIATAN PERTANIAN",
                bold=True,
                size_half_pt=26,
            )
        ],
        align="center",
        space_before=40,
        space_after=100,
        line=300,
    )
    doc.add_rule(thickness_eighth=12, space_before=40, space_after=360)

    logo_path = BASE_DIR / "Images" / "logo-unair.png"
    rid, w_px, h_px = doc.add_image_media(logo_path)
    target_h = 6.0
    target_w = target_h * (w_px / h_px)
    drawing = doc.make_drawing_run(rid, cm_to_emu(target_w), cm_to_emu(target_h), "logo-unair.png")
    doc.body_elements.append(
        '<w:p><w:pPr><w:spacing w:before="120" w:after="360"/><w:jc w:val="center"/></w:pPr>'
        f"{drawing}</w:p>"
    )

    doc.add_paragraph(
        [RunSpec("Disusun Oleh:", bold=True, size_half_pt=24)],
        align="center",
        space_before=100,
        space_after=120,
    )
    doc.add_table(
        rows=[
            [("1. Pradithya Putra Galang Islami", 1, "l"), ("182241014", 1, "r")],
            [("2. Hendra Maulana", 1, "l"), ("182241043", 1, "r")],
        ],
        col_widths_twips=[cm_to_twips(8.5), cm_to_twips(3.0)],
        refs={},
        header_rows=0,
        default_size=24,
        bordered=False,
    )
    # Bold the author table runs cleanly by rewriting last table's runs? Simpler: pass \textbf in cells!
    doc.body_elements.pop()
    doc.body_elements.pop()
    doc.add_table(
        rows=[
            [(r"\textbf{1. Pradithya Putra Galang Islami}", 1, "l"), (r"\textbf{182241014}", 1, "r")],
            [(r"\textbf{2. Hendra Maulana}", 1, "l"), (r"\textbf{182241043}", 1, "r")],
        ],
        col_widths_twips=[cm_to_twips(8.2), cm_to_twips(2.8)],
        refs={},
        header_rows=0,
        default_size=24,
        bordered=False,
    )

    # Vertical push to bottom of A4 cover page
    doc.add_paragraph([RunSpec(" ", size_half_pt=24)], align="center", space_before=1600, space_after=0)
    for line in [
        "Program Studi S1 Fisika",
        "Fakultas Sains dan Teknologi",
        "Universitas Airlangga",
        "Surabaya",
        "2026",
    ]:
        doc.add_paragraph(
            [RunSpec(line, bold=True, size_half_pt=24)],
            align="center",
            space_before=0,
            space_after=60,
            line=260,
        )
    doc.add_section_break_after_cover()


def parse_list_items(block: str) -> list[str]:
    """Split an enumerate/itemize environment into top-level \\item chunks (preserving nested lists)."""
    items: list[str] = []
    depth = 0
    cur: list[str] = []
    i = 0
    n = len(block)
    in_item = False
    while i < n:
        m_beg = re.match(r"\\begin\{(enumerate|itemize)\}", block[i:])
        if m_beg:
            depth += 1
            cur.append(m_beg.group(0))
            i += m_beg.end()
            continue
        m_end = re.match(r"\\end\{(enumerate|itemize)\}", block[i:])
        if m_end:
            depth = max(0, depth - 1)
            cur.append(m_end.group(0))
            i += m_end.end()
            continue
        if depth == 0 and re.match(r"\\item\b", block[i:]):
            if in_item:
                items.append("".join(cur).strip())
                cur.clear()
            in_item = True
            i += 5
            continue
        if in_item:
            cur.append(block[i])
        i += 1
    if in_item and "".join(cur).strip():
        items.append("".join(cur).strip())
    return items


class ProposalCompiler:
    def __init__(self, doc: DocxBuilder, refs: dict[str, str]) -> None:
        self.doc = doc
        self.refs = refs
        self.fig_num = 0
        self.tbl_num = 0
        self.eq_num = 0
        self.app_idx = 0
        self.tikz_idx = 0

    def render_list(self, kind: str, opt_arg: str, body: str, level: int = 0) -> None:
        items = parse_list_items(body)
        left = 540 + level * 420
        hanging = 360
        for idx, item_tex in enumerate(items, 1):
            if kind == "itemize":
                label = "\u2022" if level == 0 else "\u25e6"
                lbl_bold = False
            else:
                if "Tahap" in opt_arg:
                    label = f"Tahap {idx} \u2013"
                    lbl_bold = True
                    left = 1080
                    hanging = 980
                elif r"\alph*" in opt_arg:
                    label = f"{chr(ord('a') + idx - 1)}."
                    lbl_bold = True
                elif r"(\Alph*)" in opt_arg:
                    label = f"({chr(ord('A') + idx - 1)})"
                    lbl_bold = True
                    left = 600
                    hanging = 440
                elif r"[\arabic*]" in opt_arg:
                    label = f"[{idx}]"
                    lbl_bold = False
                    left = 620
                    hanging = 480
                else:
                    label = f"{idx}."
                    lbl_bold = False

            # Check for nested enumerate/itemize or equation inside the item
            nested_pat = re.compile(
                r"(\\begin\{(enumerate|itemize)\}(?:\[([^\]]*)\])?([\s\S]*?)\\end\{\2\}|"
                r"\\begin\{equation\}([\s\S]*?)\\end\{equation\})"
            )
            parts = list(nested_pat.finditer(item_tex))
            if not parts:
                runs = [RunSpec(label + " ", bold=lbl_bold)]
                runs.extend(parse_inline_tex(item_tex, self.refs))
                self.doc.add_paragraph(
                    runs,
                    align="both",
                    space_before=0,
                    space_after=70,
                    line=272,
                    left_indent=left,
                    hanging=hanging,
                )
            else:
                pos = 0
                first_chunk = True
                for m in parts:
                    lead = item_tex[pos : m.start()].strip()
                    if lead:
                        runs = [RunSpec(label + " ", bold=lbl_bold)] if first_chunk else []
                        runs.extend(parse_inline_tex(lead, self.refs))
                        self.doc.add_paragraph(
                            runs,
                            align="both",
                            space_before=0,
                            space_after=60,
                            line=272,
                            left_indent=left,
                            hanging=hanging if first_chunk else 0,
                        )
                        first_chunk = False
                    if m.group(2) in ("enumerate", "itemize"):
                        self.render_list(m.group(2), m.group(3) or "", m.group(4), level=level + 1)
                    elif m.group(5) is not None:
                        self.eq_num += 1
                        self.doc.add_equation(m.group(5), self.eq_num)
                    pos = m.end()
                tail = item_tex[pos:].strip()
                if tail:
                    self.doc.add_paragraph(
                        parse_inline_tex(tail, self.refs),
                        align="both",
                        space_before=0,
                        space_after=70,
                        line=272,
                        left_indent=left,
                    )

    def render_tex_file(self, path: Path, is_appendix: bool = False) -> None:
        raw = strip_tex_comments(path.read_text(encoding="utf-8"))
        # Unwrap harmless grouping wrappers
        raw = raw.replace(r"\begingroup", "").replace(r"\endgroup", "")
        raw = re.sub(r"\\renewcommand\{\\arraystretch\}\{[^}]+\}", "", raw)
        raw = re.sub(r"\\addcontentsline\{[^}]+\}\{[^}]+\}\{[^}]+\}", "", raw)
        raw = re.sub(r"\\label\{[^}]+\}", "", raw)
        raw = re.sub(r"\\vspace\{[^}]+\}", "", raw)
        raw = re.sub(r"\\sloppy\b", "", raw)

        # Tokenize top-level environments and commands in exact document order
        token_re = re.compile(
            r"(?P<clearpage>\\clearpage\b)|"
            r"(?P<center>\\begin\{center\}([\s\S]*?)\\end\{center\})|"
            r"(?P<figure>\\begin\{figure\}(?:\[[^\]]*\])?([\s\S]*?)\\end\{figure\})|"
            r"(?P<table>\\begin\{table\}(?:\[[^\]]*\])?([\s\S]*?)\\end\{table\})|"
            r"(?P<longtable>\\begin\{longtable\}\{([^}]+)\}([\s\S]*?)\\end\{longtable\})|"
            r"(?P<tabularx>\\begin\{tabularx\}\{\\linewidth\}\{([^}]+)\}([\s\S]*?)\\end\{tabularx\})|"
            r"(?P<sigtab>\\hfill\s*\\begin\{tabular\}\{c\}([\s\S]*?)\\end\{tabular\})|"
            r"(?P<equation>\\begin\{equation\}([\s\S]*?)\\end\{equation\})|"
            r"(?P<verbatim>\\begin\{Verbatim\}\[([^\]]*)\]([\s\S]*?)\\end\{Verbatim\})|"
            r"(?P<list>\\begin\{(enumerate|itemize)\}(?:\[([^\]]*)\])?([\s\S]*?)\\end\{\14\})|"
            r"(?P<sec>\\(section|subsection|subsubsection)\*?\{([^}]+)\})"
        )

        # Because nested lists can occur inside enumerate, match top-level lists carefully by scanning manually!
        pos = 0
        n = len(raw)

        def emit_prose(chunk: str) -> None:
            chunk = chunk.strip()
            if not chunk:
                return
            for para in re.split(r"\n\s*\n", chunk):
                p = para.strip()
                if not p or p == r"\noindent":
                    continue
                p = re.sub(r"\s+", " ", p)
                runs = parse_inline_tex(p, self.refs)
                if runs:
                    self.doc.add_paragraph(runs, align="both", space_before=0, space_after=120)

        while pos < n:
            # Find next top-level structural construct
            m = re.search(
                r"\\clearpage\b|"
                r"\\begin\{(center|figure|table|longtable|tabularx|equation|Verbatim|enumerate|itemize)\}|"
                r"\\hfill\s*\\begin\{tabular\}\{c\}|"
                r"\\(section|subsection|subsubsection)\*?\{",
                raw[pos:],
            )
            if not m:
                emit_prose(raw[pos:])
                break

            emit_prose(raw[pos : pos + m.start()])
            cur = pos + m.start()

            if raw.startswith(r"\clearpage", cur):
                self.doc.add_page_break()
                pos = cur + len(r"\clearpage")
                continue

            if m.group(2):  # section / subsection / subsubsection
                sec_kind = m.group(2)
                brace_start = raw.index("{", cur)
                title, after = extract_brace_group(raw, brace_start)
                if sec_kind == "section":
                    if is_appendix:
                        letter = chr(ord("A") + self.app_idx)
                        self.app_idx += 1
                        title = f"{letter}  {title}"
                    self.doc.add_heading(title, 1, self.refs)
                elif sec_kind == "subsection":
                    self.doc.add_heading(title, 2, self.refs)
                else:
                    self.doc.add_heading(title, 3, self.refs)
                pos = after
                continue

            if raw[cur:].startswith(r"\hfill"):
                end_tag = r"\end{tabular}"
                end_idx = raw.index(end_tag, cur)
                inner = raw[raw.index("{c}", cur) + 3 : end_idx].strip()
                lines = [l.strip() for l in re.split(r"\\\\(?:\[[^\]]*\])?", inner) if l.strip()]
                for idx, ln in enumerate(lines):
                    sb = 480 if idx == len(lines) - 1 else (120 if idx == 0 else 20)
                    self.doc.add_paragraph(
                        parse_inline_tex(ln, self.refs, size_half_pt=20),
                        align="right",
                        space_before=sb,
                        space_after=40,
                        default_size=20,
                    )
                pos = end_idx + len(end_tag)
                continue

            env = m.group(1)
            # Find matching \end{env} with nesting support
            beg_pat = re.compile(rf"\\begin\{{{re.escape(env)}\}}")
            end_pat = re.compile(rf"\\end\{{{re.escape(env)}\}}")
            scan = cur + len(f"\\begin{{{env}}}")
            depth = 1
            while depth > 0 and scan < n:
                mb = beg_pat.search(raw, scan)
                me = end_pat.search(raw, scan)
                if not me:
                    raise ValueError(f"Unclosed \\begin{{{env}}} in {path}")
                if mb and mb.start() < me.start():
                    depth += 1
                    scan = mb.end()
                else:
                    depth -= 1
                    if depth == 0:
                        env_inner = raw[cur + len(f"\\begin{{{env}}}") : me.start()]
                        pos = me.end()
                        break
                    scan = me.end()

            if env == "center":
                # Handle LPPM letterhead + rule inside center
                segs = re.split(r"\\rule\{\\linewidth\}\{[^}]+\}(?:\[[^\]]*\])?", env_inner)
                for s_idx, seg in enumerate(segs):
                    if s_idx > 0:
                        self.doc.add_rule(thickness_eighth=8, space_before=40, space_after=60)
                    seg = seg.strip()
                    if not seg:
                        continue
                    for line in re.split(r"\\\\(?:\[[^\]]*\])?", seg):
                        ln = re.sub(r"\s+", " ", line.strip())
                        if not ln:
                            continue
                        self.doc.add_paragraph(
                            parse_inline_tex(ln, self.refs, size_half_pt=21),
                            align="center",
                            space_before=0,
                            space_after=40,
                            line=245,
                            default_size=21,
                        )
            elif env == "figure":
                self.fig_num += 1
                m_cap = re.search(r"\\caption\{", env_inner)
                caption = extract_brace_group(env_inner, m_cap.end() - 1)[0] if m_cap else ""
                m_tikz = re.search(r"\\begin\{tikzpicture\}[\s\S]*?\\end\{tikzpicture\}", env_inner)
                if m_tikz:
                    self.tikz_idx += 1
                    png_path = render_tikz_to_png(m_tikz.group(0), f"tikz_fig_{self.fig_num}")
                    self.doc.add_figure(png_path, caption, self.fig_num, self.refs, width_frac=0.96, max_height_cm=15.5)
                else:
                    m_img = re.search(r"\\includegraphics(?:\[([^\]]*)\])?\{([^}]+)\}", env_inner)
                    if m_img:
                        opts, rel_img = m_img.group(1) or "", m_img.group(2).strip()
                        m_wf = re.search(r"width=([\d.]+)\\linewidth", opts)
                        wf = float(m_wf.group(1)) if m_wf else 0.94
                        self.doc.add_figure(
                            BASE_DIR / rel_img, caption, self.fig_num, self.refs, width_frac=wf, max_height_cm=17.5
                        )
            elif env == "table":
                self.tbl_num += 1
                m_cap = re.search(r"\\caption\{", env_inner)
                caption = extract_brace_group(env_inner, m_cap.end() - 1)[0] if m_cap else ""
                m_tx = re.search(r"\\begin\{tabularx\}\{\\linewidth\}", env_inner)
                if m_tx:
                    col_spec, after_cs = extract_brace_group(env_inner, m_tx.end())
                    end_tx = env_inner.index(r"\end{tabularx}", after_cs)
                    body_tx = env_inner[after_cs:end_tx]
                    widths, aligns = parse_col_spec(col_spec)
                    rows = parse_tabular_body(body_tx, aligns)
                    sz = 18 if r"\footnotesize" in env_inner else 19
                    self.doc.add_table(
                        rows, widths, self.refs, header_rows=1, default_size=sz, caption=caption, tbl_num=self.tbl_num
                    )
            elif env == "longtable":
                self.tbl_num += 1
                col_spec, after_cs = extract_brace_group(env_inner, 0)
                body_lt = env_inner[after_cs:]
                m_cap = re.search(r"\\caption\{", body_lt)
                caption = extract_brace_group(body_lt, m_cap.end() - 1)[0] if m_cap else ""
                widths, aligns = parse_col_spec(col_spec)
                rows = parse_tabular_body(body_lt, aligns)
                self.doc.add_table(
                    rows, widths, self.refs, header_rows=1, default_size=17, caption=caption, tbl_num=self.tbl_num
                )
            elif env == "tabularx":
                # Uncaptioned metadata/survey tabularx
                _, after_w = extract_brace_group(env_inner, 0)  # {\linewidth}
                col_spec, after_cs = extract_brace_group(env_inner, after_w)
                body_tx = env_inner[after_cs:]
                widths, aligns = parse_col_spec(col_spec)
                rows = parse_tabular_body(body_tx, aligns)
                # Detect 2-row header (e.g., "Tahun Pertama" banner + column headers)
                h_rows = 2 if (len(rows) >= 2 and len(rows[0]) == 1 and rows[0][0][1] > 1) else 1
                sz = 17 if r"\scriptsize" in body_tx else 19
                self.doc.add_table(rows, widths, self.refs, header_rows=h_rows, default_size=sz)
            elif env == "equation":
                self.eq_num += 1
                self.doc.add_equation(env_inner, self.eq_num)
            elif env == "Verbatim":
                m_opt = re.match(r"\[([^\]]*)\]", env_inner)
                opt = m_opt.group(1) if m_opt else ""
                body_v = env_inner[m_opt.end() :] if m_opt else env_inner
                color = "0F6B6B" if "teal" in opt else "1E3A8A"
                v_lines = [ln for ln in body_v.strip("\n").splitlines()]
                self.doc.add_verbatim_box(v_lines, border_color=color)
            elif env in ("enumerate", "itemize"):
                s_env = env_inner.lstrip()
                if s_env.startswith("["):
                    opt, after_opt = extract_opt_bracket(s_env, 0)
                    body_l = s_env[after_opt:]
                else:
                    opt, body_l = "", env_inner
                self.render_list(env, opt, body_l, level=0)


def build_docx() -> Path:
    section_files = [
        BASE_DIR / "sections" / "00_metadata.tex",
        BASE_DIR / "sections" / "01_ringkasan.tex",
        BASE_DIR / "sections" / "02_pendahuluan.tex",
        BASE_DIR / "sections" / "03_permasalahan_solusi.tex",
        BASE_DIR / "sections" / "04_metode.tex",
        BASE_DIR / "sections" / "05_gambaran_ipteks.tex",
        BASE_DIR / "sections" / "06_peta_lokasi.tex",
        BASE_DIR / "sections" / "07_daftar_pustaka.tex",
    ]
    appendix_files = [
        BASE_DIR / "appendices" / "A_baseline_teknis.tex",
        BASE_DIR / "appendices" / "B_perhitungan_energi.tex",
        BASE_DIR / "appendices" / "C_diagram_sistem.tex",
        BASE_DIR / "appendices" / "D_rab_rinci.tex",
        BASE_DIR / "appendices" / "E_pengujian_fmea.tex",
        BASE_DIR / "appendices" / "F_data_pendukung_mitra.tex",
    ]

    refs = collect_labels(section_files + appendix_files)
    doc = DocxBuilder()
    build_cover_page(doc)

    compiler = ProposalCompiler(doc, refs)
    for idx, sf in enumerate(section_files):
        compiler.render_tex_file(sf, is_appendix=False)
        if idx == 0:  # \clearpage after 00_metadata
            doc.add_page_break()

    doc.add_page_break()
    for idx, af in enumerate(appendix_files):
        compiler.render_tex_file(af, is_appendix=True)
        if idx < len(appendix_files) - 1:
            doc.add_page_break()

    doc.write(OUTPUT_DOCX)
    print(
        f"DOCX build SUCCESSFUL -> {OUTPUT_DOCX.name} "
        f"({OUTPUT_DOCX.stat().st_size:,} bytes | "
        f"{compiler.fig_num} figures, {compiler.tbl_num} captioned tables, "
        f"{compiler.eq_num} OMML equations)"
    )
    return OUTPUT_DOCX


if __name__ == "__main__":
    build_docx()
