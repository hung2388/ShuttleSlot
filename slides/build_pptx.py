"""Build Final ShuttleSlot English Database Lab Presentation (.pptx) on HUST Template 01.

Strict design standards:
- Real app screenshots (Chrome CDP) + pure matplotlib figures ONLY (zero PIL-generated mockups)
- Native editable PowerPoint Consolas SQL blocks & native editable Chen ERD shapes
- Gemini 28 logo integrated on Cover, content headers & Closing slide
- Everyday business language on Slides 3-5 (no premature DB column jargon)
- Natural bullet typography across all slides: direct '-' bullets (no redundant 'Label: ' prefixes),
  and 'Group Title:\\n    - sub-item' ONLY for true grouped sub-lists
- 24 slides total (Cover, Slides 2-6, Progressive Chen ERD 7a-7e & 8a-8d, Slides 9-16, Thank You; no backup slides)
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SLIDES_DIR = Path(__file__).resolve().parent
ASSETS = SLIDES_DIR / "assets"
TEMPLATE = Path(r"D:\HUST\hust_powerpoint_template_part01.pptx")
OUT_PPTX = SLIDES_DIR / "ShuttleSlot_Presentation_EN.pptx"
LOGO_IMG = ASSETS / "shuttleslot_logo.png"

# HUST Palette
CRIMSON = RGBColor(184, 29, 36)       # #B81D24 HUST red
CRIMSON_BG = RGBColor(254, 242, 242)  # #FEF2F2 active ERD fill
GOLD = RGBColor(198, 138, 0)          # #C68A00
INK = RGBColor(28, 35, 49)            # #1C2331 primary text
BODY = RGBColor(51, 60, 77)           # #333C4D body text
MUTED = RGBColor(95, 107, 122)        # #5F6B7A muted text
GRAY_BD = RGBColor(214, 221, 230)     # #D6DDE6 clean frame border
CREAM_BG = RGBColor(253, 246, 236)    # #FDF6EC ERD requirement callout
DARK_CODE = RGBColor(24, 29, 40)      # #181D28 native SQL block bg
CODE_INK = RGBColor(226, 232, 240)    # #E2E8F0 native SQL text
CODE_HDR = RGBColor(148, 163, 184)    # #94A3B8 code filename header
NAVY = RGBColor(30, 41, 59)           # #1E293B table header / settled ERD
SLATE_FILL = RGBColor(241, 245, 249)
OVAL_OLD = RGBColor(248, 250, 252)
DIA_OLD = RGBColor(239, 246, 255)
DIA_NEW = RGBColor(254, 243, 199)
ROW_ALT = RGBColor(248, 250, 252)
WHITE = RGBColor(255, 255, 255)

FONT = "Times New Roman"


def clear_all_slides(prs: Presentation) -> None:
    for sld_id in list(prs.slides._sldIdLst):
        rId = sld_id.get(qn("r:id"))
        prs.part.drop_rel(rId)
        prs.slides._sldIdLst.remove(sld_id)


def strip_placeholders(slide) -> None:
    for sp in list(slide.shapes):
        if sp.is_placeholder:
            sp._element.getparent().remove(sp._element)


def new_content_slide(prs: Presentation, title: str, badge: str = "") -> object:
    slide = prs.slides.add_slide(prs.slide_layouts[4])  # HUST Comparison layout
    strip_placeholders(slide)

    # Small ShuttleSlot Gemini 28 logo next to slide title
    if LOGO_IMG.exists():
        slide.shapes.add_picture(str(LOGO_IMG), Inches(0.37), Inches(0.14), width=Inches(0.38), height=Inches(0.38))

    tb = slide.shapes.add_textbox(Inches(0.84), Inches(0.13), Inches(11.18), Inches(0.46))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT
    p.font.size = Pt(21.0)
    p.font.bold = True
    p.font.color.rgb = CRIMSON

    if badge:
        pb = slide.shapes.add_textbox(Inches(12.02), Inches(0.19), Inches(0.94), Inches(0.32))
        ptf = pb.text_frame
        ptf.margin_left = ptf.margin_right = ptf.margin_top = ptf.margin_bottom = 0
        pp = ptf.paragraphs[0]
        pp.text = badge
        pp.alignment = PP_ALIGN.RIGHT
        pp.font.name = FONT
        pp.font.size = Pt(11)
        pp.font.bold = True
        pp.font.color.rgb = MUTED

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.37), Inches(0.64), Inches(12.59), Inches(0.03))
    line.fill.solid()
    line.fill.fore_color.rgb = CRIMSON
    line.line.fill.background()
    return slide


def add_natural_lines(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    entries: list[str | tuple[str, list[str]]],
    font_size: float = 13.5,
    space_after: float = 10.0,
) -> None:
    """Render clean box-free bullets directly on white canvas.
    - str entry: standalone direct bullet '- <text>' (no redundant bold label)
    - (heading, [sub_items]): true group heading ending with ':' followed by indented '- <sub_item>'
    """
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    first = True
    for entry in entries:
        if isinstance(entry, str):
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(space_after)
            p.line_spacing = 1.20
            r0 = p.add_run()
            r0.text = "- "
            r0.font.name = FONT
            r0.font.size = Pt(font_size)
            r0.font.bold = True
            r0.font.color.rgb = CRIMSON
            r1 = p.add_run()
            r1.text = entry
            r1.font.name = FONT
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = BODY
        else:
            heading, subs = entry
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(4)
            p.line_spacing = 1.15
            rh = p.add_run()
            rh.text = heading if heading.endswith(":") else f"{heading}:"
            rh.font.name = FONT
            rh.font.size = Pt(font_size)
            rh.font.bold = True
            rh.font.color.rgb = INK

            for si, sub in enumerate(subs):
                ps = tf.add_paragraph()
                ps.space_after = Pt(space_after if si == len(subs) - 1 else 4.5)
                ps.line_spacing = 1.18
                r0 = ps.add_run()
                r0.text = "    - "
                r0.font.name = FONT
                r0.font.size = Pt(font_size - 0.5)
                r0.font.bold = True
                r0.font.color.rgb = CRIMSON
                r1 = ps.add_run()
                r1.text = sub
                r1.font.name = FONT
                r1.font.size = Pt(font_size - 0.5)
                r1.font.color.rgb = BODY


def add_native_sql_block(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    filename: str,
    code_lines: list[str],
    font_size: float = 9.4,
) -> None:
    """Native editable PowerPoint monospace SQL code block (zero generated images)."""
    bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    bg.adjustments[0] = 0.03
    bg.fill.solid()
    bg.fill.fore_color.rgb = DARK_CODE
    bg.line.color.rgb = RGBColor(51, 65, 85)
    bg.line.width = Pt(1.0)
    bg.shadow.inherit = False

    tb = slide.shapes.add_textbox(Inches(left + 0.14), Inches(top + 0.10), Inches(width - 0.28), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(5)
    rh = p0.add_run()
    rh.text = f"-- {filename}"
    rh.font.name = "Consolas"
    rh.font.size = Pt(font_size)
    rh.font.bold = True
    rh.font.color.rgb = CODE_HDR

    for line in code_lines:
        p = tf.add_paragraph()
        p.space_after = Pt(1.5)
        p.line_spacing = 1.08
        r = p.add_run()
        r.text = line
        r.font.name = "Consolas"
        r.font.size = Pt(font_size)
        if line.strip().startswith("--"):
            r.font.color.rgb = RGBColor(148, 163, 184)
        else:
            r.font.color.rgb = CODE_INK


def add_picture_framed(
    slide,
    img_path: Path,
    left: float,
    top: float,
    width: float,
    height: float,
    border: bool = True,
    halign: str = "center",
    valign: str = "middle",
) -> tuple[float, float, float, float]:
    """Fit a real app screenshot or matplotlib figure cleanly with a subtle crisp border."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    box_ratio = width / height
    img_ratio = iw / ih
    if img_ratio > box_ratio:
        fw = width
        fh = width / img_ratio
        fx = left
        if valign == "top":
            fy = top
        elif valign == "bottom":
            fy = top + (height - fh)
        else:
            fy = top + (height - fh) / 2
    else:
        fh = height
        fw = height * img_ratio
        fy = top
        if halign == "left":
            fx = left
        elif halign == "right":
            fx = left + (width - fw)
        else:
            fx = left + (width - fw) / 2

    if border:
        fr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(fx - 0.02), Inches(fy - 0.02), Inches(fw + 0.04), Inches(fh + 0.04))
        fr.fill.solid()
        fr.fill.fore_color.rgb = WHITE
        fr.line.color.rgb = GRAY_BD
        fr.line.width = Pt(1.0)
        fr.shadow.inherit = False

    slide.shapes.add_picture(str(img_path), Inches(fx), Inches(fy), width=Inches(fw), height=Inches(fh))
    return (fx, fy, fw, fh)


def add_styled_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    font_size: float = 10.3,
) -> None:
    tshape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = tshape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(cw)

    for c, h in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows, 1):
        bg = WHITE if r_idx % 2 == 1 else ROW_ALT
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT
            p.font.size = Pt(font_size)
            p.font.bold = (c_idx == 0)
            p.font.color.rgb = INK if c_idx == 0 else BODY


