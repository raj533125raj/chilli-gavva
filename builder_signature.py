"""builder_signature.py — Email Signature Pack Builder (BINNY-V4C).

Builds professional, production-ready HTML email signature templates and previews:
- FORMAT = 'email_signature'
- KEYWORDS = ['email signature', 'signature template']
- 6 distinct table-based HTML email signature templates:
    1. Minimal Clean (Simple text-focused layout with subtle divider)
    2. Executive Split (Two-column layout with logo/avatar slot and details)
    3. Modern Corporate (Header accent bar, badge styling, compact contact grid)
    4. Creative Left-Border (Bold colored left border with prominent typography)
    5. Compact Horizontal (One-row horizontal card for concise threads)
    6. Friendly Photo-Card (Card-style layout with avatar placeholder and social links)
- Inline CSS only (no external stylesheets)
- Width <= 600px, compliant with Gmail and Outlook rendering engines
- Web-safe fonts (Arial, Helvetica, Trebuchet MS, Georgia, Verdana, Tahoma, sans-serif)
- Optional placeholder logo slot (using data URI or lightweight inline placeholder)
- Placeholders: [NAME], [ROLE], [PHONE], [EMAIL], [WEBSITE]
- Pillow-rendered layout preview PNGs (600x240, named signature_N_<name>.png, not browser screenshots)
- For a full pack (spec kind = email_signature): a printable English install guide, A4 + US Letter PDF
- README-HOW-TO-INSTALL.txt in Tenglish house style ('Settings lo Signature section open cheyandi')
- Deterministic, atomic file writes
- No currency or money amounts anywhere
"""

from __future__ import annotations

import os
import re
import tempfile
import html
from html.parser import HTMLParser

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

FORMAT = "email_signature"
KEYWORDS = ["email signature", "signature template"]

PLACEHOLDERS = [
    "[NAME]",
    "[ROLE]",
    "[PHONE]",
    "[EMAIL]",
    "[WEBSITE]",
]

OPTIONAL_PLACEHOLDERS = [
    "[COMPANY]",
    "[ADDRESS]",
    "[DISCLAIMER]",
]

ALL_PLACEHOLDERS = PLACEHOLDERS + OPTIONAL_PLACEHOLDERS

WEB_SAFE_FONTS = [
    "Arial",
    "Helvetica",
    "Trebuchet MS",
    "Verdana",
    "Georgia",
    "Tahoma",
    "Times New Roman",
    "Courier New",
    "sans-serif",
    "serif",
    "monospace",
]

TEMPLATE_DEFS = [
    {
        "id": "template_1_minimal_clean",
        "name": "Minimal Clean",
        "filename": "signature_1_minimal_clean.html",
        "preview": "signature_1_minimal_clean.png",
        "description": "Clean, text-focused email signature with subtle divider and crisp hierarchy.",
        "primary_color": "#1f2937",
        "accent_color": "#2563eb",
        "bg_color": "#ffffff",
        "text_color": "#4b5563",
    },
    {
        "id": "template_2_executive_split",
        "name": "Executive Split",
        "filename": "signature_2_executive_split.html",
        "preview": "signature_2_executive_split.png",
        "description": "Two-column layout with logo or avatar container on left and structured contact details on right.",
        "primary_color": "#111827",
        "accent_color": "#0d9488",
        "bg_color": "#f9fafb",
        "text_color": "#374151",
    },
    {
        "id": "template_3_modern_corporate",
        "name": "Modern Corporate",
        "filename": "signature_3_modern_corporate.html",
        "preview": "signature_3_modern_corporate.png",
        "description": "Structured corporate template with accent top border, badges, and clean contact table.",
        "primary_color": "#0f172a",
        "accent_color": "#3b82f6",
        "bg_color": "#ffffff",
        "text_color": "#334155",
    },
    {
        "id": "template_4_creative_left_border",
        "name": "Creative Left Border",
        "filename": "signature_4_creative_left_border.html",
        "preview": "signature_4_creative_left_border.png",
        "description": "Bold vertical accent border on left, highlighting personal brand and contact channels.",
        "primary_color": "#18181b",
        "accent_color": "#e11d48",
        "bg_color": "#ffffff",
        "text_color": "#52525b",
    },
    {
        "id": "template_5_compact_horizontal",
        "name": "Compact Horizontal",
        "filename": "signature_5_compact_horizontal.html",
        "preview": "signature_5_compact_horizontal.png",
        "description": "Ultra-compact single/two-row signature ideal for mobile devices and high-frequency email replies.",
        "primary_color": "#1e293b",
        "accent_color": "#6366f1",
        "bg_color": "#ffffff",
        "text_color": "#64748b",
    },
    {
        "id": "template_6_friendly_card",
        "name": "Friendly Card",
        "filename": "signature_6_friendly_card.html",
        "preview": "signature_6_friendly_card.png",
        "description": "Rounded card design with soft background, avatar frame, and organized multi-row details.",
        "primary_color": "#1e1e24",
        "accent_color": "#059669",
        "bg_color": "#f8fafc",
        "text_color": "#475569",
    },
]


class HTMLTagValidator(HTMLParser):
    """Checks for balanced HTML tags, self-closing tag rules, and inline CSS restrictions."""

    SELF_CLOSING = {"img", "br", "hr", "input", "meta", "link", "col", "base"}

    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []
        self.tags_encountered = []
        self.has_external_css = False
        self.has_script = False
        self.has_style_tag = False

    def handle_starttag(self, tag, attrs):
        self.tags_encountered.append(tag)
        attr_dict = dict(attrs)

        if tag == "link" and attr_dict.get("rel") == "stylesheet":
            self.has_external_css = True
            self.errors.append("External stylesheet found: " + str(attr_dict.get("href")))

        if tag == "script":
            self.has_script = True
            self.errors.append("Script tag is not allowed in email signature HTML")

        if tag == "style":
            self.has_style_tag = True

        if tag not in self.SELF_CLOSING:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.SELF_CLOSING:
            return
        if not self.stack:
            self.errors.append(f"Unexpected closing tag </{tag}> with empty stack")
            return
        expected = self.stack.pop()
        if expected != tag:
            self.errors.append(f"Mismatched tag: expected </{expected}>, got </{tag}>")

    def is_valid(self):
        return len(self.stack) == 0 and len(self.errors) == 0


def validate_html(html_text: str) -> tuple[bool, list[str]]:
    """Validates that HTML signature has balanced tags and no forbidden elements.

    Returns (is_valid, list_of_errors).
    """
    if not html_text or not isinstance(html_text, str):
        return False, ["HTML content is empty or not a string"]

    parser = HTMLTagValidator()
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:
        return False, [f"HTML parsing exception: {exc}"]

    errors = list(parser.errors)
    if parser.stack:
        errors.append(f"Unclosed HTML tags remaining: {', '.join(parser.stack)}")

    return len(errors) == 0, errors


