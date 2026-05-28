#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate PDF book "Язык T" from Markdown using fpdf2.
Two-pass rendering: first pass collects page numbers, second pass renders TOC with page numbers.
"""

import re
import os
import tempfile
import shutil
from fpdf import FPDF

# ============================================================
# Configuration
# ============================================================
FONT_DIR = "C:/Windows/Fonts"
FONT_SIZES = {
    "h1": 18, "h2": 14, "h3": 12, "h4": 11,
    "body": 10, "code": 8.5, "list": 10, "footer": 8,
}
LINE_HEIGHT = 5.5
CODE_LINE_HEIGHT = 4.5
PAGE_W, PAGE_H = 210, 297  # A4
MARGIN_L = 25
MARGIN_R = 20
MARGIN_T = 20
MARGIN_B = 20
BODY_W = PAGE_W - MARGIN_L - MARGIN_R  # 165mm

# Purple-pink-blue color theme (strict style)
COLOR_PRIMARY = (72, 28, 128)         # deep indigo-purple
COLOR_SECONDARY = (210, 40, 110)      # vibrant pink
COLOR_TEXT = (34, 34, 34)             # dark gray
COLOR_CODE_BG = (245, 245, 245)       # light gray
COLOR_CODE_BORDER = (200, 200, 200)   # gray
COLOR_GRAY = (120, 120, 120)          # gray
COLOR_TABLE_HEADER = (240, 235, 250)  # light lavender
COLOR_TABLE_BORDER = (180, 180, 180)  # gray
COLOR_LIST_BULLET = (72, 28, 128)     # same as primary
COLOR_COVER_ACCENT = (100, 60, 180)   # medium purple-blue

# Syntax highlighting colors
COLOR_KEYWORD = (72, 28, 128)         # purple (same as primary)
COLOR_TYPE = (40, 80, 180)            # blue
COLOR_PREPROCESSOR = (140, 60, 160)   # purple
COLOR_STRING = (50, 140, 50)          # green
COLOR_COMMENT = (140, 140, 140)       # gray
COLOR_NUMBER = (180, 100, 30)         # orange-brown

# T language keywords (English)
KEYWORDS_EN = {
    'if', 'else', 'while', 'for', 'return', 'switch', 'case', 'break',
    'continue', 'goto', 'struct', 'union', 'typedef', 'static', 'extern',
    'void', 'const', 'sizeof', 'true', 'false', 'maybe', 'do', 'default',
    'enum', 'volatile', 'register',
}

# T language keywords (Russian)
KEYWORDS_RU = {
    'если', 'иначе', 'пока', 'для', 'возврат', 'переключатель', 'выбор',
    'случай', 'прервать', 'продолжить', 'перейти', 'структура', 'объединение',
    'типрег', 'статич', 'внеш', 'пусто', 'конст', 'размер', 'истина',
    'ложь', 'может', 'выполнять', 'делать',
    'поумолчанию', 'по_умолчанию', 'умолчание',
    'перечисление', 'изменч', 'изменчивый',
    'встроен', 'авто', 'регистр', 'знак', 'беззнак',
}

# T language types (English)
TYPES_EN = {
    'trit', 'tryte', 'tshort', 'tint', 'tlong', 'tfloat', 'tdouble', 'tril',
}

# T language types (Russian)
TYPES_RU = {
    'трит', 'трайт', 'ткоротк', 'тцел', 'тдлин', 'тдлиндлин', 'твещ', 'тдвойн', 'трил',
}

# Preprocessor directives (English)
PREPROC_EN = {
    'include', 'define', 'ifdef', 'ifndef', 'endif', 'if', 'elif', 'else',
    'undef', 'pragma', 'error', 'line',
}

# Preprocessor directives (Russian)
PREPROC_RU = {
    'включить', 'определить', 'еслиопределено', 'еслинеопределено',
    'кончить', 'если', 'илиесли', 'иначе',
}

ALL_KEYWORDS = KEYWORDS_EN | KEYWORDS_RU
ALL_TYPES = TYPES_EN | TYPES_RU
ALL_PREPROC = PREPROC_EN | PREPROC_RU


# ============================================================
# Cover Image Generation (using Pillow)
# ============================================================
def generate_cover_image(output_path="cover.png", dpi=200):
    """Generate a professional cover image using Pillow."""
    from PIL import Image, ImageDraw, ImageFont

    # A4 dimensions at specified DPI
    w = int(210 * dpi / 25.4)   # ~1654 at 200 DPI
    h = int(297 * dpi / 25.4)   # ~2339 at 200 DPI

    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Helper: convert mm to pixels
    def mm_px(mm):
        return int(mm * dpi / 25.4)

    # ---- Gradient background: very light, near-white with slight lilac tint ----
    c1 = (248, 244, 252)  # almost white with hint of lilac (top)
    c2 = (235, 225, 245)  # very light lilac (bottom)
    for y in range(h):
        ratio = y / h
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # ---- Load fonts (+30% larger) ----
    font_title = ImageFont.truetype(os.path.join(FONT_DIR, "arialbd.ttf"), 130)
    font_subtitle = ImageFont.truetype(os.path.join(FONT_DIR, "ariali.ttf"), 52)
    font_author = ImageFont.truetype(os.path.join(FONT_DIR, "arial.ttf"), 36)
    font_ternary = ImageFont.truetype(os.path.join(FONT_DIR, "arialbd.ttf"), 117)
    font_info = ImageFont.truetype(os.path.join(FONT_DIR, "arial.ttf"), 31)
    font_keywords = ImageFont.truetype(os.path.join(FONT_DIR, "ariali.ttf"), 23)
    font_ornament = ImageFont.truetype(os.path.join(FONT_DIR, "arial.ttf"), 18)

    # ---- Top decorative bar ----
    bar_h = mm_px(4)
    draw.rectangle([(0, 0), (w, bar_h)], fill=COLOR_PRIMARY)
    # Accent line below top bar
    accent_h = mm_px(1)
    draw.rectangle([(0, bar_h), (w, bar_h + accent_h)], fill=COLOR_COVER_ACCENT)

    # ---- Side decorative lines ----
    line_x1 = mm_px(30)
    line_x2 = mm_px(180)
    line_y0 = mm_px(50)
    line_y1 = mm_px(200)
    draw.line([(line_x1, line_y0), (line_x1, line_y1)], fill=COLOR_COVER_ACCENT, width=1)
    draw.line([(line_x2, line_y0), (line_x2, line_y1)], fill=COLOR_COVER_ACCENT, width=1)

    # ---- Title "Язык T" ----
    title_text = "Язык T"
    title_bbox = draw.textbbox((0, 0), title_text, font=font_title)
    title_w = title_bbox[2] - title_bbox[0]
    title_x = (w - title_w) // 2
    title_y = mm_px(60)
    draw.text((title_x, title_y), title_text, font=font_title, fill=COLOR_PRIMARY)

    # ---- Subtitle ----
    sub_text = "Троичный язык системного программирования"
    sub_bbox = draw.textbbox((0, 0), sub_text, font=font_subtitle)
    sub_w = sub_bbox[2] - sub_bbox[0]
    sub_x = (w - sub_w) // 2
    sub_y = mm_px(105)
    draw.text((sub_x, sub_y), sub_text, font=font_subtitle, fill=(80, 60, 100))

    # ---- Divider line ----
    div_y = mm_px(140)
    draw.line([(mm_px(60), div_y), (mm_px(150), div_y)], fill=COLOR_COVER_ACCENT, width=2)

    # ---- Author ----
    author_text = "В стиле K&R"
    author_bbox = draw.textbbox((0, 0), author_text, font=font_author)
    author_w = author_bbox[2] - author_bbox[0]
    author_x = (w - author_w) // 2
    author_y = mm_px(158)
    draw.text((author_x, author_y), author_text, font=font_author, fill=(100, 80, 120))

    # ---- Large ternary symbols with individual colors ----
    # "−" pinkish, "0" bluish, "+" greenish
    tern_parts = [
        ("−", (220, 60, 120)),   # pinkish
        ("   ", (80, 60, 100)),  # spacer
        ("0", (50, 100, 200)),   # bluish
        ("   ", (80, 60, 100)),  # spacer
        ("+", (60, 160, 60)),    # greenish
    ]
    tern_x = mm_px(105)  # center of page
    tern_y = mm_px(185)
    # Calculate total width first
    total_tern_w = 0
    for part_text, _ in tern_parts:
        part_bbox = draw.textbbox((0, 0), part_text, font=font_ternary)
        total_tern_w += part_bbox[2] - part_bbox[0]
    tern_start_x = (w - total_tern_w) // 2
    cx = tern_start_x
    for part_text, part_color in tern_parts:
        draw.text((cx, tern_y), part_text, font=font_ternary, fill=part_color)
        part_bbox = draw.textbbox((0, 0), part_text, font=font_ternary)
        cx += part_bbox[2] - part_bbox[0]

    # ---- Info block (simplified) ----
    info_lines = [
        "Основан на сбалансированной троичной системе счисления",
        "Преемник C для троичных вычислительных систем",
    ]
    font_info = ImageFont.truetype(os.path.join(FONT_DIR, "arialbd.ttf"), 36)
    info_y = mm_px(230)
    for line_text in info_lines:
        line_bbox = draw.textbbox((0, 0), line_text, font=font_info)
        line_w = line_bbox[2] - line_bbox[0]
        line_x = (w - line_w) // 2
        draw.text((line_x, info_y), line_text, font=font_info, fill=(50, 40, 70))
        info_y += mm_px(16)

    # ---- Bottom decorative bar ----
    draw.rectangle([(0, h - bar_h), (w, h)], fill=COLOR_PRIMARY)
    draw.rectangle([(0, h - bar_h - accent_h), (w, h - bar_h)], fill=COLOR_COVER_ACCENT)

    # ---- Save ----
    img.save(output_path, dpi=(dpi, dpi))
    print(f"  Cover image saved: {output_path} ({w}x{h} px)")


class BookPDF(FPDF):
    """Custom PDF class for book generation."""

    def __init__(self, track_pages=False):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=MARGIN_B)
        self.set_margins(MARGIN_L, MARGIN_T, MARGIN_R)
        self.in_toc = False
        self.toc_entries = []  # (level, title, page_number)
        self.track_pages = track_pages  # if True, record page numbers for headings
        self._current_heading_page = 0
        self._current_chapter = ""

        # Register fonts
        self.add_font("Arial", "", os.path.join(FONT_DIR, "arial.ttf"), uni=True)
        self.add_font("Arial", "B", os.path.join(FONT_DIR, "arialbd.ttf"), uni=True)
        self.add_font("Arial", "I", os.path.join(FONT_DIR, "ariali.ttf"), uni=True)
        self.add_font("Arial", "BI", os.path.join(FONT_DIR, "arialbi.ttf"), uni=True)
        self.add_font("Consolas", "", os.path.join(FONT_DIR, "consola.ttf"), uni=True)
        self.add_font("Consolas", "B", os.path.join(FONT_DIR, "consolab.ttf"), uni=True)

    def header(self):
        if self.page_no() <= 2:
            return
        self.set_font("Arial", "I", 7)
        self.set_text_color(*COLOR_GRAY)
        if self._current_chapter:
            header_text = "Язык T — {} — {}".format(
                self._current_chapter, "троичный язык системного программирования"
            )
        else:
            header_text = "Язык T — троичный язык системного программирования"
        self.cell(0, 4, header_text, align="C")
        self.ln(5)

    def footer(self):
        if self.page_no() <= 2:
            return
        self.set_y(-15)
        self.set_font("Arial", "", 8)
        self.set_text_color(*COLOR_GRAY)
        self.cell(0, 10, str(self.page_no()), align="C")

    # ============================================================
    # Cover Page
    # ============================================================
    def add_cover_page(self):
        """Embed the pre-generated cover image."""
        self.add_page()
        cover_path = "cover.png"
        if os.path.exists(cover_path):
            self.image(cover_path, x=0, y=0, w=PAGE_W, h=PAGE_H)
        else:
            # Fallback: simple text cover
            self.set_font("Arial", "B", 24)
            self.set_text_color(*COLOR_PRIMARY)
            self.cell(0, 10, "Язык T", align="C", ln=1)

    # ============================================================
    # Table of Contents
    # ============================================================
    def add_toc_page(self):
        """Generate Table of Contents page with page numbers."""
        self.add_page()
        self.set_font("Arial", "B", 18)
        self.set_text_color(*COLOR_PRIMARY)
        self.cell(0, 10, "Содержание", align="C", ln=1)
        self.ln(3)

        # Decorative line
        self.set_draw_color(*COLOR_PRIMARY)
        self.set_line_width(0.4)
        y = self.get_y()
        self.line(MARGIN_L, y, PAGE_W - MARGIN_R, y)
        self.ln(4)

        for level, title, page_num in self.toc_entries:
            indent = (level - 1) * 6
            if level == 1:
                self.set_font("Arial", "B", 10)
                self.set_text_color(*COLOR_TEXT)
            else:
                self.set_font("Arial", "", 9)
                self.set_text_color(80, 80, 80)

            # Title text
            self.set_x(MARGIN_L + indent)
            title_w = self.get_string_width(title)
            self.cell(title_w, 5.5, title)

            # Dotted leader
            x_after_title = self.get_x()
            page_num_str = str(page_num)
            page_num_w = self.get_string_width(page_num_str)
            dots_x = MARGIN_L + indent + title_w
            dots_end = PAGE_W - MARGIN_R - page_num_w - 2

            if dots_end > dots_x:
                dots_count = int((dots_end - dots_x) / self.get_string_width("."))
                dots = "." * max(dots_count, 1)
                self.set_text_color(160, 160, 160)
                self.cell(dots_end - dots_x, 5.5, dots)
                self.set_text_color(*COLOR_TEXT)

            # Page number
            self.cell(page_num_w + 2, 5.5, page_num_str, align="R", ln=1)

    # ============================================================
    # Markdown Parser
    # ============================================================
    def write_markdown(self, md_path):
        """Parse and render a Markdown file."""
        with open(md_path, "r", encoding="utf-8-sig") as f:
            text = f.read()

        lines = text.split("\n")
        i = 0
        n = len(lines)

        while i < n:
            line = lines[i]

            # Skip TOC section
            if line.strip() == "## Table of Contents":
                self.in_toc = True
                i += 1
                continue
            if self.in_toc:
                if line.startswith("## ") and "Table of Contents" not in line:
                    self.in_toc = False
                else:
                    i += 1
                    continue

            # Fenced code block
            if line.strip().startswith("```"):
                lang = line.strip().strip("`").strip()
                i += 1
                code_lines = []
                while i < n and not lines[i].strip().startswith("```"):
                    code_lines.append(lines[i].rstrip("\n"))
                    i += 1
                i += 1
                self._render_code_block(code_lines)
                continue

            # Table
            if self._is_table_line(line):
                table_rows = []
                while i < n and self._is_table_line(lines[i]):
                    table_rows.append(lines[i].strip())
                    i += 1
                self._render_table(table_rows)
                continue

            # Headings
            h_match = re.match(r"^(#{1,4})\s+(.+)$", line)
            if h_match:
                level = len(h_match.group(1))
                text = h_match.group(2).strip()
                text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
                self._write_heading(text, level)
                i += 1
                continue

            # Horizontal rule
            if re.match(r"^---+$", line.strip()):
                self._write_hr()
                i += 1
                continue

            # Empty line
            if not line.strip():
                self.ln(2)
                i += 1
                continue

            # === List detection ===
            list_match = re.match(r"^(\s*)([-*]|\d+\.)\s+(.+)$", line)
            if list_match:
                indent_str = list_match.group(1)
                marker = list_match.group(2)
                first_text = list_match.group(3)

                # Collect all list items at this level
                list_items = []
                while i < n:
                    m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.+)$", lines[i])
                    if m:
                        list_items.append({
                            "indent": len(m.group(1)),
                            "marker": m.group(2),
                            "text": m.group(3),
                        })
                        i += 1
                    else:
                        break
                self._render_list(list_items)
                continue

            # === Paragraph ===
            para_lines = []
            while i < n and lines[i].strip():
                para_lines.append(lines[i].strip())
                i += 1
            para_text = " ".join(para_lines)
            para_text = self._process_inline(para_text)
            if para_text:
                self._write_paragraph(para_text)

    def _is_table_line(self, line):
        s = line.strip()
        return s.startswith("|") and s.endswith("|") and "|" in s[1:-1]

    def _process_inline(self, text):
        """Process inline markdown: bold, italic, code, links."""
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
        text = re.sub(r"`([^`]+)`", r"\1", text)
        return text

    # ============================================================
    # Rendering Methods
    # ============================================================

    def _write_heading(self, text, level):
        """Render a heading and track page number for TOC."""
        # Widow/orphan control: ensure at least 3 lines of body text after heading
        heading_height = {1: 8 + 4 + 3, 2: 7 + 2 + 3, 3: 6 + 1 + 3, 4: 5.5 + 1 + 3}.get(level, 8)
        min_space_needed = heading_height + LINE_HEIGHT * 3  # heading + 3 lines of text
        if self.get_y() + min_space_needed > PAGE_H - MARGIN_B:
            self.add_page()

        self.ln(3)

        # Track page number for TOC (track ALL heading levels)
        if self.track_pages:
            self.toc_entries.append((level, text, self.page_no()))

        # Track current chapter/section name for running header
        if level <= 2:
            self._current_chapter = text

        if level == 1:
            self.set_font("Arial", "B", FONT_SIZES["h1"])
            self.set_text_color(*COLOR_PRIMARY)
            self.cell(0, 8, text, ln=1)
            self.set_draw_color(*COLOR_PRIMARY)
            self.set_line_width(0.4)
            y = self.get_y()
            self.line(MARGIN_L, y, MARGIN_L + 60, y)
            self.ln(4)
        elif level == 2:
            self.set_font("Arial", "B", FONT_SIZES["h2"])
            self.set_text_color(*COLOR_PRIMARY)
            self.cell(0, 7, text, ln=1)
            self.ln(2)
        elif level == 3:
            self.set_font("Arial", "BI", FONT_SIZES["h3"])
            self.set_text_color(60, 60, 60)
            self.cell(0, 6, text, ln=1)
            self.ln(1)
        else:
            self.set_font("Arial", "I", FONT_SIZES["h4"])
            self.set_text_color(80, 80, 80)
            self.cell(0, 5.5, text, ln=1)
            self.ln(1)

    def _tokenize_paragraph_words(self, text):
        """Split text into tokens for keyword highlighting.
        Returns list of (token_text, is_keyword) tuples.
        """
        tokens = []
        # Split into word tokens (letters/underscore) and non-word tokens (everything else)
        parts = re.findall(r'[а-яА-ЯёЁa-zA-Z_]+|[^а-яА-ЯёЁa-zA-Z_]+', text)
        for token in parts:
            if token in ALL_KEYWORDS or token in ALL_TYPES:
                tokens.append((token, True))
            else:
                tokens.append((token, False))
        return tokens

    def _write_paragraph(self, text):
        """Render a paragraph with keyword highlighting and justify alignment."""
        if not text:
            return

        tokens = self._tokenize_paragraph_words(text)
        self.set_x(MARGIN_L)

        # First pass: collect tokens into lines
        lines = []  # list of list of (token_text, is_keyword, token_width)
        current_line = []
        current_line_w = 0
        first_on_line = True

        for token_text, is_keyword in tokens:
            self.set_font("Arial", "B" if is_keyword else "", FONT_SIZES["body"])
            tw = self.get_string_width(token_text)

            if current_line_w + tw > BODY_W and not first_on_line:
                # Line is full, save it
                lines.append(current_line)
                current_line = []
                current_line_w = 0
                first_on_line = True
                # Skip leading whitespace on new line
                if token_text.strip() == '':
                    continue

            current_line.append((token_text, is_keyword, tw))
            current_line_w += tw
            first_on_line = False

        if current_line:
            lines.append(current_line)

        # Second pass: render each line with justify (except last line)
        for li, line_tokens in enumerate(lines):
            is_last_line = (li == len(lines) - 1)
            self.set_x(MARGIN_L)

            # Calculate total width of non-space tokens
            total_text_w = sum(tw for _, _, tw in line_tokens)
            extra_space = BODY_W - total_text_w

            # Count inter-word gaps (spaces between non-space tokens)
            # A gap exists between two non-space tokens
            non_space_indices = [i for i, (t, _, _) in enumerate(line_tokens) if t.strip()]
            gaps = len(non_space_indices) - 1

            if is_last_line or gaps <= 0 or extra_space <= 0:
                # Last line or single token: left-aligned
                for token_text, is_keyword, tw in line_tokens:
                    if is_keyword:
                        self.set_font("Arial", "B", FONT_SIZES["body"])
                        self.set_text_color(*COLOR_PRIMARY)
                    else:
                        self.set_font("Arial", "", FONT_SIZES["body"])
                        self.set_text_color(*COLOR_TEXT)
                    self.cell(tw, LINE_HEIGHT, token_text)
            else:
                # Justify: distribute extra space between words
                space_per_gap = extra_space / gaps
                gap_idx = 0
                for token_text, is_keyword, tw in line_tokens:
                    if is_keyword:
                        self.set_font("Arial", "B", FONT_SIZES["body"])
                        self.set_text_color(*COLOR_PRIMARY)
                    else:
                        self.set_font("Arial", "", FONT_SIZES["body"])
                        self.set_text_color(*COLOR_TEXT)
                    self.cell(tw, LINE_HEIGHT, token_text)

                    # After a non-space token (except the last one), add a spaced gap
                    if token_text.strip() and gap_idx < gaps:
                        gap_idx += 1
                        if gap_idx <= gaps:
                            self.cell(space_per_gap, LINE_HEIGHT, "")

            self.ln(LINE_HEIGHT)

    def _render_list(self, items):
        """Render a list (unordered or ordered) with keyword highlighting."""
        for item in items:
            indent = item["indent"]
            marker = item["marker"]
            text = self._process_inline(item["text"])

            # Determine bullet character
            if marker in ("-", "*"):
                if indent == 0:
                    bullet = "•"
                elif indent <= 2:
                    bullet = "◦"
                else:
                    bullet = "▪"
            else:
                # Ordered list — use the number
                bullet = marker

            # Indentation
            list_indent = MARGIN_L + indent * 3
            bullet_width = self.get_string_width(bullet + " ")
            available_w = BODY_W - (list_indent - MARGIN_L) - bullet_width

            self.set_x(list_indent)

            # Bullet/number in primary color
            self.set_font("Arial", "B", FONT_SIZES["list"])
            self.set_text_color(*COLOR_LIST_BULLET)
            self.cell(bullet_width, LINE_HEIGHT, bullet + " ")

            # Tokenize text for keyword highlighting
            tokens = self._tokenize_paragraph_words(text)

            # Check if text fits on one line
            text_w = sum(self.get_string_width(t[0]) for t in tokens)
            if text_w <= available_w:
                # Single line with keyword highlighting
                for token_text, is_keyword in tokens:
                    if is_keyword:
                        self.set_font("Arial", "B", FONT_SIZES["list"])
                        self.set_text_color(*COLOR_PRIMARY)
                    else:
                        self.set_font("Arial", "", FONT_SIZES["list"])
                        self.set_text_color(*COLOR_TEXT)
                    tw = self.get_string_width(token_text)
                    self.cell(tw, LINE_HEIGHT, token_text)
                self.ln(LINE_HEIGHT)
            else:
                # Multi-line with hanging indent and keyword highlighting
                first_on_line = True
                for token_text, is_keyword in tokens:
                    if is_keyword:
                        self.set_font("Arial", "B", FONT_SIZES["list"])
                        self.set_text_color(*COLOR_PRIMARY)
                    else:
                        self.set_font("Arial", "", FONT_SIZES["list"])
                        self.set_text_color(*COLOR_TEXT)

                    tw = self.get_string_width(token_text)
                    current_x = self.get_x()

                    if current_x + tw > MARGIN_L + BODY_W and not first_on_line:
                        self.ln(LINE_HEIGHT)
                        self.set_x(list_indent + bullet_width)
                        first_on_line = True
                        if token_text.strip() == '':
                            continue

                    self.cell(tw, LINE_HEIGHT, token_text)
                    first_on_line = False
                self.ln(LINE_HEIGHT)

        self.ln(1)

    def _tokenize_code(self, line, in_block_comment=False):
        """Tokenize a line of code for syntax highlighting.
        Returns list of (token_text, token_type) tuples and updated in_block_comment flag.
        """
        tokens = []
        pos = 0
        n = len(line)

        # Handle continuation of a multi-line block comment
        if in_block_comment:
            m = re.match(r'.*?\*/', line[pos:])
            if m:
                tokens.append((m.group(), 'comment'))
                pos += m.end()
                in_block_comment = False
            else:
                # Entire line is still inside block comment
                tokens.append((line, 'comment'))
                return tokens, True

        while pos < n:
            # String literal (double quotes)
            m = re.match(r'"[^"]*"', line[pos:])
            if m:
                tokens.append((m.group(), 'string'))
                pos += m.end()
                continue

            # String literal (single quotes)
            m = re.match(r"'[^']*'", line[pos:])
            if m:
                tokens.append((m.group(), 'string'))
                pos += m.end()
                continue

            # Line comment
            m = re.match(r'//.*', line[pos:])
            if m:
                tokens.append((m.group(), 'comment'))
                pos += m.end()
                continue

            # Block comment start (may span rest of line or multiple lines)
            m = re.match(r'/\*.*', line[pos:])
            if m:
                comment_text = m.group()
                # Check if block comment closes on same line
                close_m = re.search(r'\*/', comment_text)
                if close_m:
                    # Block comment closes on same line
                    tokens.append((comment_text[:close_m.end()], 'comment'))
                    pos += close_m.end()
                else:
                    # Block comment continues to next line(s)
                    tokens.append((comment_text, 'comment'))
                    return tokens, True
                continue

            # Preprocessor directive (at start of line, possibly with leading whitespace)
            if line[:pos].strip() == '':
                m = re.match(r'#\w+', line[pos:])
                if m:
                    word = m.group()[1:]  # strip the #
                    if word in ALL_PREPROC:
                        tokens.append((m.group(), 'preprocessor'))
                        pos += m.end()
                        continue

            # Balanced ternary literal (0t prefix: digits - + 0 _)
            m = re.match(r'0t[-+0_]+', line[pos:])
            if m:
                tokens.append((m.group(), 'number'))
                pos += m.end()
                continue

            # 27-ary (tryx) literal (0y prefix: alphanumeric)
            m = re.match(r'0y[0-9A-Za-z]+', line[pos:])
            if m:
                tokens.append((m.group(), 'number'))
                pos += m.end()
                continue

            # Hex number
            m = re.match(r'0[xX][0-9a-fA-F]+', line[pos:])
            if m:
                tokens.append((m.group(), 'number'))
                pos += m.end()
                continue

            # Decimal/ternary number (optional leading sign, digits, optional t/T suffix, optional _ separators)
            m = re.match(r'-?\d[0-9_]*[tT]?', line[pos:])
            if m:
                tokens.append((m.group(), 'number'))
                pos += m.end()
                continue

            # Identifier or keyword
            m = re.match(r'[a-zA-Z_а-яА-ЯёЁ][a-zA-Z0-9_а-яА-ЯёЁ]*', line[pos:])
            if m:
                word = m.group()
                if word in ALL_KEYWORDS:
                    tokens.append((word, 'keyword'))
                elif word in ALL_TYPES:
                    tokens.append((word, 'type'))
                else:
                    tokens.append((word, 'plain'))
                pos += m.end()
                continue

            # Any other character (operator, punctuation, whitespace)
            tokens.append((line[pos], 'plain'))
            pos += 1

        return tokens, False

    def _render_code_block(self, code_lines):
        """Render a code block with background, Consolas font, and syntax highlighting."""
        if not code_lines:
            return

        num_lines = len(code_lines)
        block_h = num_lines * CODE_LINE_HEIGHT + 4

        if self.get_y() + block_h > PAGE_H - MARGIN_B:
            self.add_page()

        y0 = self.get_y()
        self.set_fill_color(*COLOR_CODE_BG)
        self.set_draw_color(*COLOR_CODE_BORDER)
        self.set_line_width(0.2)
        self.rect(MARGIN_L, y0, BODY_W, block_h, "DF")

        x0 = MARGIN_L + 2
        self.set_xy(x0, y0 + 2)

        in_block_comment = False
        for line in code_lines:
            self.set_x(x0)
            if line:
                tokens, in_block_comment = self._tokenize_code(line, in_block_comment)
                for token_text, token_type in tokens:
                    if token_type == 'keyword':
                        self.set_font("Consolas", "B", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_KEYWORD)
                    elif token_type == 'type':
                        self.set_font("Consolas", "B", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_TYPE)
                    elif token_type == 'preprocessor':
                        self.set_font("Consolas", "B", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_PREPROCESSOR)
                    elif token_type == 'string':
                        self.set_font("Consolas", "", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_STRING)
                    elif token_type == 'comment':
                        self.set_font("Consolas", "", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_COMMENT)
                    elif token_type == 'number':
                        self.set_font("Consolas", "", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_NUMBER)
                    else:
                        self.set_font("Consolas", "", FONT_SIZES["code"])
                        self.set_text_color(*COLOR_TEXT)

                    w = self.get_string_width(token_text)
                    self.cell(w, CODE_LINE_HEIGHT, token_text)
            self.ln(CODE_LINE_HEIGHT)

        self.set_y(y0 + block_h + 2)

    def _render_table(self, rows):
        """Render a markdown pipe table."""
        if len(rows) < 2:
            return

        header_cells = self._parse_table_row(rows[0])
        data_rows = []
        for r in rows[1:]:
            if re.match(r"^[\s\|:\-]+$", r):
                continue
            data_rows.append(self._parse_table_row(r))

        if not header_cells:
            return

        num_cols = len(header_cells)
        col_widths = []
        for ci in range(num_cols):
            max_w = self._get_text_width(header_cells[ci], "Arial", "B", 8.5)
            for dr in data_rows:
                if ci < len(dr):
                    w = self._get_text_width(dr[ci], "Arial", "", 8.5)
                    if w > max_w:
                        max_w = w
            col_widths.append(max_w + 3)

        total_w = sum(col_widths)
        if total_w > BODY_W:
            scale = BODY_W / total_w
            col_widths = [w * scale for w in col_widths]
        else:
            extra = (BODY_W - total_w) / num_cols
            col_widths = [w + extra for w in col_widths]

        row_h = 5.5
        table_h = row_h * (1 + len(data_rows)) + 1
        if self.get_y() + table_h > PAGE_H - MARGIN_B:
            self.add_page()

        x0 = self.get_x()
        y0 = self.get_y()
        self.set_fill_color(*COLOR_TABLE_HEADER)
        self.set_draw_color(*COLOR_TABLE_BORDER)
        self.set_line_width(0.15)
        self.set_font("Arial", "B", 8.5)
        self.set_text_color(*COLOR_TEXT)

        x = x0
        for ci, cell in enumerate(header_cells):
            w = col_widths[ci]
            self.set_xy(x, y0)
            self.cell(w, row_h, cell, border=1, fill=True, align="C")
            x += w
        self.ln(row_h)

        self.set_font("Arial", "", 8.5)
        for dr in data_rows:
            y = self.get_y()
            x = x0
            for ci in range(num_cols):
                w = col_widths[ci]
                cell_text = dr[ci] if ci < len(dr) else ""
                self.set_xy(x, y)
                self.cell(w, row_h, cell_text, border=1, align="C")
                x += w
            self.ln(row_h)

        self.ln(2)

    def _parse_table_row(self, row):
        s = row.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]

    def _get_text_width(self, text, family, style, size):
        self.set_font(family, style, size)
        return self.get_string_width(text)

    def _write_hr(self):
        y = self.get_y() + 2
        self.set_draw_color(180, 180, 180)
        self.set_line_width(0.2)
        self.line(MARGIN_L, y, PAGE_W - MARGIN_R, y)
        self.set_y(y + 4)


# ============================================================
# Chapter file list
# ============================================================
CHAPTER_FILES = [
    "book/T_book_01_preface.md",
    "book/T_book_02_ch01.md",
    "book/T_book_03_ch02.md",
    "book/T_book_04_ch03.md",
    "book/T_book_05_ch04.md",
    "book/T_book_06_ch05.md",
    "book/T_book_07_ch06.md",
    "book/T_book_08_ch07.md",
    "book/T_book_09_ch08.md",
    "book/T_book_10_appA.md",
    "book/T_book_11_appB.md",
    "book/T_book_12_appC.md",
]


def extract_toc_entries():
    """Extract TOC entries from T_book.md."""
    with open("T_book.md", "r", encoding="utf-8-sig") as f:
        md_text = f.read()

    entries = []
    in_toc = False
    for line in md_text.split("\n"):
        stripped = line.strip()
        if stripped == "## Table of Contents":
            in_toc = True
            continue
        if in_toc:
            if stripped.startswith("## ") and "Table of Contents" not in stripped:
                break
            if stripped.startswith("- "):
                indent = len(line) - len(line.lstrip())
                level = 1 if indent == 0 else 2
                title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", stripped.lstrip("- "))
                entries.append((level, title))
    return entries


def main():
    # ============================================================
    # Generate cover image
    # ============================================================
    print("Generating cover image...")
    try:
        generate_cover_image("cover.png", dpi=200)
    except Exception as e:
        print(f"  Warning: Could not generate cover image: {e}")
        print("  Will use fallback cover.")

    # ============================================================
    # PASS 1: Render all content to collect page numbers
    # ============================================================
    print("Pass 1: Collecting page numbers...")
    pdf_pass1 = BookPDF(track_pages=True)

    for ch_path in CHAPTER_FILES:
        if os.path.exists(ch_path):
            pdf_pass1.add_page()
            pdf_pass1.write_markdown(ch_path)

    # Save pass 1 to temp file
    temp_pdf = tempfile.mktemp(suffix=".pdf")
    pdf_pass1.output(temp_pdf)
    print(f"  Pass 1 complete: {pdf_pass1.page_no()} pages")

    # Build a lookup dict: title -> page_number from Pass 1 tracked headings
    heading_pages = {}
    for level, title, page in pdf_pass1.toc_entries:
        if title not in heading_pages:  # first occurrence wins
            heading_pages[title] = page

    # Extract TOC entries and match with page numbers
    raw_entries = extract_toc_entries()
    toc_with_pages = []
    for level, title in raw_entries:
        page = heading_pages.get(title, 0)
        if page > 0:
            page += 2  # offset for cover (1) + TOC (1)
        toc_with_pages.append((level, title, page))

    # ============================================================
    # PASS 2: Render final PDF with TOC page numbers
    # ============================================================
    print("Pass 2: Generating final PDF...")
    pdf = BookPDF(track_pages=False)
    pdf.toc_entries = toc_with_pages

    # Cover page
    pdf.add_cover_page()

    # TOC page
    pdf.add_toc_page()

    # All chapters
    for ch_path in CHAPTER_FILES:
        if os.path.exists(ch_path):
            pdf.add_page()
            pdf.write_markdown(ch_path)

    # Save final PDF
    output_path = "T_book.pdf"
    pdf.output(output_path)
    print(f"PDF generated: {output_path} ({pdf.page_no()} pages)")

    # Clean up temp file
    try:
        os.unlink(temp_pdf)
    except:
        pass


if __name__ == "__main__":
    main()