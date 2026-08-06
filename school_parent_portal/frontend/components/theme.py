"""Theme CSS and Streamlit chrome helpers."""

from __future__ import annotations

import streamlit as st

LIGHT = {
    "bg": "#F5F7FA",
    "panel": "#FFFFFF",
    "text": "#1A2332",
    "muted": "#5B6B7C",
    "accent": "#0F6E56",
    "accent_soft": "#D8F3E7",
    "border": "#D9E2EC",
    "sidebar": "#0B3D2E",
    "sidebar_text": "#E8F5F0",
    "card_shadow": "0 8px 24px rgba(15, 40, 30, 0.06)",
}

DARK = {
    "bg": "#0F1419",
    "panel": "#1A222C",
    "text": "#E7EEF5",
    "muted": "#9AA8B6",
    "accent": "#3DDC97",
    "accent_soft": "#143D32",
    "border": "#2A3542",
    "sidebar": "#071A14",
    "sidebar_text": "#D7F5E8",
    "card_shadow": "0 8px 24px rgba(0, 0, 0, 0.35)",
}


def theme_tokens(mode: str) -> dict[str, str]:
    return DARK if mode == "dark" else LIGHT


def inject_theme(mode: str) -> None:
    t = theme_tokens(mode)
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');

        html, body, [class*="css"]  {{
            font-family: 'DM Sans', sans-serif;
        }}
        .stApp {{
            background: radial-gradient(1200px 600px at 10% -10%, {t['accent_soft']}, {t['bg']} 55%);
            color: {t['text']};
        }}
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {t['sidebar']} 0%, #06261c 100%);
        }}
        section[data-testid="stSidebar"] * {{
            color: {t['sidebar_text']} !important;
        }}
        .portal-topnav {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.4rem 0 1rem 0;
            border-bottom: 1px solid {t['border']};
            margin-bottom: 1.25rem;
        }}
        .portal-brand {{
            font-family: 'Fraunces', serif;
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {t['text']};
        }}
        .portal-card {{
            background: {t['panel']};
            border: 1px solid {t['border']};
            border-radius: 18px;
            padding: 1.1rem 1.2rem;
            box-shadow: {t['card_shadow']};
            min-height: 120px;
        }}
        .portal-card h3 {{
            margin: 0;
            font-size: 0.85rem;
            color: {t['muted']};
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .portal-card .value {{
            margin-top: 0.55rem;
            font-family: 'Fraunces', serif;
            font-size: 2rem;
            color: {t['text']};
        }}
        .portal-muted {{
            color: {t['muted']};
            font-size: 0.95rem;
        }}
        div[data-testid="stMetric"] {{
            background: {t['panel']};
            border: 1px solid {t['border']};
            border-radius: 16px;
            padding: 0.75rem 1rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
