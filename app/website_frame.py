"""Lets Streamlit show the website in web/. It has to live in its own module, because Streamlit names the frame after it."""
from pathlib import Path

from streamlit.components.v1 import declare_component

website = declare_component("website", path=str(Path(__file__).resolve().parents[1] / "web"))
