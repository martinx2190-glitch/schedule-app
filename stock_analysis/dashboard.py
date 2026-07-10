"""Streamlit 報告瀏覽儀表板：streamlit run stock_analysis/dashboard.py"""
from pathlib import Path

import streamlit as st

REPORT_DIR = Path(__file__).parent / "reports"

st.set_page_config(page_title="台美股分析報告", layout="wide")
st.title("📈 台美股每日分析報告")

reports = sorted(REPORT_DIR.glob("*.md"), reverse=True) if REPORT_DIR.exists() else []
if not reports:
    st.info("尚無報告。請先執行 `python -m stock_analysis.main tw` 或 `morning` 產生報告。")
else:
    names = [p.stem for p in reports]
    choice = st.sidebar.radio("選擇報告", names)
    st.markdown(reports[names.index(choice)].read_text(encoding="utf-8"))
