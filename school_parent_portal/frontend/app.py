"""Smart Parent School Portal — Streamlit application.

Run from project root:
    streamlit run frontend/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend.components.layout import render_sidebar, render_topnav  # noqa: E402
from frontend.pages.dashboard import render_dashboard  # noqa: E402
from frontend.pages.login import render_login  # noqa: E402
from frontend.pages.modules import render_module_page  # noqa: E402
from frontend.pages.parents import render_parents  # noqa: E402
from frontend.pages.students import render_students  # noqa: E402
from frontend.pages.teachers import render_teachers  # noqa: E402
from frontend.utils.session import (  # noqa: E402
    ensure_fresh_session,
    init_session,
    is_authenticated,
)

st.set_page_config(
    page_title="Smart Parent School Portal",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    init_session()

    if not is_authenticated() or not ensure_fresh_session():
        render_login()
        return

    page = render_sidebar()
    render_topnav(page)

    if page == "Dashboard":
        render_dashboard()
    elif page == "Students":
        render_students()
    elif page == "Parents":
        render_parents()
    elif page == "Teachers":
        render_teachers()
    else:
        render_module_page(page)


if __name__ == "__main__":
    main()
