"""Streamlit entry point. Uses the same aggregate-only dashboard as the static site."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Zippto | Night Owl",layout="wide",initial_sidebar_state="collapsed")
components.html(Path(__file__).with_name("index.html").read_text(encoding="utf-8"),
                height=1600,scrolling=True)
