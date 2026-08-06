"""Dashboard with cards and Plotly charts."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.components.ui import metric_card, page_header


def render_dashboard() -> None:
    page_header("Dashboard", "Operational snapshot for your school")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Students", "1,248", "Active enrollments")
    with c2:
        metric_card("Attendance", "94.2%", "Today")
    with c3:
        metric_card("Fees due", "₹2.4L", "This month")
    with c4:
        metric_card("Open tickets", "17", "Messaging")

    st.write("")
    left, right = st.columns(2)

    attendance = pd.DataFrame(
        {
            "Day": ["Mon", "Tue", "Wed", "Thu", "Fri"],
            "Present %": [93, 95, 94, 92, 96],
        }
    )
    fees = pd.DataFrame(
        {
            "Category": ["Tuition", "Transport", "Lab", "Exam"],
            "Collected": [820000, 210000, 95000, 140000],
        }
    )

    with left:
        fig = px.line(
            attendance,
            x="Day",
            y="Present %",
            markers=True,
            title="Weekly attendance",
        )
        fig.update_layout(margin=dict(l=10, r=10, t=50, b=10), height=340)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig2 = px.bar(
            fees,
            x="Category",
            y="Collected",
            title="Fee collection (demo)",
            color="Category",
        )
        fig2.update_layout(
            margin=dict(l=10, r=10, t=50, b=10),
            height=340,
            showlegend=False,
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.caption(
        "Charts use demo series until module APIs are connected in Phase 5."
    )
