"""Light and dark colours. `colour("teal")` always gives the one in use."""

LIGHT = {
    "bg": "#ffffff", "ink": "#12282c", "soft": "#55696d", "line": "#d9e4e3", "panel": "#eef5f4",
    "field": "#ffffff", "edge": "#a9c4c3", "teal": "#0f7c86", "strong": "#0b4f59", "press": "#d8e9e7",
    "on_teal": "#ffffff", "coral": "#c9402d", "off": "#8fa3a4", "empty": "#dbe6e5",
    "dis_bg": "#e3eae9", "dis_ink": "#7b8c8e", "warn_bg": "#fbe9e5", "warn_ink": "#6d2015",
    "side_top": "#0f5e69", "side_low": "#0a424b", "pill": "#ffffff", "pill_ink": "#0b4f59", "scroll": "#b9cfce",
}
DARK = {
    "bg": "#0c191c", "ink": "#e4f0ef", "soft": "#9ab2b3", "line": "#20353a", "panel": "#13262a",
    "field": "#101f23", "edge": "#355158", "teal": "#2fb0b4", "strong": "#8fdcd9", "press": "#1d3a3f",
    "on_teal": "#04191b", "coral": "#e8684f", "off": "#4b6468", "empty": "#1c3035",
    "dis_bg": "#1a2c30", "dis_ink": "#6d8587", "warn_bg": "#3a1d18", "warn_ink": "#ffcabe",
    "side_top": "#0b3138", "side_low": "#061a1f", "pill": "#164a51", "pill_ink": "#ffffff", "scroll": "#2c464b",
}

_now = LIGHT


def use(dark: bool) -> None:
    global _now
    _now = DARK if dark else LIGHT


def is_dark() -> bool:
    return _now is DARK


def colour(name: str) -> str:
    return _now[name]


def style() -> str:
    c = _now
    return f"""
QWidget {{ color: {c['ink']}; font-size: 15px; font-family: "IBM Plex Sans", "IBM Plex Sans Arabic", "Segoe UI"; }}
#root, #page, #content, QStackedWidget, QScrollArea, #body {{ background: {c['bg']}; border: 0; }}
#side QLabel {{ color: #ffffff; font-size: 19px; font-weight: 600; }}
#side QPushButton {{ color: #d5eceb; background: transparent; border: 0; border-radius: 9px;
    padding: 11px 14px; text-align: left; font-size: 15px; }}
#side QPushButton:hover:!checked {{ background: rgba(255,255,255,0.09); }}
#side QPushButton:checked {{ color: {c['pill_ink']}; font-weight: 600; }}
#side QPushButton:focus {{ border: 2px solid #8fd3cf; padding: 9px 12px; }}
#h1 {{ font-size: 27px; font-weight: 600; }}
#h2 {{ font-size: 18px; font-weight: 600; }}
#soft {{ color: {c['soft']}; font-size: 14px; }}
#rowname {{ font-size: 17px; font-weight: 600; }}
#time {{ font-size: 19px; font-weight: 600; }}
#row {{ border: 0; border-bottom: 1px solid {c['line']}; }}
#row[next="true"] {{ background: {c['panel']}; border-radius: 10px; border-bottom: 1px solid transparent; }}
#notice {{ background: {c['warn_bg']}; border-radius: 10px; }}
#notice QLabel {{ color: {c['warn_ink']}; }}
#panel {{ background: {c['panel']}; border-radius: 12px; }}
#button, #plain, #danger {{ border-radius: 9px; padding: 9px 18px; font-weight: 600; border: 2px solid transparent; }}
#button {{ background: {c['teal']}; color: {c['on_teal']}; }}
#button:hover {{ background: {c['strong']}; }}
#danger {{ background: {c['coral']}; color: {'#ffffff' if c is LIGHT else '#2a0c06'}; }}
#plain {{ background: {c['field']}; border-color: {c['edge']}; color: {c['strong']}; }}
#plain:hover {{ background: {c['panel']}; }}
#plain:checked {{ background: {c['teal']}; border-color: {c['teal']}; color: {c['on_teal']}; }}
#button:focus, #danger:focus, #plain:focus {{ border-color: {c['ink']}; }}
#button:disabled, #plain:disabled {{ background: {c['dis_bg']}; color: {c['dis_ink']}; border-color: {c['dis_bg']}; }}
#step {{ background: {c['panel']}; border: 2px solid transparent; border-radius: 8px; font-size: 18px;
    font-weight: 600; color: {c['strong']}; }}
#step:hover {{ background: {c['press']}; }}
#step:focus {{ border-color: {c['teal']}; }}
#step:disabled {{ color: {c['dis_ink']}; }}
QLineEdit, QComboBox {{ background: {c['field']}; border: 1px solid {c['edge']}; border-radius: 9px;
    padding: 9px 12px; selection-background-color: {c['teal']}; selection-color: {c['on_teal']}; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {c['teal']}; padding: 8px 11px; }}
QComboBox:disabled, QLineEdit:disabled {{ background: {c['dis_bg']}; color: {c['dis_ink']}; }}
QComboBox::drop-down {{ border: 0; width: 28px; }}
QComboBox QAbstractItemView, QListWidget {{ background: {c['field']}; border: 1px solid {c['line']};
    border-radius: 9px; padding: 4px; outline: 0;
    selection-background-color: {c['press']}; selection-color: {c['ink']}; }}
QListWidget::item:hover, QListWidget::item:selected {{ background: {c['panel']}; color: {c['ink']}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {c['scroll']}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QMenu {{ background: {c['field']}; border: 1px solid {c['line']}; padding: 5px; }}
QMenu::item {{ padding: 7px 22px; }}
QMenu::item:selected {{ background: {c['panel']}; color: {c['ink']}; }}
QMenu::item:disabled {{ color: {c['dis_ink']}; }}
"""
