"""Design tokens — every colour and type decision in the app lives here.

Concept: a film-lab editing suite. Charcoal like a dark edit bay, warm paper
for text (not stark white), and a safelight-orange accent — the colour of
darkroom lamps — so the accent never reads as a generic brand purple.
Production-type colours are reserved for meaning (filmed / AI / coded /
uncertain) and never used as decoration.
"""

DARK = {
    "bg": "#101114",          # edit-bay charcoal
    "surface": "#17181e",     # cards
    "surface2": "#20222a",    # raised controls, hover
    "border": "#2a2d37",
    "text": "#ece7dc",        # warm paper, not pure white
    "muted": "#8e8a82",
    "accent": "#ff6b3d",      # safelight orange
    "accent_hover": "#ff8358",
    "accent_text": "#16120e",  # dark text on the bright accent (contrast)
    "filmed": "#5fbf7a",
    "ai": "#a98bff",
    "coded": "#5ab4e6",
    "uncertain": "#e3a33b",
    "danger": "#ef5a4f",
    "log_bg": "#0b0c0f",
    "log_text": "#c9c4b8",
}

LIGHT = {
    "bg": "#f5f2ec",          # warm paper
    "surface": "#fffdf9",
    "surface2": "#ebe6dc",
    "border": "#dcd6ca",
    "text": "#1d1a16",
    "muted": "#6b655b",
    "accent": "#d9431f",      # darker safelight for contrast on paper
    "accent_hover": "#c23a18",
    "accent_text": "#ffffff",
    "filmed": "#2f8f4e",
    "ai": "#6a4fd0",
    "coded": "#1b72ad",
    "uncertain": "#a8650a",
    "danger": "#c53a30",
    "log_bg": "#ffffff",
    "log_text": "#2b2820",
}

BUCKET_LABELS = {"filmed": "Filmed", "ai": "AI-generated",
                 "coded": "Coded", "uncertain": "Uncertain"}

# Type scale (px). One family: Segoe UI Variable on Windows 11, Segoe UI on 10.
TYPE = {"body": 14, "small": 12, "h2": 18, "h1": 28}
RADIUS = {"control": 8, "card": 14}
SPACE = 8  # base unit of the 8 px grid


def tokens(theme: str) -> dict:
    return LIGHT if theme == "light" else DARK


def stylesheet(theme: str) -> str:
    t = tokens(theme)
    return f"""
    QWidget {{ background: {t['bg']}; color: {t['text']};
        font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
        font-size: {TYPE['body']}px; }}
    QLabel, QCheckBox, QRadioButton {{ background: transparent; }}
    QFrame#card {{ background: {t['surface']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['card']}px; }}
    QLabel#muted {{ color: {t['muted']}; font-size: {TYPE['small']}px; }}
    QLabel#h1 {{ font-size: {TYPE['h1']}px; font-weight: 650; }}
    QLabel#h2 {{ font-size: {TYPE['h2']}px; font-weight: 600; }}
    QPushButton {{ background: {t['surface2']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['control']}px; padding: 8px 16px; }}
    QPushButton:hover {{ border-color: {t['accent']}; }}
    QPushButton:pressed {{ background: {t['border']}; }}
    QPushButton:disabled {{ color: {t['muted']}; border-color: {t['border']}; }}
    QPushButton#primary {{ background: {t['accent']}; color: {t['accent_text']};
        border: none; font-weight: 600; }}
    QPushButton#primary:hover {{ background: {t['accent_hover']}; }}
    QPushButton#primary:disabled {{ background: {t['surface2']}; color: {t['muted']}; }}
    QPushButton#danger {{ background: {t['danger']}; color: white; border: none; }}
    QLineEdit, QComboBox, QSpinBox {{ background: {t['surface']};
        border: 1px solid {t['border']}; border-radius: {RADIUS['control']}px;
        padding: 7px 10px; }}
    QLineEdit:focus, QComboBox:focus {{ border-color: {t['accent']}; }}
    QLineEdit:disabled, QComboBox:disabled {{ color: {t['muted']};
        background: {t['surface2']}; }}
    QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {t['muted']};
        border-radius: 4px; background: {t['surface']}; }}
    QCheckBox::indicator:checked {{ background: {t['accent']}; border-color: {t['accent']}; }}
    QCheckBox::indicator:disabled {{ border-color: {t['border']}; background: {t['surface2']}; }}
    QCheckBox:disabled {{ color: {t['muted']}; }}
    QListWidget {{ background: {t['surface']}; border: 1px solid {t['border']};
        border-radius: {RADIUS['card']}px; padding: 6px; }}
    QListWidget::item {{ padding: 8px; border-radius: {RADIUS['control']}px; }}
    QListWidget::item:selected {{ background: {t['surface2']}; color: {t['text']}; }}
    QPlainTextEdit {{ background: {t['log_bg']}; color: {t['log_text']};
        border: 1px solid {t['border']}; border-radius: {RADIUS['control']}px;
        font-family: Consolas, monospace; font-size: {TYPE['small']}px; }}
    QProgressBar {{ background: {t['surface2']}; border: none; border-radius: 4px;
        min-height: 8px; max-height: 8px; text-align: center; color: transparent; }}
    QProgressBar::chunk {{ background: {t['accent']}; border-radius: 4px; }}
    QToolButton#nav {{ padding: 12px 8px; border-radius: {RADIUS['control']}px;
        color: {t['muted']}; }}
    QToolButton#nav:hover {{ color: {t['text']}; }}
    QToolButton#nav:checked {{ background: {t['surface2']}; color: {t['text']};
        border-left: 3px solid {t['accent']}; }}
    QScrollArea {{ border: none; }}
    """