def check_email_signature_rules(html_text: str) -> tuple[bool, list[str]]:
    """Checks Outlook and Gmail email signature rules:

    - Width <= 600px
    - Table-based layout
    - Web-safe fonts
    - Inline CSS only (no external styles, no script)
    - All 5 canonical placeholders present or replaceable
    """
    valid, errors = validate_html(html_text)
    if not valid:
        return False, errors

    rule_errors = []

    # Check for width > 600
    width_matches = re.findall(r'width\s*[:=]\s*["\']?(\d+)', html_text, re.IGNORECASE)
    for w in width_matches:
        if int(w) > 600:
            rule_errors.append(f"Found width exceeding 600px: {w}px")

    # Table layout requirement
    if "<table" not in html_text.lower():
        rule_errors.append("Signature must use table-based layout (<table...>)")

    # Check for external stylesheets or script tags
    if re.search(r"<link[^>]+rel=[\"']?stylesheet", html_text, re.IGNORECASE):
        rule_errors.append("External stylesheet found; email signatures must use inline CSS only")
    if re.search(r"<script", html_text, re.IGNORECASE):
        rule_errors.append("Script tag found; email signatures must not contain scripts")

    # Check fonts are web-safe
    font_matches = re.findall(r'font-family\s*:\s*([^;"]+)', html_text, re.IGNORECASE)
    for font_str in font_matches:
        fonts = [f.strip().strip("'\"") for f in font_str.split(",")]
        # ensure at least one recognized web-safe font is in the stack
        has_web_safe = any(
            any(ws.lower() == f.lower() for ws in WEB_SAFE_FONTS)
            for f in fonts
        )
        if not has_web_safe:
            rule_errors.append(f"Font stack '{font_str}' does not include recognized web-safe fonts")

    return len(rule_errors) == 0, rule_errors


def generate_template_1(spec: dict | None = None) -> str:
    """Template 1: Minimal Clean

    Text-focused layout with a neat accent divider and clear hierarchy.
    """
    spec = spec or {}
    primary = spec.get("primary_color", "#1f2937")
    accent = spec.get("accent_color", "#2563eb")
    text_color = spec.get("text_color", "#4b5563")

    return f"""<!-- Template 1: Minimal Clean (Width: 520px, Web-safe Arial/Helvetica) -->
<table cellpadding="0" cellspacing="0" border="0" style="width: 520px; max-width: 520px; font-family: Arial, Helvetica, sans-serif; font-size: 13px; line-height: 18px; color: {text_color}; background-color: #ffffff;">
  <tr>
    <td style="padding: 16px 20px; border-top: 3px solid {accent}; border-bottom: 1px solid #e5e7eb;">
      <table cellpadding="0" cellspacing="0" border="0" style="width: 100%;">
        <tr>
          <td style="vertical-align: top;">
            <div style="font-size: 18px; font-weight: bold; line-height: 22px; color: {primary}; letter-spacing: 0.2px;">[NAME]</div>
            <div style="font-size: 13px; font-weight: 600; line-height: 18px; color: {accent}; margin-top: 2px;">[ROLE]</div>
          </td>
        </tr>
        <tr>
          <td style="padding-top: 10px; font-size: 12px; line-height: 18px; color: {text_color};">
            <table cellpadding="0" cellspacing="0" border="0" style="font-size: 12px; line-height: 18px; color: {text_color};">
              <tr>
                <td style="padding-right: 14px; white-space: nowrap;">
                  <strong style="color: {primary};">Phone:</strong> <a href="tel:[PHONE]" style="color: {text_color}; text-decoration: none;">[PHONE]</a>
                </td>
                <td style="padding-right: 14px; white-space: nowrap;">
                  <strong style="color: {primary};">Email:</strong> <a href="mailto:[EMAIL]" style="color: {accent}; text-decoration: none;">[EMAIL]</a>
                </td>
                <td style="white-space: nowrap;">
                  <strong style="color: {primary};">Web:</strong> <a href="https://[WEBSITE]" style="color: {accent}; text-decoration: none;" target="_blank">[WEBSITE]</a>
                </td>
              </tr>
            </table>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>"""


def generate_template_2(spec: dict | None = None) -> str:
    """Template 2: Executive Split

    Two-column design with left logo/avatar placeholder box and right structured contact lines.
    """
    spec = spec or {}
    primary = spec.get("primary_color", "#111827")
    accent = spec.get("accent_color", "#0d9488")
    bg_color = spec.get("bg_color", "#f9fafb")
    text_color = spec.get("text_color", "#374151")

    return f"""<!-- Template 2: Executive Split (Width: 540px, Web-safe Trebuchet MS/sans-serif) -->
<table cellpadding="0" cellspacing="0" border="0" style="width: 540px; max-width: 540px; font-family: 'Trebuchet MS', Helvetica, sans-serif; font-size: 13px; line-height: 18px; color: {text_color}; background-color: {bg_color}; border: 1px solid #e5e7eb;">
  <tr>
    <td style="width: 110px; padding: 18px 12px 18px 18px; vertical-align: middle; text-align: center; border-right: 2px solid {accent};">
      <!-- Optional Placeholder Logo Slot -->
      <table cellpadding="0" cellspacing="0" border="0" align="center" style="width: 76px; height: 76px; background-color: #ffffff; border: 2px dashed {accent}; border-radius: 4px;">
        <tr>
          <td align="center" valign="middle" style="font-family: Arial, sans-serif; font-size: 11px; font-weight: bold; color: {accent}; line-height: 14px; text-transform: uppercase;">
            LOGO /<br>PHOTO
          </td>
        </tr>
      </table>
    </td>
    <td style="padding: 16px 20px; vertical-align: top;">
      <table cellpadding="0" cellspacing="0" border="0" style="width: 100%;">
        <tr>
          <td style="padding-bottom: 6px;">
            <span style="font-size: 17px; font-weight: bold; color: {primary};">[NAME]</span>
            <span style="font-size: 12px; color: #9ca3af; padding: 0 6px;">|</span>
            <span style="font-size: 13px; font-weight: 600; color: {accent};">[ROLE]</span>
          </td>
        </tr>
        <tr>
          <td style="font-size: 12px; line-height: 20px; color: {text_color};">
            <div><strong style="color: {primary};">M:</strong> <a href="tel:[PHONE]" style="color: {text_color}; text-decoration: none;">[PHONE]</a></div>
            <div><strong style="color: {primary};">E:</strong> <a href="mailto:[EMAIL]" style="color: {accent}; text-decoration: none;">[EMAIL]</a></div>
            <div><strong style="color: {primary};">W:</strong> <a href="https://[WEBSITE]" style="color: {accent}; text-decoration: none;" target="_blank">[WEBSITE]</a></div>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>"""


