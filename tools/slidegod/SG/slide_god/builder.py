"""PowerPoint builder - converts Presentation models into .pptx files."""

from __future__ import annotations

import logging
import os

from pptx import Presentation as PptxPresentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

from .models import (
    Presentation, Slide, SlideType, InlineText, BulletItem, TableData,
    FlowchartData, FlowRow, FlowStep, CardsData, CardColumn,
)
from . import brand
from .icons import get_icon_png

log = logging.getLogger(__name__)


class PresentationBuilder:
    """Builds a Chubb-branded PPTX from a Presentation model."""

    def __init__(self, presentation: Presentation):
        self.data = presentation
        # Use Chubb template if available, else blank presentation
        if os.path.exists(brand.TEMPLATE_PATH):
            self.pptx = PptxPresentation(brand.TEMPLATE_PATH)
            self._clear_template_slides()
        else:
            self.pptx = PptxPresentation()
        self.pptx.slide_width = brand.SLIDE_WIDTH
        self.pptx.slide_height = brand.SLIDE_HEIGHT
        self._accent_idx = 0
        self._layout_cache = {}  # name -> layout object

    def _clear_template_slides(self):
        """Remove all existing slides from the loaded template."""
        from pptx.oxml.ns import qn
        sldIdLst = self.pptx.slides._sldIdLst
        for sldId in list(sldIdLst):
            rId = sldId.get(qn("r:id"))
            if rId:
                try:
                    self.pptx.part.drop_rel(rId)
                except KeyError:
                    pass
            sldIdLst.remove(sldId)

    def _next_accent(self) -> RGBColor:
        """Get next accent color in rotation."""
        color = brand.ACCENT_COLORS[self._accent_idx % len(brand.ACCENT_COLORS)]
        self._accent_idx += 1
        return color

    def _add_brand_icon(self, slide, icon_text, x, y, size,
                        color=None) -> bool:
        """Try to add a brand icon as an image. Returns True if successful.

        Args:
            slide: PowerPoint slide object.
            icon_text: Icon name string (e.g. 'email', 'shield').
            x, y: Position (EMU).
            size: Icon dimensions (EMU, square).
            color: Optional hex color string to recolor the icon.
        """
        color_hex = None
        if color:
            color_hex = "#{:02X}{:02X}{:02X}".format(color[0], color[1], color[2])
        png_path = get_icon_png(icon_text, size=128, color=color_hex)
        if not png_path:
            return False
        slide.shapes.add_picture(png_path, int(x), int(y), int(size), int(size))
        return True

    def build(self) -> PptxPresentation:
        """Build the full presentation.

        A title slide is only generated when the front-matter includes an
        explicit ``layout:`` key.  Likewise, section-divider styling is only
        applied when a slide carries ``<!-- layout: DIVIDER ... -->``.
        """
        # Title slide only when an explicit layout is requested
        if self.data.title and self.data.layout:
            self._build_title_slide()

        # Content slides
        for slide_data in self.data.slides:
            # If the slide has an explicit template layout, use it
            if slide_data.layout:
                self._build_template_slide(slide_data)
            elif slide_data.slide_type == SlideType.TABLE:
                self._build_table_slide(slide_data)
            elif slide_data.slide_type == SlideType.IMAGE:
                self._build_image_slide(slide_data)
            elif slide_data.slide_type == SlideType.FLOWCHART:
                self._build_flowchart_slide(slide_data)
            elif slide_data.slide_type == SlideType.CARDS:
                self._build_cards_slide(slide_data)
            else:
                self._build_content_slide(slide_data)

        # Set document properties from front matter
        cp = self.pptx.core_properties
        if self.data.author:
            cp.author = self.data.author
            cp.last_modified_by = self.data.author
        if self.data.title:
            cp.title = self.data.title

        return self.pptx

    def save(self, filepath: str):
        """Save the presentation to a file, then embed fonts."""
        self.pptx.save(filepath)
        from .font_embedder import embed_fonts_in_pptx
        embed_fonts_in_pptx(filepath, [
            {
                "typeface":    brand.FONT_HEADING,
                "regular":     brand.FONT_EMBED_REGULAR,
                "bold":        brand.FONT_EMBED_BOLD,
                "italic":      brand.FONT_EMBED_ITALIC,
                "bold_italic": brand.FONT_EMBED_BOLD_ITALIC,
            }
        ])

    # --- Slide Builders ---

    def _build_title_slide(self):
        """Build the opening title slide using the explicitly requested layout."""
        layout_name = self.data.layout
        slide = self._add_layout_slide(layout_name)
        self._next_accent()  # consume accent for consistency

        # Map of placeholder idx -> text value
        fill_map = {}
        if self.data.title:
            fill_map[0] = self.data.title
        if self.data.subtitle:
            fill_map[1] = self.data.subtitle
        meta_parts = []
        if self.data.author:
            meta_parts.append(self.data.author)
        if self.data.date:
            meta_parts.append(self.data.date)
        if meta_parts:
            fill_map[10] = " | ".join(meta_parts)

        # Fill known placeholders, remove the rest
        for ph in list(slide.placeholders):
            idx = ph.placeholder_format.idx
            if idx in fill_map:
                ph.text = fill_map[idx]
            else:
                sp = ph._element
                sp.getparent().remove(sp)

    def _build_content_slide(self, slide_data: Slide):
        """Build a standard content slide on a blank layout.

        Uses a clean blank slide (no template decorations) and draws the
        title, paragraphs, and bullets from scratch so the output doesn't
        carry any section/divider styling from the template.
        """
        slide = self._add_blank_slide()
        accent = self._next_accent()

        # Top accent stripe
        self._add_rect(slide, 0, 0, brand.SLIDE_WIDTH,
                        brand.TOP_STRIPE_HEIGHT, accent)

        # Title
        title_bottom = brand.CONTENT_TOP
        if slide_data.title:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, Inches(0.35),
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.5),
                text=slide_data.title,
                font_size=brand.CONTENT_TITLE_SIZE,
                font_color=brand.NEAR_BLACK,
                bold=True,
                font_name=brand.FONT_HEADING,
            )
            # Accent underline below title
            self._add_rect(slide, brand.MARGIN_LEFT, Inches(0.9),
                            Inches(1.0), Inches(0.04), accent)
            title_bottom = Inches(1.15)

        # Body content
        body_top = title_bottom
        body_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT

        # Paragraphs
        if slide_data.paragraphs:
            para_height = Inches(0.45) * len(slide_data.paragraphs)
            tf = self._add_rich_textbox(
                slide, brand.MARGIN_LEFT, body_top,
                body_width, min(para_height, Inches(2.5)),
                slide_data.paragraphs,
                font_size=brand.BODY_FONT_SIZE,
                font_color=brand.NEAR_BLACK,
            )
            body_top += para_height + Inches(0.15)

        # Bullets
        if slide_data.bullets:
            remaining = brand.SLIDE_HEIGHT - body_top - Inches(0.5)
            self._add_bullets(slide, slide_data.bullets,
                              brand.MARGIN_LEFT, body_top,
                              body_width, remaining, accent)

        # Speaker notes
        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _build_section_divider(self, slide_data: Slide):
        """Build a section divider slide using the Chubb template layout."""
        slide = self._add_layout_slide(brand.LAYOUT_DIVIDER)
        self._next_accent()  # consume accent

        # Fill template placeholders; remove unused ones
        for ph in list(slide.placeholders):
            idx = ph.placeholder_format.idx
            if idx == 0:  # Title
                ph.text = slide_data.title
            elif idx == 1:  # Subtitle
                if slide_data.subtitle:
                    ph.text = slide_data.subtitle
                else:
                    sp = ph._element
                    sp.getparent().remove(sp)
            else:
                sp = ph._element
                sp.getparent().remove(sp)

        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _build_template_slide(self, slide_data: Slide):
        """Build a slide using an explicitly requested template layout.

        Fills placeholders based on their type rather than hardcoded indices,
        so any template layout (AGENDA, END SLIDE, CALL OUT, etc.) gets its
        content placed correctly.  Rich text formatting (bold, italic) is
        preserved in body/subtitle placeholders.

        Placeholder type mapping:
          1, 3  = Title          -> slide title
          4     = Subtitle       -> subtitle or body text (rich)
          2, 7  = Body/Content   -> body text with rich formatting
          13    = Slide Number   -> removed
          15    = Footer         -> removed
          18    = Picture        -> removed (no image data here)
        """
        slide = self._add_layout_slide(slide_data.layout)
        self._next_accent()

        has_body = bool(slide_data.paragraphs or slide_data.bullets)
        title_filled = False
        body_filled = False

        for ph in list(slide.placeholders):
            ph_type = ph.placeholder_format.type

            # Title placeholders (type 1 = TITLE, type 3 = CENTER_TITLE)
            if ph_type in (1, 3):
                if slide_data.title and not title_filled:
                    ph.text = slide_data.title
                    title_filled = True
                else:
                    sp = ph._element
                    sp.getparent().remove(sp)

            # Subtitle placeholder (type 4)
            elif ph_type == 4:
                text = slide_data.subtitle
                if text and not body_filled:
                    ph.text = text
                    body_filled = True
                elif has_body and not body_filled:
                    self._fill_placeholder_rich(ph, slide_data)
                    body_filled = True
                else:
                    sp = ph._element
                    sp.getparent().remove(sp)

            # Body / Content placeholders (type 2 = BODY, type 7 = OBJECT)
            elif ph_type in (2, 7):
                if has_body and not body_filled:
                    self._fill_placeholder_rich(ph, slide_data)
                    body_filled = True
                else:
                    sp = ph._element
                    sp.getparent().remove(sp)

            # Footer, Slide Number, Picture -> remove
            else:
                sp = ph._element
                sp.getparent().remove(sp)

        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _fill_placeholder_rich(self, ph, slide_data: Slide):
        """Fill a placeholder's text frame with rich-formatted paragraphs and bullets."""
        tf = ph.text_frame
        tf.clear()
        tf.word_wrap = True
        first_para = True

        # Paragraphs
        for segments in slide_data.paragraphs:
            if first_para:
                p = tf.paragraphs[0]
                first_para = False
            else:
                p = tf.add_paragraph()
            p.space_after = Pt(5)
            p.alignment = PP_ALIGN.LEFT
            for seg in segments:
                run = p.add_run()
                run.text = seg.text
                run.font.name = brand.FONT_BODY
                run.font.size = brand.BODY_FONT_SIZE
                run.font.color.rgb = brand.NEAR_BLACK
                run.font.bold = seg.bold
                run.font.italic = seg.italic

        # Bullets
        for bullet in slide_data.bullets:
            if first_para:
                p = tf.paragraphs[0]
                first_para = False
            else:
                p = tf.add_paragraph()
            p.level = bullet.level
            p.space_after = Pt(4)
            p.space_before = Pt(2)
            p.alignment = PP_ALIGN.LEFT

            prefix = "\u2022 " if bullet.level == 0 else "\u2013 "
            for j, seg in enumerate(bullet.segments):
                run = p.add_run()
                run.text = (prefix + seg.text) if j == 0 else seg.text
                run.font.name = brand.FONT_BODY
                run.font.size = brand.BULLET_FONT_SIZE if bullet.level == 0 else brand.BULLET_NESTED_SIZE
                run.font.color.rgb = brand.NEAR_BLACK
                run.font.bold = seg.bold
                run.font.italic = seg.italic

            if bullet.level > 0:
                from pptx.oxml.ns import qn
                pPr = p._p.get_or_add_pPr()
                pPr.set(qn('a:lvl'), str(bullet.level))
                pPr.set(qn('a:marL'), str(Inches(0.5)))

    def _build_table_slide(self, slide_data: Slide):
        """Build a slide with a table."""
        slide = self._add_blank_slide()
        accent = self._next_accent()

        # Top accent stripe
        self._add_rect(slide, 0, 0, brand.SLIDE_WIDTH, brand.TOP_STRIPE_HEIGHT, accent)

        # Title
        title_bottom = Inches(0.4)
        if slide_data.title:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, Inches(0.35),
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.5),
                text=slide_data.title,
                font_size=brand.CONTENT_TITLE_SIZE,
                font_color=brand.NEAR_BLACK,
                bold=True,
                font_name=brand.FONT_HEADING,
            )
            title_bottom = Inches(1.0)

        # Paragraphs above table
        if slide_data.paragraphs:
            para_h = Inches(0.35) * len(slide_data.paragraphs)
            self._add_rich_textbox(
                slide, brand.MARGIN_LEFT, title_bottom,
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, para_h,
                slide_data.paragraphs,
                font_size=brand.BODY_FONT_SIZE,
                font_color=brand.NEAR_BLACK,
            )
            title_bottom += para_h + Inches(0.15)

        # Table
        if slide_data.table and slide_data.table.headers:
            tbl = slide_data.table
            num_rows = len(tbl.rows) + 1
            num_cols = len(tbl.headers)
            tbl_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
            row_height = Inches(0.45)
            tbl_height = row_height * num_rows

            graphic = slide.shapes.add_table(
                num_rows, num_cols,
                brand.MARGIN_LEFT, title_bottom,
                tbl_width, tbl_height,
            )
            table = graphic.table

            # Style header row
            for i, header in enumerate(tbl.headers):
                cell = table.cell(0, i)
                cell.text = ""
                p = cell.text_frame.paragraphs[0]
                run = p.add_run()
                run.text = header
                run.font.name = brand.FONT_BODY
                run.font.size = brand.TABLE_HEADER_SIZE
                run.font.bold = True
                run.font.color.rgb = brand.WHITE
                p.alignment = PP_ALIGN.CENTER
                cell.fill.solid()
                cell.fill.fore_color.rgb = accent
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE

            # Style body rows
            for row_idx, row_data in enumerate(tbl.rows):
                bg = brand.WHITE if row_idx % 2 == 0 else brand.LIGHT_GRAY
                for col_idx, cell_text in enumerate(row_data):
                    if col_idx >= num_cols:
                        break
                    cell = table.cell(row_idx + 1, col_idx)
                    cell.text = ""
                    p = cell.text_frame.paragraphs[0]
                    run = p.add_run()
                    run.text = cell_text
                    run.font.name = brand.FONT_BODY
                    run.font.size = brand.TABLE_BODY_SIZE
                    run.font.color.rgb = brand.NEAR_BLACK
                    p.alignment = PP_ALIGN.CENTER
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = bg
                    cell.vertical_anchor = MSO_ANCHOR.MIDDLE

        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _build_image_slide(self, slide_data: Slide):
        """Build a slide with an image."""
        slide = self._add_blank_slide()
        accent = self._next_accent()

        # Top accent stripe
        self._add_rect(slide, 0, 0, brand.SLIDE_WIDTH, brand.TOP_STRIPE_HEIGHT, accent)

        # Title
        if slide_data.title:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, Inches(0.35),
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.5),
                text=slide_data.title,
                font_size=brand.CONTENT_TITLE_SIZE,
                font_color=brand.NEAR_BLACK,
                bold=True,
                font_name=brand.FONT_HEADING,
            )

        # Image
        if slide_data.image and slide_data.image.path:
            img_path = slide_data.image.path
            if os.path.exists(img_path):
                max_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
                max_height = brand.SLIDE_HEIGHT - Inches(2.2)
                try:
                    pic = slide.shapes.add_picture(
                        img_path,
                        brand.MARGIN_LEFT, brand.CONTENT_TOP,
                        max_width,
                    )
                    # Scale down if too tall
                    if pic.height > max_height:
                        ratio = max_height / pic.height
                        pic.height = int(max_height)
                        pic.width = int(pic.width * ratio)
                    # Center horizontally
                    pic.left = int((brand.SLIDE_WIDTH - pic.width) / 2)
                except Exception:
                    self._add_textbox(
                        slide, brand.MARGIN_LEFT, brand.CONTENT_TOP,
                        brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(1),
                        text=f"[Image: {slide_data.image.alt_text}]",
                        font_size=brand.BODY_FONT_SIZE,
                        font_color=brand.MID_GRAY,
                    )
            else:
                self._add_textbox(
                    slide, brand.MARGIN_LEFT, brand.CONTENT_TOP,
                    brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(1),
                    text=f"[Image not found: {slide_data.image.alt_text}]",
                    font_size=brand.BODY_FONT_SIZE,
                    font_color=brand.MID_GRAY,
                )

        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _build_cards_slide(self, slide_data: Slide):
        """Build a consulting-style multi-column card slide."""
        slide = self._add_blank_slide()
        accent = self._next_accent()

        # Light warm background
        self._set_background(slide, brand.LIGHT_GRAY)

        # Thin top accent bar
        self._add_rect(slide, 0, 0, brand.SLIDE_WIDTH, Inches(0.06), accent)

        # Title
        title_bottom = Inches(0.25)
        if slide_data.title:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, Inches(0.25),
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.5),
                text=slide_data.title,
                font_size=brand.CONTENT_TITLE_SIZE,
                font_color=brand.NEAR_BLACK,
                bold=True,
                font_name=brand.FONT_HEADING,
            )
            title_bottom = Inches(0.8)

        # Subtitle
        if slide_data.subtitle:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, title_bottom,
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.35),
                text=slide_data.subtitle,
                font_size=brand.BODY_FONT_SIZE,
                font_color=brand.MID_GRAY,
                italic=True,
            )
            title_bottom += Inches(0.4)

        # Draw cards
        if slide_data.cards:
            self._draw_cards(slide, slide_data.cards, title_bottom)

        # Bullets below the cards (if any)
        if slide_data.bullets:
            body_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
            bullet_top = brand.SLIDE_HEIGHT - Inches(2.0)
            self._add_bullets(slide, slide_data.bullets,
                              brand.MARGIN_LEFT, bullet_top,
                              body_width, Inches(1.8), accent)

        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _draw_cards(self, slide, cards_data, start_top):
        """Draw multi-column card layout with icons and arrows."""
        from pptx.oxml.ns import qn
        from lxml import etree

        n_cols = len(cards_data.columns)
        if n_cols == 0:
            return

        # Layout
        usable_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
        card_gap = Inches(0.7)   # gap between cards (for arrows)
        total_gaps = card_gap * (n_cols - 1) if n_cols > 1 else 0
        card_width = (usable_width - total_gaps) / n_cols
        card_height = brand.SLIDE_HEIGHT - start_top - Inches(0.4)
        header_height = Inches(0.9)
        icon_size = Inches(0.55)
        item_height = Inches(0.38)

        for col_idx, card in enumerate(cards_data.columns):
            x = brand.MARGIN_LEFT + col_idx * (card_width + card_gap)

            # Determine card color
            if card.color:
                hex_c = card.color.lstrip("#")
                card_color = RGBColor(
                    int(hex_c[0:2], 16), int(hex_c[2:4], 16), int(hex_c[4:6], 16))
            else:
                card_color = brand.ACCENT_COLORS[col_idx % len(brand.ACCENT_COLORS)]

            # --- Card body (white rounded rect with subtle shadow) ---
            body_top = start_top + header_height - Inches(0.1)
            body_height = card_height - header_height + Inches(0.1)

            card_body = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                int(x), int(body_top),
                int(card_width), int(body_height),
            )
            card_body.fill.solid()
            card_body.fill.fore_color.rgb = brand.WHITE
            card_body.line.color.rgb = RGBColor(0xE0, 0xE0, 0xE0)
            card_body.line.width = Pt(0.75)
            try:
                card_body.adjustments[0] = 0.05
            except Exception:
                pass

            # --- Header bar (colored rectangle at top of card) ---
            header_bar = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                int(x), int(start_top),
                int(card_width), int(header_height),
            )
            header_bar.fill.solid()
            header_bar.fill.fore_color.rgb = card_color
            header_bar.line.fill.background()
            try:
                header_bar.adjustments[0] = 0.08
            except Exception:
                pass

            # --- Icon circle ---
            icon_x = x + Inches(0.25)
            icon_y = start_top + (header_height - icon_size) / 2

            # Try brand icon image first
            icon_text = card.icon if card.icon else str(col_idx + 1)
            if not self._add_brand_icon(slide, icon_text,
                                         icon_x, icon_y, icon_size,
                                         color=brand.WHITE):
                # Fallback: white circle with text
                icon_circle = slide.shapes.add_shape(
                    MSO_SHAPE.OVAL,
                    int(icon_x), int(icon_y),
                    int(icon_size), int(icon_size),
                )
                icon_circle.fill.solid()
                icon_circle.fill.fore_color.rgb = brand.WHITE
                icon_circle.line.fill.background()

                tf = icon_circle.text_frame
                tf.word_wrap = False
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                run = p.add_run()
                run.text = icon_text
                run.font.name = brand.FONT_BODY
                run.font.size = Pt(12)
                run.font.bold = True
                run.font.color.rgb = card_color
                tf.margin_top = Inches(0.02)
                tf.margin_bottom = Inches(0.02)
                tf.margin_left = Inches(0.0)
                tf.margin_right = Inches(0.0)

            # --- Header title text ---
            title_x = icon_x + icon_size + Inches(0.15)
            title_w = card_width - (title_x - x) - Inches(0.2)
            title_y = start_top + (header_height - Inches(0.4)) / 2
            self._add_textbox(
                slide, title_x, title_y, title_w, Inches(0.4),
                text=card.title,
                font_size=brand.CARD_TITLE_SIZE,
                font_color=brand.WHITE,
                bold=True,
                alignment=PP_ALIGN.LEFT,
                font_name=brand.FONT_HEADING,
            )

            # --- Item rows ---
            items_top = body_top + Inches(0.25)
            items_left = x + Inches(0.3)
            items_width = card_width - Inches(0.6)

            for item_idx, item_text in enumerate(card.items):
                item_y = items_top + item_idx * item_height

                # Colored dot
                dot_size = Inches(0.09)
                dot = slide.shapes.add_shape(
                    MSO_SHAPE.OVAL,
                    int(items_left), int(item_y + Inches(0.08)),
                    int(dot_size), int(dot_size),
                )
                dot.fill.solid()
                dot.fill.fore_color.rgb = card_color
                dot.line.fill.background()

                # Item text
                self._add_textbox(
                    slide,
                    items_left + Inches(0.2), item_y,
                    items_width - Inches(0.2), item_height,
                    text=item_text,
                    font_size=brand.CARD_ITEM_SIZE,
                    font_color=brand.NEAR_BLACK,
                    alignment=PP_ALIGN.LEFT,
                )

            # --- Arrow to next card ---
            if col_idx < n_cols - 1:
                arrow_x1 = x + card_width + Inches(0.08)
                arrow_x2 = x + card_width + card_gap - Inches(0.08)
                arrow_y = start_top + card_height / 2

                # Draw chevron arrow shape
                chevron = slide.shapes.add_shape(
                    MSO_SHAPE.CHEVRON,
                    int(arrow_x1), int(arrow_y - Inches(0.2)),
                    int(arrow_x2 - arrow_x1), int(Inches(0.4)),
                )
                chevron.fill.solid()
                chevron.fill.fore_color.rgb = card_color
                chevron.line.fill.background()
                chevron.rotation = 0.0

    def _build_flowchart_slide(self, slide_data: Slide):
        """Build a slide with a flowchart diagram."""
        slide = self._add_blank_slide()
        accent = self._next_accent()

        # Top accent stripe
        self._add_rect(slide, 0, 0, brand.SLIDE_WIDTH, brand.TOP_STRIPE_HEIGHT, accent)

        # Title
        title_bottom = Inches(0.3)
        if slide_data.title:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, Inches(0.3),
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.5),
                text=slide_data.title,
                font_size=brand.CONTENT_TITLE_SIZE,
                font_color=brand.NEAR_BLACK,
                bold=True,
                font_name=brand.FONT_HEADING,
            )
            title_bottom = Inches(0.9)

        # Subtitle
        if slide_data.subtitle:
            self._add_textbox(
                slide, brand.MARGIN_LEFT, title_bottom,
                brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT, Inches(0.35),
                text=slide_data.subtitle,
                font_size=brand.BODY_FONT_SIZE,
                font_color=brand.MID_GRAY,
                italic=True,
            )
            title_bottom += Inches(0.4)

        # Draw flowchart
        if slide_data.flowchart:
            self._draw_flowchart(slide, slide_data.flowchart,
                                 title_bottom, accent)

        # Bullets below the flowchart (if any)
        if slide_data.bullets:
            body_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
            bullet_top = brand.SLIDE_HEIGHT - Inches(2.0)
            self._add_bullets(slide, slide_data.bullets,
                              brand.MARGIN_LEFT, bullet_top,
                              body_width, Inches(1.8), accent)

        if slide_data.speaker_notes:
            self._add_notes(slide, slide_data.speaker_notes)

    def _draw_flowchart(self, slide, flowchart, start_top, accent):
        """Draw flowchart rows with Visio-like detailed boxes and arrows."""
        num_rows = len(flowchart.rows)
        if num_rows == 0:
            return

        # Check if any step has sub-items (detailed mode)
        has_details = any(s.items for r in flowchart.rows for s in r.steps)
        has_icons = any(s.icon for r in flowchart.rows for s in r.steps)

        if has_details:
            self._draw_visio_flowchart(slide, flowchart, start_top, accent)
        else:
            self._draw_simple_flowchart(slide, flowchart, start_top, accent,
                                         has_icons)

    def _draw_simple_flowchart(self, slide, flowchart, start_top, accent,
                                has_icons):
        """Draw simple flowchart (no sub-items) - original style."""
        num_rows = len(flowchart.rows)
        usable_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
        usable_height = brand.SLIDE_HEIGHT - start_top - Inches(0.5)
        row_height = usable_height / num_rows
        arrow_gap = Inches(0.45)
        icon_circle_size = Inches(0.52)

        if has_icons:
            box_height = min(Inches(1.6), row_height * 0.75)
        else:
            box_height = min(Inches(0.85), row_height * 0.6)

        flow_colors = brand.ACCENT_COLORS

        for row_idx, flow_row in enumerate(flowchart.rows):
            n_steps = len(flow_row.steps)
            if n_steps == 0:
                continue

            total_arrow_space = arrow_gap * (n_steps - 1) if n_steps > 1 else 0
            box_width = (usable_width - total_arrow_space) / n_steps
            box_width = min(box_width, Inches(3.8))

            total_row_width = box_width * n_steps + arrow_gap * max(0, n_steps - 1)
            if total_row_width > usable_width:
                box_width = (usable_width - arrow_gap * max(0, n_steps - 1)) / n_steps
                total_row_width = box_width * n_steps + arrow_gap * max(0, n_steps - 1)

            row_top = start_top + row_height * row_idx + (row_height - box_height) / 2
            row_left = brand.MARGIN_LEFT + (usable_width - total_row_width) / 2

            for step_idx, step in enumerate(flow_row.steps):
                x = row_left + step_idx * (box_width + arrow_gap)

                if step.color:
                    hex_c = step.color.lstrip("#")
                    box_color = RGBColor(
                        int(hex_c[0:2], 16), int(hex_c[2:4], 16), int(hex_c[4:6], 16))
                else:
                    color_idx = (row_idx * 10 + step_idx) % len(flow_colors)
                    box_color = flow_colors[color_idx]

                shape = slide.shapes.add_shape(
                    MSO_SHAPE.ROUNDED_RECTANGLE,
                    int(x), int(row_top),
                    int(box_width), int(box_height),
                )
                shape.fill.solid()
                shape.fill.fore_color.rgb = box_color
                shape.line.fill.background()
                try:
                    shape.adjustments[0] = 0.1
                except Exception:
                    pass

                if has_icons and step.icon:
                    ic_x = x + (box_width - icon_circle_size) / 2
                    ic_y = row_top + Inches(0.18)

                    # Try brand icon image first
                    if not self._add_brand_icon(slide, step.icon,
                                                 ic_x, ic_y,
                                                 icon_circle_size,
                                                 color=brand.WHITE):
                        # Fallback: white circle with Unicode text
                        icon_bg = slide.shapes.add_shape(
                            MSO_SHAPE.OVAL,
                            int(ic_x), int(ic_y),
                            int(icon_circle_size), int(icon_circle_size),
                        )
                        icon_bg.fill.solid()
                        icon_bg.fill.fore_color.rgb = brand.WHITE
                        icon_bg.line.fill.background()
                        tf_icon = icon_bg.text_frame
                        tf_icon.word_wrap = False
                        p_icon = tf_icon.paragraphs[0]
                        p_icon.alignment = PP_ALIGN.CENTER
                        run_icon = p_icon.add_run()
                        run_icon.text = step.icon
                        run_icon.font.size = Pt(20)
                        run_icon.font.bold = False
                        tf_icon.margin_top = Inches(0.0)
                        tf_icon.margin_bottom = Inches(0.0)
                        tf_icon.margin_left = Inches(0.0)
                        tf_icon.margin_right = Inches(0.0)

                    label_y = ic_y + icon_circle_size + Inches(0.08)
                    label_h = box_height - (label_y - row_top) - Inches(0.1)
                    self._add_textbox(
                        slide, x + Inches(0.1), label_y,
                        box_width - Inches(0.2), label_h,
                        text=step.label,
                        font_size=brand.FLOW_LABEL_SIZE,
                        font_color=brand.WHITE,
                        bold=True,
                        alignment=PP_ALIGN.CENTER,
                        font_name=brand.FONT_HEADING,
                    )
                else:
                    tf = shape.text_frame
                    tf.word_wrap = True
                    tf.auto_size = None
                    p = tf.paragraphs[0]
                    p.alignment = PP_ALIGN.CENTER
                    run = p.add_run()
                    run.text = step.label
                    run.font.name = brand.FONT_HEADING
                    run.font.size = brand.FLOW_LABEL_SIZE
                    run.font.color.rgb = brand.WHITE
                    run.font.bold = True
                    p.space_before = Pt(0)
                    p.space_after = Pt(0)
                    tf.margin_top = Inches(0.05)
                    tf.margin_bottom = Inches(0.05)

                if step_idx < n_steps - 1:
                    ax1 = x + box_width
                    ay = row_top + box_height / 2
                    ax2 = ax1 + arrow_gap
                    self._add_arrow(slide, ax1, ay, ax2, ay, brand.MID_GRAY)

            if row_idx < num_rows - 1:
                next_row = flowchart.rows[row_idx + 1]
                if len(next_row.steps) > 0:
                    curr_center_x = row_left + total_row_width / 2
                    curr_bottom = row_top + box_height
                    next_n = len(next_row.steps)
                    next_arrow_total = arrow_gap * max(0, next_n - 1)
                    next_bw = min((usable_width - next_arrow_total) / next_n, Inches(3.8))
                    next_tw = next_bw * next_n + next_arrow_total
                    if next_tw > usable_width:
                        next_bw = (usable_width - next_arrow_total) / next_n
                        next_tw = next_bw * next_n + next_arrow_total
                    next_left = brand.MARGIN_LEFT + (usable_width - next_tw) / 2
                    next_cx = next_left + next_tw / 2
                    next_top = start_top + row_height * (row_idx + 1) + (row_height - box_height) / 2
                    self._add_arrow(slide, curr_center_x, curr_bottom,
                                     next_cx, next_top, brand.MID_GRAY)

    def _draw_visio_flowchart(self, slide, flowchart, start_top, accent):
        """Draw clean flowchart: process boxes, decision diamonds, elbow arrows."""
        num_rows = len(flowchart.rows)
        flow_colors = brand.ACCENT_COLORS

        usable_width = brand.SLIDE_WIDTH - 2 * brand.MARGIN_LEFT
        usable_height = brand.SLIDE_HEIGHT - start_top - Inches(0.35)

        max_steps_per_row = max(len(r.steps) for r in flowchart.rows)
        arrow_gap_h = Inches(0.55)
        arrow_gap_v = Inches(0.5)

        total_h_gaps = arrow_gap_h * max(0, max_steps_per_row - 1)
        box_width = min((usable_width - total_h_gaps) / max_steps_per_row,
                        Inches(3.6))

        total_v_gaps = arrow_gap_v * max(0, num_rows - 1)
        box_height = min((usable_height - total_v_gaps) / num_rows, Inches(1.85))

        title_font = brand.FLOW_TITLE_SIZE
        item_font = brand.FLOW_ITEM_SIZE

        # label -> (x, y, w, h, is_decision) for connections
        step_rects = {}
        color_idx = 0

        for row_idx, flow_row in enumerate(flowchart.rows):
            n_steps = len(flow_row.steps)
            if n_steps == 0:
                continue

            total_arrow_space = arrow_gap_h * (n_steps - 1) if n_steps > 1 else 0
            row_bw = min((usable_width - total_arrow_space) / n_steps, box_width)
            total_row_width = row_bw * n_steps + total_arrow_space
            row_left = brand.MARGIN_LEFT + (usable_width - total_row_width) / 2
            row_top = start_top + row_idx * (box_height + arrow_gap_v)

            for step_idx, step in enumerate(flow_row.steps):
                x = row_left + step_idx * (row_bw + arrow_gap_h)
                is_decision = step.label.strip().endswith("?")

                if step.color:
                    hex_c = step.color.lstrip("#")
                    box_color = RGBColor(int(hex_c[0:2], 16),
                                         int(hex_c[2:4], 16),
                                         int(hex_c[4:6], 16))
                else:
                    box_color = flow_colors[color_idx % len(flow_colors)]
                color_idx += 1

                step_rects[step.label] = (x, row_top, row_bw, box_height,
                                          is_decision)

                if is_decision:
                    self._draw_decision_node(
                        slide, x, row_top, row_bw, box_height,
                        step, box_color, title_font, item_font)
                else:
                    self._draw_process_node(
                        slide, x, row_top, row_bw, box_height,
                        step, box_color, title_font, item_font)

        # Draw connections
        self._draw_flow_connections(slide, flowchart, step_rects)

    # --- Flowchart shape drawers ---

    def _draw_process_node(self, slide, x, y, w, h, step, color,
                            title_size, item_size):
        """Process box: white card with colored left bar, icon, title, bullets."""
        # White card with subtle border
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            int(x), int(y), int(w), int(h),
        )
        card.fill.solid()
        card.fill.fore_color.rgb = brand.WHITE
        card.line.color.rgb = RGBColor(0xD8, 0xD8, 0xD8)
        card.line.width = Pt(1)
        try:
            card.adjustments[0] = 0.05
        except Exception:
            pass

        # Colored left accent bar
        bar_w = Inches(0.07)
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            int(x), int(y), int(bar_w), int(h),
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = color
        bar.line.fill.background()

        # Icon circle at top-left
        text_left = x + Inches(0.2)
        if step.icon:
            ic_size = Inches(0.38)
            ic_x = x + Inches(0.18)
            ic_y = y + Inches(0.12)

            # Try brand icon image first
            if not self._add_brand_icon(slide, step.icon,
                                         ic_x, ic_y, ic_size,
                                         color=brand.WHITE):
                # Fallback: colored circle with Unicode text
                circle = slide.shapes.add_shape(
                    MSO_SHAPE.OVAL,
                    int(ic_x), int(ic_y), int(ic_size), int(ic_size),
                )
                circle.fill.solid()
                circle.fill.fore_color.rgb = color
                circle.line.fill.background()

                tf_ic = circle.text_frame
                tf_ic.word_wrap = False
                tf_ic.margin_top = tf_ic.margin_bottom = Inches(0.0)
                tf_ic.margin_left = tf_ic.margin_right = Inches(0.0)
                p_ic = tf_ic.paragraphs[0]
                p_ic.alignment = PP_ALIGN.CENTER
                r_ic = p_ic.add_run()
                r_ic.text = step.icon
                r_ic.font.size = Pt(14)
                r_ic.font.color.rgb = brand.WHITE

            text_left = ic_x + ic_size + Inches(0.1)

        # Title
        title_y = y + Inches(0.12)
        title_w = w - (text_left - x) - Inches(0.15)
        self._add_textbox(
            slide, text_left, title_y, title_w, Inches(0.35),
            text=step.label,
            font_size=title_size,
            font_color=brand.NEAR_BLACK,
            bold=True,
            alignment=PP_ALIGN.LEFT,
        )

        # Sub-items
        if step.items:
            items_top = y + Inches(0.52)
            items_left = x + Inches(0.22)
            items_w = w - Inches(0.4)
            items_h = h - Inches(0.58)

            txbox = slide.shapes.add_textbox(
                int(items_left), int(items_top),
                int(items_w), int(items_h),
            )
            tf = txbox.text_frame
            tf.word_wrap = True
            tf.margin_top = Inches(0.0)
            tf.margin_bottom = Inches(0.0)
            tf.margin_left = Inches(0.0)
            tf.margin_right = Inches(0.0)

            for i, item in enumerate(step.items):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.space_before = Pt(1)
                p.space_after = Pt(1)
                p.alignment = PP_ALIGN.LEFT
                run = p.add_run()
                run.text = "\u2022 " + item
                run.font.name = brand.FONT_BODY
                run.font.size = item_size
                run.font.color.rgb = brand.MID_GRAY

    def _draw_decision_node(self, slide, x, y, w, h, step, color,
                             title_size, item_size):
        """Decision diamond with colored fill, centered text."""
        # Diamond
        diamond = slide.shapes.add_shape(
            MSO_SHAPE.DIAMOND,
            int(x), int(y), int(w), int(h),
        )
        diamond.fill.solid()
        diamond.fill.fore_color.rgb = color
        diamond.line.color.rgb = RGBColor(
            max(0, int(color[0]) - 30), max(0, int(color[1]) - 30),
            max(0, int(color[2]) - 30))
        diamond.line.width = Pt(1.5)

        # Title in center of diamond via separate textbox (more control)
        title_text = step.label
        if step.icon:
            # Try brand icon as small image above the label
            ic_size = Inches(0.32)
            ic_x = x + (w - ic_size) / 2
            ic_y = y + h * 0.22
            if self._add_brand_icon(slide, step.icon,
                                     ic_x, ic_y, ic_size,
                                     color=brand.WHITE):
                # Shift text down to make room for icon
                cx = x + w * 0.25
                cy = y + h * 0.45
                tw = w * 0.5
                th = h * 0.25
            else:
                # Fallback: prepend icon character to text
                title_text = step.icon + " " + step.label
                cx = x + w * 0.25
                cy = y + h * 0.35
                tw = w * 0.5
                th = h * 0.3
        else:
            cx = x + w * 0.25
            cy = y + h * 0.35
            tw = w * 0.5
            th = h * 0.3
        self._add_textbox(
            slide, cx, cy, tw, th,
            text=title_text,
            font_size=title_size,
            font_color=brand.WHITE,
            bold=True,
            alignment=PP_ALIGN.CENTER,
        )

    # --- Connection drawing ---

    def _resolve_step_label(self, name, step_rects):
        """Find a step rect by exact or substring match."""
        if name in step_rects:
            return step_rects[name]
        name_lower = name.lower()
        for label, rect in step_rects.items():
            if name_lower in label.lower():
                return rect
        return None

    def _draw_flow_connections(self, slide, flowchart, step_rects):
        """Draw all ==> connections with elbow routing and labels."""
        for conn in flowchart.connections:
            src = self._resolve_step_label(conn.from_label, step_rects)
            dst = self._resolve_step_label(conn.to_label, step_rects)
            if not src or not dst:
                continue

            sx, sy, sw, sh, s_dia = src
            dx, dy, dw, dh, d_dia = dst

            src_cx = sx + sw / 2
            src_cy = sy + sh / 2
            dst_cx = dx + dw / 2
            dst_cy = dy + dh / 2

            arrow_color = brand.DARK_TEAL if conn.text else brand.NEAR_BLACK

            # Classify the connection direction
            horiz = dst_cx - src_cx
            vert = dst_cy - src_cy

            same_row = abs(vert) < sh * 0.5
            adjacent_right = same_row and horiz > 0 and horiz < (sw + sw)
            far_right = same_row and horiz > sw * 1.5
            going_down = vert > sh * 0.5
            going_up = vert < -sh * 0.5

            if adjacent_right or (same_row and horiz > 0):
                # Straight horizontal arrow
                x1 = sx + sw
                x2 = dx
                y1 = src_cy
                y2 = dst_cy
                self._add_arrow(slide, x1, y1, x2, y2, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, (x1 + x2) / 2,
                                            min(y1, y2) - Inches(0.28),
                                            conn.text)

            elif going_down and abs(horiz) < sw * 0.5:
                # Straight vertical arrow (same column, next row)
                x1 = src_cx
                x2 = dst_cx
                y1 = sy + sh
                y2 = dy
                self._add_arrow(slide, x1, y1, x2, y2, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, x1 + Inches(0.12),
                                            (y1 + y2) / 2 - Inches(0.12),
                                            conn.text)

            elif going_down and horiz < -sw * 0.5:
                # Elbow: down from source, then left to dest
                # e.g. Label Found? (NO) -> AI Classification
                x1 = src_cx
                y1 = sy + sh
                mid_y = y1 + (dy - y1) / 2
                x2 = dx + dw / 2
                y2 = dy
                # Segment 1: straight down to mid_y
                self._add_line(slide, x1, y1, x1, mid_y, arrow_color)
                # Segment 2: horizontal to target column
                self._add_line(slide, x1, mid_y, x2, mid_y, arrow_color)
                # Segment 3: down to target with arrowhead
                self._add_arrow(slide, x2, mid_y, x2, y2, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, x1 + Inches(0.08),
                                            y1 + Inches(0.02), conn.text)

            elif going_down and horiz > sw * 0.5:
                # Elbow: down from source, then right to dest
                # e.g. Label Found? (YES) -> Output
                x1 = src_cx
                y1 = sy + sh
                mid_y = y1 + (dy - y1) / 2
                x2 = dx + dw / 2
                y2 = dy
                self._add_line(slide, x1, y1, x1, mid_y, arrow_color)
                self._add_line(slide, x1, mid_y, x2, mid_y, arrow_color)
                self._add_arrow(slide, x2, mid_y, x2, y2, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, x1 + Inches(0.08),
                                            y1 + Inches(0.02), conn.text)

            elif going_up:
                # Feedback loop: go down from source bottom, route left
                # around everything, then up to destination top
                x1 = sx + sw
                y1 = src_cy
                # Route to the far right, then up, then left to dest
                route_x = max(sx + sw, dx + dw) + Inches(0.3)
                y2 = dst_cy
                x2 = dx + dw
                self._add_line(slide, x1, y1, route_x, y1, arrow_color)
                self._add_line(slide, route_x, y1, route_x, y2, arrow_color)
                self._add_arrow(slide, route_x, y2, x2, y2, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, route_x - Inches(0.25),
                                            (y1 + y2) / 2 - Inches(0.12),
                                            conn.text)

            elif same_row and horiz < 0:
                # Same row, going left
                x1 = sx
                x2 = dx + dw
                self._add_arrow(slide, x1, src_cy, x2, dst_cy, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, (x1 + x2) / 2,
                                            src_cy - Inches(0.28),
                                            conn.text)
            else:
                # Fallback: straight line
                x1, y1 = src_cx, sy + sh
                x2, y2 = dst_cx, dy
                self._add_arrow(slide, x1, y1, x2, y2, arrow_color)
                if conn.text:
                    self._draw_arrow_label(slide, (x1 + x2) / 2,
                                            (y1 + y2) / 2 - Inches(0.28),
                                            conn.text)

    def _draw_arrow_label(self, slide, x, y, text):
        """Draw a small label pill on an arrow."""
        label_w = Inches(0.5)
        label_h = Inches(0.22)
        pill = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            int(x), int(y), int(label_w), int(label_h),
        )
        pill.fill.solid()
        pill.fill.fore_color.rgb = brand.NEAR_BLACK
        pill.line.fill.background()
        try:
            pill.adjustments[0] = 0.35
        except Exception:
            pass

        tf = pill.text_frame
        tf.word_wrap = False
        tf.margin_top = tf.margin_bottom = Inches(0.0)
        tf.margin_left = tf.margin_right = Inches(0.0)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = text
        run.font.name = brand.FONT_BODY
        run.font.size = Pt(8)
        run.font.color.rgb = brand.WHITE
        run.font.bold = True

    def _add_line(self, slide, x1, y1, x2, y2, color):
        """Add a plain line segment (no arrowhead)."""
        connector = slide.shapes.add_connector(
            1, int(x1), int(y1), int(x2), int(y2),
        )
        connector.line.color.rgb = color
        connector.line.width = Pt(2)
        return connector

    def _add_arrow(self, slide, x1, y1, x2, y2, color):
        """Add a connector with a solid arrowhead."""
        from pptx.oxml.ns import qn
        from lxml import etree

        connector = slide.shapes.add_connector(
            1, int(x1), int(y1), int(x2), int(y2),
        )
        connector.line.color.rgb = color
        connector.line.width = Pt(2)

        ln = connector.line._ln
        tail_end = ln.find(qn('a:tailEnd'))
        if tail_end is None:
            tail_end = etree.SubElement(ln, qn('a:tailEnd'))
        tail_end.set('type', 'triangle')
        tail_end.set('w', 'lg')
        tail_end.set('len', 'lg')

        return connector

    # --- Helper Methods ---

    def _get_layout(self, name: str):
        """Get a slide layout by name, with caching and fallback."""
        if name in self._layout_cache:
            return self._layout_cache[name]
        for layout in self.pptx.slide_layouts:
            if layout.name == name:
                self._layout_cache[name] = layout
                return layout
        # Fallback: try to find a blank layout
        for layout in self.pptx.slide_layouts:
            if "blank" in layout.name.lower():
                self._layout_cache[name] = layout
                return layout
        # Last resort: use last layout (typically blank)
        layout = self.pptx.slide_layouts[-1]
        self._layout_cache[name] = layout
        return layout

    def _add_blank_slide(self):
        """Add a truly blank slide with no template decorations."""
        layout = self._get_layout(brand.LAYOUT_BLANK)
        slide = self.pptx.slides.add_slide(layout)
        # Remove all placeholders to prevent ghost prompt text;
        # these slides draw everything from scratch via shapes/textboxes.
        for ph in list(slide.placeholders):
            sp = ph._element
            sp.getparent().remove(sp)
        return slide

    def _add_layout_slide(self, layout_name: str):
        """Add a slide using a specific template layout.

        Callers are responsible for filling or removing placeholders.
        """
        layout = self._get_layout(layout_name)
        slide = self.pptx.slides.add_slide(layout)
        return slide

    def _set_background(self, slide, color: RGBColor):
        """Set a solid background color on a slide."""
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = color

    def _add_rect(self, slide, left, top, width, height, color: RGBColor):
        """Add a colored rectangle shape."""
        shape = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            int(left), int(top), int(width), int(height),
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = color
        shape.line.fill.background()  # No outline
        return shape

    def _add_textbox(self, slide, left, top, width, height,
                     text="", font_size=Pt(11), font_color=None,
                     bold=False, italic=False,
                     alignment=PP_ALIGN.LEFT,
                     font_name=None):
        """Add a simple text box with uniform formatting."""
        txbox = slide.shapes.add_textbox(int(left), int(top), int(width), int(height))
        tf = txbox.text_frame
        tf.word_wrap = True

        p = tf.paragraphs[0]
        p.text = text
        p.font.name = font_name or brand.FONT_BODY
        p.font.size = font_size
        if font_color:
            p.font.color.rgb = font_color
        p.font.bold = bold
        p.font.italic = italic
        p.alignment = alignment

        return txbox

    def _add_rich_textbox(self, slide, left, top, width, height,
                          paragraphs, font_size=None,
                          font_color=None):
        """Add a text box with multiple paragraphs containing inline formatting."""
        font_size = font_size or brand.BODY_FONT_SIZE
        txbox = slide.shapes.add_textbox(int(left), int(top), int(width), int(height))
        tf = txbox.text_frame
        tf.word_wrap = True

        for i, segments in enumerate(paragraphs):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()

            p.space_after = Pt(6)
            p.space_before = Pt(2)
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = Pt(18)

            for seg in segments:
                run = p.add_run()
                run.text = seg.text
                run.font.name = brand.FONT_BODY
                run.font.size = font_size
                if font_color:
                    run.font.color.rgb = font_color
                run.font.bold = seg.bold
                run.font.italic = seg.italic

        return txbox

    def _add_bullets(self, slide, bullets, left, top, width, height,
                     accent_color: RGBColor):
        """Add bullet list as a text box with proper formatting.

        Uses colored bullet characters for level-0 and dash for nested items.
        """
        from pptx.oxml.ns import qn

        txbox = slide.shapes.add_textbox(int(left), int(top), int(width), int(height))
        tf = txbox.text_frame
        tf.word_wrap = True

        for i, bullet in enumerate(bullets):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()

            p.level = bullet.level
            p.space_after = Pt(5)
            p.space_before = Pt(2)

            if bullet.level == 0:
                bullet_run = p.add_run()
                bullet_run.text = "\u2022  "
                bullet_run.font.name = brand.FONT_BODY
                bullet_run.font.size = brand.BULLET_FONT_SIZE
                bullet_run.font.color.rgb = accent_color
                bullet_run.font.bold = True
            else:
                dash_run = p.add_run()
                dash_run.text = "\u2013  "
                dash_run.font.name = brand.FONT_BODY
                dash_run.font.size = brand.BULLET_NESTED_SIZE
                dash_run.font.color.rgb = brand.MID_GRAY

            for seg in bullet.segments:
                run = p.add_run()
                run.text = seg.text
                run.font.name = brand.FONT_BODY
                run.font.size = brand.BULLET_FONT_SIZE if bullet.level == 0 else brand.BULLET_NESTED_SIZE
                run.font.color.rgb = brand.NEAR_BLACK
                run.font.bold = seg.bold
                run.font.italic = seg.italic

            if bullet.level > 0:
                pPr = p._p.get_or_add_pPr()
                pPr.set(qn('a:lvl'), str(bullet.level))
                pPr.set(qn('a:marL'), str(Inches(0.5)))
                pPr.set(qn('a:indent'), str(Inches(-0.25)))

        return txbox

    def _add_notes(self, slide, notes_text: str):
        """Add speaker notes to a slide."""
        notes_slide = slide.notes_slide
        tf = notes_slide.notes_text_frame
        tf.text = notes_text