def draw_rel_table_box(
    slide,
    left: float,
    top: float,
    width: float,
    title: str,
    pk_rows: list[tuple[str, str]],
    body_rows: list[tuple[str, str]],
    font_size: float = 7.4,
    hdr_h: float = 0.24,
    row_h: float = 0.165,
) -> tuple[float, float, float, float]:
    """Draw a classic textbook Relational Schema table box matching the reference diagram:
    - Light gray header row with centered table name
    - PK compartment with left PK/PK,FK gutter + underlined PK column names
    - Body compartment with left FK1/FK2 gutter + regular/FK column names
    Returns (left, top, width, total_height).
    """
    gutter_w = min(0.56, width * 0.27)
    pk_h = max(0.21, len(pk_rows) * row_h + 0.05)
    body_h = max(0.20, len(body_rows) * row_h + 0.06) if body_rows else 0.0
    total_h = hdr_h + pk_h + body_h

    # Outer white box with crisp dark border
    outer = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(total_h))
    outer.fill.solid()
    outer.fill.fore_color.rgb = WHITE
    outer.line.color.rgb = INK
    outer.line.width = Pt(1.0)
    outer.shadow.inherit = False

    # Header bar (light gray)
    hdr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(hdr_h))
    hdr.fill.solid()
    hdr.fill.fore_color.rgb = RGBColor(218, 223, 230)
    hdr.line.color.rgb = INK
    hdr.line.width = Pt(1.0)
    hdr.shadow.inherit = False
    htf = hdr.text_frame
    htf.word_wrap = False
    htf.vertical_anchor = MSO_ANCHOR.MIDDLE
    htf.margin_left = htf.margin_right = htf.margin_top = htf.margin_bottom = 0
    hp = htf.paragraphs[0]
    hp.alignment = PP_ALIGN.CENTER
    hr = hp.add_run()
    hr.text = title
    hr.font.name = FONT
    hr.font.size = Pt(font_size + 0.8)
    hr.font.bold = True
    hr.font.color.rgb = INK

    # Vertical divider separating PK/FK gutter from column names
    vdiv = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(left + gutter_w), Inches(top + hdr_h),
        Inches(left + gutter_w), Inches(top + total_h),
    )
    vdiv.line.color.rgb = INK
    vdiv.line.width = Pt(0.85)

    # Horizontal divider between PK section and body section
    if body_rows:
        hdiv = slide.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT,
            Inches(left), Inches(top + hdr_h + pk_h),
            Inches(left + width), Inches(top + hdr_h + pk_h),
        )
        hdiv.line.color.rgb = INK
        hdiv.line.width = Pt(0.95)

    def write_col_block(x: float, y: float, w: float, h: float, texts: list[str], underline: bool = False, bold: bool = False, color: RGBColor = INK):
        tb = slide.shapes.add_textbox(Inches(x + 0.04), Inches(y + 0.02), Inches(w - 0.07), Inches(h - 0.03))
        tf = tb.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, txt in enumerate(texts):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(0.5)
            p.line_spacing = 1.05
            r = p.add_run()
            r.text = txt
            r.font.name = FONT
            r.font.size = Pt(font_size)
            r.font.bold = bold
            r.font.underline = underline
            r.font.color.rgb = color

    # PK section
    write_col_block(left, top + hdr_h, gutter_w, pk_h, [k for k, _ in pk_rows], underline=False, bold=True, color=CRIMSON)
    write_col_block(left + gutter_w, top + hdr_h, width - gutter_w, pk_h, [c for _, c in pk_rows], underline=True, bold=True, color=INK)

    # Body section
    if body_rows:
        write_col_block(left, top + hdr_h + pk_h, gutter_w, body_h, [k for k, _ in body_rows], underline=False, bold=True, color=NAVY)
        write_col_block(left + gutter_w, top + hdr_h + pk_h, width - gutter_w, body_h, [c for _, c in body_rows], underline=False, bold=False, color=BODY)

    return (left, top, width, total_h)


def draw_fk_arrow(slide, pts: list[tuple[float, float]]) -> None:
    """Draw clean orthogonal/straight black FK -> PK arrow polyline with triangle arrowhead at last segment."""
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        seg = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        seg.line.color.rgb = INK
        seg.line.width = Pt(1.1)
        if i == len(pts) - 2:
            ln = seg.line._get_or_add_ln()
            ln.append(parse_xml('<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" type="triangle" w="med" len="med"/>'))


def add_left_bullets_right_screenshot_slide(
    prs: Presentation,
    title: str,
    badge: str,
    entries: list[str | tuple[str, list[str]]],
    img_path: Path,
    img_caption: str = "",
    lead_text: str = "",
    font_size: float = 14.0,
    space_after: float = 11.0,
    left_w: float = 5.88,
) -> None:
    """Clean box-free layout: top title -> left natural bullets -> right tightly-fitted real app screenshot."""
    slide = new_content_slide(prs, title, badge)

    top_y = 0.86
    if lead_text:
        ltb = slide.shapes.add_textbox(Inches(0.40), Inches(0.78), Inches(left_w), Inches(0.48))
        ltf = ltb.text_frame
        ltf.word_wrap = True
        ltf.margin_left = ltf.margin_right = ltf.margin_top = ltf.margin_bottom = 0
        lp = ltf.paragraphs[0]
        lp.text = lead_text
        lp.font.name = FONT
        lp.font.size = Pt(13.2)
        lp.font.italic = True
        lp.font.color.rgb = MUTED
        top_y = 1.32

    add_natural_lines(slide, 0.40, top_y, left_w, 6.46 - top_y, entries, font_size=font_size, space_after=space_after)

    right_x = 0.40 + left_w + 0.24
    right_w = 12.96 - right_x
    fx, fy, fw, fh = add_picture_framed(slide, img_path, right_x, 0.80, right_w, 4.72, border=True)

    if img_caption:
        ctb = slide.shapes.add_textbox(Inches(fx), Inches(fy + fh + 0.07), Inches(fw), Inches(0.28))
        cp = ctb.text_frame.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cp.text = img_caption
        cp.font.name = FONT
        cp.font.size = Pt(10.0)
        cp.font.italic = True
        cp.font.color.rgb = MUTED


# ---------------------------------------------------------------------------
# Native PowerPoint Chen ERD Renderer (Rectangle / Diamond / Oval / 1-N-M)
# ---------------------------------------------------------------------------
def add_req_callout(slide, step_tag: str, req_text: str) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.37), Inches(0.74), Inches(12.59), Inches(0.68))
    box.adjustments[0] = 0.08
    box.fill.solid()
    box.fill.fore_color.rgb = CREAM_BG
    box.line.color.rgb = CRIMSON
    box.line.width = Pt(1.4)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.37), Inches(0.74), Inches(0.11), Inches(0.68))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CRIMSON
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.58), Inches(0.79), Inches(12.22), Inches(0.58))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r1 = p.add_run()
    r1.text = f"[{step_tag}]  "
    r1.font.name = FONT
    r1.font.size = Pt(11.5)
    r1.font.bold = True
    r1.font.color.rgb = CRIMSON
    r2 = p.add_run()
    r2.text = req_text
    r2.font.name = FONT
    r2.font.size = Pt(11.5)
    r2.font.color.rgb = INK

    stage = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.37), Inches(1.49), Inches(12.59), Inches(5.15))
    stage.adjustments[0] = 0.02
    stage.fill.solid()
    stage.fill.fore_color.rgb = WHITE
    stage.line.color.rgb = GRAY_BD
    stage.line.width = Pt(1.0)


def draw_chen_scene(slide, active_step: int, entities: list[dict], diamonds: list[dict], ovals: list[dict], edges: list[dict]) -> None:
    node_pos = {n["id"]: (n["x"], n["y"]) for n in (*entities, *diamonds, *ovals)}

    for ed in edges:
        if ed["step"] > active_step:
            continue
        is_new = ed["step"] == active_step
        x1, y1 = node_pos[ed["a"]]
        x2, y2 = node_pos[ed["b"]]
        conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        conn.line.color.rgb = CRIMSON if is_new else RGBColor(100, 116, 139)
        conn.line.width = Pt(1.8 if is_new else 1.2)

    for o in ovals:
        if o["step"] > active_step:
            continue
        is_new = o["step"] == active_step
        w, h = o.get("w", 0.96), o.get("h", 0.30)
        sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(o["x"] - w / 2), Inches(o["y"] - h / 2), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = CRIMSON_BG if is_new else OVAL_OLD
        sh.line.color.rgb = CRIMSON if is_new else RGBColor(120, 136, 156)
        sh.line.width = Pt(1.4 if is_new else 0.95)
        tf = sh.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = o["label"]
        r.font.name = FONT
        r.font.size = Pt(o.get("fs", 7.8))
        r.font.bold = bool(o.get("pk") or is_new)
        r.font.underline = bool(o.get("pk"))
        r.font.color.rgb = CRIMSON if is_new else BODY

    for d in diamonds:
        if d["step"] > active_step:
            continue
        is_new = d["step"] == active_step
        w, h = d.get("w", 1.06), d.get("h", 0.52)
        sh = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(d["x"] - w / 2), Inches(d["y"] - h / 2), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = DIA_NEW if is_new else DIA_OLD
        sh.line.color.rgb = CRIMSON if is_new else NAVY
        sh.line.width = Pt(1.8 if is_new else 1.2)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = d["label"]
        r.font.name = FONT
        r.font.size = Pt(d.get("fs", 8.2))
        r.font.bold = True
        r.font.italic = True
        r.font.color.rgb = CRIMSON if is_new else INK

    for e in entities:
        if e["step"] > active_step:
            continue
        is_new = e["step"] == active_step
        w, h = e.get("w", 1.38), e.get("h", 0.42)
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(e["x"] - w / 2), Inches(e["y"] - h / 2), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = CRIMSON_BG if is_new else SLATE_FILL
        sh.line.color.rgb = CRIMSON if is_new else NAVY
        sh.line.width = Pt(2.2 if is_new else 1.5)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = e["label"]
        r.font.name = FONT
        r.font.size = Pt(e.get("fs", 9.2))
        r.font.bold = True
        r.font.color.rgb = CRIMSON if is_new else INK

    for ed in edges:
        if ed["step"] > active_step or not ed.get("card"):
            continue
        is_new = ed["step"] == active_step
        x1, y1 = node_pos[ed["a"]]
        x2, y2 = node_pos[ed["b"]]
        t = ed.get("t", 0.48)
        cx = x1 + (x2 - x1) * t + ed.get("dx", 0.0)
        cy = y1 + (y2 - y1) * t + ed.get("dy", 0.0)
        bw, bh = 0.28, 0.21
        badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx - bw / 2), Inches(cy - bh / 2), Inches(bw), Inches(bh))
        badge.adjustments[0] = 0.3
        badge.fill.solid()
        badge.fill.fore_color.rgb = WHITE
        badge.line.color.rgb = CRIMSON if is_new else GRAY_BD
        badge.line.width = Pt(0.8)
        tf = badge.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = ed["card"]
        r.font.name = FONT
        r.font.size = Pt(8.5)
        r.font.bold = True
        r.font.color.rgb = CRIMSON if is_new else NAVY

    tb = slide.shapes.add_textbox(Inches(0.50), Inches(6.38), Inches(9.8), Inches(0.22))
    p = tb.text_frame.paragraphs[0]
    p.text = "Chen Notation:  [Rectangle] Entity   |   <Diamond> Relationship   |   (Oval) Attribute (underlined = PK)   |   Red = Added This Step"
    p.font.name = FONT
    p.font.size = Pt(8.5)
    p.font.italic = True
    p.font.color.rgb = MUTED