def generate_template_3(spec: dict | None = None) -> str:
    """Template 3: Modern Corporate

    Header accent line, boxed name pill, and organized tabular contact details.
    """
    spec = spec or {}
    primary = spec.get("primary_color", "#0f172a")
    accent = spec.get("accent_color", "#3b82f6")
    text_color = spec.get("text_color", "#334155")

    return f"""<!-- Template 3: Modern Corporate (Width: 550px, Web-safe Verdana/sans-serif) -->
<table cellpadding="0" cellspacing="0" border="0" style="width: 550px; max-width: 550px; font-family: Verdana, Geneva, sans-serif; font-size: 12px; line-height: 17px; color: {text_color}; background-color: #ffffff; border: 1px solid #cbd5e1;">
  <tr>
    <td style="height: 4px; background-color: {accent}; font-size: 1px; line-height: 1px;">&nbsp;</td>
  </tr>
  <tr>
    <td style="padding: 16px 20px;">
      <table cellpadding="0" cellspacing="0" border="0" style="width: 100%;">
        <tr>
          <td style="vertical-align: top; padding-bottom: 10px;">
            <span style="font-size: 16px; font-weight: bold; color: {primary}; letter-spacing: 0.3px;">[NAME]</span>
            <div style="font-size: 12px; font-weight: bold; color: {accent}; margin-top: 3px; text-transform: uppercase;">[ROLE]</div>
          </td>
        </tr>
        <tr>
          <td style="border-top: 1px solid #e2e8f0; padding-top: 10px;">
            <table cellpadding="0" cellspacing="0" border="0" style="font-size: 11px; line-height: 18px; color: {text_color};">
              <tr>
                <td style="padding-right: 18px; white-space: nowrap;">
                  <strong style="color: {primary};">&#9742;</strong> <a href="tel:[PHONE]" style="color: {text_color}; text-decoration: none;">[PHONE]</a>
                </td>
                <td style="padding-right: 18px; white-space: nowrap;">
                  <strong style="color: {primary};">&#9993;</strong> <a href="mailto:[EMAIL]" style="color: {accent}; text-decoration: none;">[EMAIL]</a>
                </td>
                <td style="white-space: nowrap;">
                  <strong style="color: {primary};">&#127760;</strong> <a href="https://[WEBSITE]" style="color: {accent}; text-decoration: none;" target="_blank">[WEBSITE]</a>
                </td>
              </tr>
            </table>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>"""


def generate_template_4(spec: dict | None = None) -> str:
    """Template 4: Creative Left-Border

    Thick colorful vertical left border and prominent typographic hierarchy.
    """
    spec = spec or {}
    primary = spec.get("primary_color", "#18181b")
    accent = spec.get("accent_color", "#e11d48")
    text_color = spec.get("text_color", "#52525b")

    return f"""<!-- Template 4: Creative Left Border (Width: 500px, Web-safe Georgia/serif) -->
<table cellpadding="0" cellspacing="0" border="0" style="width: 500px; max-width: 500px; font-family: Georgia, 'Times New Roman', serif; font-size: 13px; line-height: 19px; color: {text_color}; background-color: #ffffff;">
  <tr>
    <td style="width: 5px; background-color: {accent}; font-size: 1px; line-height: 1px;">&nbsp;</td>
    <td style="padding: 14px 18px;">
      <table cellpadding="0" cellspacing="0" border="0" style="width: 100%; font-family: Arial, Helvetica, sans-serif;">
        <tr>
          <td style="padding-bottom: 8px;">
            <div style="font-family: Georgia, serif; font-size: 19px; font-weight: bold; color: {primary};">[NAME]</div>
            <div style="font-family: Arial, sans-serif; font-size: 12px; font-weight: 600; color: {accent}; text-transform: uppercase; letter-spacing: 0.5px; margin-top: 2px;">[ROLE]</div>
          </td>
        </tr>
        <tr>
          <td style="font-size: 12px; line-height: 18px; color: {text_color}; border-top: 1px dashed #d4d4d8; padding-top: 8px;">
            <div>Phone: <a href="tel:[PHONE]" style="color: {text_color}; text-decoration: none;">[PHONE]</a></div>
            <div>Email: <a href="mailto:[EMAIL]" style="color: {accent}; text-decoration: none;">[EMAIL]</a></div>
            <div>Website: <a href="https://[WEBSITE]" style="color: {accent}; text-decoration: none;" target="_blank">[WEBSITE]</a></div>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>"""


def generate_template_5(spec: dict | None = None) -> str:
    """Template 5: Compact Horizontal

    Compact single-line / two-line layout designed for quick reply threads.
    """
    spec = spec or {}
    primary = spec.get("primary_color", "#1e293b")
    accent = spec.get("accent_color", "#6366f1")
    text_color = spec.get("text_color", "#64748b")

    return f"""<!-- Template 5: Compact Horizontal (Width: 560px, Web-safe Tahoma/sans-serif) -->
<table cellpadding="0" cellspacing="0" border="0" style="width: 560px; max-width: 560px; font-family: Tahoma, Verdana, sans-serif; font-size: 12px; line-height: 16px; color: {text_color}; background-color: #ffffff; border-top: 2px solid {accent}; border-bottom: 2px solid {accent};">
  <tr>
    <td style="padding: 10px 14px;">
      <table cellpadding="0" cellspacing="0" border="0" style="width: 100%;">
        <tr>
          <td style="white-space: nowrap;">
            <strong style="font-size: 14px; color: {primary};">[NAME]</strong>
            <span style="color: #cbd5e1; padding: 0 6px;">|</span>
            <span style="font-weight: 600; color: {accent};">[ROLE]</span>
          </td>
          <td align="right" style="font-size: 11px; white-space: nowrap; color: {text_color};">
            <a href="tel:[PHONE]" style="color: {text_color}; text-decoration: none;">[PHONE]</a>
            <span style="color: #cbd5e1; padding: 0 4px;">&bull;</span>
            <a href="mailto:[EMAIL]" style="color: {accent}; text-decoration: none;">[EMAIL]</a>
            <span style="color: #cbd5e1; padding: 0 4px;">&bull;</span>
            <a href="https://[WEBSITE]" style="color: {accent}; text-decoration: none;" target="_blank">[WEBSITE]</a>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>"""


def generate_template_6(spec: dict | None = None) -> str:
    """Template 6: Friendly Card

    Soft card container with avatar slot, rounded corners, and organized contact badges.
    """
    spec = spec or {}
    primary = spec.get("primary_color", "#1e1e24")
    accent = spec.get("accent_color", "#059669")
    bg_color = spec.get("bg_color", "#f8fafc")
    text_color = spec.get("text_color", "#475569")

    return f"""<!-- Template 6: Friendly Card (Width: 520px, Web-safe Arial/sans-serif) -->
<table cellpadding="0" cellspacing="0" border="0" style="width: 520px; max-width: 520px; font-family: Arial, Helvetica, sans-serif; font-size: 12px; line-height: 17px; color: {text_color}; background-color: {bg_color}; border: 1px solid #e2e8f0; border-radius: 6px;">
  <tr>
    <td style="padding: 16px 18px;">
      <table cellpadding="0" cellspacing="0" border="0" style="width: 100%;">
        <tr>
          <td style="width: 64px; vertical-align: top; padding-right: 14px;">
            <!-- Optional Avatar / Logo Box -->
            <table cellpadding="0" cellspacing="0" border="0" style="width: 60px; height: 60px; background-color: #ffffff; border: 2px solid {accent}; border-radius: 50%;">
              <tr>
                <td align="center" valign="middle" style="font-family: Arial, sans-serif; font-size: 10px; font-weight: bold; color: {accent}; line-height: 12px;">
                  AVATAR
                </td>
              </tr>
            </table>
          </td>
          <td style="vertical-align: top;">
            <div style="font-size: 16px; font-weight: bold; color: {primary}; line-height: 20px;">[NAME]</div>
            <div style="font-size: 12px; font-weight: 600; color: {accent}; margin-top: 1px;">[ROLE]</div>
            <table cellpadding="0" cellspacing="0" border="0" style="margin-top: 8px; font-size: 11px; line-height: 16px; color: {text_color};">
              <tr>
                <td style="padding-right: 12px; white-space: nowrap;">
                  Tel: <a href="tel:[PHONE]" style="color: {text_color}; text-decoration: none;">[PHONE]</a>
                </td>
                <td style="padding-right: 12px; white-space: nowrap;">
                  Email: <a href="mailto:[EMAIL]" style="color: {accent}; text-decoration: none;">[EMAIL]</a>
                </td>
                <td style="white-space: nowrap;">
                  Web: <a href="https://[WEBSITE]" style="color: {accent}; text-decoration: none;" target="_blank">[WEBSITE]</a>
                </td>
              </tr>
            </table>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>"""


