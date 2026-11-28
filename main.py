"""Entry point for launching the Learner Attendance Register with Streamlit."""

import streamlit as st

st.set_page_config(
    page_title="Learner Attendance Register",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)

from app import main


if __name__ == "__main__":
    main()
