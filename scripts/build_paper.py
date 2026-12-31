"""Build the cleanly typeset Discrete Mathematics paper (both .docx and .tex).

Outputs:
  1. report/基于图着色的大学考试排程算法比较研究_精简版.docx
     - Concise, zero-fluff content with comfortable academic spacing (no cramming)
     - Properly rendered native Word OMML equations (xml:space="preserve", native
       operator spacing, Unicode minus, <m:bar>, <m:sSubSup>, numbered display equations)
     - Monospace styling for inline code identifiers (zero raw markdown backticks)
     - Airy three-line tables (booktabs-style) with unified units and scientific notation
  2. report/基于图着色的大学考试排程算法比较研究.tex
     - Clean XeLaTeX / Overleaf-ready source matching the exact same content & figures
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path
from statistics import mean

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement as O, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "results" / "figures"
OUT_DOCX = ROOT / "report" / "基于图着色的大学考试排程算法比较研究_精简版.docx"
OUT_TEX = ROOT / "report" / "基于图着色的大学考试排程算法比较研究.tex"

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


# -------------------- Native Word OMML Math Helpers --------------------
def _xml_esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _m_run(text: str, normal: bool = False, size_pt: float | None = None) -> str:
    r"""Create a Word OMML math run (<m:r>) with Cambria Math and preserved spaces.

    Important: leave normal=False for variables, digits, brackets, and math operators
    so Word applies native Cambria Math italic/upright rules and automatic operator
    spacing. Only pass normal=True for explicit upright words (\text, \mathrm, \max, \min).
    """
    esc = _xml_esc(text)
    rpr = "<m:rPr><m:nor/></m:rPr>" if normal else ""
    sz_xml = ""
    if size_pt is not None:
        half_pt = int(round(size_pt * 2))
        sz_xml = f'<w:sz w:val="{half_pt}"/><w:szCs w:val="{half_pt}"/>'
    return (
        f'<m:r>{rpr}'
        f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>{sz_xml}</w:rPr>'
        f'<m:t xml:space="preserve">{esc}</m:t></m:r>'
    )


def _m_sup(base_xml: str, sup_xml: str) -> str:
    return f"<m:sSup><m:e>{base_xml}</m:e><m:sup>{sup_xml}</m:sup></m:sSup>"


def _m_sub(base_xml: str, sub_xml: str) -> str:
    return f"<m:sSub><m:e>{base_xml}</m:e><m:sub>{sub_xml}</m:sub></m:sSub>"


def _m_subsup(base_xml: str, sub_xml: str, sup_xml: str) -> str:
    return f"<m:sSubSup><m:e>{base_xml}</m:e><m:sub>{sub_xml}</m:sub><m:sup>{sup_xml}</m:sup></m:sSubSup>"


def _m_bar(inner_xml: str) -> str:
    return f'<m:bar><m:barPr><m:pos m:val="top"/></m:barPr><m:e>{inner_xml}</m:e></m:bar>'


# Ordered longest-first so e.g. \setminus matches before \set, \leftarrow before \le
LATEX_SYMBOLS = [
    (r"\leftarrow", "←"),
    (r"\setminus", "∖"),
    (r"\subseteq", "⊆"),
    (r"\emptyset", "∅"),
    (r"\forall", "∀"),
    (r"\exists", "∃"),
    (r"\Delta", "Δ"),
    (r"\times", "×"),
    (r"\Omega", "Ω"),
    (r"\omega", "ω"),
    (r"\cdot", "·"),
    (r"\dots", "…"),
    (r"\quad", "\u2003"),
    (r"\chi", "χ"),
    (r"\mid", "∣"),
    (r"\cup", "∪"),
    (r"\cap", "∩"),
    (r"\sim", "∼"),
    (r"\le", "≤"),
    (r"\ge", "≥"),
    (r"\ne", "≠"),
    (r"\in", "∈"),
    (r"\to", "→"),
    (r"\mu", "μ"),
    (r"\bigl", ""),
    (r"\bigr", ""),
    (r"\left", ""),
    (r"\right", ""),
    (r"\{", "{"),
    (r"\}", "}"),
    (r"\%", "%"),
    (r"\,", "\u2009"),
    (r"\:", "\u2005"),
    (r"\;", "\u2004"),
    (r"\ ", " "),
]


def latex_to_omml_inner(expr: str, size_pt: float | None = None) -> str:
    """Convert a LaTeX math expression into clean Word OMML XML."""
    s = expr.strip()
    out: list[str] = []
    i = 0
    n = len(s)

    def mrun(txt: str, normal: bool = False) -> str:
        return _m_run(txt, normal=normal, size_pt=size_pt)

    def read_group(pos: int) -> tuple[str, int]:
        while pos < n and s[pos] == " ":
            pos += 1
        if pos < n and s[pos] == "{":
            depth = 0
            start = pos + 1
            j = pos
            while j < n:
                if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
                    depth += 1
                elif s[j] == "}" and (j == 0 or s[j - 1] != "\\"):
                    depth -= 1
                    if depth == 0:
                        return s[start:j], j + 1
                j += 1
        if pos < n and s[pos] == "\\":
            # Read a single control sequence as one atom
            j = pos + 1
            while j < n and s[j].isalpha():
                j += 1
            return s[pos:j], j
        return (s[pos] if pos < n else ""), pos + 1

    while i < n:
        ch = s[i]

        # Upright text / roman commands (keep ASCII hyphen inside text!)
        if s.startswith(r"\text", i):
            grp, i = read_group(i + 5)
            out.append(mrun(grp, normal=True))
            continue
        if s.startswith(r"\mathrm", i):
            grp, i = read_group(i + 7)
            out.append(mrun(grp, normal=True))
            continue
        if s.startswith(r"\overline", i):
            grp, i = read_group(i + 9)
            out.append(_m_bar(latex_to_omml_inner(grp, size_pt=size_pt)))
            continue
        if s.startswith(r"\bar", i):
            grp, i = read_group(i + 4)
            out.append(_m_bar(latex_to_omml_inner(grp, size_pt=size_pt)))
            continue
        if s.startswith(r"\max", i) and (i + 4 == n or not s[i + 4].isalpha()):
            out.append(mrun("max", normal=True))
            i += 4
            continue
        if s.startswith(r"\min", i) and (i + 4 == n or not s[i + 4].isalpha()):
            out.append(mrun("min", normal=True))
            i += 4
            continue

        # Subscript / superscript (including combined sSubSup)
        if ch in ("_", "^") and out:
            sub_expr: str | None = None
            sup_expr: str | None = None
            while i < n and s[i] in ("_", "^"):
                kind = s[i]
                grp, i = read_group(i + 1)
                if kind == "_":
                    sub_expr = grp
                else:
                    sup_expr = grp
            base = out.pop()
            if sub_expr is not None and sup_expr is not None:
                out.append(_m_subsup(base, latex_to_omml_inner(sub_expr, size_pt=size_pt), latex_to_omml_inner(sup_expr, size_pt=size_pt)))
            elif sub_expr is not None:
                out.append(_m_sub(base, latex_to_omml_inner(sub_expr, size_pt=size_pt)))
            else:
                out.append(_m_sup(base, latex_to_omml_inner(sup_expr or "", size_pt=size_pt)))
            continue

        # Known LaTeX symbol commands
        if ch == "\\":
            matched = False
            for cmd, uni in LATEX_SYMBOLS:
                if s.startswith(cmd, i):
                    # Ensure word commands don't prefix-match longer words (e.g., \in vs \infty)
                    if cmd[1:].isalpha() and (i + len(cmd) < n) and s[i + len(cmd)].isalpha():
                        continue
                    if uni:
                        out.append(mrun(uni, normal=False))
                    i += len(cmd)
                    matched = True
                    break
            if matched:
                continue
            raise ValueError(f"Unsupported LaTeX command at position {i} in: {expr!r}")

        # ASCII hyphen in math mode -> true Unicode minus U+2212
        if ch == "-":
            out.append(mrun("−", normal=False))
            i += 1
            continue

        # Grouping braces used directly without _ / ^
        if ch in ("{", "}"):
            i += 1
            continue

        # Coalesce consecutive digits into a single run for cleaner kerning
        if ch.isdigit() or (ch == "." and i + 1 < n and s[i + 1].isdigit()):
            j = i
            while j < n and (s[j].isdigit() or s[j] == "."):
                j += 1
            out.append(mrun(s[i:j], normal=False))
            i = j
            continue

        out.append(mrun(ch, normal=False))
        i += 1

    return "".join(out)


def append_omml(paragraph, latex_expr: str, display: bool = False, size_pt: float | None = None):
    inner = latex_to_omml_inner(latex_expr, size_pt=size_pt)
    if display:
        xml = f'<m:oMathPara xmlns:m="{M_NS}" xmlns:w="{W_NS}"><m:oMath>{inner}</m:oMath></m:oMathPara>'
    else:
        xml = f'<m:oMath xmlns:m="{M_NS}" xmlns:w="{W_NS}">{inner}</m:oMath>'
    paragraph._p.append(parse_xml(xml))


# -------------------- Data & Styling Helpers --------------------
def load_summary():
    with (ROOT / "results" / "exact" / "summary.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with (ROOT / "results" / "exact" / "proof.csv").open(encoding="utf-8") as f:
        proofs = list(csv.DictReader(f))
    return rows, mean(int(r["chi"]) for r in proofs)


def find_row(rows, alg, n="all", p="all"):
    return next(r for r in rows if r["algorithm"] == alg and r["n"] == str(n) and r["p"] == str(p))


def set_run_font(run, size, bold=False, face="宋体", color="1E293B", mono=False):
    if mono:
        run.font.name = "Consolas"
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Consolas")
    else:
        run.font.name = "Times New Roman"
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), face)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)
    return run


def add_rich_text(p, text: str, size=10.5, bold=False, face="宋体", color="1E293B"):
    """Parse inline $...$ LaTeX math -> OMML, and `...` code -> Consolas monospace."""
    tokens = re.split(r"(\$[^$]+\$|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("$") and tok.endswith("$"):
            append_omml(p, tok[1:-1], display=False, size_pt=size)
        elif tok.startswith("`") and tok.endswith("`"):
            code_sz = max(size - 0.8, 7.5)
            r = p.add_run(tok[1:-1])
            set_run_font(r, code_sz, bold=bold, color="0F172A", mono=True)
            shd = O("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "F1F5F9")
            r._element.get_or_add_rPr().append(shd)
        else:
            # Handle explicit soft line breaks inside table cells
            lines = tok.split("\n")
            for idx, seg in enumerate(lines):
                if idx > 0:
                    p.add_run().add_break()
                if seg:
                    set_run_font(p.add_run(seg), size, bold=bold, face=face, color=color)


def set_three_line_borders(table):
    tblPr = table._tbl.tblPr
    borders = O("w:tblBorders")
    for side, val, sz, color in [
        ("top", "single", "12", "0F172A"),
        ("bottom", "single", "12", "0F172A"),
        ("insideH", "single", "4", "CBD5E1"),
        ("left", "none", "0", "auto"),
        ("right", "none", "0", "auto"),
        ("insideV", "none", "0", "auto"),
    ]:
        b = O(f"w:{side}")
        b.set(qn("w:val"), val)
        if sz != "0":
            b.set(qn("w:sz"), sz)
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), color)
        borders.append(b)
    tblPr.append(borders)


def set_borderless(table):
    tblPr = table._tbl.tblPr
    borders = O("w:tblBorders")
    for side in ("top", "bottom", "left", "right", "insideH", "insideV"):
        b = O(f"w:{side}")
        b.set(qn("w:val"), "none")
        borders.append(b)
    tblPr.append(borders)


def set_col_widths(table, widths_cm: list[float]):
    """Set fixed tblLayout + explicit tblGrid + per-cell tcW for Word & LibreOffice parity."""
    total_dxa = int(round(sum(widths_cm) * 566.929))
    tblPr = table._tbl.tblPr
    tblW = O("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    tblLayout = O("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    # Replace tblGrid
    old_grid = table._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        table._tbl.remove(old_grid)
    grid = O("w:tblGrid")
    for w_cm in widths_cm:
        gc = O("w:gridCol")
        gc.set(qn("w:w"), str(int(round(w_cm * 566.929))))
        grid.append(gc)
    tblPr.addnext(grid)


def set_cell_margins(cell, top=65, bottom=65, left=80, right=80):
    """Cell padding in dxa (1 pt = 20 dxa). 65 dxa ≈ 3.25 pt."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = O("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = O(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def fmt_time_pair(us: float, lower_bound: bool = False) -> tuple[str, str]:
    """Return (docx_str, tex_str) using μs under 1 ms, and scientific notation + (ms) above."""
    if us >= 1000.0:
        exp = int(math.floor(math.log10(us)))
        mant = us / (10 ** exp)
        ms = us / 1000.0
        ms_str = f"{ms:.0f}" if ms >= 100 else f"{ms:.1f}"
        pre = r"\ge " if lower_bound else ""
        val = f"${pre}{mant:.2f}\\times 10^{{{exp}}}$\n({ms_str} ms)"
        tex = f"${pre}{mant:.2f}\\times 10^{{{exp}}}$\\\\({ms_str}\\,ms)"
        return val, tex
    if lower_bound:
        return f"$\\ge {us:.2f}$", f"$\\ge {us:.2f}$"
    return f"{us:.2f}", f"{us:.2f}"


# -------------------- Build Table 2 Rows --------------------
def prepare_table2_data(rows, mean_chi):
    alg_order = [
        ("G", "Greedy (G)"),
        ("WP", "Welsh–Powell (WP)"),
        ("DS", "DSATUR (DS)"),
        ("G_CCE", "G + CCE"),
        ("WP_CCE", "WP + CCE"),
        ("DS_CCE", "DS + CCE"),
        ("BT_dynamic", "BT-Dynamic"),
        ("BT_fixed", "BT-Fixed (限时 1 s)"),
    ]
    docx_rows = [[
        "算法",
        "平均时段\n$k$",
        "命中率",
        "平均差距\n$k - \\chi$",
        "n = 10\n(μs)",
        "n = 30\n(μs)",
        "n = 60\n(μs)",
        "全样本均值\n(μs)",
        "完成证明",
    ]]
    tex_rows = []
    for code, label in alg_order:
        r_all = find_row(rows, code, "all", "all")
        r10 = find_row(rows, code, 10, "all")
        r30 = find_row(rows, code, 30, "all")
        r60 = find_row(rows, code, 60, "all")
        if code == "BT_fixed":
            t60_lb = (float(r60["total_cpu_us"]) + 120 * 1e6) / 200.0
            tall_lb = (float(r_all["total_cpu_us"]) + 120 * 1e6) / 600.0
            c60_d, c60_t = fmt_time_pair(t60_lb, True)
            call_d, call_t = fmt_time_pair(tall_lb, True)
        else:
            c60_d, c60_t = fmt_time_pair(float(r60["mean_cpu_us"]))
            call_d, call_t = fmt_time_pair(float(r_all["mean_cpu_us"]))
        c10_d, c10_t = fmt_time_pair(float(r10["mean_cpu_us"]))
        c30_d, c30_t = fmt_time_pair(float(r30["mean_cpu_us"]))
        k_str = f"{mean_chi + float(r_all['mean_gap']):.3f}"
        hit_str = f"{float(r_all['hit_rate']) * 100:.2f}%"
        gap_str = f"{float(r_all['mean_gap']):.3f}"
        sol_str = f"{r_all['solved']}/600"
        docx_rows.append([label, k_str, hit_str, gap_str, c10_d, c30_d, c60_d, call_d, sol_str])
        tex_rows.append([label, k_str, hit_str.replace("%", r"\%"), gap_str, c10_t, c30_t, c60_t, call_t, sol_str])
    return docx_rows, tex_rows


# -------------------- Word (.docx) Builder --------------------
def build_docx(rows, mean_chi):
    doc = Document()

    # Comfortable A4 margins (text width = 21.0 - 4.8 = 16.2 cm)
    sec = doc.sections[0]
    sec.page_height = Cm(29.7)
    sec.page_width = Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(2.4)
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.1)
    sec.header_distance = sec.footer_distance = Cm(1.1)

    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(hdr.add_run("离散数学课程论文　　基于图着色的大学考试排程算法比较研究"), 8.5, False, "宋体", "64748B")

    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = O("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    ftr._p.append(fld)

    doc.core_properties.title = "基于图着色的大学考试排程算法比较研究"

    def add_p(text="", size=10.5, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              space_before=0, space_after=4.8, line=18.0, bold=False, face="宋体", color="1E293B"):
        p = doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.first_line_indent = Pt(size * 2 if indent else 0)
        pf.line_spacing = Pt(line)
        pf.widow_control = True
        add_rich_text(p, text, size=size, bold=bold, face=face, color=color)
        return p

    def add_bullet(label_bold: str, body: str, space_after=3.5):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Cm(0.55)
        pf.first_line_indent = Cm(-0.35)
        pf.space_before = Pt(0)
        pf.space_after = Pt(space_after)
        pf.line_spacing = Pt(17.5)
        set_run_font(p.add_run("•  "), 10.0, bold=True, color="334155")
        if label_bold:
            add_rich_text(p, label_bold, size=10.0, bold=True, face="黑体", color="0F172A")
        add_rich_text(p, body, size=10.0, bold=False, face="宋体", color="1E293B")
        return p

    def add_eq(latex_expr: str, number: str):
        """Centered display equation with right-aligned equation number."""
        tbl = doc.add_table(rows=1, cols=3)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_borderless(tbl)
        widths = [1.4, 13.4, 1.4]
        set_col_widths(tbl, widths)
        cells = tbl.rows[0].cells
        for c, w in zip(cells, widths):
            c.width = Cm(w)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(c, top=70, bottom=70, left=20, right=20)
        # Empty left cell for exact visual centering
        cells[0].paragraphs[0].paragraph_format.space_after = Pt(0)
        # Center math cell
        mp = cells[1].paragraphs[0]
        mp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        mp.paragraph_format.space_before = Pt(0)
        mp.paragraph_format.space_after = Pt(0)
        append_omml(mp, latex_expr, display=True)
        # Right equation number
        np_ = cells[2].paragraphs[0]
        np_.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        np_.paragraph_format.space_before = Pt(0)
        np_.paragraph_format.space_after = Pt(0)
        set_run_font(np_.add_run(f"({number})"), 10.0, False, "宋体", "334155")
        # Small vertical cushion after display equation
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(2)
        sp.paragraph_format.line_spacing = Pt(3)

    def add_h1(text: str, page_break: bool = False):
        p = doc.add_paragraph(style="Heading 1")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.space_before = Pt(11)
        pf.space_after = Pt(5)
        pf.line_spacing = Pt(21)
        pf.keep_with_next = True
        pf.page_break_before = page_break
        set_run_font(p.add_run(text), 13.5, True, "黑体", "0F172A")
        return p

    def add_h2(text: str):
        p = doc.add_paragraph(style="Heading 2")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.space_before = Pt(8)
        pf.space_after = Pt(3.5)
        pf.line_spacing = Pt(18)
        pf.keep_with_next = True
        set_run_font(p.add_run(text), 11.0, True, "黑体", "1E293B")
        return p

    def add_cap(text: str, space_before=3, space_after=6, keep_with_next=False):
        p = add_p(text, size=9.2, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
                  space_before=space_before, space_after=space_after, line=14.5,
                  bold=True, face="黑体", color="0F172A")
        p.paragraph_format.keep_with_next = keep_with_next
        return p

    def add_note(text: str):
        return add_p(text, size=8.6, indent=False, align=WD_ALIGN_PARAGRAPH.LEFT,
                     space_before=2, space_after=6, line=13.5, face="宋体", color="475569")

    def add_fig(filename: str, width_cm: float, caption: str):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(FIG_DIR / filename), width=Cm(width_cm))
        add_cap(caption, space_before=2, space_after=7)

    def add_table(data, widths_cm, font_size=8.4, align_left_cols=(), header_bottom=True):
        tbl = doc.add_table(rows=0, cols=len(widths_cm))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_three_line_borders(tbl)
        set_col_widths(tbl, widths_cm)
        for r_idx, row in enumerate(data):
            cells = tbl.add_row().cells
            trPr = tbl.rows[r_idx]._tr.get_or_add_trPr()
            trPr.append(O("w:cantSplit"))
            if r_idx == 0:
                trPr.append(O("w:tblHeader"))
            for c_idx, (cell, val) in enumerate(zip(cells, row)):
                cell.width = Cm(widths_cm[c_idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(cell, top=68, bottom=68, left=60, right=60)
                p = cell.paragraphs[0]
                p.alignment = (
                    WD_ALIGN_PARAGRAPH.LEFT
                    if (c_idx in align_left_cols and r_idx > 0)
                    else WD_ALIGN_PARAGRAPH.CENTER
                )
                pf = p.paragraph_format
                pf.space_before = Pt(0)
                pf.space_after = Pt(0)
                pf.line_spacing = Pt(12.8)
                add_rich_text(
                    p, str(val), size=font_size, bold=(r_idx == 0),
                    face="黑体" if r_idx == 0 else "宋体",
                    color="0F172A" if r_idx == 0 else "1E293B",
                )
                tcPr = cell._tc.get_or_add_tcPr()
                if r_idx == 0:
                    sh = O("w:shd")
                    sh.set(qn("w:fill"), "E2E8F0")
                    tcPr.append(sh)
                    if header_bottom:
                        tcB = O("w:tcBorders")
                        btm = O("w:bottom")
                        btm.set(qn("w:val"), "single")
                        btm.set(qn("w:sz"), "8")
                        btm.set(qn("w:space"), "0")
                        btm.set(qn("w:color"), "0F172A")
                        tcB.append(btm)
                        tcPr.append(tcB)
                elif r_idx % 2 == 0:
                    sh = O("w:shd")
                    sh.set(qn("w:fill"), "F8FAFC")
                    tcPr.append(sh)

    # ==================== TITLE BLOCK ====================
    add_p(
        "基于图着色的大学考试排程算法比较研究",
        size=18, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=2, space_after=6, line=26, bold=True, face="黑体", color="0F172A",
    )
    add_p(
        "姓名：庄惠晴　　学号：2026080014　　课程：离散数学",
        size=10.0, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0, space_after=10, line=16, color="334155",
    )

    # ==================== ABSTRACT ====================
    add_h1("摘要")
    add_p(
        "考试排程要求存在共同考生的两门课程不能同时开考，可建模为无向简单图 $G = (V, E)$ 的顶点着色问题，最少时段数即色数 $\\chi(G)$。"
        "本文在 Erdős–Rényi 随机图模型 $G(n, p)$ 上生成 600 张冲突图（$n \\in \\{10, 30, 60\\}$，$p \\in \\{0.1, 0.3, 0.5, 0.7\\}$，每组 50 张），"
        "用 C++17 同机配对评测 8 种算法：3 种经典启发式（Greedy、Welsh–Powell、DSATUR）、3 种叠加颜色类消除（CCE）后处理的版本，以及固定顺序回溯（BT-Fixed，单图限时 1 s）与动态回溯（BT-Dynamic）。"
    )
    add_p(
        "实验结果表明：（1）小图（$n \\le 30$）上各算法均为微秒级；但增至 $n = 60$ 时，BT-Fixed 在 $p \\ge 0.5$ 全部超时（$n = 60$ 共 120/200 张超过 1 s），BT-Dynamic 虽解完全部 600 张图，均值仍骤升至 41.0 ms（最慢 1.16 s），较 DS + CCE（12.9 $\\mu\\text{s}$）慢约 3,000 至 90,000 倍。"
        "（2）快速算法中 DSATUR + CCE 表现最佳，全样本平均 6.935 场（距最优平均多 0.537 场，精确命中率 62.67%），平均耗时 5.54 $\\mu\\text{s}$。"
        "（3）CCE 对弱初排（Greedy / WP）改善显著（49.5% / 29.3%），但对 DSATUR 仅改善 4.7%（仅 6 张转为精确最优），且会止步于 $b$-着色局部最优。"
    )
    add_p(
        "关键词：图着色；考试排程；颜色类消除（CCE）；DSATUR；精确回溯；NP 完全性",
        size=9.8, indent=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=2, space_after=6, bold=True, face="黑体",
    )

    # ==================== 1. INTRODUCTION ====================
    add_h1("1  引言")
    add_p(
        "离散数学课堂介绍了顶点着色与色数 $\\chi(G)$ 的定义，但很少量化比较不同着色算法在较大规模图上的真实差距。"
        "以大学考试排程为例：每门课对应一个顶点，存在共同考生的两门课连一条无向边，同色顶点安排在同一时段，最少时段数即为 $\\chi(G)$。"
    )
    add_p("本文主要讨论三个问题：")
    add_bullet("初排顺序差异：", "Greedy、Welsh–Powell（WP）与 DSATUR 三种经典顺序在时段数与运行速度上差多少？")
    add_bullet("CCE 后处理的真实价值：", "颜色类消除（CCE）的原理是什么、究竟能省下多少时段、为何会陷入局部最优？")
    add_bullet("启发式与精确搜索的权衡：", "多项式启发式与精确回溯（BT-Fixed、BT-Dynamic）在最优性与时间成本上的权衡边界在哪里？", space_after=5)

    # ==================== 2. LITERATURE REVIEW ====================
    add_h1("2  文献综述")
    add_p(
        "图着色启发式方面，Welsh 与 Powell（1967）[7] 提出按顶点度数降序着色，并给出经典度序列上界："
    )
    add_eq(r"\chi(G) \le 1 + \max_{i} \min(d_i, i - 1)", "1")
    add_p(
        "其中 $d_1 \\ge d_2 \\ge \\dots \\ge d_n$ 为降序顶点度数。Brélaz（1979）[1] 进一步提出动态饱和度优先算法 DSATUR，每步选择相邻已着色顶点占用不同颜色种数最多的顶点，在稀疏与中等密度图上显著优于静态排序。"
    )
    add_p(
        "考试排程应用方面，Carter 等（1996）[2] 与 Qu 等（2009）[6] 系统评估了构造启发式与现实约束（考场容量、连考间隔等）；本文聚焦纯冲突图模型，以纯粹度量算法本身的排序与搜索差异。"
    )
    add_p(
        "后处理方面，将某一颜色类整体重染以消色的思路源于 Irving 与 Manlove（1999）[5] 研究的 $b$-着色理论——当每个颜色类均存在邻居覆盖其余全部颜色的顶点时，单类消除即终止。CCE 的思路并非本文首创；本文将其固定为确定性的最小类优先规则，统一接入三种初排，并在 600 张图上以精确色数 $\\chi(G)$ 为基准比较其实际效果。"
    )
    add_p(
        "计算复杂性方面，Garey 等（1976）[4] 证明一般图 3-可着色性判定为 NP 完全问题，因此精确求解通常依赖团下界、对称破除与动态剪枝回溯。"
    )

    # ==================== 3. METHODOLOGY ====================
    add_h1("3  研究方法与实验设计")

    add_h2("3.1  数学模型与 600 张随机冲突图基准")
    add_p(
        "设无向简单图 $G = (V, E)$，$V = \\{0, 1, \\dots, n - 1\\}$ 表示 $n$ 门课，合法排程 $c: V \\to \\{0, \\dots, k - 1\\}$ 满足 $\\forall (u, v) \\in E,\\; c(u) \\ne c(v)$。"
        "若图含大小为 $L$ 的团（两两冲突的课程子集），则必有上下界不等式："
    )
    add_eq(r"L \le \omega(G) \le \chi(G) \le k", "2")
    add_p(
        "其中 $\\omega(G)$ 为最大团大小；当 $L = k$ 时即直接证明该排程最优。"
        "实验采用 Erdős–Rényi（1959）[3] 随机图模型 $G(n, p)$：对每对课程 $u < v$ 独立以概率 $p$ 连一条无向边。"
        "参数取 $n \\in \\{10, 30, 60\\}$、$p \\in \\{0.1, 0.3, 0.5, 0.7\\}$，共 12 组，每组由主种子 20261230 经 `mt19937` 独立生成 50 张图，总计 600 张。"
    )

    add_h2("3.2  八种算法实现")
    add_bullet(
        "Greedy（G）：",
        "按顶点编号 $0, 1, \\dots, n - 1$ 顺序依次分配最小合法时段（First-Fit）。",
    )
    add_bullet(
        "Welsh–Powell（WP）：",
        "按度数降序（平局按编号升序）生成静态序列后执行 First-Fit。",
    )
    add_bullet(
        "DSATUR（DS）：",
        "每步动态选取饱和度最大（平局按剩余未着色度数降序、再按编号升序）的顶点执行 First-Fit。",
    )
    add_bullet(
        "颜色类消除（CCE）：",
        "设当前时段集 $S = \\{0, \\dots, k - 1\\}$，时段 $i$ 课程集 $C_i = \\{v \\in V \\mid c(v) = i\\}$，定义顶点 $v$ 的合法替代时段集为：",
        space_after=2,
    )
    add_eq(r"A(v) = S \setminus \bigl(\{c(v)\} \cup \{c(u) \mid u \in N(v)\}\bigr)", "3")
    add_p(
        "命题 1：在其余时段安排保持不变时，$C_i$ 可整体清空，当且仅当 $\\forall v \\in C_i,\\; A(v) \\ne \\emptyset$。"
        "（证明：因 $C_i$ 为独立集、类内任意两顶点无边相连，各顶点同时改染为各自 $A(v)$ 中任意颜色，既不与外部邻居冲突，也不在类内产生新冲突；必要性显然。）"
    )
    add_p(
        "CCE 每轮为每个顶点求最小替代色，在所有未被封锁（不存在 $A(v) = \\emptyset$ 顶点）的类中选顶点数最少者整体迁移并压缩编号，循环至所有类均被封锁。"
        "但 CCE 仅执行单类局部移动：图 1 的 $P_6$ 反例表明，在合法 3-着色下三类均被红框顶点封锁，CCE 会停止在 3 色 $b$-着色局部最优，无法达到 $\\chi(P_6) = 2$。"
    )
    add_bullet(
        "固定顺序回溯（BT-Fixed）：",
        "以 DS + CCE 得上界 $K$、以贪心团得下界 $L$，递增测试 $k = L, \\dots, K - 1$ 是否存在合法 $k$-着色（已用 $q$ 色时仅试 $0, \\dots, \\min(k - 1, q)$ 以破除颜色置换对称）。按固定度降序回溯，单图限时 1 s。",
    )
    add_bullet(
        "动态回溯（BT-Dynamic）：",
        "先分支定界求精确最大团 $\\omega(G)$ 并固定团色 $0, \\dots, \\omega(G) - 1$，再以 64 位位掩码（适用于 $n \\le 64$）动态选择禁用色最多的顶点，配合前向检验（任一未着色邻居失去全部 $k$ 色立即剪枝回退）。",
        space_after=5,
    )

    add_fig("p6_counterexample.png", 13.8, "图 1  路径 $P_6$ 上的 CCE 局部最优反例：3-色 $b$-着色下三类均被封锁，而精确最优为 $\\chi(P_6) = 2$")

    add_cap("表 1  八种算法的复杂度与特性对比（邻接矩阵占 $O(n^2)$ 空间，$K$ 为初始上界）", space_before=4, space_after=4, keep_with_next=True)
    add_table([
        ["算法", "核心机制", "最坏时间复杂度", "辅助空间", "最优性保证", "核心权衡"],
        ["Greedy (G)", "按编号顺序 First-Fit", "$O(n^2)$", "$O(n)$", "无", "最快，质量最差"],
        ["WP", "静态度降序 First-Fit", "$O(n^2)$", "$O(n)$", "无", "简单较快，忽略动态约束"],
        ["DSATUR (DS)", "动态饱和度 + 剩余度优先", "$O(n^2)$", "$O(n^2)$", "无", "初排质量最佳"],
        ["G / WP / DS + CCE", "对应初排 + 迭代最小类消除", "$O(n^3)$", "$O(n)$ / $O(n^2)$", "无（止于 $b$-着色）", "微秒级局部修复"],
        ["BT-Fixed", "贪心团下界 + 静态度序回溯", "$O(n^2 K^n)$", "$O(n)$", "超时前完备", "大图高密度严重超时"],
        ["BT-Dynamic", "最大团固定 + 动态选点 + 前向检验", "$O(n^2(2^n + K^n))$", "$O(n)$", "100% 保证 $\\chi(G)$", "600 图全解，高密大图长尾"],
    ], [2.65, 3.65, 3.15, 1.90, 2.25, 2.60], font_size=8.3, align_left_cols=(1, 5))

    add_p(
        "实验环境：Intel Core 7 240H，WSL2 Debian 13，GCC 14.4.0，C++17 `-O2` 单线程。"
        "8 种算法同机顺序评测，预热后倍增重复次数至单批 CPU 时间 $\\ge 5\\,\\text{ms}$，取 5 批中位数作为该图耗时。"
        "全部 4,800 份结果均通过逐边无冲突校验；精确求解器另在 5 顶点全部 1,024 张图上与暴力枚举交叉核对无误。",
        space_before=5, space_after=6,
    )

    # ==================== 4. RESULTS ====================
    add_h1("4  实验结果与分析")

    add_cap("表 2  八种算法在 600 张冲突图上的质量与分规模耗时对比（平均精确色数 $\\overline{\\chi} = 6.398$）", space_before=3, space_after=4, keep_with_next=True)
    t2_docx, _ = prepare_table2_data(rows, mean_chi)
    add_table(t2_docx, [2.65, 1.35, 1.30, 1.45, 1.35, 1.35, 2.60, 2.60, 1.55], font_size=8.2, align_left_cols=(0,))
    add_note(
        "注：超过 1 ms 的耗时以科学计数法表示并在括号内注明毫秒值。"
        "为避免剔除超时图造成的幸存者偏差，BT-Fixed 未完成的 120 张 $n = 60$ 图按 1 s（$10^6\\,\\mu\\text{s}$）下界计入均值（标 $\\ge$）；"
        "其命中率包含超时后碰巧保留最优解的 1 张图。"
    )

    add_fig("colors.png", 15.6, "图 2  八种算法在不同规模与密度下的最优差距 $k - \\chi(G)$（上，95% CI）与平均时段数（下，非零起点缩放）")

    add_p(
        "排程质量（表 2、图 2）：选点顺序起决定性作用。三种初排中 DSATUR 平均仅 6.982 场，远优于 WP（7.548）与 Greedy（8.203）；"
        "在 $n = 60,\\; p = 0.7$ 时 Greedy 比精确色数多用 5.30 场，DSATUR 将差距压半至 2.24 场。"
        "BT-Dynamic 全程保持 0.000 差距，而 BT-Fixed 在 $n = 60,\\; p \\ge 0.3$ 因超时退回上界，差距升至 2.10 场。"
    )

    add_fig("delta.png", 15.6, "图 3  CCE 后处理效果：平均节省时段数 $\\Delta k$（上，95% CI）与改善率 / 首次转优率对比（下）")

    add_p(
        "CCE 真实收益（图 3）：CCE 对弱初排补救显著——G + CCE 改善 297/600 张（49.5%，累计省 411 场），WP + CCE 改善 176/600 张（29.3%，累计省 202 场），"
        "但 G + CCE 平均仍不如纯 DSATUR（7.518 vs. 6.982）。"
        "对高质量初排 DSATUR，CCE 仅改善 28/600 张（4.67%），其中仅 6 张由次优变为精确最优（命中率从 61.67% 升至 62.67%）。"
        "不过叠加 CCE 平均仅多花 1.99 $\\mu\\text{s}$，时间代价很低，仍适合作为局部改进步骤。"
    )

    add_fig("cpu.png", 15.6, "图 4  八种算法单图 CPU 中位耗时（对数坐标，阴影为 IQR；红线为 BT-Fixed 的 1 s 上限）")
    add_fig("hit_rate.png", 15.2, "图 5  精确最优命中率 (a)–(c) 及 600 图平均耗时–最优差距帕累托前沿 (d)")

    add_p("综合图 4 与图 5，为何不能全部使用回溯算法？")
    add_bullet(
        "规模敏感度悬殊：",
        "在 $n \\le 30$ 时所有算法均为微秒级；但 $n$ 从 30 翻倍至 60（$p = 0.7$）时，DS + CCE 均值仅涨 4 倍（3.28 $\\to$ 13.04 $\\mu\\text{s}$），"
        "BT-Fixed 全线超过 1 s 上限（0/100 完成），BT-Dynamic 均值则暴涨 4,850 倍（20.5 $\\mu\\text{s} \\to 99.5\\,\\text{ms}$；"
        "最慢样本 `n060_p070_r006` 回溯 $5.20 \\times 10^6$ 次、耗时 1.16 s，同组单图极差跨度超 1,000 倍，最慢与最快相差约 1,273 倍）。按此增长趋势，在高校实际 150–500 门课的规模下，精确回溯很难在可接受时间内完成。",
    )
    add_bullet(
        "最优性与协同：",
        "DS + CCE 精确命中率随规模由 100%（$n = 10$）跌至 22%（$n = 60$）；二者并非对立，"
        "600 张图中有 266 张（44.3%）因 $\\omega(G) = k_{\\text{DS+CCE}}$ 使 BT-Dynamic 零递归即证最优。",
    )
    add_bullet(
        "帕累托前沿与 P/NP：",
        "图 5(d) 表明仅 G、WP、DS、DS + CCE 与 BT-Dynamic 位于帕累托前沿，其余三者均被严格支配。"
        "验证合法排程仅需 $O(m)$ 多项式时间，而 3-着色判定为 NP 完全；图 4 中 $n = 60$ 时陡峭抬升的耗时曲线直观反映了这种组合爆炸。",
        space_after=5,
    )

    # ==================== 5. CONCLUSION ====================
    add_h1("5  结论与研究局限")
    add_bullet(
        "算法选型：",
        "追求极速选 Greedy（1.76 $\\mu\\text{s}$）；微秒级最优质量首选 DSATUR + CCE（6.935 场，5.54 $\\mu\\text{s}$）；"
        "需 100% 精确最优且可接受毫秒至秒级开销时，采用“DS + CCE 上界 + 最大团固定 + 动态饱和度前向检验回溯（BT-Dynamic）”。",
    )
    add_bullet(
        "CCE 定位：",
        "适合作为弱初排的补救，或作为 DSATUR 之后的轻量后处理，不能替代动态排序或精确搜索。",
    )
    add_bullet(
        "研究局限：",
        "$G(n, p)$ 假设冲突边相互独立，未反映真实选课的同专业团聚结构，也未纳入考场容量与连考间隔约束，未来可在真实匿名教务数据上扩展验证。",
        space_after=5,
    )

    # ==================== REFERENCES ====================
    add_h1("参考文献")
    refs = [
        "[1] Brélaz, D. (1979). New methods to color the vertices of a graph. Communications of the ACM, 22(4), 251–256.",
        "[2] Carter, M. W., Laporte, G., & Lee, S. Y. (1996). Examination timetabling: Algorithmic strategies and applications. Journal of the Operational Research Society, 47(3), 373–383.",
        "[3] Erdős, P., & Rényi, A. (1959). On random graphs I. Publicationes Mathematicae Debrecen, 6, 290–297.",
        "[4] Garey, M. R., Johnson, D. S., & Stockmeyer, L. (1976). Some simplified NP-complete graph problems. Theoretical Computer Science, 1(3), 237–267.",
        "[5] Irving, R. W., & Manlove, D. F. (1999). The b-chromatic number of a graph. Discrete Applied Mathematics, 91(1–3), 127–141.",
        "[6] Qu, R., Burke, E. K., McCollum, B., et al. (2009). A survey of search methodologies and automated system development for examination timetabling. Journal of Scheduling, 12(1), 55–89.",
        "[7] Welsh, D. J. A., & Powell, M. B. (1967). An upper bound for the chromatic number of a graph and its application to timetabling problems. The Computer Journal, 10(1), 85–86.",
    ]
    for ref in refs:
        add_p(ref, size=9.2, indent=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=3.0, line=14.0)

    # ==================== APPENDIX ====================
    add_h1("附录 A  离散数学课程感悟", page_break=True)
    add_p(
        "这门课当之无愧是学长姐口中大一上最难的课。从计数到图论，它系统梳理并深化了我对许多“以前听过却未曾深究”的概念的理解。"
        "其中不少图论概念虽然在算法课中接触过，却从未从数学层面深入探讨。课堂上，我常常好奇这些定理究竟如何落地到算法设计与实际问题中，"
        "因此本次论文选择通过编程实现图着色的多种算法，并比较它们的排程效果与运行效率。"
        "最颠覆直觉的收获有两点：一是 CCE 听起来巧妙，但 600 张图实测对 DSATUR 仅改善 4.7%，且在 $P_6$ 上即卡死——这让我意识到直觉必须经反例与统计检验；"
        "二是同样做回溯，固定顺序在 60 门课几乎全线超时，而利用团下界与动态饱和度剪枝后竟提速数百倍，真切体会到离散结构性质转化为算法威力的魅力。",
        size=10.0, line=17.0,
    )

    add_h1("附录 B  开源代码与可视化网站", page_break=True)
    add_p(
        "GitHub 仓库：https://github.com/hqching77/discreteMath",
        size=10.0, indent=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3.0, line=17.0,
    )
    add_p(
        "在线交互式可视化网站：https://hqching77.github.io/discreteMath/",
        size=10.0, indent=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6.0, line=17.0,
    )
    add_p(
        "仓库包含 C++17 求解器（Greedy / WP / DSATUR / CCE / BT-Fixed / BT-Dynamic）、"
        "600 张随机冲突图数据、数据处理与绘图脚本，以及交互式网页（支持逐张浏览全部 600 张图与 8 种算法回放）。",
        size=10.0, indent=False, line=17.0,
    )

    # -------------------- Automated Quality Checks --------------------
    all_texts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                all_texts.append(c.text)
    full_txt = "\n".join(all_texts)
    assert "$" not in full_txt, f"Stray $ found in docx text!"
    assert "`" not in full_txt, f"Stray backtick ` found in docx text!"
    omaths = doc.element.xpath('.//*[local-name()="oMath"]')
    for m in omaths:
        txt = "".join(m.xpath('.//*[local-name()="t"]/text()'))
        assert "\\" not in txt, f"Unparsed LaTeX in OMML: {txt!r}"
    for mt in doc.element.xpath('.//*[local-name()="t" and namespace-uri()="http://schemas.openxmlformats.org/officeDocument/2006/math"]'):
        assert mt.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve", "Missing xml:space='preserve' on m:t"

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"Saved Word paper: {OUT_DOCX} (OMML equations: {len(omaths)}, checks: ALL PASS)")


# -------------------- XeLaTeX (.tex) Builder --------------------
def build_tex(rows, mean_chi):
    _, tex_rows = prepare_table2_data(rows, mean_chi)
    t2_body = "\n".join(
        " & ".join(
            f"\\makecell{{{cell}}}" if r"\\" in cell else cell
            for cell in row
        ) + r" \\"
        for row in tex_rows
    )

    tex = r"""% Compile with XeLaTeX (supports Chinese via ctexart) — works directly in Overleaf.
\documentclass[11pt,a4paper]{ctexart}
\usepackage[margin=2.4cm]{geometry}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{booktabs,makecell,tabularx}
\usepackage{graphicx}
\usepackage{float}
\usepackage{enumitem}
\usepackage{hyperref}
\usepackage{caption}
\captionsetup{font=small,labelfont=bf}
\setlist[itemize]{leftmargin=1.6em,itemsep=2pt,topsep=3pt}
\linespread{1.32}

\newtheorem{proposition}{命题}

\title{\textbf{基于图着色的大学考试排程算法比较研究}}
\author{姓名：\underline{\hspace{3.2cm}} \qquad 学号：\underline{\hspace{3.2cm}} \qquad 课程：离散数学}
\date{}

\begin{document}
\maketitle

\begin{abstract}
考试排程要求存在共同考生的两门课程不能同时开考，可建模为无向简单图 $G=(V,E)$ 的顶点着色问题，最少时段数即色数 $\chi(G)$。本文在 Erd\H{o}s--R\'enyi 随机图模型 $G(n,p)$ 上生成 600 张冲突图（$n\in\{10,30,60\}$，$p\in\{0.1,0.3,0.5,0.7\}$，每组 50 张），用 C++17 同机配对评测 8 种算法：3 种经典启发式（Greedy、Welsh--Powell、DSATUR）、3 种叠加颜色类消除（CCE）后处理的版本，以及固定顺序回溯（BT-Fixed，单图限时 1\,s）与动态回溯（BT-Dynamic）。实验结果表明：（1）小图（$n\le 30$）上各算法均为微秒级；但增至 $n=60$ 时，BT-Fixed 在 $p\ge 0.5$ 全部超时（$n=60$ 共 120/200 张超过 1\,s），BT-Dynamic 虽解完全部 600 张图，均值仍骤升至 41.0\,ms（最慢 1.16\,s），较 DS+CCE（12.9\,$\mu$s）慢约 3{,}000 至 90{,}000 倍。（2）快速算法中 DSATUR+CCE 表现最佳，全样本平均 6.935 场（距最优平均多 0.537 场，精确命中率 62.67\%），平均耗时 5.54\,$\mu$s。（3）CCE 对弱初排（Greedy / WP）改善显著（49.5\% / 29.3\%），但对 DSATUR 仅改善 4.7\%（仅 6 张转为精确最优），且会止步于 $b$-着色局部最优。

\noindent\textbf{关键词：}图着色；考试排程；颜色类消除（CCE）；DSATUR；精确回溯；NP 完全性
\end{abstract}

\section{引言}
离散数学课堂介绍了顶点着色与色数 $\chi(G)$ 的定义，但很少量化比较不同着色算法在较大规模图上的真实差距。以大学考试排程为例：每门课对应一个顶点，存在共同考生的两门课连一条无向边，同色顶点安排在同一时段，最少时段数即为 $\chi(G)$。本文围绕三个核心问题展开实证探索：
\begin{itemize}
  \item \textbf{初排顺序差异：}Greedy、Welsh--Powell（WP）与 DSATUR 三种经典顺序在时段数与运行速度上差多少？
  \item \textbf{CCE 后处理的真实价值：}颜色类消除（CCE）的原理是什么、究竟能省下多少时段、为何会陷入局部最优？
  \item \textbf{启发式与精确搜索的权衡：}多项式启发式与精确回溯（BT-Fixed、BT-Dynamic）在最优性与时间成本上的权衡边界在哪里？
\end{itemize}

\section{文献综述}
图着色启发式方面，Welsh 与 Powell（1967）\cite{welsh1967} 提出按顶点度数降序着色，并给出经典度序列上界：
\begin{equation}
  \chi(G) \le 1 + \max_{i} \min(d_i, i - 1),
\end{equation}
其中 $d_1 \ge d_2 \ge \dots \ge d_n$ 为降序顶点度数。Br\'elaz（1979）\cite{brelaz1979} 进一步提出动态饱和度优先算法 DSATUR，每步选择相邻已着色顶点占用不同颜色种数最多的顶点，在稀疏与中等密度图上显著优于静态排序。

考试排程应用方面，Carter 等（1996）\cite{carter1996} 与 Qu 等（2009）\cite{qu2009} 系统评估了构造启发式与现实约束（考场容量、连考间隔等）；本文聚焦纯冲突图模型，以纯粹度量算法本身的排序与搜索差异。

后处理方面，将某一颜色类整体重染以消色的思路源于 Irving 与 Manlove（1999）\cite{irving1999} 研究的 $b$-着色理论——当每个颜色类均存在邻居覆盖其余全部颜色的顶点时，单类消除即终止。需要明确指出，CCE 并非本文首创；本文将其规范为确定性最小类优先规则，统一接入三种初排并在 600 张图上相对精确色数 $\chi(G)$ 量化其边际价值。

计算复杂性方面，Garey 等（1976）\cite{garey1976} 证明一般图 3-可着色性判定为 NP 完全问题，因此精确求解通常依赖团下界、对称破除与动态剪枝回溯。

\section{研究方法与实验设计}
\subsection{数学模型与 600 张随机冲突图基准}
设无向简单图 $G=(V,E)$，$V=\{0,1,\dots,n-1\}$ 表示 $n$ 门课，合法排程 $c:V\to\{0,\dots,k-1\}$ 满足 $\forall (u,v)\in E,\; c(u)\ne c(v)$。若图含大小为 $L$ 的团（两两冲突的课程子集），则必有上下界不等式：
\begin{equation}
  L \le \omega(G) \le \chi(G) \le k,
\end{equation}
其中 $\omega(G)$ 为最大团大小；当 $L=k$ 时即直接证明该排程最优。实验采用 Erd\H{o}s--R\'enyi（1959）\cite{erdos1959} 随机图模型 $G(n,p)$：对每对课程 $u<v$ 独立以概率 $p$ 连一条无向边。参数取 $n\in\{10,30,60\}$、$p\in\{0.1,0.3,0.5,0.7\}$，共 12 组，每组由主种子 20261230 经 \texttt{mt19937} 独立生成 50 张图，总计 600 张。

\subsection{八种算法实现}
\begin{itemize}
  \item \textbf{Greedy（G）：}按顶点编号 $0,1,\dots,n-1$ 顺序依次分配最小合法时段（First-Fit）。
  \item \textbf{Welsh--Powell（WP）：}按度数降序（平局按编号升序）生成静态序列后执行 First-Fit。
  \item \textbf{DSATUR（DS）：}每步动态选取饱和度最大（平局按剩余未着色度数降序、再按编号升序）的顶点执行 First-Fit。
  \item \textbf{颜色类消除（CCE）：}设当前时段集 $S=\{0,\dots,k-1\}$，时段 $i$ 课程集 $C_i=\{v\in V \mid c(v)=i\}$，定义顶点 $v$ 的合法替代时段集为：
  \begin{equation}
    A(v) = S \setminus \bigl(\{c(v)\} \cup \{c(u) \mid u\in N(v)\}\bigr).
  \end{equation}
\end{itemize}

\begin{proposition}
在其余时段安排保持不变时，$C_i$ 可整体清空，当且仅当 $\forall v\in C_i,\; A(v)\ne\emptyset$。
\end{proposition}
\begin{proof}
因 $C_i$ 为独立集、类内任意两顶点无边相连，各顶点同时改染为各自 $A(v)$ 中任意颜色，既不与外部邻居冲突，也不在类内产生新冲突。必要性显然。
\end{proof}

CCE 每轮为每个顶点求最小替代色，在所有未被封锁（不存在 $A(v)=\emptyset$ 顶点）的类中选顶点数最少者整体迁移并压缩编号，循环至所有类均被封锁。但 CCE 仅执行单类局部移动：图~\ref{fig:p6} 的 $P_6$ 反例表明，在合法 3-着色下三类均被红框顶点封锁，CCE 会停止在 3 色 $b$-着色局部最优，无法达到 $\chi(P_6)=2$。

\begin{itemize}
  \item \textbf{固定顺序回溯（BT-Fixed）：}以 DS+CCE 得上界 $K$、以贪心团得下界 $L$，递增测试 $k=L,\dots,K-1$ 是否存在合法 $k$-着色（已用 $q$ 色时仅试 $0,\dots,\min(k-1,q)$ 以破除颜色置换对称）。按固定度降序回溯，单图限时 1\,s。
  \item \textbf{动态回溯（BT-Dynamic）：}先分支定界求精确最大团 $\omega(G)$ 并固定团色 $0,\dots,\omega(G)-1$，再以 64 位位掩码（适用于 $n\le 64$）动态选择禁用色最多的顶点，配合前向检验（任一未着色邻居失去全部 $k$ 色立即剪枝回退）。
\end{itemize}

\begin{figure}[H]
  \centering
  \includegraphics[width=0.88\textwidth]{../results/figures/p6_counterexample.png}
  \caption{路径 $P_6$ 上的 CCE 局部最优反例：3-色 $b$-着色下三类均被封锁，而精确最优为 $\chi(P_6)=2$}
  \label{fig:p6}
\end{figure}

\begin{table}[H]
  \centering
  \caption{八种算法的复杂度与特性对比（邻接矩阵占 $O(n^2)$ 空间，$K$ 为初始上界）}
  \label{tab:complexity}
  \small
  \begin{tabular}{@{}llllll@{}}
    \toprule
    算法 & 核心机制 & 最坏时间复杂度 & 辅助空间 & 最优性保证 & 核心权衡 \\
    \midrule
    Greedy (G) & 按编号顺序 First-Fit & $O(n^2)$ & $O(n)$ & 无 & 最快，质量最差 \\
    WP & 静态度降序 First-Fit & $O(n^2)$ & $O(n)$ & 无 & 简单较快，忽略动态约束 \\
    DSATUR (DS) & 动态饱和度 + 剩余度优先 & $O(n^2)$ & $O(n^2)$ & 无 & 初排质量最佳 \\
    G/WP/DS+CCE & 对应初排 + 迭代最小类消除 & $O(n^3)$ & $O(n)/O(n^2)$ & 无（止于 $b$-着色） & 微秒级局部修复 \\
    BT-Fixed & 贪心团下界 + 静态度序回溯 & $O(n^2 K^n)$ & $O(n)$ & 超时前完备 & 大图高密度严重超时 \\
    BT-Dynamic & 最大团固定 + 动态选点 + 前向检验 & $O(n^2(2^n + K^n))$ & $O(n)$ & 100\% 保证 $\chi(G)$ & 600 图全解，高密大图长尾 \\
    \bottomrule
  \end{tabular}
\end{table}

实验环境：Intel Core 7 240H，WSL2 Debian 13，GCC 14.4.0，C++17 \texttt{-O2} 单线程。8 种算法同机顺序评测，预热后倍增重复次数至单批 CPU 时间 $\ge 5$\,ms，取 5 批中位数作为该图耗时。全部 4{,}800 份结果均通过逐边无冲突校验；精确求解器另在 5 顶点全部 1{,}024 张图上与暴力枚举交叉核对无误。

\section{实验结果与分析}

\begin{table}[H]
  \centering
  \caption{八种算法在 600 张冲突图上的质量与分规模耗时对比（平均精确色数 $\overline{\chi}=6.398$）}
  \label{tab:results}
  \small
  \begin{tabular}{@{}lcccccccc@{}}
    \toprule
    算法 & \makecell{平均时段\\$k$} & 命中率 & \makecell{平均差距\\$k-\chi$} & \makecell{$n=10$\\($\mu$s)} & \makecell{$n=30$\\($\mu$s)} & \makecell{$n=60$\\($\mu$s)} & \makecell{全样本均值\\($\mu$s)} & 完成证明 \\
    \midrule
__T2_BODY__
    \bottomrule
  \end{tabular}
  \par\smallskip\raggedright\footnotesize
  注：表头已统一标注耗时单位为 $\mu$s；超过 1\,ms 的条目以科学计数法表示并在括号内给出毫秒值。为避免剔除超时图造成的幸存者偏差，BT-Fixed 未完成的 120 张 $n=60$ 图按 1\,s（$10^6\,\mu$s）下界计入均值（标 $\ge$）；其命中率包含超时后碰巧保留最优解的 1 张图。
\end{table}

\begin{figure}[H]
  \centering
  \includegraphics[width=0.98\textwidth]{../results/figures/colors.png}
  \caption{八种算法在不同规模与密度下的最优差距 $k-\chi(G)$（上，95\% CI）与平均时段数（下，非零起点缩放）}
  \label{fig:colors}
\end{figure}

排程质量（表~\ref{tab:results}、图~\ref{fig:colors}）：选点顺序起决定性作用。三种初排中 DSATUR 平均仅 6.982 场，远优于 WP（7.548）与 Greedy（8.203）；在 $n=60,\;p=0.7$ 时 Greedy 比精确色数多用 5.30 场，DSATUR 将差距压半至 2.24 场。BT-Dynamic 全程保持 0.000 差距，而 BT-Fixed 在 $n=60,\;p\ge 0.3$ 因超时退回上界，差距升至 2.10 场。

\begin{figure}[H]
  \centering
  \includegraphics[width=0.98\textwidth]{../results/figures/delta.png}
  \caption{CCE 后处理效果：平均节省时段数 $\Delta k$（上，95\% CI）与改善率 / 首次转优率对比（下）}
  \label{fig:delta}
\end{figure}

CCE 真实收益（图~\ref{fig:delta}）：CCE 对弱初排补救显著——G+CCE 改善 297/600 张（49.5\%，累计省 411 场），WP+CCE 改善 176/600 张（29.3\%，累计省 202 场），但 G+CCE 平均仍不如纯 DSATUR（7.518 vs.\ 6.982）。对高质量初排 DSATUR，CCE 仅改善 28/600 张（4.67\%），其中仅 6 张由次优变为精确最优（命中率从 61.67\% 升至 62.67\%）。不过叠加 CCE 平均仅增耗 1.99\,$\mu$s，仍是低门槛的局部收尾手段。

\begin{figure}[H]
  \centering
  \includegraphics[width=0.98\textwidth]{../results/figures/cpu.png}
  \caption{八种算法单图 CPU 中位耗时（对数坐标，阴影为 IQR；红线为 BT-Fixed 的 1\,s 上限）}
  \label{fig:cpu}
\end{figure}

\begin{figure}[H]
  \centering
  \includegraphics[width=0.96\textwidth]{../results/figures/hit_rate.png}
  \caption{精确最优命中率 (a)--(c) 及 600 图平均耗时--最优差距帕累托前沿 (d)}
  \label{fig:hit}
\end{figure}

综合图~\ref{fig:cpu} 与图~\ref{fig:hit}，为何不能全部使用回溯算法？
\begin{itemize}
  \item \textbf{规模敏感度悬殊：}在 $n\le 30$ 时所有算法均为微秒级；但 $n$ 从 30 翻倍至 60（$p=0.7$）时，DS+CCE 均值仅涨 4 倍（$3.28\to 13.04\,\mu$s），BT-Fixed 全线超过 1\,s 上限（0/100 完成），BT-Dynamic 均值则暴涨 4{,}850 倍（$20.5\,\mu\text{s}\to 99.5\,\text{ms}$；最慢样本 \texttt{n060\_p070\_r006} 回溯 $5.20\times 10^6$ 次、耗时 1.16\,s，同组单图极差跨度超 1{,}000 倍，最慢与最快相差约 1{,}273 倍）。按此指数斜率，高校实际 150--500 门课规模下精确回溯将彻底超时。
  \item \textbf{最优性与协同：}DS+CCE 精确命中率随规模由 100\%（$n=10$）跌至 22\%（$n=60$）；二者并非对立，600 张图中有 266 张（44.3\%）因 $\omega(G)=k_{\text{DS+CCE}}$ 使 BT-Dynamic 零递归即证最优。
  \item \textbf{帕累托前沿与 P/NP：}图~\ref{fig:hit}(d) 表明仅 G、WP、DS、DS+CCE 与 BT-Dynamic 位于帕累托前沿，其余三者均被严格支配。验证合法排程仅需 $O(m)$ 多项式时间，而 3-着色判定为 NP 完全；图~\ref{fig:cpu} 在 $n=60$ 陡峭抬升的对数斜率正是组合爆炸的实证体现。
\end{itemize}

\section{结论与研究局限}
\begin{itemize}
  \item \textbf{算法选型：}追求极速选 Greedy（1.76\,$\mu$s）；微秒级最优质量首选 DSATUR+CCE（6.935 场，5.54\,$\mu$s）；需 100\% 精确最优且可接受毫秒至秒级开销时，采用``DS+CCE 上界 + 最大团固定 + 动态饱和度前向检验回溯（BT-Dynamic）''。
  \item \textbf{CCE 定位：}适合作为弱初排的补救或 DSATUR 的廉价打磨，不能替代动态排序或精确搜索。
  \item \textbf{研究局限：}$G(n,p)$ 假设冲突边相互独立，未反映真实选课的同专业团聚结构，也未纳入考场容量与连考间隔约束，未来可在真实匿名教务数据上扩展验证。
\end{itemize}

\begin{thebibliography}{9}
\bibitem{brelaz1979} Br\'elaz, D. (1979). New methods to color the vertices of a graph. \emph{Communications of the ACM}, 22(4), 251--256.
\bibitem{carter1996} Carter, M. W., Laporte, G., \& Lee, S. Y. (1996). Examination timetabling: Algorithmic strategies and applications. \emph{Journal of the Operational Research Society}, 47(3), 373--383.
\bibitem{erdos1959} Erd\H{o}s, P., \& R\'enyi, A. (1959). On random graphs I. \emph{Publicationes Mathematicae Debrecen}, 6, 290--297.
\bibitem{garey1976} Garey, M. R., Johnson, D. S., \& Stockmeyer, L. (1976). Some simplified NP-complete graph problems. \emph{Theoretical Computer Science}, 1(3), 237--267.
\bibitem{irving1999} Irving, R. W., \& Manlove, D. F. (1999). The b-chromatic number of a graph. \emph{Discrete Applied Mathematics}, 91(1--3), 127--141.
\bibitem{qu2009} Qu, R., Burke, E. K., McCollum, B., et al. (2009). A survey of search methodologies and automated system development for examination timetabling. \emph{Journal of Scheduling}, 12(1), 55--89.
\bibitem{welsh1967} Welsh, D. J. A., \& Powell, M. B. (1967). An upper bound for the chromatic number of a graph and its application to timetabling problems. \emph{The Computer Journal}, 10(1), 85--86.
\end{thebibliography}

\appendix
\section{离散数学课程感悟}
这门课让我第一次把抽象的图论概念（色数、团、独立集、NP 完全性）真正落到了可运行、可度量的代码实验里。最颠覆直觉的收获有两点：一是 CCE 听起来巧妙，但 600 张图实测对 DSATUR 仅改善 4.7\%，且在 $P_6$ 上即卡死——这让我意识到直觉必须经反例与统计检验；二是同样做回溯，固定顺序在 60 门课几乎全线超时，而利用团下界与动态饱和度剪枝后竟提速数百倍，真切体会到离散结构性质转化为算法威力的魅力。

\section{开源代码与可视化网站}
GitHub 仓库：\url{https://github.com/hqching77/discreteMath}；在线交互式可视化网站：\url{https://hqching77.github.io/discreteMath/}。包含 C++17 求解器（Greedy / WP / DSATUR / CCE / BT-Fixed / BT-Dynamic）、600 张随机冲突图数据、300\,DPI 图表脚本、XeLaTeX 源码及交互式网页（支持逐张浏览全部 600 张图与 8 种算法回放）。

\end{document}
""".replace("__T2_BODY__", "\n".join("    " + line for line in t2_body.splitlines()))
    OUT_TEX.write_text(tex, encoding="utf-8")
    print(f"Saved XeLaTeX paper: {OUT_TEX}")


def main():
    rows, mean_chi = load_summary()
    build_docx(rows, mean_chi)


if __name__ == "__main__":
    main()