def build_chen_cluster_1(prs: Presentation) -> None:
    steps = [
        (1, "Step 1 / 5", "Each branch has a code, name, city, address, phone, and map location, with different weekday and weekend opening hours."),
        (2, "Step 2 / 5", "Each court belongs to one branch (code, type, floor surface, AC, status) and can offer multiple amenities."),
        (3, "Step 3 / 5", "Playing time is divided into 30-minute slots; pricing depends on branch, court type, day type, and time of day."),
        (4, "Step 4 / 5", "Customers belong to a membership level (guests book by phone); a booking reserves one or more slots with its price, and may apply one voucher."),
        (5, "Step 5 / 5", "Each booking generates one bill (invoice), and a bill can be settled through one or more payments or refunds."),
    ]
    entities = [
        {"id": "OP_HRS",   "label": "OP. HOURS",    "x": 1.30, "y": 2.38, "w": 1.25, "step": 1},
        {"id": "BRANCH",   "label": "BRANCH",       "x": 4.15, "y": 2.38, "w": 1.28, "step": 1},
        {"id": "COURT",    "label": "COURT",        "x": 7.50, "y": 2.38, "w": 1.22, "step": 2},
        {"id": "AMENITY",  "label": "AMENITY",      "x": 10.95,"y": 2.38, "w": 1.25, "step": 2},
        {"id": "PRICE",    "label": "PRICING RULE", "x": 4.15, "y": 4.02, "w": 1.44, "step": 3},
        {"id": "SLOT",     "label": "TIMESLOT",     "x": 11.75,"y": 4.02, "w": 1.28, "step": 3},
        {"id": "TIER",     "label": "TIER",         "x": 1.25, "y": 4.02, "w": 1.15, "step": 4},
        {"id": "CUST",     "label": "CUSTOMER",     "x": 1.25, "y": 5.54, "w": 1.32, "step": 4},
        {"id": "BOOKING",  "label": "BOOKING",      "x": 4.45, "y": 5.54, "w": 1.28, "step": 4},
        {"id": "BSLOT",    "label": "BOOKING SLOT", "x": 7.80, "y": 4.02, "w": 1.46, "step": 4},
        {"id": "VOUCHER",  "label": "VOUCHER",      "x": 2.75, "y": 4.66, "w": 1.14, "step": 4},
        {"id": "INVOICE",  "label": "INVOICE",      "x": 8.20, "y": 5.54, "w": 1.26, "step": 5},
        {"id": "PAYMENT",  "label": "PAYMENT",      "x": 11.75,"y": 5.54, "w": 1.26, "step": 5},
    ]
    diamonds = [
        {"id": "d_has",    "label": "has",      "x": 2.72, "y": 2.38, "w": 0.90, "h": 0.46, "step": 1},
        {"id": "d_cont",   "label": "contains", "x": 5.82, "y": 2.38, "w": 1.04, "h": 0.48, "step": 2},
        {"id": "d_equip",  "label": "equipped", "x": 9.22, "y": 2.38, "w": 1.04, "h": 0.48, "step": 2},
        {"id": "d_sets",   "label": "sets",     "x": 4.15, "y": 3.20, "w": 0.88, "h": 0.44, "step": 3},
        {"id": "d_ranks",  "label": "ranks",    "x": 1.25, "y": 4.78, "w": 0.90, "h": 0.44, "step": 4},
        {"id": "d_places", "label": "places",   "x": 2.85, "y": 5.54, "w": 0.96, "h": 0.46, "step": 4},
        {"id": "d_locks",  "label": "locks",    "x": 6.12, "y": 4.78, "w": 0.92, "h": 0.46, "step": 4},
        {"id": "d_books",  "label": "reserves", "x": 7.65, "y": 3.20, "w": 1.02, "h": 0.46, "step": 4},
        {"id": "d_uses",   "label": "at_slot",  "x": 9.80, "y": 4.02, "w": 0.96, "h": 0.46, "step": 4},
        {"id": "d_applies","label": "applies",  "x": 3.65, "y": 5.02, "w": 0.92, "h": 0.42, "step": 4, "fs": 7.6},
        {"id": "d_billed", "label": "billed",   "x": 6.32, "y": 5.54, "w": 0.96, "h": 0.46, "step": 5},
        {"id": "d_paid",   "label": "settled",  "x": 9.98, "y": 5.54, "w": 1.00, "h": 0.46, "step": 5},
    ]
    ovals = [
        {"id": "o_oh1", "label": "DayType",   "x": 0.90, "y": 1.78, "w": 0.88, "pk": True,  "step": 1},
        {"id": "o_oh2", "label": "Open/Close","x": 1.92, "y": 1.78, "w": 0.96, "pk": False, "step": 1},
        {"id": "o_br1", "label": "BranchID",  "x": 3.40, "y": 1.78, "w": 0.90, "pk": True,  "step": 1},
        {"id": "o_br2", "label": "Code, Name","x": 4.42, "y": 1.78, "w": 0.98, "pk": False, "step": 1},
        {"id": "o_br3", "label": "Addr, GPS", "x": 5.42, "y": 1.78, "w": 0.92, "pk": False, "step": 1},
        {"id": "o_ct1", "label": "CourtID",   "x": 6.80, "y": 1.78, "w": 0.86, "pk": True,  "step": 2},
        {"id": "o_ct2", "label": "Type, AC",  "x": 7.75, "y": 1.78, "w": 0.90, "pk": False, "step": 2},
        {"id": "o_ct3", "label": "Surface",   "x": 8.68, "y": 1.78, "w": 0.84, "pk": False, "step": 2},
        {"id": "o_am1", "label": "AmenityID", "x": 10.50,"y": 1.78, "w": 0.94, "pk": True,  "step": 2},
        {"id": "o_am2", "label": "Name",      "x": 11.55,"y": 1.78, "w": 0.78, "pk": False, "step": 2},
        {"id": "o_pr1", "label": "RuleID",    "x": 2.88, "y": 3.68, "w": 0.82, "pk": True,  "step": 3},
        {"id": "o_pr2", "label": "Day, Band", "x": 5.45, "y": 3.68, "w": 0.94, "pk": False, "step": 3},
        {"id": "o_pr3", "label": "Price/Slot","x": 5.45, "y": 4.16, "w": 0.96, "pk": False, "step": 3},
        {"id": "o_sl1", "label": "SlotID",    "x": 11.20,"y": 3.44, "w": 0.80, "pk": True,  "step": 3},
        {"id": "o_sl2", "label": "30m, Band", "x": 12.22,"y": 3.44, "w": 0.98, "pk": False, "step": 3},
        {"id": "o_tr1", "label": "TierID",    "x": 0.86, "y": 3.44, "w": 0.78, "pk": True,  "step": 4},
        {"id": "o_tr2", "label": "Disc%, PL", "x": 1.82, "y": 3.44, "w": 0.94, "pk": False, "step": 4},
        {"id": "o_cu1", "label": "CustID",    "x": 0.84, "y": 6.08, "w": 0.80, "pk": True,  "step": 4},
        {"id": "o_cu2", "label": "Phone,Pts", "x": 1.88, "y": 6.08, "w": 0.98, "pk": False, "step": 4},
        {"id": "o_bk1", "label": "BookingID", "x": 3.85, "y": 6.08, "w": 0.94, "pk": True,  "step": 4},
        {"id": "o_bk2", "label": "Status,Rec","x": 5.05, "y": 6.08, "w": 1.00, "pk": False, "step": 4},
        {"id": "o_bs1", "label": "PlayDate",  "x": 8.95, "y": 3.44, "w": 0.88, "pk": False, "step": 4},
        {"id": "o_bs2", "label": "UnitPrice", "x": 8.95, "y": 4.58, "w": 0.92, "pk": False, "step": 4},
        {"id": "o_vc1", "label": "Code",      "x": 2.40, "y": 4.18, "w": 0.72, "pk": True,  "step": 4},
        {"id": "o_iv1", "label": "InvoiceID", "x": 7.65, "y": 6.08, "w": 0.92, "pk": True,  "step": 5},
        {"id": "o_iv2", "label": "FinalAmt",  "x": 8.78, "y": 6.08, "w": 0.92, "pk": False, "step": 5},
        {"id": "o_py1", "label": "PaymentID", "x": 11.15,"y": 6.08, "w": 0.96, "pk": True,  "step": 5},
        {"id": "o_py2", "label": "Type, Amt", "x": 12.28,"y": 6.08, "w": 0.96, "pk": False, "step": 5},
    ]
    edges = [
        {"a": "OP_HRS", "b": "d_has",   "card": "N", "t": 0.45, "step": 1},
        {"a": "d_has",  "b": "BRANCH",  "card": "1", "t": 0.55, "step": 1},
        {"a": "OP_HRS", "b": "o_oh1",   "step": 1}, {"a": "OP_HRS", "b": "o_oh2", "step": 1},
        {"a": "BRANCH", "b": "o_br1",   "step": 1}, {"a": "BRANCH", "b": "o_br2", "step": 1}, {"a": "BRANCH", "b": "o_br3", "step": 1},
        {"a": "BRANCH", "b": "d_cont",  "card": "1", "t": 0.46, "step": 2},
        {"a": "d_cont", "b": "COURT",   "card": "N", "t": 0.54, "step": 2},
        {"a": "COURT",  "b": "d_equip", "card": "M", "t": 0.46, "step": 2},
        {"a": "d_equip","b": "AMENITY", "card": "N", "t": 0.54, "step": 2},
        {"a": "COURT",  "b": "o_ct1",   "step": 2}, {"a": "COURT", "b": "o_ct2", "step": 2}, {"a": "COURT", "b": "o_ct3", "step": 2},
        {"a": "AMENITY","b": "o_am1",   "step": 2}, {"a": "AMENITY","b": "o_am2", "step": 2},
        {"a": "BRANCH", "b": "d_sets",  "card": "1", "t": 0.45, "dx": -0.22, "step": 3},
        {"a": "d_sets", "b": "PRICE",   "card": "N", "t": 0.55, "dx": -0.22, "step": 3},
        {"a": "PRICE",  "b": "o_pr1",   "step": 3}, {"a": "PRICE", "b": "o_pr2", "step": 3}, {"a": "PRICE", "b": "o_pr3", "step": 3},
        {"a": "SLOT",   "b": "o_sl1",   "step": 3}, {"a": "SLOT",  "b": "o_sl2", "step": 3},
        {"a": "TIER",   "b": "d_ranks", "card": "1", "t": 0.44, "dx": -0.22, "step": 4},
        {"a": "d_ranks","b": "CUST",    "card": "N", "t": 0.56, "dx": -0.22, "step": 4},
        {"a": "CUST",   "b": "d_places","card": "1", "t": 0.46, "step": 4},
        {"a": "d_places","b": "BOOKING","card": "N", "t": 0.54, "step": 4},
        {"a": "BOOKING","b": "d_locks", "card": "1", "t": 0.45, "step": 4},
        {"a": "d_locks","b": "BSLOT",   "card": "N", "t": 0.55, "step": 4},
        {"a": "COURT",  "b": "d_books", "card": "1", "t": 0.45, "dx": 0.22, "step": 4},
        {"a": "d_books","b": "BSLOT",   "card": "N", "t": 0.55, "dx": 0.22, "step": 4},
        {"a": "BSLOT",  "b": "d_uses",  "card": "N", "t": 0.45, "step": 4},
        {"a": "d_uses", "b": "SLOT",    "card": "1", "t": 0.55, "step": 4},
        {"a": "VOUCHER","b": "d_applies","card": "1", "t": 0.62, "dx": 0.16, "dy": -0.18, "step": 4},
        {"a": "d_applies","b": "BOOKING","card": "N", "t": 0.50, "dx": 0.22, "dy": -0.12, "step": 4},
        {"a": "TIER",   "b": "o_tr1",   "step": 4}, {"a": "TIER", "b": "o_tr2", "step": 4},
        {"a": "CUST",   "b": "o_cu1",   "step": 4}, {"a": "CUST", "b": "o_cu2", "step": 4},
        {"a": "BOOKING","b": "o_bk1",   "step": 4}, {"a": "BOOKING","b": "o_bk2", "step": 4},
        {"a": "BSLOT",  "b": "o_bs1",   "step": 4}, {"a": "BSLOT", "b": "o_bs2", "step": 4},
        {"a": "VOUCHER","b": "o_vc1",   "step": 4},
        {"a": "BOOKING","b": "d_billed","card": "1", "t": 0.46, "step": 5},
        {"a": "d_billed","b": "INVOICE","card": "1", "t": 0.54, "step": 5},
        {"a": "INVOICE","b": "d_paid",  "card": "1", "t": 0.46, "step": 5},
        {"a": "d_paid", "b": "PAYMENT", "card": "N", "t": 0.54, "step": 5},
        {"a": "INVOICE","b": "o_iv1",   "step": 5}, {"a": "INVOICE","b": "o_iv2", "step": 5},
        {"a": "PAYMENT","b": "o_py1",   "step": 5}, {"a": "PAYMENT","b": "o_py2", "step": 5},
    ]
    for step_num, tag, req in steps:
        slide = new_content_slide(prs, f"Chen ERD · Cluster 1: Core Booking & Billing ({step_num}/5)", f"7{chr(96 + step_num)}")
        add_req_callout(slide, tag, req)
        draw_chen_scene(slide, step_num, entities, diamonds, ovals, edges)