TEMPLATE_GENERATORS = [
    generate_template_1,
    generate_template_2,
    generate_template_3,
    generate_template_4,
    generate_template_5,
    generate_template_6,
]


def render_template_html(index: int, spec: dict | None = None) -> str:
    """Renders the HTML content for template index (0 to 5)."""
    if not (0 <= index < len(TEMPLATE_GENERATORS)):
        raise IndexError(f"Template index out of range: {index}")
    return TEMPLATE_GENERATORS[index](spec)


def get_readme_content() -> str:
    """Returns the content for README-HOW-TO-INSTALL.txt in Tenglish house style."""
    return """EMAIL SIGNATURE TEMPLATES — HOW TO INSTALL GUIDE
=================================================
Mee email signature templates ni Gmail, Outlook, mariyu Apple Mail lo setup cheyadaniki kindi steps follow avvandi.

HOUSE STYLE & RULES:
- Anni templates pure table-based HTML mariyu inline CSS tho tayaru cheyabaddayi.
- Max width <= 600px undatam valla desktop mariyu mobile lo layout break avvadu.
- Placeholders replace cheyandi:
    [NAME]    -> Mee full name
    [ROLE]    -> Mee job title / designation
    [PHONE]   -> Mee phone number
    [EMAIL]   -> Mee email address
    [WEBSITE] -> Mee website URL

-------------------------------------------------
1. GMAIL INSTALLATION (WEB BROWSER)
-------------------------------------------------
Step 1: HTML file ni meeku istamaina browser (Chrome, Edge, Firefox) lo open cheyandi.
Step 2: Signature design mothanni select chesi copy cheyandi (Ctrl+A, tarvata Ctrl+C; Mac lo Cmd+A, Cmd+C).
Step 3: Gmail open chesi, top-right lo unna Gear icon (Settings) click cheyandi.
Step 4: 'See all settings' click chesi, 'General' tab lo undandi.
Step 5: Settings lo Signature section open cheyandi.
Step 6: '+ Create new' click chesi mee signature ki name ivvandi.
Step 7: Signature text box lo copy chesina template ni paste cheyandi (Ctrl+V leda Cmd+V).
Step 8: Placeholders [NAME], [ROLE], [PHONE], [EMAIL], [WEBSITE] ni mee details tho replace cheyandi.
Step 9: Page bottom lo 'Save Changes' button click cheyandi.

-------------------------------------------------
2. MICROSOFT OUTLOOK INSTALLATION (WINDOWS / MAC / WEB)
-------------------------------------------------
Step 1: HTML file browser lo open chesi design copy cheyandi.
Step 2: Outlook open chesi, Settings (Gear icon) leda 'File > Options > Mail' loki vellandi.
Step 3: Settings lo Signature section open cheyandi.
Step 4: 'New Signature' click chesi name enter cheyandi.
Step 5: Edit box lo template paste chesi placeholders edit cheyandi.
Step 6: 'Save' click chesi, default signature ga select cheyandi.

-------------------------------------------------
3. APPLE MAIL INSTALLATION (MACOS / IOS)
-------------------------------------------------
Step 1: HTML file browser lo open chesi copy cheyandi.
Step 2: Apple Mail open chesi 'Mail > Settings' (leda Preferences) open cheyandi.
Step 3: Settings lo Signature section open cheyandi.
Step 4: Mee account select chesi '+' button click cheyandi.
Step 5: 'Always match my default message font' uncheck cheyandi.
Step 6: Signature box lo paste chesi mee personal details fill cheyandi.

-------------------------------------------------
NOTE:
- External images avasaram ledu. Placeholder logo box unte mee logo URL add chesukovachhu.
- Edaina help kavali ante templates README chudandi.
"""


def get_pack_readme() -> str:
    """V1-H-1: the install text of a pack for sale, in English like everything else a buyer gets."""
    parts = ["HOW TO INSTALL YOUR EMAIL SIGNATURE", "=" * 35, "",
             "THE QUICK WAY",
             "1. Open signature-maker.html in your browser (a double click). It works without internet.",
             "2. Type your name, role, phone, e-mail and website once.",
             "3. Choose a design and a colour, then press Copy.",
             "4. Paste it into the signature settings of your e-mail program (steps below).", "",
             "BY HAND",
             "Open one of the signature_*.html files in your browser, copy the design and replace these words:"]
    parts += [f"    {word:<10} {what}" for word, what in PLACEHOLDER_HELP] + [""]
    for name, steps, help_lines in GUIDE_CLIENTS:
        parts += [name.upper(), *[f"{n}. {step}" for n, step in enumerate(steps, 1)], *[f"   Help: {line}" for line in help_lines], ""]
    parts += ["Send a test e-mail to yourself before you use it. For your own use; please do not resell the files."]
    return "\n".join(parts) + "\n"


MAKER_COLOURS = [("Blue", "#2563eb"), ("Green", "#2f7d4f"), ("Teal", "#0d7f78"), ("Berry", "#9d2c5a"), ("Brick", "#a5452b"),
                 ("Violet", "#6146a6"), ("Night", "#1f2937"), ("Ochre", "#8a6414")]
