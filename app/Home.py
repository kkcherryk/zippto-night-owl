"""Starts the dashboard: the menu, then the chosen page, then the account and help area in the sidebar."""
from pathlib import Path

import streamlit as st
from account import account_area

WEBSITE = "https://kkcherryk.github.io/zippto-night-owl/"  # the opening page; the name in the corner leads back to it
PAGES = {
    "The answer": [("0_Overview", "Overview", "dark_mode"), ("1_Unit_economics", "Money per order", "payments"), ("2_Experiment", "Free delivery test", "science")],
    "Look closer": [("3_Cities_and_stores", "Cities and stores", "storefront"), ("4_Riders_and_ops", "Riders and delivery", "two_wheeler"), ("5_Data_quality", "Data quality", "fact_check")],
    "Plan": [("6_Forecast", "Forecast", "trending_up"), ("7_Scenario_simulator", "Try a scenario", "tune"), ("8_Ask_the_data", "Ask the data", "forum")],
}
st.logo(str(Path(__file__).parent / "logo.svg"), size="large", link=WEBSITE)
page = st.navigation({group: [st.Page(f"views/{file}.py", url_path=file[2:], title=title, icon=f":material/{icon}:", default=file.startswith("0"))
                              for file, title, icon in pages] for group, pages in PAGES.items()})
st.session_state["_filters_go_here"] = st.sidebar.container()  # keeps the filters above the account area
account_area()
page.run()
