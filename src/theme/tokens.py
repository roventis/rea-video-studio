"""Design tokens — every colour and type decision in the app lives here.

Concept v2 (0.4.0): a million-dollar film-lab suite. Deep ink-navy edit
bay, layered glass surfaces, safelight-orange to amber gradient accent,
violet reserved for AI meaning. Built from the design skills installed
in the workspace: ui-design-system (8pt grid, token scales),
premium-frontend-ui (strong identity, cinematic depth), better-ui
(concentric radius, shadows for elevation / borders for structure,
optical alignment), ui-final-polish (hierarchy first), typography-first
(one family, clear scale), color-accessibility-guide (WCAG-checked
pairs: body text > 12:1 on bg, muted > 4.5:1, accent text dark on
bright gradient). Production-type colours stay semantic, never decor.
"""

DARK = {
    "bg": "#0a0d17",           # deep ink navy
    "bg2": "#0e1220",          # gradient floor
    "surface": "#141927",      # cards
    "surface2": "#1c2236",     # raised controls, hover
    "surface3": "#252c44",     # pressed / selected
    "border": "#262e47",
    "border_strong": "#39436a",
    "text": "#f2efe6",         # warm paper white
    "muted": "#a3a8bd",        # >4.5:1 on bg
    "accent": "#ff6b3d",       # safelight orange
    "accent2": "#ffb03a",      # amber gradient end
    "accent_hover": "#ff8358",
    "accent_text": "#1a1005",  # dark on bright gradient
    "accent_tint": "#2a1c22",  # nav checked wash
    "filmed": "#5fbf7a",
    "ai": "#a98bff",
    "coded": "#5ab4e6",
    "uncertain": "#a87408",  # = logo uncertain (brand.md)
    "danger": "#ef5a4f",
    "pass": "#5fbf7a", "warn": "#e3a33b", "fail": "#ef5a4f",
    "log_bg": "#070a12",
    "log_text": "#cfc9ba",
}

LIGHT = {
    "bg": "#f4f1ea",
    "bg2": "#ece7db",
    "surface": "#fffdf8",
    "surface2": "#f0ebdf",
    "surface3": "#e4ddcd",
    "border": "#ddd5c4",
    "border_strong": "#c4b998",
    "text": "#1c1913",
    "muted": "#5f594c",
    "accent": "#c23a18",
    "accent2": "#d96a12",
    "accent_hover": "#a82e0e",
    "accent_text": "#ffffff",
    "accent_tint": "#fbe9df",
    "filmed": "#25703c",
    "ai": "#6a4fd0",
    "coded": "#1b72ad",
    "uncertain": "#a87408",  # = logo uncertain (brand.md)
    "danger": "#c53a30",
    "pass": "#25703c", "warn": "#8a5408", "fail": "#c53a30",
    "log_bg": "#ffffff",
    "log_text": "#2b2820",
}

BUCKET_LABELS = {"filmed": "Filmed", "ai": "AI-generated",
                 "coded": "Coded", "uncertain": "Uncertain"}

# Type scale (px), 8pt spacing grid, concentric radius scale
# (outer = inner + padding, per better-ui).
TYPE = {"body": 14, "small": 12, "caption": 11, "h3": 15, "h2": 19, "h1": 30}
RADIUS = {"control": 10, "card": 16, "pill": 999}
SPACE = 8


def tokens(theme: str) -> dict:
    return LIGHT if theme == "light" else DARK


