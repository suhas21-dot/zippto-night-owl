from __future__ import annotations

import logging
from pathlib import Path
import sys

import streamlit as st


APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from utils.ui import apply_theme


logger = logging.getLogger("zippto.performance")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")
    )
    logger.addHandler(handler)
    logger.propagate = False

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_theme()

pages = [
    st.Page(
        "pages/1_Executive_Overview.py",
        title="Executive Overview",
        default=True,
        icon=":material/dashboard:",
    ),
    st.Page(
        "pages/2_Unit_Economics.py",
        title="Unit Economics",
        icon=":material/account_balance:",
    ),
    st.Page(
        "pages/3_City_Performance.py",
        title="City Performance",
        icon=":material/location_city:",
    ),
    st.Page(
        "pages/4_Experiment_Analysis.py",
        title="Experiment Analysis",
        icon=":material/science:",
    ),
    st.Page(
        "pages/5_Customer_Behaviour.py",
        title="Customer Behaviour",
        icon=":material/groups:",
    ),
    st.Page(
        "pages/6_Data_Quality.py",
        title="Data Quality",
        icon=":material/fact_check:",
    ),
    st.Page(
        "pages/7_Business_Questions.py",
        title="Business Questions",
        icon=":material/checklist:",
    ),
    st.Page(
        "pages/8_Executive_Insights.py",
        title="Executive Insights",
        icon=":material/insights:",
    ),
]

navigation = st.navigation(
    pages,
    position="sidebar",
    expanded=True,
)
navigation.run()
