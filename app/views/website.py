"""The opening page: shows the website in web/ across the whole window. "Open the dashboard" moves to the first dashboard page."""
import streamlit as st
from website_frame import website

st.set_page_config(page_title="Zippto Night Owl: do late-night orders pay?", page_icon=":material/dark_mode:", layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stExpandSidebarButton"] { display: none; }
.stApp { background: #0f0d0c; }
iframe[title$="website"] { position: fixed; inset: 0; width: 100vw; height: 100vh !important; height: 100dvh !important; border: 0; z-index: 10; }
</style>""", unsafe_allow_html=True)
if website(key="website", default=None):  # set when someone presses "Open the dashboard"
    st.switch_page("views/0_Overview.py")