def build_chen_cluster_2(prs: Presentation) -> None:
    steps = [
        (1, "Step 1 / 4", "Staff members have a name, login account, and job role; front-desk staff belong to one branch."),
        (2, "Step 2 / 4", "Each branch sells drinks/shuttlecocks or rents rackets/shoes, recorded on the customer's bill with quantity and return status."),
        (3, "Step 3 / 4", "Branch managers can schedule maintenance windows to temporarily lock a court for repair."),
        (4, "Step 4 / 4", "Registered customers leave one review per completed visit, receive notifications, and the system records activity logs."),
    ]
    entities = [
        {"id": "BRANCH",  "label": "BRANCH",       "x": 1.45, "y": 2.48, "w": 1.28, "step": 1},
        {"id": "STAFF",   "label": "STAFF",        "x": 4.95, "y": 2.48, "w": 1.28, "step": 1},
        {"id": "PRODUCT", "label": "PRODUCT",      "x": 1.45, "y": 4.72, "w": 1.32, "step": 2},
        {"id": "INVOICE", "label": "INVOICE",      "x": 5.25, "y": 4.72, "w": 1.28, "step": 2},
        {"id": "MAINT",   "label": "MAINTENANCE",  "x": 8.45, "y": 2.48, "w": 1.42, "step": 3},
        {"id": "COURT",   "label": "COURT",        "x": 11.75,"y": 2.48, "w": 1.24, "step": 3},
        {"id": "CUST",    "label": "CUSTOMER",     "x": 8.15, "y": 4.35, "w": 1.32, "step": 4},
        {"id": "REVIEW",  "label": "REVIEW",       "x": 11.60,"y": 4.35, "w": 1.24, "step": 4},
        {"id": "BOOKING", "label": "BOOKING",      "x": 11.60,"y": 5.88, "w": 1.24, "step": 4},
        {"id": "NOTIF",   "label": "NOTIFICATION", "x": 8.15, "y": 5.88, "w": 1.42, "step": 4},
        {"id": "AUDIT",   "label": "AUDIT LOG",    "x": 4.55, "y": 5.88, "w": 1.32, "step": 4},
    ]
    diamonds = [
        {"id": "d_emp",   "label": "employs",     "x": 3.20, "y": 2.48, "w": 1.02, "h": 0.48, "step": 1},
        {"id": "d_stk",   "label": "stocks",      "x": 1.45, "y": 3.60, "w": 0.96, "h": 0.46, "step": 2},
        {"id": "d_pos",   "label": "buys / rents","x": 3.35, "y": 4.72, "w": 1.24, "h": 0.54, "step": 2, "fs": 7.8},
        {"id": "d_sch",   "label": "schedules",   "x": 6.68, "y": 2.48, "w": 1.08, "h": 0.48, "step": 3},
        {"id": "d_on",    "label": "locks_court", "x": 10.12,"y": 2.48, "w": 1.12, "h": 0.48, "step": 3, "fs": 7.8},
        {"id": "d_wr",    "label": "writes",      "x": 9.88, "y": 4.35, "w": 0.94, "h": 0.46, "step": 4},
        {"id": "d_rt",    "label": "rates",       "x": 11.60,"y": 5.12, "w": 0.92, "h": 0.44, "step": 4},
        {"id": "d_rc",    "label": "receives",    "x": 8.15, "y": 5.12, "w": 1.02, "h": 0.44, "step": 4},
    ]
    ovals = [
        {"id": "o_b1",  "label": "BranchID",  "x": 1.00, "y": 1.84, "w": 0.90, "pk": True,  "step": 1},
        {"id": "o_b2",  "label": "Name",      "x": 2.02, "y": 1.84, "w": 0.78, "pk": False, "step": 1},
        {"id": "o_st1", "label": "StaffID",   "x": 3.92, "y": 1.84, "w": 0.84, "pk": True,  "step": 1},
        {"id": "o_st2", "label": "FullName",  "x": 4.92, "y": 1.84, "w": 0.90, "pk": False, "step": 1},
        {"id": "o_st3", "label": "User, Role","x": 5.98, "y": 1.84, "w": 0.98, "pk": False, "step": 1},
        {"id": "o_p1",  "label": "ProductID", "x": 0.96, "y": 5.42, "w": 0.92, "pk": True,  "step": 2},
        {"id": "o_p2",  "label": "Kind, Price","x": 2.04,"y": 5.42, "w": 0.98, "pk": False, "step": 2},
        {"id": "o_p3",  "label": "StockQty",  "x": 1.45, "y": 5.88, "w": 0.90, "pk": False, "step": 2},
        {"id": "o_pr1", "label": "Qty",       "x": 2.86, "y": 4.08, "w": 0.68, "pk": False, "step": 2},
        {"id": "o_pr2", "label": "RetStatus", "x": 3.84, "y": 4.08, "w": 0.96, "pk": False, "step": 2},
        {"id": "o_i1",  "label": "InvoiceID", "x": 5.25, "y": 4.08, "w": 0.92, "pk": True,  "step": 2},
        {"id": "o_m1",  "label": "MaintID",   "x": 7.55, "y": 1.84, "w": 0.86, "pk": True,  "step": 3},
        {"id": "o_m2",  "label": "Date, Slot","x": 8.58, "y": 1.84, "w": 0.96, "pk": False, "step": 3},
        {"id": "o_m3",  "label": "Reason",    "x": 9.58, "y": 1.84, "w": 0.82, "pk": False, "step": 3},
        {"id": "o_c1",  "label": "CourtID",   "x": 11.25,"y": 1.84, "w": 0.86, "pk": True,  "step": 3},
        {"id": "o_c2",  "label": "Status",    "x": 12.22,"y": 1.84, "w": 0.80, "pk": False, "step": 3},
        {"id": "o_cu1", "label": "CustID",    "x": 7.72, "y": 3.74, "w": 0.80, "pk": True,  "step": 4},
        {"id": "o_cu2", "label": "FullName",  "x": 8.68, "y": 3.74, "w": 0.90, "pk": False, "step": 4},
        {"id": "o_rv1", "label": "ReviewID",  "x": 11.08,"y": 3.74, "w": 0.90, "pk": True,  "step": 4},
        {"id": "o_rv2", "label": "Rating,Txt","x": 12.16,"y": 3.74, "w": 0.98, "pk": False, "step": 4},
        {"id": "o_nf1", "label": "NotifID",   "x": 6.72, "y": 5.66, "w": 0.84, "pk": True,  "step": 4},
        {"id": "o_nf2", "label": "Title,Read","x": 6.72, "y": 6.08, "w": 0.96, "pk": False, "step": 4},
        {"id": "o_au1", "label": "LogID",     "x": 3.22, "y": 5.68, "w": 0.78, "pk": True,  "step": 4},
        {"id": "o_au2", "label": "Tbl, Action","x": 3.22,"y": 6.08, "w": 0.98, "pk": False, "step": 4},
    ]
    edges = [
        {"a": "BRANCH",  "b": "d_emp",  "card": "1", "t": 0.45, "step": 1},
        {"a": "d_emp",   "b": "STAFF",  "card": "N", "t": 0.55, "step": 1},
        {"a": "BRANCH",  "b": "o_b1",   "step": 1}, {"a": "BRANCH", "b": "o_b2", "step": 1},
        {"a": "STAFF",   "b": "o_st1",  "step": 1}, {"a": "STAFF", "b": "o_st2", "step": 1}, {"a": "STAFF", "b": "o_st3", "step": 1},
        {"a": "BRANCH",  "b": "d_stk",  "card": "1", "t": 0.44, "dx": -0.22, "step": 2},
        {"a": "d_stk",   "b": "PRODUCT","card": "N", "t": 0.56, "dx": -0.22, "step": 2},
        {"a": "PRODUCT", "b": "d_pos",  "card": "M", "t": 0.45, "step": 2},
        {"a": "d_pos",   "b": "INVOICE","card": "N", "t": 0.55, "step": 2},
        {"a": "PRODUCT", "b": "o_p1",   "step": 2}, {"a": "PRODUCT","b": "o_p2", "step": 2}, {"a": "PRODUCT","b": "o_p3", "step": 2},
        {"a": "d_pos",   "b": "o_pr1",  "step": 2}, {"a": "d_pos",  "b": "o_pr2","step": 2},
        {"a": "INVOICE", "b": "o_i1",   "step": 2},
        {"a": "STAFF",   "b": "d_sch",  "card": "1", "t": 0.45, "step": 3},
        {"a": "d_sch",   "b": "MAINT",  "card": "N", "t": 0.55, "step": 3},
        {"a": "MAINT",   "b": "d_on",   "card": "N", "t": 0.45, "step": 3},
        {"a": "d_on",    "b": "COURT",  "card": "1", "t": 0.55, "step": 3},
        {"a": "MAINT",   "b": "o_m1",   "step": 3}, {"a": "MAINT", "b": "o_m2", "step": 3}, {"a": "MAINT", "b": "o_m3", "step": 3},
        {"a": "COURT",   "b": "o_c1",   "step": 3}, {"a": "COURT", "b": "o_c2", "step": 3},
        {"a": "CUST",    "b": "d_wr",   "card": "1", "t": 0.45, "step": 4},
        {"a": "d_wr",    "b": "REVIEW", "card": "N", "t": 0.55, "step": 4},
        {"a": "REVIEW",  "b": "d_rt",   "card": "1", "t": 0.44, "dx": 0.22, "step": 4},
        {"a": "d_rt",    "b": "BOOKING","card": "1", "t": 0.56, "dx": 0.22, "step": 4},
        {"a": "CUST",    "b": "d_rc",   "card": "1", "t": 0.44, "dx": 0.22, "step": 4},
        {"a": "d_rc",    "b": "NOTIF",  "card": "N", "t": 0.56, "dx": 0.22, "step": 4},
        {"a": "CUST",    "b": "o_cu1",  "step": 4}, {"a": "CUST", "b": "o_cu2", "step": 4},
        {"a": "REVIEW",  "b": "o_rv1",  "step": 4}, {"a": "REVIEW","b": "o_rv2", "step": 4},
        {"a": "NOTIF",   "b": "o_nf1",  "step": 4}, {"a": "NOTIF", "b": "o_nf2", "step": 4},
        {"a": "AUDIT",   "b": "o_au1",  "step": 4}, {"a": "AUDIT", "b": "o_au2", "step": 4},
    ]
    for step_num, tag, req in steps:
        slide = new_content_slide(prs, f"Chen ERD · Cluster 2: Operations, POS & Feedback ({step_num}/4)", f"8{chr(96 + step_num)}")
        add_req_callout(slide, tag, req)
        draw_chen_scene(slide, step_num, entities, diamonds, ovals, edges)