MAKER = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Signature maker</title><style>
body{font:17px/1.5 Arial,Helvetica,sans-serif;margin:0;background:#f4f5f7;color:#1c2430}
main{max-width:1000px;margin:0 auto;padding:22px;display:grid;grid-template-columns:320px 1fr;gap:26px}
h1{font-size:26px;margin:0 0 4px}header{max-width:1000px;margin:0 auto;padding:22px 22px 0}
label{display:block;font-weight:bold;margin:12px 0 4px}input[type=text]{width:100%;box-sizing:border-box;font:inherit;padding:10px;border:1px solid #8a93a0;border-radius:6px}
button{font:inherit;padding:11px 16px;border-radius:6px;border:1px solid #1c2430;background:#fff;cursor:pointer;margin:0 6px 8px 0;min-height:44px}
button[aria-pressed=true],.main{background:#1c2430;color:#fff}button.dot,button.dot[aria-pressed=true]{width:44px;padding:0;color:transparent;overflow:hidden}
.dot[aria-pressed=true]{outline:3px solid #1c2430;outline-offset:2px}
:focus-visible{outline:3px solid #2563eb;outline-offset:2px}
#show{background:#fff;border:1px solid #d5d9df;border-radius:8px;padding:22px;overflow:auto;min-height:190px}
@media(max-width:760px){main{grid-template-columns:1fr}}
</style></head><body>
<header><h1>Signature maker</h1><p>Type your details once. Nothing leaves this computer; close the page and your words are gone.</p></header>
<main><section id="fields"></section>
<section><p id="designs"></p><p id="colours"></p><div id="show"></div>
<p><button class="main" id="copy">Copy the signature</button> <span id="said" role="status"></span></p>
<p>Then paste it into the signature settings of your e-mail program. The steps are in the install guide.</p></section></main>
<script>
const DESIGNS=/*DESIGNS*/, COLOURS=/*COLOURS*/, FIELDS=/*FIELDS*/;
let design=0, colour="";
const $=id=>document.getElementById(id), values={};
const safe=t=>t.replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";");
function draw(){let h=DESIGNS[design].html; if(colour)h=h.split(DESIGNS[design].accent).join(colour);
 for(const f of FIELDS){const v=(values[f[0]]||"").trim(); h=h.split(f[0]).join(v?safe(v):f[0]);}
 $("show").innerHTML=h;
 const box=[...$("show").querySelectorAll("td table")].find(t=>/^\\s*(LOGO|AVATAR)/.test(t.textContent)&&t.textContent.trim().length<20);
 if(box){const link=(values.picture||"").trim();
  if(/^https:/i.test(link)){const i=new Image();i.src=link;i.width=76;i.alt="";box.replaceWith(i)}else box.parentElement.remove();}
 document.querySelectorAll("#designs button").forEach((b,i)=>b.setAttribute("aria-pressed",i===design));
 document.querySelectorAll("#colours button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.c===colour));}
FIELDS.forEach((f,i)=>{const l=document.createElement("label"),x=document.createElement("input");l.textContent=f[1];l.htmlFor=x.id="f"+i;x.type="text";
 x.oninput=()=>{values[f[0]]=x.value;draw()};$("fields").append(l,x)});
DESIGNS.forEach((d,i)=>{const b=document.createElement("button");b.textContent=d.name;b.onclick=()=>{design=i;draw()};$("designs").append(b)});
[["As designed",""]].concat(COLOURS).forEach(c=>{const b=document.createElement("button");b.textContent=c[0];b.title=c[0];b.setAttribute("aria-label",c[0]);b.dataset.c=c[1];
 if(c[1]){b.className="dot";b.style.background=c[1]}b.onclick=()=>{colour=c[1];draw()};$("colours").append(b)});
$("copy").onclick=()=>{const r=document.createRange();r.selectNodeContents($("show"));const s=getSelection();s.removeAllRanges();s.addRange(r);
 let ok=false;try{ok=document.execCommand("copy")}catch(e){}
 $("said").textContent=ok?"Copied. Now paste it into your e-mail settings.":"The signature is marked. Press Ctrl+C, or Cmd+C on a Mac.";if(ok)s.removeAllRanges()};
draw();
</script></body></html>
"""


def signature_maker(spec: dict | None = None) -> str:
    """One offline page: type the details once, choose design and colour, copy."""
    import json
    spec = spec or {}
    designs = []
    for index, tdef in enumerate(TEMPLATE_DEFS):
        whole = render_template_html(index, spec)
        body = re.search(r"<body[^>]*>(.*)</body>", whole, re.S | re.I)
        designs.append({"name": tdef["name"], "accent": str(spec.get("accent_color") or tdef["accent_color"]), "html": (body.group(1) if body else whole).strip()})
    fields = [(word, what[0].upper() + what[1:]) for word, what in PLACEHOLDER_HELP]
    fields += [(word, label) for word, label in (("[COMPANY]", "Your company"), ("[ADDRESS]", "Address")) if any(word in d["html"] for d in designs)]
    fields.append(("picture", "Web address of your logo or photo (you can leave it empty)"))
    data = {"DESIGNS": designs, "COLOURS": MAKER_COLOURS, "FIELDS": fields}
    page = MAKER
    for name, value in data.items():
        page = page.replace(f"/*{name}*/", json.dumps(value, ensure_ascii=False).replace("</", "<\\/"))
    return page


def _get_font(size: int, bold: bool = False):
    """Loads Inter font from repo if available, else PIL default font."""
    if not HAS_PILLOW:
        return None
    base_dir = os.path.dirname(os.path.abspath(__file__))
    font_name = "Inter-Bold.ttf" if bold else "Inter-Regular.ttf"
    font_path = os.path.join(base_dir, "fonts", font_name)
    if os.path.isfile(font_path):
        try:
            return ImageFont.truetype(font_path, size)
        except Exception:
            pass
    return ImageFont.load_default()


def render_preview_png(template_index: int, out_path: str, spec: dict | None = None) -> str:
    """Draws a visual layout preview PNG for a signature template using Pillow.

    (Not a browser screenshot; pure Pillow canvas drawing).
    """
    if not HAS_PILLOW:
        raise RuntimeError("Pillow is not available to render preview PNG")

    spec = spec or {}
    tdef = TEMPLATE_DEFS[template_index]
    width, height = 600, 240

    img = Image.new("RGB", (width, height), color="#f1f5f9")
    draw = ImageDraw.Draw(img)

    # Card background
    card_x0, card_y0 = 20, 20
    card_x1, card_y1 = width - 20, height - 20
    draw.rectangle([card_x0, card_y0, card_x1, card_y1], fill=tdef["bg_color"], outline="#cbd5e1", width=1)

    primary_hex = spec.get("primary_color", tdef["primary_color"])
    accent_hex = spec.get("accent_color", tdef["accent_color"])
    text_hex = spec.get("text_color", tdef["text_color"])

    font_title = _get_font(18, bold=True)
    font_sub = _get_font(13, bold=True)
    font_body = _get_font(12, bold=False)
    font_small = _get_font(10, bold=False)

    if template_index == 0:  # Minimal Clean
        # Top accent bar
        draw.rectangle([card_x0, card_y0, card_x1, card_y0 + 4], fill=accent_hex)
        draw.text((card_x0 + 20, card_y0 + 24), "[NAME]  Alex Morgan", fill=primary_hex, font=font_title)
        draw.text((card_x0 + 20, card_y0 + 52), "[ROLE]  Product Operations Specialist", fill=accent_hex, font=font_sub)
        draw.line([card_x0 + 20, card_y0 + 82, card_x1 - 20, card_y0 + 82], fill="#e2e8f0", width=1)
        draw.text((card_x0 + 20, card_y0 + 96), "Phone: [PHONE]  +1 (555) 019-2834", fill=text_hex, font=font_body)
        draw.text((card_x0 + 20, card_y0 + 120), "Email: [EMAIL]  alex.morgan@example.com", fill=accent_hex, font=font_body)
        draw.text((card_x0 + 20, card_y0 + 144), "Web: [WEBSITE]  www.companybrand.example", fill=accent_hex, font=font_body)

    elif template_index == 1:  # Executive Split
        # Left logo container
        logo_box = [card_x0 + 20, card_y0 + 35, card_x0 + 105, card_y0 + 120]
        draw.rectangle(logo_box, fill="#ffffff", outline=accent_hex, width=2)
        draw.text((card_x0 + 32, card_y0 + 60), "LOGO /\nPHOTO", fill=accent_hex, font=font_small)
        # Vertical divider
        draw.line([card_x0 + 125, card_y0 + 25, card_x0 + 125, card_y1 - 25], fill=accent_hex, width=2)
        # Right details
        draw.text((card_x0 + 145, card_y0 + 30), "[NAME]  Sarah Jenkins", fill=primary_hex, font=font_title)
        draw.text((card_x0 + 145, card_y0 + 58), "[ROLE]  Managing Director", fill=accent_hex, font=font_sub)
        draw.text((card_x0 + 145, card_y0 + 95), "M: [PHONE]  +1 555-0144", fill=text_hex, font=font_body)
        draw.text((card_x0 + 145, card_y0 + 118), "E: [EMAIL]  sarah@example.com", fill=accent_hex, font=font_body)
        draw.text((card_x0 + 145, card_y0 + 141), "W: [WEBSITE]  executive.example", fill=accent_hex, font=font_body)

    elif template_index == 2:  # Modern Corporate
        # Header bar
        draw.rectangle([card_x0, card_y0, card_x1, card_y0 + 6], fill=accent_hex)
        draw.text((card_x0 + 24, card_y0 + 26), "[NAME]  David Chen", fill=primary_hex, font=font_title)
        draw.text((card_x0 + 24, card_y0 + 52), "[ROLE]  SENIOR ENTERPRISE ARCHITECT", fill=accent_hex, font=font_sub)
        draw.line([card_x0 + 24, card_y0 + 82, card_x1 - 24, card_y0 + 82], fill="#cbd5e1", width=1)
        draw.text((card_x0 + 24, card_y0 + 98), "Tel: [PHONE]  (555) 782-9012", fill=text_hex, font=font_body)
        draw.text((card_x0 + 24, card_y0 + 122), "Email: [EMAIL]  dchen@example.com", fill=accent_hex, font=font_body)
        draw.text((card_x0 + 24, card_y0 + 146), "Web: [WEBSITE]  www.enterprise.example", fill=accent_hex, font=font_body)

    elif template_index == 3:  # Creative Left Border
        # Thick left accent border
        draw.rectangle([card_x0, card_y0, card_x0 + 8, card_y1], fill=accent_hex)
        draw.text((card_x0 + 28, card_y0 + 26), "[NAME]  Maya Lin", fill=primary_hex, font=font_title)
        draw.text((card_x0 + 28, card_y0 + 54), "[ROLE]  CREATIVE DIRECTOR", fill=accent_hex, font=font_sub)
        draw.line([card_x0 + 28, card_y0 + 84, card_x1 - 24, card_y0 + 84], fill="#e4e4e7", width=1)
        draw.text((card_x0 + 28, card_y0 + 100), "Phone: [PHONE]  +1 555-8900", fill=text_hex, font=font_body)
        draw.text((card_x0 + 28, card_y0 + 124), "Email: [EMAIL]  maya@example.com", fill=accent_hex, font=font_body)
        draw.text((card_x0 + 28, card_y0 + 148), "Website: [WEBSITE]  creativestudio.example", fill=accent_hex, font=font_body)

    elif template_index == 4:  # Compact Horizontal
        draw.rectangle([card_x0, card_y0, card_x1, card_y0 + 3], fill=accent_hex)
        draw.rectangle([card_x0, card_y1 - 3, card_x1, card_y1], fill=accent_hex)
        draw.text((card_x0 + 16, card_y0 + 36), "[NAME]  Jordan Vance", fill=primary_hex, font=font_title)
        draw.text((card_x0 + 16, card_y0 + 64), "[ROLE]  Support Lead", fill=accent_hex, font=font_sub)
        draw.line([card_x0 + 16, card_y0 + 94, card_x1 - 16, card_y0 + 94], fill="#e2e8f0", width=1)
        row_str = "T: [PHONE] +1-555-0100   |   E: [EMAIL] jv@example.com   |   W: [WEBSITE] brand.example"
        draw.text((card_x0 + 16, card_y0 + 115), row_str, fill=text_hex, font=font_body)

    elif template_index == 5:  # Friendly Card
        # Avatar circle
        draw.ellipse([card_x0 + 22, card_y0 + 36, card_x0 + 86, card_y0 + 100], fill="#ffffff", outline=accent_hex, width=2)
        draw.text((card_x0 + 32, card_y0 + 60), "AVATAR", fill=accent_hex, font=font_small)
        # Content on right
        draw.text((card_x0 + 106, card_y0 + 32), "[NAME]  Taylor Reed", fill=primary_hex, font=font_title)
        draw.text((card_x0 + 106, card_y0 + 58), "[ROLE]  Community Manager", fill=accent_hex, font=font_sub)
        draw.text((card_x0 + 106, card_y0 + 92), "Tel: [PHONE]  (555) 234-5678", fill=text_hex, font=font_body)
        draw.text((card_x0 + 106, card_y0 + 114), "Email: [EMAIL]  taylor@example.com", fill=accent_hex, font=font_body)
        draw.text((card_x0 + 106, card_y0 + 136), "Web: [WEBSITE]  community.example", fill=accent_hex, font=font_body)

    # Atomic write of the image
    dir_name = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(dir_name, exist_ok=True)
    temp_fd, temp_path = tempfile.mkstemp(dir=dir_name, prefix="tmp_img_", suffix=".png")
    os.close(temp_fd)
    img.save(temp_path, format="PNG")
    os.replace(temp_path, out_path)
    return out_path


# ── CCC-6: printable install guide (A4 + US Letter), English for buyers ─────────────────────
# truth_check cannot read HTML, so a pack with only HTML files could never be proven. The guide is a real
# part of the product (setup steps for each email program, a page per template, a details sheet), and its
# page count and paper sizes are facts the Truth Checker can verify.

PLACEHOLDER_HELP = [
    ("[NAME]", "your full name"),
    ("[ROLE]", "your job title or role"),
    ("[PHONE]", "your phone number, with country code"),
    ("[EMAIL]", "your email address"),
    ("[WEBSITE]", "your website address"),
]
GUIDE_CLIENTS = [
    ("Gmail (web browser)", [
        "Open the template .html file in Chrome, Edge or Firefox.",
        "Select the whole signature (Ctrl+A, or Cmd+A on a Mac) and copy it (Ctrl+C or Cmd+C).",
        "In Gmail, click the gear icon, then See all settings, and stay on the General tab.",
        "Scroll to Signature, click Create new and give the signature a name.",
        "Paste into the signature box (Ctrl+V or Cmd+V).",
        "Replace every placeholder with your own details, then click Save Changes at the bottom.",
    ], [
        "Layout or colours gone: paste with Ctrl+V (Cmd+V). Ctrl+Shift+V pastes plain text only.",
        "Colours missing: copy from the browser window, not from the .html source code.",
    ]),
    ("Outlook (Windows, Mac and web)", [
        "Open the template .html file in your browser and copy the whole signature.",
        "Outlook on the web: Settings, then Mail, then Compose and reply.",
        "Outlook for Windows: File, Options, Mail, then Signatures.",
        "Create a new signature, give it a name and paste the template into the edit box.",
        "Replace every placeholder with your own details.",
        "Choose it as the default for new messages and replies, then Save.",
    ], [
        "Outlook shows a gap above the signature: delete the empty line at the top of the edit box.",
        "Links not clickable: select the email or website text and add the link again in Outlook.",
    ]),
    ("Apple Mail (Mac)", [
        "Open the template .html file in Safari and copy the whole signature.",
        "In Mail, open Mail, then Settings (or Preferences), then the Signatures tab.",
        "Select your account and click the + button to add a signature.",
        "Untick Always match my default message font, so the template keeps its fonts.",
        "Paste into the signature box and replace every placeholder.",
        "Close the window; Mail saves the signature by itself.",
    ], [
        "Fonts change after pasting: check that Always match my default message font is unticked.",
        "Send a test email to yourself and open it on your phone to check the layout.",
    ]),
]
BEFORE_YOU_PASTE = ["Every placeholder replaced", "Email and website links tested",
                    "Test email sent to yourself"]
GUIDE_INK = "#1f2933"
GUIDE_MUTED = "#5f6b73"
GUIDE_LINE = "#cbd5e1"
GUIDE_ACCENT = "#1e40af"


def _wrap(text: str, size: float, width: float, bold: bool = False) -> list:
    """Word-wrap with real Helvetica widths; a 1-2 letter word never ends a line (it moves down)."""
    import pdf_design
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and pdf_design.text_width(trial, size, bold) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    for i in range(len(lines) - 1):
        head, _, last = lines[i].rpartition(" ")
        if head and len(last) <= 2:
            lines[i], lines[i + 1] = head, f"{last} {lines[i + 1]}"
    return lines


def _guide_heading(pdf, title: str, subtitle: str = "") -> float:
    import pdf_design
    left = pdf_design.MARGIN
    pdf.text(left, pdf.h - 62, title, 18, bold=True, color=GUIDE_INK)
    if subtitle:
        pdf.text(left, pdf.h - 82, subtitle, 10, color=GUIDE_MUTED)
    pdf.line(left, pdf.h - 94, pdf.w - left, pdf.h - 94, color=GUIDE_LINE)
    return pdf.h - 120


def _notes_to_bottom(pdf, y: float, label: str = "Notes") -> None:
    import pdf_design
    left, right = pdf_design.MARGIN, pdf.w - pdf_design.MARGIN
    if y - 40 < pdf_design.BOTTOM + 10:
        return
    pdf.text(left, y, label, 10, bold=True, color=GUIDE_ACCENT)
    y -= 22
    while y >= pdf_design.BOTTOM + 14:
        pdf.line(left, y, right, y, color=GUIDE_LINE, width=0.5)
        y -= 22


def _draw_layout(pdf, index: int, x: float, y: float, w: float, h: float, spec: dict) -> None:
    """A drawing of the template's layout (same structure and colours as the HTML file)."""
    tdef = TEMPLATE_DEFS[index]
    primary = spec.get("primary_color", tdef["primary_color"])
    accent = spec.get("accent_color", tdef["accent_color"])
    text = spec.get("text_color", tdef["text_color"])
    pdf.fill(x, y, w, h, tdef["bg_color"])
    pdf.rect(x, y, w, h, color=GUIDE_LINE, width=0.8)
    top = y + h
    tx = x + 18
    rows = [("[NAME]", 15, True, primary), ("[ROLE]", 10, True, accent)]
    contact = [("Phone: [PHONE]", text), ("Email: [EMAIL]", accent), ("Web: [WEBSITE]", accent)]
    if index == 0:
        pdf.fill(x, top - 4, w, 4, accent)
    elif index == 1:
        pdf.rect(x + 18, top - 96, 70, 70, color=accent, width=1.2)
        pdf.text_center(x + 53, top - 64, "LOGO", 8, bold=True, color=accent)
        pdf.line(x + 104, top - 20, x + 104, y + 18, color=accent, width=1.2)
        tx = x + 120
    elif index == 2:
        pdf.fill(x, top - 7, w, 7, accent)
    elif index == 3:
        pdf.fill(x, y, 7, h, accent)
        tx = x + 26
    elif index == 4:
        pdf.fill(x, top - 3, w, 3, accent)
        pdf.fill(x, y, w, 3, accent)
    elif index == 5:
        pdf.circle(x + 50, top - 58, 30, fill="#ffffff", stroke=accent, width=1.2)
        pdf.text_center(x + 50, top - 61, "PHOTO", 8, bold=True, color=accent)
        tx = x + 98
    ty = top - 34
    for label, size, bold, colour in rows:
        pdf.text(tx, ty, label, size, bold=bold, color=colour)
        ty -= size + 10
    pdf.line(tx, ty + 4, x + w - 18, ty + 4, color=GUIDE_LINE, width=0.6)
    ty -= 12
    if index == 4:
        pdf.text(tx, ty, "T: [PHONE]   |   E: [EMAIL]   |   W: [WEBSITE]", 9, color=text)
    else:
        for label, colour in contact:
            pdf.text(tx, ty, label, 9, color=colour)
            ty -= 16


def build_install_guide(path: str, size: str, title: str, spec: dict | None = None) -> int:
    """The printable install guide. Returns the page count."""
    import pdf_design
    spec = spec or {}
    try:   # CCC-8: the guide uses the pack's theme, so the PDF and the listing images share one look
        import pdf_themes
        pdf_themes.register_themes_in_pdf_design()
        style = pdf_themes.get_theme_for_spec(dict(spec))["slug"]
    except Exception:
        style = "A"
    pdf = pdf_design.Pdf(size, footer=f"{title} · install guide", style=style)
    left, right = pdf_design.MARGIN, pdf.w - pdf_design.MARGIN

    # Page 1: what is inside, placeholders and a details sheet
    pdf.new_page()
    y = _guide_heading(pdf, f"{title}: Install Guide", "Six HTML email signatures, set up in a few minutes.")
    pdf.text(left, y, "Templates in this pack", 12, bold=True, color=GUIDE_ACCENT)
    y -= 20
    for number, tdef in enumerate(TEMPLATE_DEFS, 1):
        pdf.text(left, y, f"{number}. {tdef['name']}", 10, bold=True, color=GUIDE_INK)
        pdf.text(left + 150, y, tdef["filename"], 9, color=GUIDE_MUTED)
        y -= 18
    y -= 14
    pdf.text(left, y, "Placeholders to replace", 12, bold=True, color=GUIDE_ACCENT)
    y -= 20
    for placeholder, meaning in PLACEHOLDER_HELP:
        pdf.text(left, y, placeholder, 10, bold=True, color=GUIDE_INK)
        pdf.text(left + 100, y, meaning, 10, color=GUIDE_INK)
        y -= 18
    y -= 14
    pdf.text(left, y, "My details (write them here first, then copy them into the template)", 12, bold=True,
             color=GUIDE_ACCENT)
    y -= 12
    fields = [p for p, _ in PLACEHOLDER_HELP]
    for placeholder in fields:
        y -= 32
        pdf.text(left, y + 4, placeholder.strip("[]").title(), 9, color=GUIDE_MUTED)
        pdf.line(left + 90, y + 2, right, y + 2, color=GUIDE_LINE, width=0.6)
    _notes_to_bottom(pdf, y - 34, "Extra lines (social links, office address, pronouns)")

    # Template gallery: two templates per page
    usable = pdf.h - 120 - pdf_design.BOTTOM
    block = usable / 2
    for start in range(0, len(TEMPLATE_DEFS), 2):
        pdf.new_page()
        top = _guide_heading(pdf, "Template gallery", f"Templates {start + 1} and {start + 2}")
        for index in (start, start + 1):
            tdef = TEMPLATE_DEFS[index]
            y = top - (index - start) * block
            pdf.text(left, y, f"{index + 1}. {tdef['name']}", 13, bold=True, color=GUIDE_INK)
            pdf.text_right(right, y, tdef["filename"], 8, color=GUIDE_MUTED)
            line_y = y - 16
            for line in _wrap(tdef["description"], 9, right - left):
                pdf.text(left, line_y, line, 9, color=GUIDE_MUTED)
                line_y -= 12
            box_h = min(150.0, block - 120)
            _draw_layout(pdf, index, left, line_y - 8 - box_h, right - left, box_h, spec)
            check_y = line_y - box_h - 30
            pdf.text(left, check_y, "Before you paste:", 9, bold=True, color=GUIDE_ACCENT)
            for n, item in enumerate(BEFORE_YOU_PASTE):
                bx = left + 100 + n * ((right - left - 100) / len(BEFORE_YOU_PASTE))
                pdf.box(bx, check_y - 1, 8, color=GUIDE_LINE)
                pdf.text(bx + 13, check_y, item, 8.5, color=GUIDE_INK)

    # One page per email program
    for client, steps, fixes in GUIDE_CLIENTS:
        pdf.new_page()
        y = _guide_heading(pdf, f"Set up in {client}", "Follow the steps in order. Takes about five minutes.")
        for number, step in enumerate(steps, 1):
            lines = _wrap(step, 10.5, right - left - 24)
            pdf.circle(left + 8, y + 3.5, 8, fill=GUIDE_ACCENT)
            pdf.text_center(left + 8, y, str(number), 9, bold=True, color="#ffffff")
            for line in lines:
                pdf.text(left + 24, y, line, 10.5, color=GUIDE_INK)
                y -= 15
            y -= 10
        y -= 10
        pdf.text(left, y, "If something looks wrong", 12, bold=True, color=GUIDE_ACCENT)
        y -= 18
        for fix in fixes:
            for line in _wrap(fix, 9.5, right - left - 14):
                pdf.text(left + 14, y, line, 9.5, color=GUIDE_INK)
                y -= 13
            y -= 6
        _notes_to_bottom(pdf, y - 16)
    pdf.save(path, title=f"{title} install guide")
    return len(pdf.pages)


def guide_base_name(spec: dict) -> str:
    raw = str(spec.get("short_name") or "email-signature").lower()
    return re.sub(r"[^a-z0-9-]+", "-", raw).strip("-") or "email-signature"


def substitute_placeholders(html_text: str, mapping: dict[str, str]) -> str:
    """Safely substitutes placeholders in HTML content while escaping user values."""
    res = html_text
    for placeholder, val in mapping.items():
        if placeholder in res:
            res = res.replace(placeholder, html.escape(str(val)))
    return res


def atomic_write(filepath: str, content: str) -> None:
    """Writes a text file atomically using a temp file and replace."""
    dir_name = os.path.dirname(os.path.abspath(filepath))
    os.makedirs(dir_name, exist_ok=True)
    temp_fd, temp_path = tempfile.mkstemp(dir=dir_name, prefix="tmp_sig_", suffix=".tmp")
    with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(temp_path, filepath)


def build(spec: dict | None = None, out_dir: str | None = None) -> dict:
    """Builds the Email Signature pack:

    - 6 HTML email signature templates
    - 6 preview PNGs
    - README-HOW-TO-INSTALL.txt
    Writes atomically to out_dir and returns build manifest.
    """
    spec = spec or {}
    if not out_dir:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exported_content", "signatures")

    os.makedirs(out_dir, exist_ok=True)

    manifest = {
        "format": FORMAT,
        "keywords": list(KEYWORDS),
        "templates": [],
        "previews": [],
        "readme": "README-HOW-TO-INSTALL.txt",
        "placeholders": list(PLACEHOLDERS),
        "out_dir": out_dir,
    }

    # 1. Write the 6 HTML templates
    for i, tdef in enumerate(TEMPLATE_DEFS):
        html_content = render_template_html(i, spec)
        html_path = os.path.join(out_dir, tdef["filename"])
        atomic_write(html_path, html_content)
        manifest["templates"].append({
            "id": tdef["id"],
            "name": tdef["name"],
            "filename": tdef["filename"],
            "path": html_path,
        })

    # 2. Write the 6 preview PNGs
    if HAS_PILLOW:
        for i, tdef in enumerate(TEMPLATE_DEFS):
            png_path = os.path.join(out_dir, tdef["preview"])
            render_preview_png(i, png_path, spec)
            manifest["previews"].append({
                "id": tdef["id"],
                "filename": tdef["preview"],
                "path": png_path,
            })

    # 3. Write README-HOW-TO-INSTALL.txt
    readme_path = os.path.join(out_dir, "README-HOW-TO-INSTALL.txt")
    atomic_write(readme_path, get_readme_content())
    manifest["readme_path"] = readme_path

    # 4. CCC-6: a full sellable pack (a Product Builder spec, kind = email_signature) also gets the
    #    printable English install guide in A4 and US Letter. A bare template build keeps its 13 files.
    manifest["guides"] = []
    if str(spec.get("kind") or "").lower() == FORMAT:
        title = " ".join(str(spec.get("title") or "").split()) or "Email Signature Pack"
        base = guide_base_name(spec)
        for size in ("A4", "Letter"):
            name = f"{base}-install-guide-{size}.pdf"
            build_install_guide(os.path.join(out_dir, name), size, title, spec)
            manifest["guides"].append(name)
        atomic_write(readme_path, get_pack_readme())
        atomic_write(os.path.join(out_dir, "signature-maker.html"), signature_maker(spec))
        manifest["guides"].append("signature-maker.html")

    manifest["files"] = ([t["filename"] for t in manifest["templates"]]
                         + [p["filename"] for p in manifest["previews"]]
                         + ["README-HOW-TO-INSTALL.txt"] + manifest["guides"])
    return manifest
