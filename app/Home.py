"""Starts the app: the website opens first, and the dashboard pages are in the menu. Pressing the name in the corner goes back to the website."""
from pathlib import Path

import streamlit as st
from account import account_area

PAGES = {
    "The answer": [("0_Overview", "Overview", "dark_mode"), ("1_Unit_economics", "Money per order", "payments"), ("2_Experiment", "Free delivery test", "science")],
    "Look closer": [("3_Cities_and_stores", "Cities and stores", "storefront"), ("4_Riders_and_ops", "Riders and delivery", "two_wheeler"), ("5_Data_quality", "Data quality", "fact_check")],
    "Plan": [("6_Forecast", "Forecast", "trending_up"), ("7_Scenario_simulator", "Try a scenario", "tune"), ("8_Ask_the_data", "Ask the data", "forum")],
}
st.logo(str(Path(__file__).parent / "logo.svg"), size="large")
website = st.Page("views/website.py", title="Main page", icon=":material/home:", default=True)
page = st.navigation({"": [website]} | {group: [st.Page(f"views/{file}.py", url_path="dashboard" if file.startswith("0") else file[2:], title=title, icon=f":material/{icon}:")
                                                for file, title, icon in pages] for group, pages in PAGES.items()})
st.session_state["_filters_go_here"] = st.sidebar.container()  # keeps the filters above the account area
if page != website:
    account_area()
page.run()
