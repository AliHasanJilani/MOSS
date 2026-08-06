"""Parents Streamlit page."""

from __future__ import annotations

import streamlit as st

from frontend.components.ui import empty_state, page_header, show_error, show_success
from frontend.services.api_client import ApiError
from frontend.utils.session import api_client, current_roles


def render_parents() -> None:
    page_header("Parents", "Guardian accounts for your school")
    client = api_client()
    can_manage = any(r in current_roles() for r in ("school_admin", "super_admin"))
    user = st.session_state.get("user") or {}
    school_id = next((r.get("school_id") for r in user.get("roles", []) if r.get("school_id")), None)

    q = st.text_input("Search parents", "")
    try:
        with st.spinner("Loading parents..."):
            params = {"page": 1, "page_size": 50}
            if q.strip():
                params["q"] = q.strip()
            if school_id:
                params["school_id"] = school_id
            data = client.request("GET", "/api/v1/parents", params=params)
    except ApiError as exc:
        show_error(exc.message)
        return

    items = data.get("items") or []
    if not items:
        empty_state("No parents found.")
    else:
        st.dataframe(
            [
                {
                    "Name": f"{p['first_name']} {p['last_name']}",
                    "Email": p["email"],
                    "Phone": p.get("phone") or "",
                    "Occupation": p.get("occupation") or "",
                }
                for p in items
            ],
            use_container_width=True,
            hide_index=True,
        )

    if can_manage and school_id:
        st.divider()
        with st.form("create_parent"):
            c1, c2 = st.columns(2)
            with c1:
                email = st.text_input("Email")
                first_name = st.text_input("First name")
                password = st.text_input("Temp password", type="password")
            with c2:
                last_name = st.text_input("Last name")
                phone = st.text_input("Phone")
                occupation = st.text_input("Occupation")
            if st.form_submit_button("Create parent"):
                try:
                    client.request(
                        "POST",
                        "/api/v1/parents",
                        json={
                            "school_id": school_id,
                            "email": email,
                            "password": password,
                            "first_name": first_name,
                            "last_name": last_name,
                            "phone": phone or None,
                            "occupation": occupation or None,
                        },
                    )
                    show_success("Parent created.")
                    st.rerun()
                except ApiError as exc:
                    show_error(exc.message)