def stylesheet(theme: str) -> str:
    t = tokens(theme)
    grad = (f"qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {t['accent']}, stop:1 {t['accent2']})")
    bg_grad = (f"qlineargradient(x1:0, y1:0, x2:0, y2:1, "
               f"stop:0 {t['bg2']}, stop:1 {t['bg']})")
    return f"""
    QWidget {{ background: {t['bg']}; color: {t['text']};
        font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
        font-size: {TYPE['body']}px; }}
    QMainWindow, QStackedWidget {{ background: {bg_grad}; }}
    QLabel, QCheckBox, QRadioButton {{ background: transparent; }}
    QLabel#muted {{ color: {t['muted']}; font-size: {TYPE['small']}px; }}
    QLabel#caption {{ color: {t['muted']}; font-size: {TYPE['caption']}px;
        letter-spacing: 1px; }}
    QLabel#h1 {{ font-size: {TYPE['h1']}px; font-weight: 700; }}
    QLabel#h2 {{ font-size: {TYPE['h2']}px; font-weight: 650; }}
    QLabel#h3 {{ font-size: {TYPE['h3']}px; font-weight: 600; }}
    QLabel#hero {{ font-size: 34px; font-weight: 750; }}
    QFrame#card {{ background: {t['surface']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['card']}px; }}
    QFrame#card:hover {{ border-color: {t['border_strong']}; }}
    QFrame#heroCard {{ background: {grad}; border: none;
        border-radius: {RADIUS['card']}px; }}
    QPushButton {{ background: {t['surface2']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['control']}px; padding: 9px 18px;
        font-weight: 550; }}
    QPushButton:hover {{ background: {t['surface3']};
        border-color: {t['border_strong']}; }}
    QPushButton:pressed {{ background: {t['surface']}; }}
    QPushButton:focus {{ border-color: {t['accent']}; outline: none; }}
    QPushButton:disabled {{ color: {t['muted']}; background: {t['surface']};
        border-color: {t['border']}; }}
    QPushButton#primary {{ background: {grad}; color: {t['accent_text']};
        border: none; font-weight: 700; padding: 11px 22px; }}
    QPushButton#primary:hover {{ background: {t['accent_hover']}; }}
    QPushButton#primary:pressed {{ background: {t['accent']}; }}
    QPushButton#primary:disabled {{ background: {t['surface2']};
        color: {t['muted']}; }}
    QPushButton#danger {{ background: {t['danger']}; color: white;
        border: none; font-weight: 650; }}
    QPushButton#ghost {{ background: transparent; border: none;
        color: {t['muted']}; }}
    QPushButton#ghost:hover {{ color: {t['text']}; background: {t['surface2']}; }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background: {t['surface']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['control']}px; padding: 8px 12px;
        selection-background-color: {t['accent']};
        selection-color: {t['accent_text']}; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 2px solid {t['accent']}; padding: 7px 11px; }}
    QLineEdit:disabled, QComboBox:disabled {{ color: {t['muted']};
        background: {t['surface2']}; }}
    QComboBox::drop-down {{ border: none; width: 24px; }}
    QComboBox QAbstractItemView {{ background: {t['surface2']};
        border: 1px solid {t['border']}; border-radius: {RADIUS['control']}px;
        selection-background-color: {t['surface3']};
        selection-color: {t['text']}; padding: 4px; }}
    QCheckBox, QRadioButton {{ spacing: 8px; }}
    QCheckBox::indicator, QRadioButton::indicator {{ width: 18px; height: 18px;
        border: 1px solid {t['border_strong']}; border-radius: 5px;
        background: {t['surface']}; }}
    QRadioButton::indicator {{ border-radius: 9px; }}
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
        background: {grad}; border-color: {t['accent']}; }}
    QCheckBox::indicator:disabled {{ border-color: {t['border']};
        background: {t['surface2']}; }}
    QCheckBox:disabled {{ color: {t['muted']}; }}
    QListWidget, QTableWidget {{ background: {t['surface']};
        border: 1px solid {t['border']}; border-radius: {RADIUS['card']}px;
        padding: 6px; gridline-color: {t['border']}; }}
    QListWidget::item {{ padding: 9px 10px;
        border-radius: {RADIUS['control']}px; }}
    QListWidget::item:hover {{ background: {t['surface2']}; }}
    QListWidget::item:selected {{ background: {t['surface3']};
        color: {t['text']}; }}
    QHeaderView::section {{ background: {t['surface2']}; color: {t['muted']};
        border: none; padding: 8px; font-size: {TYPE['small']}px;
        font-weight: 650; }}
    QPlainTextEdit, QTextEdit {{ background: {t['log_bg']};
        color: {t['log_text']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['control']}px;
        font-family: Consolas, "Cascadia Mono", monospace;
        font-size: {TYPE['small']}px; padding: 6px; }}
    QProgressBar {{ background: {t['surface2']}; border: none;
        border-radius: 5px; min-height: 10px; max-height: 10px;
        text-align: center; color: transparent; }}
    QProgressBar::chunk {{ background: {grad}; border-radius: 5px; }}
    QSlider::groove:horizontal {{ height: 6px; border-radius: 3px;
        background: {t['surface3']}; }}
    QSlider::sub-page:horizontal {{ background: {grad}; border-radius: 3px; }}
    QSlider::handle:horizontal {{ width: 18px; height: 18px; margin: -6px 0;
        border-radius: 9px; background: {t['text']};
        border: 2px solid {t['accent']}; }}
    QToolButton#nav {{ padding: 13px 8px; border-radius: 12px;
        color: {t['muted']}; font-weight: 600; border: 1px solid transparent; }}
    QToolButton#nav:hover {{ color: {t['text']}; background: {t['surface2']}; }}
    QToolButton#nav:checked {{ background: {t['accent_tint']};
        color: {t['text']}; border: 1px solid {t['accent']}; }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 10px;
        margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {t['surface3']};
        border-radius: 5px; min-height: 36px; }}
    QScrollBar::handle:vertical:hover {{ background: {t['border_strong']}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px;
        margin: 2px; }}
    QScrollBar::handle:horizontal {{ background: {t['surface3']};
        border-radius: 5px; min-width: 36px; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0; }}
    QMenuBar {{ background: {t['bg']}; color: {t['muted']}; }}
    QMenuBar::item:selected {{ background: {t['surface2']};
        color: {t['text']}; border-radius: 6px; }}
    QMenu {{ background: {t['surface2']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['control']}px; padding: 6px; }}
    QMenu::item {{ padding: 7px 24px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {t['surface3']}; }}
    QToolTip {{ background: {t['surface3']}; color: {t['text']};
        border: 1px solid {t['border_strong']}; border-radius: 8px;
        padding: 6px 10px; font-size: {TYPE['small']}px; }}
    QGroupBox {{ border: 1px solid {t['border']};
        border-radius: {RADIUS['card']}px; margin-top: 14px;
        padding: 14px 12px 12px 12px; font-weight: 650; }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 14px;
        padding: 0 6px; color: {t['muted']}; }}
    QDialog {{ background: {t['bg2']}; }}
    QMessageBox {{ background: {t['bg2']}; }}
    """
