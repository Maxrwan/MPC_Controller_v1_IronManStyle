"""Standalone entry for the additive, execution-gated V2 preset."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from tools.apex_workbench.physics_v2_panel import render  # noqa: E402

st.set_page_config(page_title="APEX · Physics V2", page_icon="🏎", layout="wide")
render()
