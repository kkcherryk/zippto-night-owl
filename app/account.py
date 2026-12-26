"""Sidebar account and help area. Signing in is optional: every page works without it.

Google sign-in needs an [auth] section in the app's secrets (see docs/google_sign_in.md). Until then the button is hidden.
"""
import streamlit as st

REPO = "https://github.com/kkcherryk/zippto-night-owl"


def sign_in_ready() -> bool:
    try:
        return "auth" in st.secrets
    except Exception:  # no secrets file at all
        return False


def account_area():
    with st.sidebar:
        st.divider()
        if sign_in_ready():
            if st.user.is_logged_in:
                st.markdown(f"Signed in as **{st.user.get('name') or 'Google user'}**")
                st.button("Log out", icon=":material/logout:", width="stretch", on_click=st.logout)
            else:
                st.button("Sign in with Google", icon=":material/login:", width="stretch", on_click=st.login)
        with st.popover("Help and support", icon=":material/help:", width="stretch"):
            st.markdown("""
**What the words mean**
- **Night**: ordered between 12 and 4 AM, India time. Night delivery started on 28 Sep 2026.
- **Margin per order**: what is left after the rider, packaging and night store are paid.
- **Break-even**: the orders a store needs in one night to cover its ₹2,300 cost.
- **Free delivery test**: half the customers paid ₹0 at night, the others paid ₹25.

**Using the filters**: tap the choices you want. Nothing chosen means everything is included.
""")
            st.link_button("Report a problem", f"{REPO}/issues/new", icon=":material/flag:", width="stretch")
            st.link_button("Read the full report", f"{REPO}/blob/main/report/report.pdf", icon=":material/description:", width="stretch")
