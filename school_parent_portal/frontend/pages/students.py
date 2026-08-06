"""Students Streamlit page wired to the Students API."""

from __future__ import annotations

import streamlit as st

from frontend.components.ui import empty_state, page_header, show_error, show_success
from frontend.services.api_client import ApiError
from frontend.utils.session import api_client, current_roles


def _school_id_from_user() -> str | None:
    user = st.session_state.get("user") or {}
    for role in user.get("roles", []):
        if role.get("school_id"):
            return role["school_id"]
    return None


def render_students() -> None:
    page_header("Students", "Directory of enrolled students")
    client = api_client()
    roles = current_roles()
    can_manage = any(r in roles for r in ("school_admin", "super_admin"))
    school_id = _school_id_from_user()

    q = st.text_input("Search name or admission number", "")
    col_a, col_b = st.columns([1, 3])
    with col_a:
        refresh = st.button("Refresh", use_container_width=True)

    try:
        with st.spinner("Loading students..."):
            params = {"page": 1, "page_size": 50, "sort_by": "admission_number"}
            if q.strip():
                params["q"] = q.strip()
            if school_id:
                params["school_id"] = school_id
            data = client.request("GET", "/api/v1/students", params=params)
    except ApiError as exc:
        show_error(exc.message)
        return

    items = data.get("items") or []
    if not items:
        empty_state("No students yet. Create one below." if can_manage else "No students found.")
    else:
        st.dataframe(
            [
                {
                    "Admission #": s["admission_number"],
                    "Name": f"{s['first_name']} {s['last_name']}",
                    "Status": s["status"],
                    "RTE": s["is_rte"],
                }
                for s in items
            ],
            use_container_width=True,
            hide_index=True,
        )
        st.caption(f"Showing {len(items)} of {data.get('total', len(items))}")

    if can_manage and school_id:
        st.divider()
        st.subheader("Add student")
        with st.form("create_student"):
            c1, c2 = st.columns(2)
            with c1:
                admission_number = st.text_input("Admission number")
                first_name = st.text_input("First name")
            with c2:
                last_name = st.text_input("Last name")
                is_rte = st.checkbox("RTE")
            submitted = st.form_submit_button("Create")
            if submitted:
                if not admission_number or not first_name or not last_name:
                    show_error("Admission number and name are required.")
                else:
                    try:
                        client.request(
                            "POST",
                            "/api/v1/students",
                            json={
                                "school_id": school_id,
                                "admission_number": admission_number.strip(),
                                "first_name": first_name.strip(),
                                "last_name": last_name.strip(),
                                "is_rte": is_rte,
                            },
                        )
                        show_success("Student created.")
                        st.rerun()
                    except ApiError as exc:
                        show_error(exc.message)
    elif refresh:
        st.rerun()
