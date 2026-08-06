"""Teachers Streamlit page."""

from __future__ import annotations

import streamlit as st

from frontend.components.ui import empty_state, page_header, show_error, show_success
from frontend.services.api_client import ApiError
from frontend.utils.session import api_client, current_roles


def render_teachers() -> None:
    page_header("Teachers", "Teaching staff directory")
    client = api_client()
    can_manage = any(r in current_roles() for r in ("school_admin", "super_admin"))
    user = st.session_state.get("user") or {}
    school_id = next((r.get("school_id") for r in user.get("roles", []) if r.get("school_id")), None)

    q = st.text_input("Search teachers", "")
    try:
        with st.spinner("Loading teachers..."):
            params = {"page": 1, "page_size": 50}
            if q.strip():
                params["q"] = q.strip()
            if school_id:
                params["school_id"] = school_id
            data = client.request("GET", "/api/v1/teachers", params=params)
    except ApiError as exc:
        show_error(exc.message)
        return

    items = data.get("items") or []
    if not items:
        empty_state("No teachers found.")
    else:
        st.dataframe(
            [
                {
                    "Name": f"{t['first_name']} {t['last_name']}",
                    "Email": t["email"],
                    "Code": t.get("employee_code") or "",
                    "Designation": t.get("designation") or "",
                    "Class teacher": t.get("is_class_teacher"),
                }
                for t in items
            ],
            use_container_width=True,
            hide_index=True,
        )

    if can_manage and school_id:
        st.divider()
        with st.form("create_teacher"):
            c1, c2 = st.columns(2)
            with c1:
                email = st.text_input("Email")
                first_name = st.text_input("First name")
                password = st.text_input("Temp password", type="password")
                employee_code = st.text_input("Employee code")
            with c2:
                last_name = st.text_input("Last name")
                designation = st.text_input("Designation")
                is_class_teacher = st.checkbox("Class teacher")
            if st.form_submit_button("Create teacher"):
                try:
                    client.request(
                        "POST",
                        "/api/v1/teachers",
                        json={
                            "school_id": school_id,
                            "email": email,
                            "password": password,
                            "first_name": first_name,
                            "last_name": last_name,
                            "employee_code": employee_code or None,
                            "designation": designation or None,
                            "is_class_teacher": is_class_teacher,
                        },
                    )
                    show_success("Teacher created.")
                    st.rerun()
                except ApiError as exc:
                    show_error(exc.message)
