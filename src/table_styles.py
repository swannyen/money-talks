import streamlit as st

_LIGHT = {
    "green": "background-color: #b7e4c7; color: #1b4332",
    "red": "background-color: #f4acb7; color: #7f0019",
    "yellow": "background-color: #ffe066; color: #5c4a00",
}

_DARK = {
    "green": "background-color: #1b4332; color: #95d5b2",
    "red": "background-color: #7f1d1d; color: #fecaca",
    "yellow": "background-color: #854d0e; color: #fde047",
}


def _is_dark_theme() -> bool:
    try:
        return st.context.theme.base == "dark"
    except (AttributeError, RuntimeError):
        return False


def row_highlight_style(kind: str) -> str:
    """Return a CSS style string for row highlighting (green/red/yellow)."""
    palette = _DARK if _is_dark_theme() else _LIGHT
    return palette[kind]