def build_deck() -> None:
    prs = Presentation(str(TEMPLATE))
    clear_all_slides(prs)

    # =========================================================================
    # SLIDE 1 — COVER (HUST Layout 1 + Gemini 28 ShuttleSlot Logo)
    # =========================================================================
    s1 = prs.slides.add_slide(prs.slide_layouts[1])
    strip_placeholders(s1)

    if LOGO_IMG.exists():
        s1.shapes.add_picture(str(LOGO_IMG), Inches(0.45), Inches(1.88), width=Inches(1.08), height=Inches(1.08))

    tb1 = s1.shapes.add_textbox(Inches(1.72), Inches(1.98), Inches(7.8), Inches(0.95))
    p = tb1.text_frame.paragraphs[0]
    p.text = "SHUTTLESLOT"
    p.font.name = FONT
    p.font.size = Pt(46)
    p.font.bold = True
    p.font.color.rgb = CRIMSON

    tb2 = s1.shapes.add_textbox(Inches(0.45), Inches(3.22), Inches(8.9), Inches(2.50))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    for i, (txt, sz, bold, col) in enumerate([
        ("Multi-Branch Badminton Court Booking & Management System", 20, True, INK),
        ("Course: Database Lab — Hanoi University of Science and Technology (HUST)", 14.5, False, BODY),
        ("", 8, False, BODY),
        ("Team: <Member 1 – Student ID>  |  <Member 2 – Student ID>  |  <Member 3 – Student ID>", 13, True, BODY),
        ("Class / Instructor: <Class Code>  ·  <Instructor Name>", 13, False, MUTED),
        ("Microsoft SQL Server 2022/2025 Express  ·  FastAPI  ·  6 Schemas · 27 Tables", 12.5, True, CRIMSON),
    ]):
        cp = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
        cp.space_after = Pt(6)
        r = cp.add_run()
        r.text = txt
        r.font.name = FONT
        r.font.size = Pt(sz)
        r.font.bold = bold
        r.font.color.rgb = col

    # =========================================================================
    # SLIDE 2 — PROBLEM STATEMENT
    # =========================================================================
    add_left_bullets_right_screenshot_slide(
        prs,
        "Problem Statement",
        "2 / 16",
        entries=[
            "Taking court bookings by phone or paper notebooks frequently leads to overlapping reservations during busy evening hours.",
            "Court prices change depending on the time of day, weekday or weekend, holiday schedule, and court category.",
            "Tracking cancellations, refund amounts, drink and gear inventory, and daily revenue manually is slow and error-prone.",
            ("Who uses the system", [
                "Main users: badminton players (both guests and registered members).",
                "Operations team: front-desk receptionists, branch managers, and system admins.",
            ]),
        ],
        img_path=ASSETS / "crop_app_welcome.png",
        img_caption="Live ShuttleSlot Welcome Screen (/welcome/)",
        font_size=14.6,
        space_after=14.0,
        left_w=5.82,
    )

    # =========================================================================
    # SLIDE 3 — SPECIFICATION (1/3): COURT BOOKING (Everyday Language!)
    # =========================================================================
    add_left_bullets_right_screenshot_slide(
        prs,
        "Problem Specification (1/3) - Court Booking",
        "3 / 16",
        lead_text="ShuttleSlot wants to build an application to manage badminton court bookings and venue usage:",
        entries=[
            "Each branch has a code, name, city, address, phone number, and map location. Opening hours differ between weekdays and weekends.",
            "Each court belongs to one branch and records its code, name, court tier, floor surface, area, indoor and air-conditioning setup, current status, and available amenities.",
            "Playing time is divided into 30-minute intervals throughout the day.",
            "Court rates depend on the branch, court tier, whether the day is a weekday, weekend, or holiday, and the time of day.",
            "Registered customers have a profile with their name, phone, email, reward points, wallet balance, and membership level; walk-in or guest players can still book with just a phone number.",
        ],
        img_path=ASSETS / "crop_app_map.png",
        img_caption="Live Branch Map & Multi-City Network (/index.html)",
        font_size=13.0,
        space_after=9.0,
        left_w=6.05,
    )

    # =========================================================================
    # SLIDE 4 — SPECIFICATION (2/3): BOOKINGS & PAYMENTS (Everyday Language!)
    # =========================================================================
    add_left_bullets_right_screenshot_slide(
        prs,
        "Problem Specification (2/3) - Bookings & Payments",
        "4 / 16",
        entries=[
            "A booking can reserve one or more 30-minute slots, recording the chosen court, play date, and the court price at the moment of booking.",
            "At any given time, a court in a specific time slot can only belong to one active booking.",
            "Every booking produces one bill, and a bill can be settled through one or more payments or refunds.",
            "At most one discount voucher can be applied to a booking.",
            "Regular players can subscribe to a fixed weekly schedule across multiple weeks.",
        ],
        img_path=ASSETS / "crop_app_booking.png",
        img_caption="Live 30-Minute Court Booking Grid (/booking.html)",
        font_size=14.4,
        space_after=14.5,
        left_w=5.82,
    )

    # =========================================================================
    # SLIDE 5 — SPECIFICATION (3/3): OPERATIONS (Everyday Language!)
    # =========================================================================
    add_left_bullets_right_screenshot_slide(
        prs,
        "Problem Specification (3/3) - Venue Operations",
        "5 / 16",
        entries=[
            "Staff members have a name, login username, and job role. Front-desk receptionists work at one assigned branch.",
            "Each branch sells refreshments and accessories or rents out rackets and shoes; every customer bill tracks items bought or rented.",
            "Branch managers can schedule court maintenance whenever a court needs repair.",
            "Registered customers can leave one review per completed visit and receive in-app notifications.",
            "The system keeps a history log of important administrative changes.",
        ],
        img_path=ASSETS / "crop_app_staff.png",
        img_caption="Live Front-Desk Reception, POS & Rentals (/staff.html)",
        font_size=14.4,
        space_after=14.5,
        left_w=5.82,
    )

    # =========================================================================
    # SLIDE 6 — BUSINESS RULES & BOOKING STATES
    # =========================================================================
    add_left_bullets_right_screenshot_slide(
        prs,
        "Business Rules & Booking States",
        "6 / 16",
        entries=[
            "Unpaid reservations are held for 15 minutes and released automatically when time runs out.",
            ("Cancellation refund policy", [
                "24 hours or more before play: 100% refund.",
                "6 to under 24 hours before play: 50% refund.",
                "Under 6 hours: no refund; venue maintenance cancellations always refund 100%.",
            ]),
            "Gold and Platinum members can play first and pay later; weekly recurring schedules receive 5% off.",
            "Customer wallet balances and branch product stock can never drop below zero.",
            ("Booking lifecycle", [
                "Main flow: PendingPayment -> Confirmed -> CheckedIn -> Completed.",
                "Exit branches: Expired (hold timeout) and Cancelled.",
            ]),
        ],
        img_path=ASSETS / "crop_app_profile.png",
        img_caption="Live Member Profile, Tier Progress & Wallet (/profile.html)",
        font_size=13.2,
        space_after=9.5,
        left_w=5.88,
    )

    # =========================================================================
    # SLIDES 7a-7e & 8a-8d — PROGRESSIVE CHEN ERD (NATIVE POWERPOINT SHAPES)
    # =========================================================================
    build_chen_cluster_1(prs)
    build_chen_cluster_2(prs)

    # =========================================================================
    # SLIDE 9a & 9b — RELATIONAL SCHEMA DIAGRAMS (CLASSIC PK/FK BOXES + ARROWS)
    # =========================================================================
    s9a = new_content_slide(prs, "Relational Schema (1/2) - org (11+1) & customer (5) Tables", "9a")

    sub9a = s9a.shapes.add_textbox(Inches(0.42), Inches(0.70), Inches(12.50), Inches(0.24))
    p9a = sub9a.text_frame.paragraphs[0]
    p9a.text = "Classic relational diagram: gray header = table, underlined = Primary Key (PK), arrows point from Foreign Key (FK) -> referenced PK."
    p9a.font.name = FONT; p9a.font.size = Pt(10.0); p9a.font.italic = True; p9a.font.color.rgb = MUTED

    # 5 clean columns: C1=0.38, C2=2.92, C3=5.46, C4=8.00, C5=10.54 (box w=2.22, gap=0.32)
    b_oh = draw_rel_table_box(
        s9a, 0.38, 0.98, 2.22, "org.BranchOperatingHours",
        [("PK", "OperatingHourID")],
        [("FK1", "BranchID"), ("", "DayType"), ("", "OpenTime"), ("", "CloseTime")],
        font_size=7.3, row_h=0.16,
    )
    b_br = draw_rel_table_box(
        s9a, 2.92, 0.98, 2.22, "org.Branches",
        [("PK", "BranchID")],
        [("", "BranchCode"), ("", "BranchName"), ("", "City, Address"), ("", "Phone, Lat, Lng"), ("", "IsActive, IsDeleted")],
        font_size=7.3, row_h=0.16,
    )
    b_ct = draw_rel_table_box(
        s9a, 5.46, 0.98, 2.22, "org.Courts",
        [("PK", "CourtID")],
        [("FK1", "BranchID"), ("", "CourtCode, Name"), ("", "CourtType, Surface"), ("", "HasAC, IsIndoor"), ("", "Status, IsDeleted")],
        font_size=7.3, row_h=0.16,
    )
    b_ca = draw_rel_table_box(
        s9a, 8.00, 0.98, 2.22, "org.CourtAmenities",
        [("PK,FK1", "CourtID"), ("PK,FK2", "AmenityID")],
        [],
        font_size=7.3, row_h=0.18,
    )
    b_am = draw_rel_table_box(
        s9a, 10.54, 0.98, 2.38, "org.Amenities",
        [("PK", "AmenityID")],
        [("", "AmenityName"), ("", "IconName")],
        font_size=7.3, row_h=0.17,
    )

    # Row 2 (y=2.84): PricingRules(+History), StaffUsers, CourtMaintenance, TimeSlots, Holidays + SystemSettings
    b_pr = draw_rel_table_box(
        s9a, 0.38, 2.84, 2.22, "org.PricingRules (+Hist)",
        [("PK", "PricingRuleID")],
        [("FK1", "BranchID"), ("", "CourtType, DayCat"), ("", "TimeBand, Price"), ("", "SysStart / SysEnd")],
        font_size=7.3, row_h=0.16,
    )
    b_st = draw_rel_table_box(
        s9a, 2.92, 2.84, 2.22, "org.StaffUsers",
        [("PK", "StaffID")],
        [("FK1", "BranchID"), ("", "Username"), ("", "PasswordHash"), ("", "FullName, Role")],
        font_size=7.3, row_h=0.16,
    )
    b_mt = draw_rel_table_box(
        s9a, 5.46, 2.84, 2.22, "org.CourtMaintenance",
        [("PK", "MaintenanceID")],
        [("FK1", "CourtID"), ("FK2", "StartSlotID, EndSlotID"), ("FK3", "CreatedByStaffID"), ("", "MaintDate, Reason"), ("", "Status")],
        font_size=7.2, row_h=0.16,
    )
    b_ts = draw_rel_table_box(
        s9a, 8.00, 2.84, 2.22, "org.TimeSlots",
        [("PK", "SlotID")],
        [("", "StartTime, EndTime"), ("", "SlotDurationMin*"), ("", "TimeBand")],
        font_size=7.3, row_h=0.16,
    )
    b_hl = draw_rel_table_box(
        s9a, 10.54, 2.22, 2.38, "org.Holidays",
        [("PK", "HolidayID")],
        [("", "HolidayDate"), ("", "HolidayName")],
        font_size=7.3, row_h=0.16,
    )
    b_ss = draw_rel_table_box(
        s9a, 10.54, 3.32, 2.38, "org.SystemSettings",
        [("PK", "SettingKey")],
        [("FK1", "UpdatedByStaffID"), ("", "SettingValue, Desc")],
        font_size=7.3, row_h=0.16,
    )

    # Row 3 (y=4.80): customer schema (5 tables)
    b_tr = draw_rel_table_box(
        s9a, 0.38, 4.82, 2.22, "customer.MembershipTiers",
        [("PK", "TierID")],
        [("", "TierName"), ("", "MinTotalSpent"), ("", "DiscountPercent"), ("", "AllowPayLater, Max")],
        font_size=7.2, row_h=0.16,
    )
    b_cu = draw_rel_table_box(
        s9a, 2.92, 4.82, 2.22, "customer.Customers",
        [("PK", "CustomerID")],
        [("FK1", "TierID"), ("", "FullName, Phone"), ("", "Email, TotalSpent"), ("", "Points, WalletBal")],
        font_size=7.3, row_h=0.16,
    )
    b_wt = draw_rel_table_box(
        s9a, 5.46, 4.82, 2.22, "customer.WalletTransactions",
        [("PK", "WalletTxID")],
        [("FK1", "CustomerID"), ("FK2", "CreatedByStaffID"), ("", "TransactionType"), ("", "Amount, BalBefore/After")],
        font_size=7.1, row_h=0.16,
    )
    b_nf = draw_rel_table_box(
        s9a, 8.00, 4.82, 2.22, "customer.Notifications",
        [("PK", "NotificationID")],
        [("FK1", "CustomerID"), ("", "Title, Message"), ("", "NotifType, IsRead"), ("", "RelatedBookingID")],
        font_size=7.2, row_h=0.16,
    )
    b_rv = draw_rel_table_box(
        s9a, 10.54, 4.82, 2.38, "customer.Reviews",
        [("PK", "ReviewID")],
        [("FK1", "CustomerID"), ("FK2", "BranchID, CourtID"), ("", "BookingID (UQ)"), ("", "Rating (1-5), Comment")],
        font_size=7.2, row_h=0.16,
    )

    # Clean orthogonal FK -> PK arrows on Slide 9a
    draw_fk_arrow(s9a, [(2.60, 1.48), (2.92, 1.48)])                                    # OperatingHours -> Branches
    draw_fk_arrow(s9a, [(5.46, 1.48), (5.14, 1.48)])                                    # Courts -> Branches
    draw_fk_arrow(s9a, [(8.00, 1.32), (7.68, 1.32)])                                    # CourtAmenities -> Courts
    draw_fk_arrow(s9a, [(10.22, 1.32), (10.54, 1.32)])                                  # CourtAmenities -> Amenities
    draw_fk_arrow(s9a, [(1.49, 2.84), (1.49, 2.66), (3.45, 2.66), (3.45, 2.30)])        # PricingRules -> Branches
    draw_fk_arrow(s9a, [(4.03, 2.84), (4.03, 2.30)])                                    # StaffUsers -> Branches
    draw_fk_arrow(s9a, [(6.57, 2.84), (6.57, 2.30)])                                    # Maintenance -> Courts
    draw_fk_arrow(s9a, [(5.46, 3.60), (5.14, 3.60)])                                    # Maintenance -> StaffUsers
    draw_fk_arrow(s9a, [(7.68, 3.44), (8.00, 3.44)])                                    # Maintenance -> TimeSlots
    draw_fk_arrow(s9a, [(2.92, 5.38), (2.60, 5.38)])                                    # Customers -> MembershipTiers
    draw_fk_arrow(s9a, [(5.46, 5.38), (5.14, 5.38)])                                    # WalletTx -> Customers
    draw_fk_arrow(s9a, [(6.10, 4.82), (6.10, 4.62), (4.03, 4.62), (4.03, 4.00)])        # WalletTx -> StaffUsers
    draw_fk_arrow(s9a, [(9.11, 4.82), (9.11, 4.46), (4.72, 4.46), (4.72, 4.82)])        # Notifications -> Customers
    draw_fk_arrow(s9a, [(11.73, 4.82), (11.73, 4.34), (4.92, 4.34), (4.92, 4.82)])      # Reviews -> Customers

    # -------------------------------------------------------------------------
    # SLIDE 9b — RELATIONAL SCHEMA (2/2): booking (7), pos (3), audit (1)
    # -------------------------------------------------------------------------
    s9b = new_content_slide(prs, "Relational Schema (2/2) - booking (7), pos (3), audit (1) & analytics", "9b")

    sub9b = s9b.shapes.add_textbox(Inches(0.42), Inches(0.70), Inches(12.50), Inches(0.24))
    p9b = sub9b.text_frame.paragraphs[0]
    p9b.text = "Transactional booking spine, POS inventory & rentals, audit trail, and analytics views (* = PERSISTED computed column; arrows: FK -> PK)."
    p9b.font.name = FONT; p9b.font.size = Pt(10.0); p9b.font.italic = True; p9b.font.color.rgb = MUTED

    # 4 spacious columns: C1=0.40, C2=3.58, C3=6.76, C4=9.94 (box w=2.66, gap=0.52)
    draw_rel_table_box(
        s9b, 0.40, 0.98, 2.66, "booking.Vouchers",
        [("PK", "VoucherID")],
        [("", "VoucherCode (UQ)"), ("", "DiscountType, Value"), ("", "MaxDiscount, MinOrder"), ("", "ValidFrom / ValidTo"), ("", "MaxUsage, UsagePerUser")],
        font_size=7.6, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 3.58, 0.98, 2.66, "booking.VoucherUsages",
        [("PK", "VoucherUsageID")],
        [("FK1", "VoucherID"), ("FK2", "BookingID (UQ)"), ("FK3", "CustomerID"), ("", "GuestPhone, DiscountAmt")],
        font_size=7.6, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 6.76, 0.98, 2.66, "booking.RecurringPlans",
        [("PK", "RecurringPlanID")],
        [("FK1", "BranchID, CourtID"), ("FK2", "CustomerID"), ("FK3", "StartSlotID, EndSlotID"), ("", "DaysOfWeekCsv, Dates"), ("", "DiscountPercent, Status")],
        font_size=7.5, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 9.94, 0.98, 2.98, "audit.AuditLogs",
        [("PK", "AuditLogID")],
        [("", "TableName, RecordID"), ("", "ActionType"), ("", "OldValues, NewValues"), ("", "ChangedByActor, ChangedAt")],
        font_size=7.6, row_h=0.17,
    )

    # Row 2 (y=2.92): Core Booking Spine
    draw_rel_table_box(
        s9b, 0.40, 2.92, 2.66, "booking.BookingSlots",
        [("PK", "BookingSlotID")],
        [("FK1", "BookingID"), ("FK2", "CourtID, SlotID"), ("", "PlayDate, UnitPrice"), ("", "SlotStatus (Held/Booked)")],
        font_size=7.6, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 3.58, 2.92, 2.66, "booking.Bookings",
        [("PK", "BookingID")],
        [("FK1", "BranchID, CustomerID"), ("FK2", "RecurringPlanID"), ("", "BookingCode, GuestPhone"), ("", "Status, PaymentTerm"), ("", "HoldExpiresAt, TotalCourt")],
        font_size=7.5, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 6.76, 2.92, 2.66, "booking.Invoices",
        [("PK", "InvoiceID")],
        [("FK1", "BookingID (UQ)"), ("FK2", "BranchID"), ("", "Court/Pos/RentalSub"), ("", "TotalDiscount*, FinalAmt*"), ("", "PaidAmount, PaymentStatus")],
        font_size=7.5, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 9.94, 2.92, 2.98, "booking.Payments",
        [("PK", "PaymentID")],
        [("FK1", "InvoiceID"), ("FK2", "ProcessedByStaffID"), ("", "TransactionType, Method"), ("", "Amount, Status"), ("", "TransactionRef, PaidAt")],
        font_size=7.5, row_h=0.17,
    )

    # Row 3 (y=4.84): POS & Rentals + Analytics summary
    draw_rel_table_box(
        s9b, 0.40, 4.86, 2.66, "pos.Products",
        [("PK", "ProductID")],
        [("FK1", "BranchID"), ("", "SKU, ProductName"), ("", "Category, ItemKind"), ("", "UnitPrice, StockQty")],
        font_size=7.6, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 3.58, 4.86, 2.66, "pos.InvoiceProductItems",
        [("PK", "InvoiceItemID")],
        [("FK1", "InvoiceID"), ("FK2", "ProductID"), ("FK3", "AddedByStaffID"), ("", "Quantity, UnitPrice, LineTotal*")],
        font_size=7.5, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 6.76, 4.86, 2.66, "pos.EquipmentRentals",
        [("PK", "RentalID")],
        [("FK1", "InvoiceID"), ("FK2", "ProductID"), ("", "Qty, UnitFee, DamageFee"), ("", "TotalRentalFee*, Status")],
        font_size=7.5, row_h=0.17,
    )
    draw_rel_table_box(
        s9b, 9.94, 4.86, 2.98, "analytics (Views & SP Only)",
        [("CIX", "vw_BranchDailyRevenue_Indexed")],
        [("", "9 Reporting & Ops Views"), ("", "usp_GetManagerAnalytics"), ("", "0 Base Tables (27+1 Total)")],
        font_size=7.4, row_h=0.18,
    )

    # Clean orthogonal FK -> PK arrows on Slide 9b
    draw_fk_arrow(s9b, [(3.58, 1.56), (3.06, 1.56)])                                    # VoucherUsages -> Vouchers
    draw_fk_arrow(s9b, [(4.91, 2.22), (4.91, 2.92)])                                    # VoucherUsages -> Bookings
    draw_fk_arrow(s9b, [(5.60, 2.92), (5.60, 2.62), (8.09, 2.62), (8.09, 2.38)])        # Bookings -> RecurringPlans
    draw_fk_arrow(s9b, [(3.06, 3.55), (3.58, 3.55)])                                    # BookingSlots -> Bookings
    draw_fk_arrow(s9b, [(6.76, 3.55), (6.24, 3.55)])                                    # Invoices -> Bookings
    draw_fk_arrow(s9b, [(9.94, 3.55), (9.42, 3.55)])                                    # Payments -> Invoices
    draw_fk_arrow(s9b, [(3.58, 5.52), (3.06, 5.52)])                                    # InvoiceProductItems -> Products
    draw_fk_arrow(s9b, [(4.91, 4.86), (4.91, 4.64), (7.50, 4.64), (7.50, 4.32)])        # InvoiceProductItems -> Invoices
    draw_fk_arrow(s9b, [(8.09, 4.86), (8.09, 4.32)])                                    # EquipmentRentals -> Invoices
    draw_fk_arrow(s9b, [(8.09, 6.08), (8.09, 6.32), (1.73, 6.32), (1.73, 6.08)])        # EquipmentRentals -> Products

    # =========================================================================
    # SLIDE 10 — FROM BUSINESS RULES TO PHYSICAL DESIGN
    # =========================================================================
    s10 = new_content_slide(prs, "From Business Rules to Physical Database Design", "10 / 16")

    add_styled_table(
        s10, 0.40, 0.84, 12.56, 4.18,
        headers=["Business Requirement", "Physical Database Design", "Why This Design Solves the Problem"],
        rows=[
            ["One booking spans multiple slots", "Bookings (1-N) BookingSlots", "Supports multi-court bookings & cross-band slots (e.g., 16:30 Normal + 17:00 Peak) cleanly."],
            ["Courts & Amenities (M-N)", "org.CourtAmenities(CourtID, AmenityID)", "Eliminates repeating columns; composite PK + ON DELETE CASCADE guarantees clean M-N integrity."],
            ["Zero double-booking on active slots", "Filtered Unique Index on BookingSlots", "UNIQUE(CourtID, PlayDate, SlotID) WHERE SlotStatus IN ('Held','Booked') allows re-booking cancelled slots."],
            ["Preserve price at booking time", "booking.BookingSlots.UnitPrice", "Snapshots per-slot rate so future PricingRules edits never corrupt historical invoices."],
            ["Keep full pricing change history", "System-Versioned Temporal Table", "org.PricingRules + org.PricingRulesHistory supports native FOR SYSTEM_TIME AS OF point-in-time queries."],
        ],
        col_widths=[3.10, 3.56, 5.90],
        font_size=11.2,
    )

    add_natural_lines(
        s10, 0.40, 5.20, 12.56, 1.38,
        [
            "org.Courts uses soft deletion (IsDeleted = 1) paired with an INSTEAD OF DELETE trigger so courts with historical bookings never break past invoices.",
            "Placing Customers inside the dedicated customer schema lets a single schema-level DENY protect customer PII from role_sys_admin.",
        ],
        font_size=13.0, space_after=8.0,
    )

    # =========================================================================
    # SLIDE 11 — NORMALIZATION (3NF PROOF ON 1 TABLE + CONTROLLED DENORMALIZATION)
    # =========================================================================
    add_left_bullets_right_screenshot_slide(
        prs,
        "Normalization (3NF Proof) & Controlled Denormalization",
        "11 / 16",
        entries=[
            "Most tables in ShuttleSlot satisfy 3NF. We prove 3NF step by step using org.PricingRules(PricingRuleID, BranchID, CourtType, DayCategory, TimeBand, PricePerSlot), shown live on the right:",
            ("3NF proof on org.PricingRules", [
                "1NF: Every column stores a single atomic value — no multi-valued cells or repeating price columns.",
                "2NF: Under the natural composite key (BranchID, CourtType, DayCategory, TimeBand) -> PricePerSlot, removing any of the 4 key attributes cannot determine the price, so there are zero partial dependencies.",
                "3NF: No transitive dependencies exist — branch details live in org.Branches, slot hours in org.TimeSlots, and holidays in org.Holidays, so every non-key attribute depends solely on the key.",
            ]),
            ("Controlled denormalization for fast reads", [
                "We intentionally store cached subtotals on booking.Invoices (Court, POS, Rental) and booking.Bookings (TotalCourtAmount) to avoid repeated multi-table SUM() joins when printing bills.",
                "Consistency is enforced inside SQL Server by triggers, stored procedures, and PERSISTED computed columns (TotalDiscount, FinalAmount).",
            ]),
        ],
        img_path=ASSETS / "crop_app_pricing.png",
        img_caption="Live org.PricingRules 4-Factor Matrix (/pricing.html)",
        font_size=11.4,
        space_after=6.5,
        left_w=6.55,
    )

    # =========================================================================
    # SLIDE 12 — CONSTRAINTS, INDEX SELECTION STRATEGY & 50,000-ROW BENCHMARK
    # =========================================================================
    s12 = new_content_slide(prs, "Constraints, Index Selection & 50,000-Row Benchmark", "12 / 16")

    add_natural_lines(
        s12, 0.40, 0.74, 7.12, 2.75,
        [
            "Data integrity is enforced via PK, FK, CHECK constraints (valid phone, rating 1–5, non-negative wallet & stock), and 5 PERSISTED computed columns.",
            ("Index selection strategy (10 indexes — large/high-query tables only)", [
                "Small lookup tables skipped: Branches (3 rows), MembershipTiers (4), TimeSlots (32), Amenities — each fits in one 8 KB page.",
                "Booking & slot queries (BookingSlots, Bookings): anti-double-booking filtered unique index, full-day grid covering index, branch live board, guest phone lookup, and 15-min hold sweep.",
                "Billing, customers & maintenance (Invoices, Payments, Customers, CourtMaintenance): revenue covering index + Indexed View (NOEXPAND), payment history, nullable unique email, tier spend, and maintenance conflicts.",
            ]),
        ],
        font_size=11.0, space_after=4.5,
    )

    add_picture_framed(s12, ASSETS / "crop_vscode_01_indexes.png", 0.40, 3.60, 7.12, 2.92, border=True, halign="left")
    add_picture_framed(s12, ASSETS / "fig_benchmark_50k.png", 7.72, 0.76, 5.24, 3.04, border=True)
    add_styled_table(
        s12, 7.72, 3.92, 5.24, 2.60,
        headers=["Query (50k Rows)", "Access Path", "Reads", "CPU", "Gain"],
        rows=[
            ["Branch 1 Rev.", "Table Scan (Invoices)", "152 pg", "16 ms", "Base"],
            ["Branch 1 Rev.", "Indexed View (NOEXPAND)", "5 pg", "0 ms", "30.4x"],
            ["Guest Phone", "Covering Seek (IX_Phone)", "4 pg", "0 ms", "O(log N)"],
        ],
        col_widths=[1.16, 1.80, 0.68, 0.68, 0.92],
        font_size=8.9,
    )

    # =========================================================================
    # SLIDE 13 — DATABASE PROGRAMMING (FULL INVENTORY + 1 REPRESENTATIVE EXAMPLE)
    # =========================================================================
    s13 = new_content_slide(prs, "Database Programming - Full Inventory & Trigger Example", "13 / 16")

    add_natural_lines(
        s13, 0.40, 0.76, 6.26, 5.80,
        [
            ("11 Stored Procedures (core transactional write & analytics flows)", [
                "Booking lifecycle: create booking, expire 15-min holds, confirm payment, cancel & refund, reschedule, weekly recurring booking, and wallet top-up.",
                "Venue ops & reporting: maintenance conflict detection, VIP court reassignment, POS checkout & completion, and manager analytics.",
            ]),
            ("6 Set-Based Triggers (multi-row via inserted & deleted)", [
                "POS stock deduction & subtotal sync, rental stock sync, booking court-amount sync, loyalty points & tier upgrade, pricing audit log, and soft-delete guard on courts.",
            ]),
            ("6 Functions", [
                "Day category, 4-factor slot unit price, refund rate (100/50/0%), available slot lookup, replacement court finder, and recurring date expansion.",
            ]),
            ("10 Views", [
                "1 Indexed View (daily branch revenue) + 9 operational/reporting views (cashflow, daily schedule, peak hours, ratings, catalog, customer history, low stock, top products, vouchers).",
            ]),
        ],
        font_size=11.4, space_after=7.5,
    )

    add_natural_lines(
        s13, 6.84, 0.76, 6.12, 2.25,
        [
            ("Representative example: pos.trg_InvoiceProductItems_AfterChange", [
                "Fires AFTER INSERT, UPDATE, DELETE whenever reception adds, edits, or removes drinks/shuttlecocks on a bill.",
                "Computes net stock delta across all affected rows via inserted UNION ALL deleted — never a row-by-row cursor.",
                "If stock is insufficient, rolls back the entire transaction with error 50010; otherwise deducts StockQuantity and updates Invoices.PosSubtotal.",
            ]),
        ],
        font_size=11.3, space_after=5.5,
    )

    add_picture_framed(s13, ASSETS / "crop_vscode_02_triggers.png", 6.84, 3.12, 6.12, 3.38, border=True)

    # =========================================================================
    # SLIDE 14 — TRANSACTION & CONCURRENCY (FULL SCOPE + usp_CreateBooking)
    # =========================================================================
    s14 = new_content_slide(prs, "Transaction & Concurrency Control (usp_CreateBooking)", "14 / 16")

    add_natural_lines(
        s14, 0.40, 0.76, 7.04, 2.58,
        [
            "All multi-table write flows (booking, payment, cancellation/refund, maintenance reassignment, and POS checkout) execute inside atomic TRY-CATCH transactions. Below is our highest-contention example, booking.usp_CreateBooking:",
            "Before inserting Bookings, BookingSlots, and Invoices, sp_getapplock serializes requests per branch and date, while WITH (UPDLOCK, HOLDLOCK) blocks taken slots with error 50001 — backed by our filtered unique index as layer 2.",
            "On the right is our live 10-bot stress test across 10 SQL Server sessions (@@SPID): exactly 1 request succeeded (201) and all 9 others were cleanly blocked (409 Conflict), with zero double-bookings.",
        ],
        font_size=11.2, space_after=5.5,
    )

    add_picture_framed(s14, ASSETS / "crop_vscode_03_transaction.png", 0.40, 3.38, 7.04, 3.14, border=True)
    add_picture_framed(s14, ASSETS / "fig_concurrency_10bot.png", 7.62, 0.76, 5.34, 5.76, border=True)

    # =========================================================================
    # SLIDE 15 — DATABASE SECURITY (4 ROLES + SQLi & DENY PII EXAMPLE)
    # =========================================================================
    s15 = new_content_slide(prs, "Database Security - 4 Roles, SQLi & Role-Level PII DENY", "15 / 16")

    add_natural_lines(
        s15, 0.40, 0.74, 8.34, 2.22,
        [
            "Passwords are hashed with bcrypt, transfers are simulated (no card data stored), and every query uses bound parameters — on the top right, ' OR 1=1 -- exposes 20 courts unsafely vs 0 rows safely.",
            "Least privilege is enforced across 4 SQL Server roles: role_customer (self-booking), role_receptionist (front-desk POS & check-in), role_manager (branch ops & reports; DENY DELETE on Bookings/Payments), and role_sys_admin (infrastructure & audit).",
            "Representative rule below: role_sys_admin is explicitly DENIED on SCHEMA::customer and Bookings(GuestName, GuestPhone) — proven live on the bottom right with SQL Server Error 229.",
        ],
        font_size=11.1, space_after=4.8,
    )

    add_picture_framed(s15, ASSETS / "crop_vscode_04_security.png", 0.40, 3.00, 8.34, 3.52, border=True, halign="left")
    add_picture_framed(s15, ASSETS / "crop_admin_sqli.png", 8.94, 0.76, 4.02, 2.18, border=True)
    add_picture_framed(s15, ASSETS / "crop_admin_deny.png", 8.94, 3.02, 4.02, 3.46, border=True)

    # =========================================================================
    # SLIDE 16 — FEATURE-TO-DATABASE SYNCHRONIZATION
    # =========================================================================
    s16 = new_content_slide(prs, "Application-to-Database Synchronization & Verification", "16 / 16")

    add_styled_table(
        s16, 0.40, 0.84, 12.56, 4.30,
        headers=["Application Feature", "Primary Stored Procedure / Object", "Core Tables Synchronized"],
        rows=[
            ["Online / Walk-in Booking", "booking.usp_CreateBooking", "booking.Bookings, booking.BookingSlots, booking.Invoices"],
            ["Payment Confirmation", "booking.usp_ConfirmBookingPayment (+ Loyalty Trigger)", "booking.Payments, booking.Invoices, customer.Customers"],
            ["Cancellation & Refund", "booking.usp_CancelBooking (+ fn_CalculateRefundRate)", "booking.Bookings, booking.BookingSlots, booking.Payments, WalletTx"],
            ["Maintenance & VIP Move", "org.usp_CreateMaintenanceAndDetectConflicts / usp_ReassignCourt...", "org.CourtMaintenance, booking.Bookings, customer.Notifications"],
            ["POS Checkout & Return", "pos.usp_CheckoutAndCompleteBooking (+ POS/Rental Triggers)", "booking.Invoices, pos.Products, pos.EquipmentRentals, Payments"],
            ["Recurring & Analytics", "booking.usp_CreateRecurringBooking / analytics.usp_GetManagerAnalytics", "booking.RecurringPlans, vw_BranchDailyRevenue_Indexed (NOEXPAND)"],
        ],
        col_widths=[2.56, 5.18, 4.82],
        font_size=10.8,
    )

    add_natural_lines(
        s16, 0.40, 5.30, 12.56, 1.30,
        [
            "All 4 automated verification gates pass cleanly (33 / 33): clean DB rebuild, 18 DB contract tests, 7 API E2E suites, and 8 UI smoke & reporting tests.",
            "Live application ready at http://127.0.0.1:8000/ for end-to-end defense demo.",
        ],
        font_size=13.0, space_after=8.0,
    )

    # =========================================================================
    # SLIDE 17 — THANK YOU (HUST Layout 11 + Gemini 28 Logo, ZERO Backup Slides)
    # =========================================================================
    s17 = prs.slides.add_slide(prs.slide_layouts[11])
    strip_placeholders(s17)

    if LOGO_IMG.exists():
        s17.shapes.add_picture(str(LOGO_IMG), Inches(6.08), Inches(1.22), width=Inches(1.18), height=Inches(1.18))

    ty = s17.shapes.add_textbox(Inches(0.50), Inches(2.52), Inches(12.33), Inches(1.35))
    typ = ty.text_frame.paragraphs[0]
    typ.alignment = PP_ALIGN.CENTER
    typ.text = "THANK YOU !"
    typ.font.name = FONT
    typ.font.size = Pt(64)
    typ.font.bold = True
    typ.font.color.rgb = CRIMSON

    tsub = s17.shapes.add_textbox(Inches(1.00), Inches(4.08), Inches(11.33), Inches(1.10))
    tsub_tf = tsub.text_frame
    tsub_tf.word_wrap = True
    pa = tsub_tf.paragraphs[0]
    pa.alignment = PP_ALIGN.CENTER
    pa.text = "Thank you for your time and attention!"
    pa.font.name = FONT
    pa.font.size = Pt(20)
    pa.font.color.rgb = INK
    pb = tsub_tf.add_paragraph()
    pb.alignment = PP_ALIGN.CENTER
    pb.space_before = Pt(8)
    pb.text = "ShuttleSlot — Live Demo & Q & A"
    pb.font.name = FONT
    pb.font.size = Pt(18)
    pb.font.bold = True
    pb.font.color.rgb = MUTED

    candidates = [OUT_PPTX] + [OUT_PPTX.with_name(f"{OUT_PPTX.stem}_v{i}{OUT_PPTX.suffix}") for i in range(2, 12)]
    for target in candidates:
        try:
            prs.save(str(target))
            print(f"Saved FINAL presentation ({len(prs.slides)} slides) -> {target}")
            return
        except PermissionError:
            continue
    raise PermissionError("All target PPTX files are locked in PowerPoint.")


if __name__ == "__main__":
    build_deck()
