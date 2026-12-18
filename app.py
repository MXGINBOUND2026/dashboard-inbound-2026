import base64
import datetime
import gc
import io
import os
import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

st.set_page_config(
    page_title="Database Inbound 2026",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================
# PALET WARNA TEMA (#1B365D, #005A9C, #60C1E5, #A0E0EF)
# =========================================================
PALETTE = {
    "navy": "#1B365D",
    "blue": "#005A9C",
    "cyan": "#60C1E5",
    "aqua": "#A0E0EF",
}

TARGET_GDRIVE_FOLDER_ID = "1qLpozZT-UX2Wm_6F6FzCIjESUkEgbMaP"
JNE_LOGO_FILE_ID = "1ipRujTy4wadeEwb40Bhhi7KDR7DKpW8s"
OUTPUT_PARQUET_NAME = "data_inbound_2026.parquet"
LOCAL_PARQUET_PATH = os.path.join(os.getcwd(), OUTPUT_PARQUET_NAME)


# =========================================================
# HELPER GOOGLE DRIVE SERVICE & LOGO JNE
# =========================================================
def get_drive_service():
    SCOPES = ["https://www.googleapis.com/auth/drive"]
    creds_dict = None
    if hasattr(st, "secrets") and "gcp_service_account" in st.secrets:
        creds_dict = dict(st.secrets["gcp_service_account"])
    if creds_dict and "private_key" in creds_dict:
        pk = str(creds_dict["private_key"]).replace("\\n", "\n").strip()
        creds_dict["private_key"] = pk
    return build(
        "drive",
        "v3",
        credentials=service_account.Credentials.from_service_account_info(
            creds_dict, scopes=SCOPES
        ),
    )


@st.cache_data(ttl=86400, show_spinner=False)
def get_jne_logo_src(file_id: str) -> str:
    try:
        service = get_drive_service()
        meta = service.files().get(fileId=file_id, fields="mimeType").execute()
        mime_type = meta.get("mimeType", "image/png")
        request = service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        b64_str = base64.b64encode(fh.getvalue()).decode("utf-8")
        return f"data:{mime_type};base64,{b64_str}"
    except Exception:
        return f"https://lh3.googleusercontent.com/d/{file_id}"


# =========================================================
# STATE NAVIGASI & TEMA SIDEBAR
# =========================================================
if "active_menu_page" not in st.session_state:
    st.session_state.active_menu_page = "Main Dashboard"
if "ui_theme_mode" not in st.session_state:
    st.session_state.ui_theme_mode = "Light"

IS_DARK = st.session_state.ui_theme_mode == "Dark"
JNE_LOGO_SRC = get_jne_logo_src(JNE_LOGO_FILE_ID)

# =========================================================
# SIDEBAR (SPACING RAPI & PRESISI)
# =========================================================
with st.sidebar:
    st.markdown(
        f"""
        <div class="sb-top-brand">
            <img src="{JNE_LOGO_SRC}" alt="JNE Logo" class="sb-jne-logo" />
            <span class="sb-top-title">JNE MALANG</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(key="sb_theme_box"):
        t_col1, t_col2 = st.columns([1.45, 0.85], gap="small")
        with t_col1:
            if st.button(
                "☀️ Light Mode",
                key="btn_theme_light",
                type="primary" if not IS_DARK else "secondary",
                use_container_width=True,
            ):
                if IS_DARK:
                    st.session_state.ui_theme_mode = "Light"
                    st.rerun()
        with t_col2:
            if st.button(
                "🌙",
                key="btn_theme_dark",
                type="primary" if IS_DARK else "secondary",
                use_container_width=True,
            ):
                if not IS_DARK:
                    st.session_state.ui_theme_mode = "Dark"
                    st.rerun()

    with st.container(key="sb_nav_box"):
        if st.button(
            "📊\u00A0\u00A0Main Dashboard",
            key="nav_btn_main",
            type="primary"
            if st.session_state.active_menu_page == "Main Dashboard"
            else "secondary",
            use_container_width=True,
        ):
            if st.session_state.active_menu_page != "Main Dashboard":
                st.session_state.active_menu_page = "Main Dashboard"
                st.rerun()

        if st.button(
            "🔒\u00A0\u00A0Summary Exec",
            key="nav_btn_exec",
            type="primary"
            if st.session_state.active_menu_page == "Summary Exec"
            else "secondary",
            use_container_width=True,
        ):
            if st.session_state.active_menu_page != "Summary Exec":
                st.session_state.active_menu_page = "Summary Exec"
                st.rerun()

    st.markdown(
        '<div class="sb-section-header">🔐 Keamanan Executive</div>',
        unsafe_allow_html=True,
    )
    summary_pass = st.text_input(
        "Password Summary Exec:",
        type="password",
        placeholder="Masukkan password...",
        key="summary_pass_input",
    )

    st.markdown(
        '<div class="sb-section-header">🔍 Filter Data Dashboard</div>',
        unsafe_allow_html=True,
    )

active_menu = st.session_state.active_menu_page

# Konfigurasi Token Warna Dinamis Light vs Dark Mode
if IS_DARK:
    UI_THEME = {
        "app_bg": "#081221",
        "sidebar_bg": "#0D1B31",
        "card_bg": "linear-gradient(160deg, #132644 0%, #0E1D35 100%)",
        "card_solid": "#11223D",
        "input_bg": "#152B4D",
        "toggle_track": "#162B4D",
        "toggle_active_bg": "#005A9C",
        "toggle_active_fg": "#FFFFFF",
        "toggle_inactive_fg": "#94A3B8",
        "nav_inactive_fg": "#94A3B8",
        "card_border": "rgba(96, 193, 229, 0.25)",
        "card_shadow": "0 14px 30px -6px rgba(0, 0, 0, 0.62), 0 4px 12px -2px rgba(0, 90, 156, 0.28), inset 0 1px 0 rgba(160, 224, 239, 0.16)",
        "card_shadow_hover": "0 20px 38px -6px rgba(0, 0, 0, 0.75), 0 6px 18px -2px rgba(96, 193, 229, 0.30)",
        "text_primary": "#F1F7FC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "banner_bg": "linear-gradient(90deg, #132644 0%, #0F294A 100%)",
        "track_bg": "#1E3A5F",
        "grid_color": "rgba(160, 224, 239, 0.12)",
        "chart_font": "#E2E8F0",
        "chart_title": "#F8FAFC",
        "tbl_zero_bg": "#13233C",
        "tbl_zero_fg": "#64748B",
        "zona_c_line": PALETTE["aqua"],
        "trend_line": PALETTE["cyan"],
        "trend_fill": "rgba(96, 193, 229, 0.22)",
        "trend_marker": PALETTE["aqua"],
    }
else:
    UI_THEME = {
        "app_bg": "#EBF2F8",
        "sidebar_bg": "#F4F7FA",
        "card_bg": "linear-gradient(180deg, #FFFFFF 0%, #F7FBFF 100%)",
        "card_solid": "#FFFFFF",
        "input_bg": "#FFFFFF",
        "toggle_track": "#E2E8F0",
        "toggle_active_bg": "#FFFFFF",
        "toggle_active_fg": "#1B365D",
        "toggle_inactive_fg": "#475569",
        "nav_inactive_fg": "#64748B",
        "card_border": "rgba(27, 54, 93, 0.12)",
        "card_shadow": "0 12px 26px -6px rgba(27, 54, 93, 0.13), 0 4px 10px -2px rgba(0, 90, 156, 0.07), inset 0 1px 0 rgba(255, 255, 255, 0.98)",
        "card_shadow_hover": "0 18px 34px -6px rgba(27, 54, 93, 0.19), 0 6px 14px -2px rgba(0, 90, 156, 0.12)",
        "text_primary": "#1B365D",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "banner_bg": "linear-gradient(90deg, #FFFFFF 0%, #E8F4FB 100%)",
        "track_bg": "#DCE8F5",
        "grid_color": "rgba(27, 54, 93, 0.08)",
        "chart_font": "#334155",
        "chart_title": "#1B365D",
        "tbl_zero_bg": "#F8FAFC",
        "tbl_zero_fg": "#94A3B8",
        "zona_c_line": PALETTE["navy"],
        "trend_line": PALETTE["blue"],
        "trend_fill": "rgba(96, 193, 229, 0.28)",
        "trend_marker": PALETTE["navy"],
    }

# =========================================================
# CSS STYLING (SIDEBAR SPACING PRESISI & 3D BENTO CARDS)
# =========================================================
st.markdown(
    f"""<style>
[data-testid="stAppViewContainer"] {{
    background-color: {UI_THEME['app_bg']} !important;
    color: {UI_THEME['text_primary']};
}}
header[data-testid="stHeader"] {{
    background: transparent !important;
}}
.block-container {{
    padding-top: 1.35rem !important;
    padding-bottom: 2rem !important;
    padding-left: 1.8rem !important;
    padding-right: 1.8rem !important;
    max-width: 100% !important;
}}

/* Sidebar Base & Top Alignment */
[data-testid="stSidebar"] {{
    background-color: {UI_THEME['sidebar_bg']} !important;
    border-right: 1px solid {UI_THEME['card_border']} !important;
}}
[data-testid="stSidebarHeader"] {{
    height: 26px !important;
    min-height: 26px !important;
    padding: 4px 8px 0 8px !important;
}}
[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {{
    padding: 0.2rem 0.9rem 1.25rem 0.9rem !important;
}}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
    gap: 0.48rem !important;
}}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stMarkdown p {{
    color: {UI_THEME['text_primary']} !important;
    font-size: 13px !important;
}}

/* Top Brand Header */
.sb-top-brand {{
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 0 2px;
    margin-top: 0 !important;
    margin-bottom: 10px !important;
}}
.sb-jne-logo {{
    height: 20px;
    width: auto;
    object-fit: contain;
    display: block;
}}
.sb-top-title {{
    font-size: 15px;
    font-weight: 800;
    color: {UI_THEME['text_primary']} !important;
    letter-spacing: 0.3px;
    line-height: 1.2;
    white-space: nowrap;
}}

.sb-section-header {{
    border-top: 1px solid {UI_THEME['card_border']};
    padding-top: 12px !important;
    margin-top: 6px !important;
    margin-bottom: 8px !important;
    font-size: 14px;
    font-weight: 800;
    color: {UI_THEME['text_primary']} !important;
    display: flex;
    align-items: center;
    gap: 6px;
    line-height: 1.35;
}}

[data-testid="stSidebar"] [data-testid="stTextInput"] {{
    margin-bottom: 6px !important;
}}
[data-testid="stSidebar"] [data-testid="stTextInput"] label {{
    margin-bottom: 6px !important;
    min-height: 0 !important;
    line-height: 1.35 !important;
}}
[data-testid="stSidebar"] [data-testid="stTextInput"] div[data-baseweb="input"] {{
    min-height: 36px !important;
    height: 36px !important;
    border-radius: 8px !important;
}}
[data-testid="stSidebar"] [data-testid="stCheckbox"] {{
    margin-top: 2px !important;
    margin-bottom: 8px !important;
}}
[data-testid="stSidebar"] [data-testid="stCheckbox"] label {{
    line-height: 1.35 !important;
}}
[data-testid="stSidebar"] [data-testid="stForm"] {{
    border: none !important;
    padding: 0 !important;
    background: transparent !important;
    box-shadow: none !important;
}}
[data-testid="stSidebar"] [data-testid="stForm"] [data-testid="stVerticalBlock"] {{
    gap: 0.48rem !important;
}}
[data-testid="stSidebar"] [data-baseweb="select"] > div {{
    min-height: 36px !important;
    border-radius: 8px !important;
}}

[data-testid="stTextInput"] div[data-baseweb="input"],
[data-testid="stTextInput"] div[data-baseweb="base-input"],
[data-testid="stTextInput"] input {{
    background-color: {UI_THEME['input_bg']} !important;
    color: {UI_THEME['text_primary']} !important;
}}
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="base-input"] {{
    background-color: {UI_THEME['input_bg']} !important;
    border: 1px solid {UI_THEME['card_border']} !important;
    border-radius: 8px !important;
    color: {UI_THEME['text_primary']} !important;
}}
[data-baseweb="select"] span,
[data-baseweb="select"] div,
[data-baseweb="input"] input {{
    color: {UI_THEME['text_primary']} !important;
    font-size: 13px !important;
}}
[data-baseweb="tag"] {{
    background-color: #005A9C !important;
    color: #FFFFFF !important;
    border-radius: 6px !important;
}}
[data-baseweb="tag"] span {{
    color: #FFFFFF !important;
}}

.st-key-sb_theme_box {{
    margin-bottom: 8px !important;
}}
.st-key-sb_theme_box [data-testid="stHorizontalBlock"] {{
    background-color: {UI_THEME['toggle_track']} !important;
    border-radius: 999px !important;
    padding: 3px !important;
    gap: 4px !important;
    align-items: center !important;
    border: 1px solid {UI_THEME['card_border']} !important;
}}
.st-key-sb_theme_box button {{
    border-radius: 999px !important;
    min-height: 30px !important;
    height: 30px !important;
    padding: 0 10px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    text-align: center !important;
    border: none !important;
    box-shadow: none !important;
    margin: 0 !important;
}}
.st-key-sb_theme_box button > div {{
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 100% !important;
}}
.st-key-sb_theme_box button[kind="primary"] {{
    background: {UI_THEME['toggle_active_bg']} !important;
    color: {UI_THEME['toggle_active_fg']} !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.14) !important;
}}
.st-key-sb_theme_box button[kind="primary"] p {{
    color: {UI_THEME['toggle_active_fg']} !important;
    font-weight: 700 !important;
    font-size: 12.5px !important;
    margin: 0 !important;
}}
.st-key-sb_theme_box button[kind="secondary"] {{
    background: transparent !important;
    color: {UI_THEME['toggle_inactive_fg']} !important;
}}
.st-key-sb_theme_box button[kind="secondary"] p {{
    color: {UI_THEME['toggle_inactive_fg']} !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    margin: 0 !important;
}}

.st-key-sb_nav_box {{
    margin-bottom: 4px !important;
}}
.st-key-sb_nav_box [data-testid="stVerticalBlock"] {{
    gap: 4px !important;
}}
.st-key-sb_nav_box button {{
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    border-radius: 8px !important;
    min-height: 36px !important;
    height: 36px !important;
    padding: 0 12px !important;
    margin: 0 !important;
    transition: all 0.15s ease !important;
}}
.st-key-sb_nav_box button > div {{
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    width: 100% !important;
}}
.st-key-sb_nav_box button[kind="secondary"] {{
    background: transparent !important;
    border: 1px solid transparent !important;
    box-shadow: none !important;
}}
.st-key-sb_nav_box button[kind="secondary"] p {{
    color: {UI_THEME['nav_inactive_fg']} !important;
    font-weight: 500 !important;
    font-size: 13.5px !important;
    margin: 0 !important;
}}
.st-key-sb_nav_box button[kind="secondary"]:hover {{
    background: rgba(96, 193, 229, 0.12) !important;
}}
.st-key-sb_nav_box button[kind="primary"] {{
    background: linear-gradient(90deg, #102A4C 0%, #005A9C 65%, #0D74B8 100%) !important;
    border: none !important;
    box-shadow: 0 3px 10px rgba(0, 90, 156, 0.24) !important;
}}
.st-key-sb_nav_box button[kind="primary"] p {{
    color: #FFFFFF !important;
    font-weight: 700 !important;
    font-size: 13.5px !important;
    margin: 0 !important;
}}

h1, h2, h3, h4, .stSubheader {{
    color: {UI_THEME['text_primary']} !important;
}}

section.main div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {UI_THEME['card_bg']} !important;
    border: 1px solid {UI_THEME['card_border']} !important;
    border-radius: 18px !important;
    padding: 14px 16px !important;
    box-shadow: {UI_THEME['card_shadow']} !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    margin-bottom: 12px;
}}
section.main div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    box-shadow: {UI_THEME['card_shadow_hover']} !important;
}}

.hero-header {{
    background: {UI_THEME['card_bg']};
    border: 1px solid {UI_THEME['card_border']};
    border-radius: 18px;
    padding: 16px 22px;
    margin-bottom: 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    box-shadow: {UI_THEME['card_shadow']};
}}
.hero-left {{
    display: flex;
    align-items: center;
    gap: 14px;
}}
.hero-emblem {{
    width: 46px;
    height: 46px;
    border-radius: 14px;
    background: linear-gradient(135deg, #1B365D 0%, #005A9C 65%, #60C1E5 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    color: #FFFFFF;
    box-shadow: 0 6px 14px rgba(0, 90, 156, 0.28);
}}
.hero-title {{
    font-size: 22px;
    font-weight: 800;
    color: {UI_THEME['text_primary']};
    margin: 0;
    letter-spacing: -0.3px;
}}
.hero-subtitle {{
    font-size: 13px;
    color: {UI_THEME['text_secondary']};
    margin-top: 2px;
}}
.hero-bar {{
    display: flex;
    gap: 4px;
    margin-top: 7px;
    width: 140px;
    height: 4px;
}}
.hero-bar span {{
    flex: 1;
    border-radius: 4px;
}}
.update-badge {{
    background: linear-gradient(135deg, rgba(0, 90, 156, 0.12) 0%, rgba(96, 193, 229, 0.22) 100%);
    border: 1px solid #60C1E5;
    color: {UI_THEME['text_primary']};
    padding: 7px 14px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    box-shadow: 0 3px 10px rgba(96, 193, 229, 0.16);
}}

@keyframes marquee {{
    0% {{ transform: translateX(100%); }}
    100% {{ transform: translateX(-100%); }}
}}
.marquee-container-tab1 {{
    width: 100%;
    overflow: hidden;
    white-space: nowrap;
    background: {UI_THEME['card_bg']};
    border: 1px solid {UI_THEME['card_border']};
    padding: 9px 0;
    border-radius: 14px;
    box-sizing: border-box;
    margin-bottom: 16px;
    box-shadow: {UI_THEME['card_shadow']};
}}
.marquee-text-tab1 {{
    display: inline-block;
    padding-left: 35%;
    animation: marquee 45s linear infinite;
    color: {'#A0E0EF' if IS_DARK else '#005A9C'};
    font-weight: 700;
    font-size: 13px;
}}

.kpi-card {{
    background: {UI_THEME['card_bg']};
    border: 1px solid {UI_THEME['card_border']};
    border-radius: 18px;
    padding: 15px 17px;
    margin-bottom: 10px;
    box-shadow: {UI_THEME['card_shadow']};
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    position: relative;
    overflow: hidden;
}}
.kpi-card:hover {{
    transform: translateY(-2px);
    box-shadow: {UI_THEME['card_shadow_hover']};
}}
.kpi-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
    gap: 6px;
}}
.kpi-label {{
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.45px;
    color: {UI_THEME['text_muted']};
}}
.kpi-pill {{
    font-size: 10px;
    font-weight: 800;
    padding: 3px 9px;
    border-radius: 999px;
    white-space: nowrap;
}}
.kpi-value {{
    font-size: 25px;
    font-weight: 800;
    color: {UI_THEME['text_primary']};
    line-height: 1.15;
    margin: 4px 0 6px 0;
}}
.kpi-sub {{
    font-size: 11.5px;
    color: {UI_THEME['text_secondary']};
    margin-bottom: 9px;
}}
.progress-track {{
    width: 100%;
    height: 7px;
    background-color: {UI_THEME['track_bg']};
    border-radius: 999px;
    overflow: hidden;
}}
.progress-fill {{
    height: 100%;
    border-radius: 999px;
}}

.section-banner {{
    background: {UI_THEME['banner_bg']};
    border: 1px solid {UI_THEME['card_border']};
    padding: 10px 16px;
    border-radius: 14px;
    font-size: 14.5px;
    font-weight: 800;
    color: {UI_THEME['text_primary']};
    margin: 12px 0;
    box-shadow: {UI_THEME['card_shadow']};
    display: flex;
    align-items: center;
    gap: 10px;
}}
.banner-accent-pill {{
    display: inline-block;
    width: 5px;
    height: 20px;
    border-radius: 999px;
    background: linear-gradient(180deg, #1B365D 0%, #005A9C 55%, #60C1E5 100%);
    flex-shrink: 0;
}}

.sla-legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    font-size: 12px;
    color: {UI_THEME['text_secondary']};
    background: {UI_THEME['card_solid']};
    border: 1px solid {UI_THEME['card_border']};
    padding: 7px 14px;
    border-radius: 12px;
    margin-bottom: 10px;
    box-shadow: 0 3px 10px rgba(27, 54, 93, 0.06);
}}
.kpi-ref-box {{
    background: {UI_THEME['card_solid']};
    border: 1px solid {UI_THEME['card_border']};
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 12px;
    color: {UI_THEME['text_secondary']};
    margin-bottom: 10px;
    box-shadow: 0 3px 10px rgba(27, 54, 93, 0.06);
}}

[data-testid="stExpander"] {{
    background: {UI_THEME['card_bg']} !important;
    border: 1px solid {UI_THEME['card_border']} !important;
    border-radius: 18px !important;
    box-shadow: {UI_THEME['card_shadow']} !important;
    overflow: hidden;
    margin-bottom: 12px;
}}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {{
    color: {UI_THEME['text_primary']} !important;
    font-weight: 700 !important;
}}

section.main .stButton > button[kind="secondary"],
section.main .stDownloadButton > button,
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button,
.st-key-sb_refresh_btn button {{
    background: {UI_THEME['card_solid']} !important;
    color: {UI_THEME['text_primary']} !important;
    border-radius: 8px !important;
    min-height: 36px !important;
    height: 36px !important;
    border: 1px solid {UI_THEME['card_border']} !important;
    box-shadow: 0 2px 6px rgba(27, 54, 93, 0.06) !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    transition: all 0.16s ease !important;
}}
section.main .stButton > button[kind="secondary"]:hover,
section.main .stDownloadButton > button:hover,
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button:hover,
.st-key-sb_refresh_btn button:hover {{
    border-color: #60C1E5 !important;
    transform: translateY(-1px);
}}

.dot-green {{ display:inline-block; width:10px; height:10px; background:#28a745; border-radius:3px; margin-right:5px; }}
.dot-yellow {{ display:inline-block; width:10px; height:10px; background:#ffc107; border-radius:3px; margin-right:5px; }}
.dot-red {{ display:inline-block; width:10px; height:10px; background:#dc3545; border-radius:3px; margin-right:5px; }}
.dot-blue {{ display:inline-block; width:10px; height:10px; background:#005A9C; border-radius:3px; margin-right:5px; }}
.dot-zero {{ display:inline-block; width:10px; height:10px; background:{UI_THEME['tbl_zero_bg']}; border:1px solid #64748B; border-radius:3px; margin-right:5px; }}
</style>""",
    unsafe_allow_html=True,
)

AGING_ORDER = ["H+0", "H+1", "H+2", "H+3", "H+4", "H+5", "H+6", "H+7", ">H+7"]
AGING_COLOR_MAP = {
    "H+0": "#005A9C",
    "H+1": "#60C1E5",
    "H+2": "#A0E0EF",
    "H+3": "#dc3545",
    "H+4": "#dc3545",
    "H+5": "#dc3545",
    "H+6": "#dc3545",
    "H+7": "#dc3545",
    ">H+7": "#1B365D",
}

LT_RUNNING_BUCKETS = [
    "H+0 jam 00:00-12:00",
    "H+0 jam 12:01-17:00",
    "H+0 jam 17:01-23:59",
    "H+1",
    "H+2",
    "H+3",
    "H+4",
    "H+5",
    "H+6",
    "H+7",
    ">H+7",
]

H0_BUCKETS = [
    "H+0 jam 00:00-12:00",
    "H+0 jam 12:01-17:00",
    "H+0 jam 17:01-23:59",
]

# =========================================================
# KONFIGURASI TARGET KPI TERPUSAT (DELIVERED & 1ST RUNSHEET)
# =========================================================
KPI_TARGETS_CONFIG = {
    "REG": {
        "Non COD": {
            "A": {"H+0": 95.0, "H+1": 98.0},
            "B": {"H+1": 95.0, "H+2": 98.0},
            "C": {"H+1": 95.0, "H+2": 98.0},
        },
        "COD": {
            "A": {"H+1": 90.0, "H+3": 95.0},
            "B": {"H+2": 90.0, "H+4": 95.0},
            "C": {"H+2": 90.0, "H+4": 95.0},
        },
    },
    "JTR": {
        "Non COD": {
            "A": {"H+0": 95.0, "H+1": 98.0},
            "B": {"H+1": 95.0, "H+2": 98.0},
            "C": {"H+2": 95.0, "H+3": 98.0},
        },
        "COD": {
            "A": {"H+1": 90.0, "H+3": 95.0},
            "B": {"H+2": 90.0, "H+4": 95.0},
            "C": {"H+2": 90.0, "H+4": 95.0},
        },
    },
    "CTC": {"H+0": 95.0, "H+1": 99.0},
    "YES": {"H+0": 95.0, "H+1": 99.0},
    # Target SLA Runsheet (1st Runsheet)
    "RUNSHEET_ENTRY": {"H+0": 100.0},
    "RUNSHEET_INBOUND": {"H+1": 100.0},
}

# =========================================================
# KLASIFIKASI KATEGORI ISI KIRIMAN (GOODS_DESCR)
# =========================================================
GOODS_CATEGORY_SQL = """
CASE
    WHEN GOODS_DESCR IS NULL OR TRIM(CAST(GOODS_DESCR AS VARCHAR)) IN ('', '-', '.', '0') THEN 'Lain-lain'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'DOCUMENT|DOKUMEN|DOC |^DOC$|SURAT|INVOICE|FAKTUR|KONTRAK|SERTIFIKAT|IJAZAH|PASPOR|PASSPORT|KTP|KK |STNK|BPKB|BUKU TABUNGAN|CEK|GIRO|KARTU KREDIT|ATM |DB NASABAH|ISSUE-|FILE|MAP |BERKAS|ARSIP|PAPER|RESI') THEN 'Dokumen'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'PAKAIAN|BAJU|KAOS|KEMEJA|BLOUSE|CELANA|JEANS|ROK|GAMIS|DRESS|JAKET|HOODIE|SWEATER|CARDIGAN|COAT|BLAZER|ROMPI|VEST|PIYAMA|DASTER|SWEATPANTS|LEGGING|JOGGER|SHORTS|KOLOR|DALAMAN|UNDERWEAR|BRA |BH |CD |BOXER|SINGLET|TUNIK|MUKENA|SARUNG|HIJAB|JILBAB|KERUDUNG|PASHMINA|KHIMAR|SEPATU|SANDAL|SLIPPER|SNEAKERS|BOOTS|HEELS|APPAREL|FASHION|CLOTHING|GARMENT|OUTFIT|SETELAN|ATASAN|BAWAHAN|OUTER|BUSANA|SERAGAM|JERSEY|BATIK|KNIT') THEN 'Pakaian'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'MAKANAN|MINUMAN|SNACK|KERIPIK|KRIPIK|KERUPUK|KRUPUK|BISKUIT|BISCUIT|ROTI|BREAD|KUE|CAKE|COOKIES|COKLAT|CHOCOLATE|PERMEN|CANDY|GULA|KOPI|COFFEE|TEH |TEA |SUSU|MILK|FORMULA|MADU|HONEY|SIRUP|SYRUP|JUS |JUICE|SARI |AIR MINERAL|SODA|MIE |NOODLE|RAMEN|PASTA|SPAGHETTI|BERAS|TEPUNG|FLOUR|BAKING|BUMBU|SAUS|SAUCE|KECAP|SAMBAL|MINYAK GORENG|MARGARIN|MENTEGA|BUTTER|KEJU|CHEESE|SELAI|KACANG|ALMOND|KURMA|BUAH|SAYUR|DAGING|AYAM|IKAN|SEAFOOD|FROZEN|SOSIS|NUGGET|BAKSO|ABON|RENDANG|DENDENG|TELUR|CEREAL|SEREAL|OAT|GRANOLA|WAFER|JELLY|PUDING|ES KRIM|ICE CREAM|KALDU|GARAM|MERICA|LADA|REMPAH|MPASI|BUBUR BAYI|CEMILAN|JAJAN|OLEH-OLEH|PANGAN|SEMBAKO|GROCERY|FOOD|DRINK|BEVERAGE|MATCHA|LATTE|CAPPUCCINO') THEN 'Makanan & Minuman'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'KOSMETIK|COSMETIC|SKINCARE|SKIN CARE|MAKEUP|MAKE UP|SUNSCREEN|SUNBLOCK|SPF|SERUM|TONER|MOISTURIZER|PELEMBAB|CREAM|KRIM|LOTION|BODY LOTION|SABUN|SOAP|SHAMPOO|SAMPO|CONDITIONER|MASKER WAJAH|SHEET MASK|LIPSTIK|LIPSTICK|LIP CREAM|LIP TINT|LIP BALM|LIP GLOSS|BEDAK|POWDER|FOUNDATION|CUSHION|CONCEALER|BLUSH|EYESHADOW|EYELINER|MASCARA|PENSIL ALIS|EYEBROW|PARFUM|PERFUME|EAU DE|FRAGRANCE|BODY MIST|DEODORANT|ROLL ON|MICELLAR|CLEANSER|FACIAL|SCRUB|PEELING|LULUR|ESSENCE|AMPOULE|POMADE|HAIR OIL|HAIR TONIC|HAIR MASK|CAT RAMBUT|PEWARNA RAMBUT|KUTEK|NAIL POLISH|PASTA GIGI|ODOL|MOUTHWASH|OBAT KUMUR|BODY WASH|SHOWER GEL|HAND CREAM|HAND SOAP|GLOW|WHITENING|ACNE|JERAWAT|ANTI AGING|BEAUTY|KAPAS WAJAH|BRUSH MAKEUP|SPONS MAKEUP') THEN 'Kosmetik'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'HANDPHONE|HP |SMARTPHONE|IPHONE|SAMSUNG|XIAOMI|OPPO|VIVO|REALME|LAPTOP|NOTEBOOK|KOMPUTER|PC |MONITOR|KEYBOARD|MOUSE|PRINTER|SCANNER|TV |TELEVISI|LED TV|SMART TV|AUDIO|SPEAKER|HEADSET|EARPHONE|TWS|AIRPODS|CHARGER|ADAPTOR|ADAPTER|KABEL DATA|POWERBANK|POWER BANK|BATERAI|BATTERY|KAMERA|CAMERA|CCTV|ROUTER|MODEM|WIFI|KIPAS|FAN |PENDINGIN|AC |AIR CONDITIONER|KULKAS|LEMARI ES|MESIN CUCI|BLENDER|MIXER|RICE COOKER|PENANAK NASI|MAGIC COM|OVEN|MICROWAVE|AIR FRYER|TOASTER|DISPENSER|SETRIKA|VACUUM|VACUM|HAIR DRYER|CATOKAN|LAMPU|BOHLAM|LED |SENTER|LISTRIK|STOP KONTAK|SAKLAR|STABILIZER|UPS|MESIN JAHIT|BOR |GERINDA|SOLDER|ELEKTRONIK|ELECTRONIC|GADGET|TABLET|IPAD|SMARTWATCH|FLASHDISK|FLASHDRIVE|SSD|HARDDISK|MOTHERBOARD|PROCESSOR|VGA|MICROPHONE|PROYEKTOR|PROJECTOR|KALKULATOR|TIMBANGAN DIGITAL|POMPA AIR|WATER HEATER|KOMPOR LISTRIK|KOMPOR INDUKSI|HUMIDIFIER|DIFFUSER|PURIFIER') THEN 'Elektronik'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'FURNITURE|LEMARI|KABINET|KURSI|BANGKU|MEJA|RAK |KASUR|MATRAS|BANTAL|GULING|SPREI|BEDCOVER|SELIMUT|KARPET|TIKAR|KESET|TIRAI|GORDEN|WALLPAPER|STIKER DINDING|DEKORASI|PERABOT|RUMAH TANGGA|PERLENGKAPAN DAPUR|PERANGKAT DAPUR|PERALATAN DAPUR|DAPUR|PANCI|WAJAN|TEFLON|KUALI|PIRING|MANGKOK|MANGKUK|GELAS|CANGKIR|MUG|TUMBLER|BOTOL MINUM|TERMOS|SENDOK|GARPU|PISAU|TALENAN|TEMPAT PENYIMPANAN|TOPLES|LUNCH BOX|KOTAK MAKAN|KERANJANG|LAUNDRY|ORGANIZER|BOX |CONTAINER|EMBER|GAYUNG|BASKOM|SAPU|PEL |MOP |SIKAT|KEMOCENG|TEMPAT SAMPAH|TISU|TISSUE|DETERGEN|DETERJEN|PEWANGI|PEMBERSIH|CAIRAN CUCI|JEMURAN|TALI JEMURAN|HANGER|GANTUNGAN BAJU|PENJEPIT|PAPAN SETRIKA|HANDUK|KAMAR MANDI|KAMAR TIDUR|SHOWER|KRAN|SELANG|GALON|DUPA|PENGUSIR NYAMUK|KAMPER|PENGHARUM RUANGAN|LILIN|ASBAK|VAS BUNGA|JAM DINDING|CERMIN|KACA|PINTU|JENDELA|GEMBOK|KUNCI|PERAWATAN RUMAH|PERALATAN MAKAN|KOMPOR GAS|REGULATOR|GAS ') THEN 'Peralatan Rumah Tangga'
    WHEN REGEXP_MATCHES(UPPER(CAST(GOODS_DESCR AS VARCHAR)), 'AKSESORIS|AKSESORI|ACCESSORIES|ACCESSORY|CINCIN|KALUNG|GELANG|ANTING|BROS|PERHIASAN|JEWELRY|EMAS|PERAK|TITANIUM|JAM TANGAN|WATCH|KACAMATA|SUNGLASSES|TOPI|CAP |HAT |SYAL|SCARF|IKAT PINGGANG|BELT|GESPER|DASI|DOMPET|WALLET|CARD HOLDER|TAS |BAG |RANSEL|BACKPACK|SLING BAG|TOTE BAG|CLUTCH|POUCH|KOPER|LUGGAGE|GANTUNGAN KUNCI|KEYCHAIN|BANDO|JEPIT RAMBUT|IKAT RAMBUT|SCRUNCHIE|PITA|CASING|CASE HP|SOFTCASE|HARDCASE|TEMPERED GLASS|ANTI GORES|SCREEN GUARD|STRAP|TALI JAM|TALI HP|LANYARD|PHONE HOLDER|STAND HP|RING LIGHT|TONGSIS|TRIPOD|SARUNG TANGAN|KAOS KAKI|SOCKS|MANSET|CIPUT|PIN |EMBLEM|BADGE|STIKER|STICKER|DECAL|GANTUNGAN') THEN 'Aksesoris'
    ELSE 'Lain-lain'
END
"""

EXEC_PASSWORD = (
    st.secrets.get("SUMMARY_EXEC_PASS", "MXG125")
    if hasattr(st, "secrets")
    else "MXG125"
)


# =========================================================
# ENGINE DUCKDB TERPUSAT & HEMAT RAM
# =========================================================
@st.cache_resource
def get_duckdb_con():
    con = duckdb.connect(database=":memory:", read_only=False)
    con.execute("SET memory_limit='512MB';")
    con.execute("SET threads=2;")
    return con


def ensure_view():
    con = get_duckdb_con()
    con.execute(
        f"CREATE OR REPLACE VIEW v_inbound AS SELECT * FROM read_parquet('{LOCAL_PARQUET_PATH}')"
    )
    return con


@st.cache_data(ttl=3600, show_spinner=False)
def run_query(sql_query):
    con = ensure_view()
    return con.execute(sql_query).fetchdf()


def download_file_from_drive(service, folder_id, file_name, local_path):
    try:
        query = (
            f"'{folder_id}' in parents and name = '{file_name}' and trashed = false"
        )
        results = service.files().list(q=query, fields="files(id, name)").execute()
        items = results.get("files", [])
        if not items:
            return False
        file_id = items[0]["id"]
        request = service.files().get_media(fileId=file_id)
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        with open(local_path, "wb") as f:
            f.write(fh.getvalue())
        return True
    except Exception:
        return False


@st.cache_resource
def sync_parquet_from_gdrive():
    with st.spinner("🔄 Mengunduh file database terbaru..."):
        try:
            service = get_drive_service()
            return download_file_from_drive(
                service,
                TARGET_GDRIVE_FOLDER_ID,
                OUTPUT_PARQUET_NAME,
                LOCAL_PARQUET_PATH,
            )
        except Exception as e:
            st.error(f"Kesalahan GDrive: {e}")
            return False


def render_section_banner(text_html):
    return (
        f'<div class="section-banner">'
        f'<span class="banner-accent-pill"></span>'
        f"<span>{text_html}</span>"
        f"</div>"
    )


def render_kpi_card(
    title,
    value_str,
    sub_str,
    accent_color="#005A9C",
    pill_text=None,
    progress_pct=None,
    value_color=None,
    pill_color=None,
):
    pct_clamped = (
        max(0.0, min(100.0, float(progress_pct)))
        if progress_pct is not None
        else 0.0
    )
    resolved_val_color = value_color if value_color else UI_THEME["text_primary"]
    if pill_color:
        p_text_color = pill_color
    else:
        p_text_color = (
            "#A0E0EF"
            if IS_DARK and accent_color in ("#1B365D", "#005A9C", "#60C1E5")
            else accent_color
        )
    pill_html = (
        f'<span class="kpi-pill" style="background:{accent_color}22; color:{p_text_color}; border:1px solid {accent_color}66;">{pill_text}</span>'
        if pill_text
        else ""
    )
    bar_html = (
        f'<div class="progress-track"><div class="progress-fill" style="width:{pct_clamped:.1f}%; background:linear-gradient(90deg, {accent_color}, #60C1E5);"></div></div>'
        if progress_pct is not None
        else ""
    )
    return (
        f'<div class="kpi-card">'
        f'<div style="position:absolute;top:0;left:0;right:0;height:4px;background:{accent_color};"></div>'
        f'<div class="kpi-top"><span class="kpi-label">{title}</span>{pill_html}</div>'
        f'<div class="kpi-value" style="color:{resolved_val_color};">{value_str}</div>'
        f'<div class="kpi-sub">{sub_str}</div>'
        f"{bar_html}"
        f"</div>"
    )


def get_kpi_status_visual(actual_pct, target_pct):
    diff = actual_pct - target_pct
    if actual_pct >= target_pct:
        return (
            "#28a745",
            f"ON TARGET ({diff:+.2f}%)",
            "#4ade80" if IS_DARK else "#15803d",
        )
    elif actual_pct >= (target_pct - 5.0):
        return (
            "#ffc107",
            f"WARNING ({diff:+.2f}%)",
            "#facc15" if IS_DARK else "#b45309",
        )
    else:
        return (
            "#dc3545",
            f"BELOW ({diff:+.2f}%)",
            "#f87171" if IS_DARK else "#b91c1c",
        )


def get_kpi_targets_for_row(
    mode, zona_code, pay_mode="Non COD", service_group="REG", svc_display="All"
):
    z = str(zona_code).strip().upper()
    if z not in ("A", "B", "C"):
        z = "B"

    if mode in ("RUNSHEET_ENTRY", "RUNSHEET_INBOUND"):
        if svc_display in ("YES", "CTC"):
            raw_t = {"H+0": 100.0}
        else:
            raw_t = {"H+1": 100.0}
    elif mode in ("CTC", "YES"):
        raw_t = KPI_TARGETS_CONFIG[mode]
    else:
        svc_key = "JTR" if service_group == "JTR" else "REG"
        pay_key = "COD" if pay_mode == "COD" else "Non COD"
        raw_t = KPI_TARGETS_CONFIG[svc_key][pay_key][z]

    expanded_targets = {}
    for k, v in raw_t.items():
        if k == "H+0":
            for hb in H0_BUCKETS:
                expanded_targets[hb] = v
        else:
            expanded_targets[k] = v
    return expanded_targets


def get_final_milestone_info(
    mode, zona_code, pay_mode="Non COD", service_group="REG", svc_display="REG"
):
    z = str(zona_code).strip().upper()
    if z not in ("A", "B", "C"):
        z = "B"

    if mode in ("CTC", "YES"):
        raw_t = KPI_TARGETS_CONFIG[mode]
        prefix = mode
    elif mode in ("RUNSHEET_ENTRY", "RUNSHEET_INBOUND"):
        if svc_display in ("YES", "CTC"):
            raw_t = {"H+0": 100.0}
        else:
            raw_t = {"H+1": 100.0}
        svc_lbl = "All Service" if svc_display == "All" else svc_display
        pay_lbl = f" {pay_mode}" if pay_mode in ("Non COD", "COD") else ""
        prefix = f"{svc_lbl}{pay_lbl}"
    else:
        svc_key = "JTR" if service_group == "JTR" else "REG"
        pay_key = "COD" if pay_mode == "COD" else "Non COD"
        raw_t = KPI_TARGETS_CONFIG[svc_key][pay_key][z]
        svc_lbl = "REG & JTR" if svc_display == "All" else svc_key
        pay_lbl = pay_mode if pay_mode in ("Non COD", "COD") else "All"
        prefix = f"{svc_lbl} {pay_lbl}"

    last_bucket_label = list(raw_t.keys())[-1]
    last_target = float(raw_t[last_bucket_label])
    legend_name = f"{prefix}: Zona {z} {last_bucket_label}:{int(last_target)}%"
    last_bucket = "H+0 jam 17:01-23:59" if last_bucket_label == "H+0" else last_bucket_label
    return last_bucket, last_target, legend_name


def evaluate_kpi_cell_style(val_pct, bucket_name, targets_dict, is_parent_row=False):
    if pd.isna(val_pct):
        return (
            PALETTE["navy"] if is_parent_row else UI_THEME["tbl_zero_bg"],
            UI_THEME["tbl_zero_fg"],
        )

    final_target = max(targets_dict.values()) if targets_dict else 95.0
    target_indices = [
        LT_RUNNING_BUCKETS.index(k)
        for k in targets_dict.keys()
        if k in LT_RUNNING_BUCKETS
    ]
    max_target_idx = max(target_indices) if target_indices else 3
    curr_idx = (
        LT_RUNNING_BUCKETS.index(bucket_name)
        if bucket_name in LT_RUNNING_BUCKETS
        else max_target_idx + 1
    )

    if bucket_name in targets_dict:
        tgt = targets_dict[bucket_name]
        if val_pct >= tgt:
            return ("#15803d" if is_parent_row else "#28a745", "#ffffff")
        elif val_pct >= (tgt - 5.0):
            return (
                "#b45309" if is_parent_row else "#ffc107",
                "#ffffff" if is_parent_row else "#000000",
            )
        else:
            return ("#991b1b" if is_parent_row else "#dc3545", "#ffffff")
    elif curr_idx < max_target_idx:
        next_targets = [
            targets_dict[LT_RUNNING_BUCKETS[i]]
            for i in range(curr_idx + 1, max_target_idx + 1)
            if LT_RUNNING_BUCKETS[i] in targets_dict
        ]
        next_tgt = next_targets[0] if next_targets else final_target
        if val_pct >= next_tgt:
            return ("#15803d" if is_parent_row else "#28a745", "#ffffff")
        elif val_pct >= (next_tgt - 10.0):
            return (
                "#b45309" if is_parent_row else "#ffc107",
                "#ffffff" if is_parent_row else "#000000",
            )
        else:
            return ("#7f1d1d" if is_parent_row else "#991b1b", "#fecaca")
    else:
        if val_pct >= final_target:
            return ("#1B365D" if is_parent_row else "#005A9C", "#ffffff")
        elif val_pct >= (final_target - 5.0):
            return (
                "#b45309" if is_parent_row else "#ffc107",
                "#ffffff" if is_parent_row else "#000000",
            )
        else:
            return ("#991b1b" if is_parent_row else "#dc3545", "#ffffff")


# =========================================================
# DOWNLOAD & VALIDASI DATA PARQUET
# =========================================================
if not os.path.exists(LOCAL_PARQUET_PATH):
    if not sync_parquet_from_gdrive():
        st.error("File database tidak dapat diunduh. Silakan cek koneksi/GDrive.")
        st.stop()


try:
    schema_cols = (
        ensure_view().execute("DESCRIBE v_inbound").fetchdf()["column_name"].tolist()
    )
    has_new_schema = all(
        col in schema_cols
        for col in ["Type_Shipment", "lt_inbound_bucket", "lt_entry_bucket"]
    )
    has_runsheet_lt_schema = all(
        col in schema_cols
        for col in [
            "lt_entry_1st_runsheet_bucket",
            "lt_inbound_1st_runsheet_bucket",
        ]
    )
    has_goods_descr = "GOODS_DESCR" in schema_cols
    has_shipper_addr_consignee = all(
        col in schema_cols
        for col in ["SHIPPER_NAME", "ADDR1", "CONSIGNEE_NAME"]
    )
    extra_party_cols_sql = (
        "SHIPPER_NAME, ADDR1, CONSIGNEE_NAME, "
        if has_shipper_addr_consignee
        else ""
    )

    @st.cache_data(ttl=3600, show_spinner=False)
    def get_filter_options(schema_ready):
        con = ensure_view()
        locs = (
            con.execute(
                "SELECT DISTINCT LAST_LOCATION FROM v_inbound WHERE LAST_LOCATION IS NOT NULL ORDER BY 1"
            )
            .fetchdf()["LAST_LOCATION"]
            .tolist()
        )
        cab = (
            con.execute(
                "SELECT DISTINCT Cabang FROM v_inbound WHERE Cabang IS NOT NULL ORDER BY 1"
            )
            .fetchdf()["Cabang"]
            .tolist()
        )
        zon = (
            con.execute(
                "SELECT DISTINCT Zona FROM v_inbound WHERE Zona IS NOT NULL AND UPPER(TRIM(Zona)) != 'D' ORDER BY 1"
            )
            .fetchdf()["Zona"]
            .tolist()
        )
        kec = (
            con.execute(
                "SELECT DISTINCT Kecamatan FROM v_inbound WHERE Kecamatan IS NOT NULL ORDER BY 1"
            )
            .fetchdf()["Kecamatan"]
            .tolist()
        )
        stat = (
            con.execute(
                "SELECT DISTINCT Status_Shipment FROM v_inbound WHERE Status_Shipment IS NOT NULL ORDER BY 1"
            )
            .fetchdf()["Status_Shipment"]
            .tolist()
        )
        hrs = (
            con.execute(
                "SELECT DISTINCT HRS FROM v_inbound WHERE HRS IS NOT NULL ORDER BY 1"
            )
            .fetchdf()["HRS"]
            .tolist()
        )
        types = (
            con.execute(
                "SELECT DISTINCT Type_Shipment FROM v_inbound WHERE Type_Shipment IS NOT NULL ORDER BY 1"
            )
            .fetchdf()["Type_Shipment"]
            .tolist()
            if schema_ready
            else []
        )

        minmax = con.execute(
            """
            SELECT MIN(TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')), MAX(TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')) 
            FROM v_inbound WHERE Last_Inbound IS NOT NULL AND Last_Inbound != '-'
            """
        ).fetchdf()

        return locs, cab, zon, kec, stat, hrs, types, minmax

    (
        unique_locations,
        unique_cabang_db,
        unique_zona,
        unique_kecamatan,
        unique_status,
        unique_hrs,
        unique_type_shipment,
        min_max_date,
    ) = get_filter_options(has_new_schema)

    allowed_cabang_list = [
        "Malang",
        "Batu",
        "Blitar",
        "Kepanjen",
        "Bululawang",
        "Turen",
    ]
    unique_cabang = [
        c
        for c in unique_cabang_db
        if any(
            allowed.lower() == str(c).strip().lower()
            for allowed in allowed_cabang_list
        )
    ]

    default_end = (
        min_max_date.iloc[0, 1].date()
        if not min_max_date.empty and pd.notnull(min_max_date.iloc[0, 1])
        else datetime.date.today()
    )
    default_start = default_end - datetime.timedelta(days=30)

    with st.sidebar:
        enable_date_filter = st.checkbox(
            "Aktifkan Filter Rentang Tanggal",
            value=False,
            key="chk_sidebar_date_filter",
        )
        date_range = (
            st.date_input(
                "Pilih Rentang Tanggal:",
                value=(default_start, default_end),
                label_visibility="collapsed",
            )
            if enable_date_filter
            else None
        )

        with st.form("filter_form"):
            chosen_loc = st.multiselect(
                "Filter Last Location",
                unique_locations,
                placeholder="Filter Last Location",
                label_visibility="collapsed",
            )
            chosen_cabang = st.multiselect(
                "Filter Cabang",
                unique_cabang,
                placeholder="Filter Cabang",
                label_visibility="collapsed",
            )
            chosen_zona = st.multiselect(
                "Filter Zona (QCE)",
                unique_zona,
                placeholder="Filter Zona (QCE)",
                label_visibility="collapsed",
            )
            chosen_kecamatan = st.multiselect(
                "Filter Kecamatan",
                unique_kecamatan,
                placeholder="Filter Kecamatan",
                label_visibility="collapsed",
            )
            chosen_status = st.multiselect(
                "Filter Shipment Status",
                unique_status,
                placeholder="Filter Shipment Status",
                label_visibility="collapsed",
            )
            chosen_hrs = st.multiselect(
                "Filter Status HRS",
                unique_hrs,
                placeholder="Filter Status HRS",
                label_visibility="collapsed",
            )
            chosen_type = (
                st.multiselect(
                    "Filter Type Shipment",
                    unique_type_shipment,
                    placeholder="Filter Type Shipment",
                    label_visibility="collapsed",
                )
                if has_new_schema
                else []
            )
            service_group_options = ["YES", "CTC", "REG", "JTR", "TRC", "CML"]
            chosen_service_group = st.multiselect(
                "Filter Group Service",
                service_group_options,
                placeholder="Filter Group Service",
                label_visibility="collapsed",
            )
            goods_category_options = [
                "Dokumen",
                "Pakaian",
                "Makanan & Minuman",
                "Kosmetik",
                "Elektronik",
                "Peralatan Rumah Tangga",
                "Aksesoris",
                "Lain-lain",
            ]
            chosen_goods_category = (
                st.multiselect(
                    "Filter Jenis Isi Kiriman",
                    goods_category_options,
                    placeholder="Filter Jenis Isi Kiriman",
                    label_visibility="collapsed",
                )
                if has_goods_descr
                else []
            )

            submit_filter = st.form_submit_button(
                "🚀 Terapkan Filter", use_container_width=True
            )

        with st.container(key="sb_refresh_btn"):
            if st.button(
                "🔄 Refresh & Tarik Data Terbaru",
                key="btn_refresh_bottom",
                use_container_width=True,
            ):
                st.cache_resource.clear()
                st.cache_data.clear()
                if os.path.exists(LOCAL_PARQUET_PATH):
                    os.remove(LOCAL_PARQUET_PATH)
                gc.collect()
                st.success("Cache dibersihkan! Mengunduh file terbaru...")
                st.rerun()

    def build_in_clause(column_name, selected_list):
        if not selected_list:
            return None
        formatted_items = [
            f"'{str(item).replace(chr(39), chr(39)*2)}'" for item in selected_list
        ]
        return f"{column_name} IN ({', '.join(formatted_items)})"

    def build_service_group_clause(selected_groups):
        if not selected_groups:
            return None
        conditions = []
        for grp in selected_groups:
            clean_grp = str(grp).strip().upper().replace("'", "''")
            conditions.append(f"UPPER(COALESCE(SERVICE, '')) LIKE '%{clean_grp}%'")
        return f"({' OR '.join(conditions)})"

    where_clauses_general_no_goods = []
    if date_range and isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = date_range
        where_clauses_general_no_goods.append(
            f"CAST(TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M') AS DATE) BETWEEN '{start_d}' AND '{end_d}'"
        )

    if chosen_loc:
        where_clauses_general_no_goods.append(build_in_clause("LAST_LOCATION", chosen_loc))
    if chosen_cabang:
        where_clauses_general_no_goods.append(build_in_clause("Cabang", chosen_cabang))
    if chosen_zona:
        where_clauses_general_no_goods.append(build_in_clause("Zona", chosen_zona))
    if chosen_kecamatan:
        where_clauses_general_no_goods.append(build_in_clause("Kecamatan", chosen_kecamatan))
    if chosen_hrs:
        where_clauses_general_no_goods.append(build_in_clause("HRS", chosen_hrs))
    if chosen_type and has_new_schema:
        where_clauses_general_no_goods.append(build_in_clause("Type_Shipment", chosen_type))
    if chosen_service_group:
        where_clauses_general_no_goods.append(build_service_group_clause(chosen_service_group))

    where_clauses_general = list(where_clauses_general_no_goods)
    if chosen_goods_category and has_goods_descr:
        formatted_goods = ", ".join(
            [f"'{str(g).replace(chr(39), chr(39)*2)}'" for g in chosen_goods_category]
        )
        where_clauses_general.append(f"({GOODS_CATEGORY_SQL}) IN ({formatted_goods})")

    where_clauses_full = list(where_clauses_general)
    where_clauses_full_no_goods = list(where_clauses_general_no_goods)
    if chosen_status:
        status_in = build_in_clause("Status_Shipment", chosen_status)
        where_clauses_full.append(status_in)
        where_clauses_full_no_goods.append(status_in)

    where_sql = (
        "WHERE " + " AND ".join(where_clauses_full)
        if where_clauses_full
        else "WHERE 1=1"
    )
    where_sql_no_goods = (
        "WHERE " + " AND ".join(where_clauses_full_no_goods)
        if where_clauses_full_no_goods
        else "WHERE 1=1"
    )
    where_sql_trend = (
        "WHERE " + " AND ".join(where_clauses_general)
        if where_clauses_general
        else "WHERE 1=1"
    )

    max_date_df = run_query(
        """
        SELECT MAX(COALESCE(
            TRY_STRPTIME(TGL_TARIK_REPORT, '%m/%d/%Y %H:%M'), 
            TRY_STRPTIME(TGL_TARIK_REPORT, '%m/%d/%Y %H:%M:%S'), 
            TRY_STRPTIME(TGL_TARIK_REPORT, '%d-%b-%Y %H:%M'), 
            TRY_CAST(TGL_TARIK_REPORT AS TIMESTAMP)
        )) as max_dt FROM v_inbound
        """
    )
    max_date = max_date_df["max_dt"][0] if not max_date_df.empty else None
    formatted_date = (
        pd.to_datetime(max_date).strftime("%d %b %Y %H:%M")
        if pd.notnull(max_date)
        else "Waktu pembaruan tidak tersedia"
    )

    active_page_badge = (
        "MAIN DASHBOARD" if active_menu == "Main Dashboard" else "EXECUTIVE SUMMARY"
    )
    badge_accent = PALETTE["cyan"] if IS_DARK else PALETTE["blue"]

    st.markdown(
        f'<div class="hero-header">'
        f'<div class="hero-left">'
        f'<div class="hero-emblem">🚚</div>'
        f"<div>"
        f'<div class="hero-title">Dashboard Inbound 2026 &bull; <span style="color:{badge_accent};">{active_page_badge}</span></div>'
        f'<div class="hero-subtitle">Monitoring SLA Runsheet, UnInbound, &amp; Kepatuhan HRS Real-Time</div>'
        f'<div class="hero-bar">'
        f'<span style="background:{PALETTE["navy"]};"></span>'
        f'<span style="background:{PALETTE["blue"]};"></span>'
        f'<span style="background:{PALETTE["cyan"]};"></span>'
        f'<span style="background:{PALETTE["aqua"]};"></span>'
        f"</div>"
        f"</div>"
        f"</div>"
        f'<div class="update-badge">🕒 Last Update: {formatted_date}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    if not has_new_schema or not has_runsheet_lt_schema:
        st.warning(
            "⚠️ File Parquet saat ini belum memiliki kolom `DATE_1ST_ATTEMPT` / `lt_inbound_1st_runsheet_bucket`. "
            "Jalankan ulang `convert_to_parquet_2.py` lalu klik **🔄 Refresh & Tarik Data Terbaru** di sidebar."
        )

    # =========================================================
    # MENU 1: MAIN DASHBOARD
    # =========================================================
    if active_menu == "Main Dashboard":
        with st.spinner("⏳ Memuat Main Dashboard..."):
            unrunsheet_status_clause = (
                ""
                if chosen_status
                else "AND Status_Shipment IN ('UnRunsheet', 'UnRunsheet with PRA')"
            )

            top_kec_df = run_query(
                f"""
                SELECT Kecamatan, COUNT(DISTINCT AWB) as total 
                FROM v_inbound {where_sql} {unrunsheet_status_clause}
                GROUP BY Kecamatan ORDER BY total DESC LIMIT 5
                """
            )
            top_kecamatan_str = (
                " &nbsp;&nbsp;&bull;&nbsp;&nbsp; ".join(
                    [
                        f"{row.Kecamatan} ({row.total:,} AWB)"
                        for _, row in top_kec_df.iterrows()
                    ]
                )
                or "Tidak ada UnRunsheet"
            )

            st.markdown(
                f'<div class="marquee-container-tab1">'
                f'<div class="marquee-text-tab1">🔥 TOP 5 UNRUNSHEET: &nbsp;&nbsp;{top_kecamatan_str}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )

            if "active_view" not in st.session_state:
                st.session_state.active_view = "UnRunsheet"
            if "active_card_filter" not in st.session_state:
                st.session_state.active_card_filter = None
            if "selected_aging_card" not in st.session_state:
                st.session_state.selected_aging_card = None

            metrics_res = run_query(
                f"""
                SELECT 
                    COUNT(DISTINCT AWB) AS total_awb,
                    COUNT(DISTINCT CASE WHEN Status_Shipment = 'UnInbound' THEN AWB END) AS total_uninbound,
                    COUNT(DISTINCT CASE WHEN Status_Shipment IN ('UnRunsheet', 'UnRunsheet with PRA') THEN AWB END) AS total_unrunsheet,
                    COUNT(DISTINCT CASE WHEN Status_Shipment = 'UnRunsheet with PRA' THEN AWB END) AS total_unrunsheet_pra,
                    COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') THEN AWB END) AS total_success,
                    COUNT(DISTINCT CASE WHEN Status_Shipment = 'SUCCESS RETURN SHIPPER' THEN AWB END) AS total_return,
                    COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' THEN AWB END) AS total_undel,
                    COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' THEN AWB END) AS total_success_unhrs,
                    COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' THEN AWB END) AS total_undel_unhrs
                FROM v_inbound {where_sql}
                """
            )

            r_m = metrics_res.iloc[0]
            total_awb = int(r_m["total_awb"] or 0)
            total_uninbound = int(r_m["total_uninbound"] or 0)
            total_unrunsheet = int(r_m["total_unrunsheet"] or 0)
            total_unrunsheet_pra = int(r_m["total_unrunsheet_pra"] or 0)
            total_success = int(r_m["total_success"] or 0)
            total_return = int(r_m["total_return"] or 0)
            total_success_unhrs = int(r_m["total_success_unhrs"] or 0)
            total_undel_unhrs = int(r_m["total_undel_unhrs"] or 0)

            success_rate = (total_success / total_awb * 100.0) if total_awb > 0 else 0.0
            return_rate = (total_return / total_awb * 100.0) if total_awb > 0 else 0.0
            unrunsheet_rate = (
                (total_unrunsheet / total_awb * 100.0) if total_awb > 0 else 0.0
            )
            uninbound_rate = (
                (total_uninbound / total_awb * 100.0) if total_awb > 0 else 0.0
            )
            pra_share = (
                (total_unrunsheet_pra / total_unrunsheet * 100.0)
                if total_unrunsheet > 0
                else 0.0
            )

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(
                    render_kpi_card(
                        "📦 Total Inbound AWB",
                        f"{total_awb:,}",
                        f"Success: <b>{success_rate:.1f}%</b> &nbsp;|&nbsp; Return: <b>{return_rate:.1f}%</b>",
                        accent_color=PALETTE["blue"],
                        pill_text=f"SR {success_rate:.1f}%",
                        progress_pct=success_rate,
                    ),
                    unsafe_allow_html=True,
                )
            with c2:
                st.markdown(
                    render_kpi_card(
                        "⚠️ UnInbound",
                        f"{total_uninbound:,}",
                        f"Porsi dari Total AWB: <b>{uninbound_rate:.2f}%</b>",
                        accent_color=PALETTE["cyan"] if total_uninbound > 0 else "#28a745",
                        pill_text="PENDING INBOUND",
                        progress_pct=min(uninbound_rate * 5, 100),
                    ),
                    unsafe_allow_html=True,
                )
                if st.button(
                    "🔍 Drilldown UnInbound",
                    key="btn_uninbound",
                    use_container_width=True,
                ):
                    st.session_state.active_view = "UnInbound"
                    st.session_state.active_card_filter = "UnInbound"
                    st.rerun()
            with c3:
                st.markdown(
                    render_kpi_card(
                        "🚨 Total UnRunsheet",
                        f"{total_unrunsheet:,}",
                        f"Rasio UnRunsheet: <b>{unrunsheet_rate:.2f}%</b> dari Total AWB",
                        accent_color="#dc3545" if total_unrunsheet > 0 else "#28a745",
                        pill_text="ACTION NEEDED",
                        progress_pct=min(unrunsheet_rate * 4, 100),
                    ),
                    unsafe_allow_html=True,
                )
                if st.button(
                    "🔍 Drilldown UnRunsheet",
                    key="btn_unrunsheet",
                    use_container_width=True,
                ):
                    st.session_state.active_view = "UnRunsheet"
                    st.session_state.active_card_filter = "Total UnRunsheet"
                    st.rerun()
            with c4:
                st.markdown(
                    render_kpi_card(
                        "🚚 UnRunsheet with PRA",
                        f"{total_unrunsheet_pra:,}",
                        f"Kontribusi: <b>{pra_share:.1f}%</b> dari Total UnRunsheet",
                        accent_color=PALETTE["navy"] if not IS_DARK else PALETTE["aqua"],
                        pill_text="PRA STATUS",
                        progress_pct=pra_share,
                    ),
                    unsafe_allow_html=True,
                )
                if st.button(
                    "🔍 Drilldown UnRunsheet PRA",
                    key="btn_unrunsheet_pra",
                    use_container_width=True,
                ):
                    st.session_state.active_view = "UnRunsheet PRA"
                    st.session_state.active_card_filter = "UnRunsheet with PRA"
                    st.rerun()

            col_m1, col_m2 = st.columns(2)
            with col_m1:
                st.markdown(
                    render_kpi_card(
                        "⚠️ Audit POD: Success UnHRS (MXG)",
                        f"{total_success_unhrs:,} AWB",
                        "Shipment Success/Return yang belum ter-closing HRS",
                        accent_color=PALETTE["blue"],
                        pill_text="UNCLOSED HRS",
                    ),
                    unsafe_allow_html=True,
                )
                if st.button(
                    "📋 Buka Detail Success UnHRS",
                    key="btn_success_unhrs",
                    use_container_width=True,
                ):
                    st.session_state.active_card_filter = "Success UnHRS"
                    st.rerun()
            with col_m2:
                st.markdown(
                    render_kpi_card(
                        "❌ Audit POD: Undel UnHRS (MXG)",
                        f"{total_undel_unhrs:,} AWB",
                        "Shipment Undelivery yang belum ter-closing HRS",
                        accent_color="#dc3545",
                        pill_text="UNCLOSED UNDEL",
                    ),
                    unsafe_allow_html=True,
                )
                if st.button(
                    "📋 Buka Detail Undel UnHRS",
                    key="btn_undel_unhrs",
                    use_container_width=True,
                ):
                    st.session_state.active_card_filter = "Undel UnHRS"
                    st.rerun()

            if st.session_state.active_card_filter:
                card_title = st.session_state.active_card_filter
                with st.expander(
                    f"📋 Detail AWB — Filter Aktif: [{card_title}]", expanded=True
                ):
                    if card_title == "Success UnHRS":
                        card_query_filter = "Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%'"
                    elif card_title == "Undel UnHRS":
                        card_query_filter = "Status_Shipment = 'UNDELIVERY' AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%'"
                    elif card_title == "Total UnRunsheet":
                        card_query_filter = (
                            "Status_Shipment IN ('UnRunsheet', 'UnRunsheet with PRA')"
                        )
                    elif card_title == "UnRunsheet with PRA":
                        card_query_filter = "Status_Shipment = 'UnRunsheet with PRA'"
                    elif card_title == "UnInbound":
                        card_query_filter = "Status_Shipment = 'UnInbound'"
                    else:
                        card_query_filter = "1=1"

                    type_col_sql = "Type_Shipment, " if has_new_schema else ""
                    df_card_detail_full = run_query(
                        f"""
                        SELECT AWB, {type_col_sql}Last_Inbound, TGL_UPDATE_STATUS_POD, RUNSHEET_NO, payment_type, age_days AS "Aging (Hari)", LAST_LOCATION, Cabang, Zona, Kecamatan, SERVICE, Status_Shipment, HRS, {extra_party_cols_sql}RUNSHEET_COURIER_NAME
                        FROM v_inbound {where_sql} AND {card_query_filter}
                        ORDER BY age_days DESC
                        """
                    )

                    if not df_card_detail_full.empty:
                        st.dataframe(
                            df_card_detail_full.head(200),
                            use_container_width=True,
                            height=290,
                        )
                        st.caption(
                            f"ℹ️ Menampilkan 200 baris teratas di layar (hemat RAM). Total data: **{len(df_card_detail_full):,} AWB**."
                        )
                        c_dl, c_rst = st.columns([3, 1])
                        with c_dl:
                            st.download_button(
                                label=f"📥 Download CSV Lengkap [{card_title}] ({len(df_card_detail_full):,} AWB)",
                                data=df_card_detail_full.to_csv(index=False).encode(
                                    "utf-8"
                                ),
                                file_name=f"Detail_{card_title}_Full.csv",
                                mime="text/csv",
                                use_container_width=True,
                            )
                        with c_rst:
                            if st.button(
                                "✖ Tutup Filter", use_container_width=True
                            ):
                                st.session_state.active_card_filter = None
                                gc.collect()
                                st.rerun()
                    else:
                        st.info("Tidak ada data untuk kategori ini.")

            st.markdown("---")
            view_choice = st.radio(
                "📌 Mode Visualisasi Operasional:",
                ["📊 Analisis Infografis UnRunsheet", "⚠️ Tabel UnInbound"],
                horizontal=True,
            )

            if view_choice == "📊 Analisis Infografis UnRunsheet":
                st.markdown(
                    render_section_banner(
                        "📊 Visualisasi Komposisi Zona &amp; Distribusi Usia SLA (Aging)"
                    ),
                    unsafe_allow_html=True,
                )

                df_aging = run_query(
                    f"""
                    SELECT aging_group, COUNT(DISTINCT AWB) AS total_awb
                    FROM v_inbound {where_sql} {unrunsheet_status_clause}
                    GROUP BY 1 ORDER BY CASE aging_group WHEN 'H+0' THEN 0 WHEN 'H+1' THEN 1 WHEN 'H+2' THEN 2 WHEN 'H+3' THEN 3 WHEN 'H+4' THEN 4 WHEN 'H+5' THEN 5 WHEN 'H+6' THEN 6 WHEN 'H+7' THEN 7 WHEN '>H+7' THEN 8 END
                    """
                )

                with st.container(border=True):
                    st.caption(
                        "🎯 **Filter Cepat Kategori Aging** (Klik kategori untuk memfilter tabel wilayah & detail di bawah):"
                    )
                    card_cols = st.columns(len(AGING_ORDER) + 1)
                    with card_cols[0]:
                        if st.button("🔄 All", use_container_width=True):
                            st.session_state.selected_aging_card = None
                            st.rerun()

                    for idx, ag in enumerate(AGING_ORDER):
                        with card_cols[idx + 1]:
                            match_row = (
                                df_aging[df_aging["aging_group"] == ag]["total_awb"].values
                                if not df_aging.empty
                                else [0]
                            )
                            vol_ag = int(match_row[0]) if len(match_row) > 0 else 0
                            is_selected = st.session_state.selected_aging_card == ag
                            btn_label = (
                                f"✨ {ag}\n({vol_ag:,})"
                                if is_selected
                                else f"{ag}\n({vol_ag:,})"
                            )
                            if st.button(
                                btn_label, key=f"card_ag_{ag}", use_container_width=True
                            ):
                                st.session_state.selected_aging_card = ag
                                st.rerun()

                selected_aging_filter = st.session_state.selected_aging_card
                if selected_aging_filter:
                    st.info(
                        f"📌 Filter Aging Aktif: **{selected_aging_filter}** (Klik 'All' untuk reset)"
                    )

                chart_c1, chart_c2 = st.columns([1, 1.55])

                with chart_c1:
                    with st.container(border=True):
                        df_unrun_zona = run_query(
                            f"""
                            SELECT 
                                UPPER(TRIM(Zona)) AS zona_code,
                                COUNT(DISTINCT AWB) AS total_awb
                            FROM v_inbound {where_sql} {unrunsheet_status_clause}
                            AND UPPER(TRIM(Zona)) IN ('A', 'B', 'C')
                            GROUP BY 1
                            """
                        )

                        zona_map = (
                            dict(
                                zip(
                                    df_unrun_zona["zona_code"],
                                    df_unrun_zona["total_awb"],
                                )
                            )
                            if not df_unrun_zona.empty
                            else {}
                        )
                        zona_labels = ["Zona A", "Zona B", "Zona C"]
                        zona_values = [
                            int(zona_map.get("A", 0)),
                            int(zona_map.get("B", 0)),
                            int(zona_map.get("C", 0)),
                        ]
                        total_unrun_zona = sum(zona_values)

                        if total_unrun_zona > 0:
                            fig_donut = px.pie(
                                names=zona_labels,
                                values=zona_values,
                                hole=0.60,
                                color=zona_labels,
                                color_discrete_map={
                                    "Zona A": PALETTE["blue"],
                                    "Zona B": PALETTE["cyan"],
                                    "Zona C": PALETTE["navy"]
                                    if not IS_DARK
                                    else PALETTE["aqua"],
                                },
                            )
                            fig_donut.update_traces(
                                sort=False,
                                textposition="inside",
                                textinfo="percent",
                                marker=dict(
                                    line=dict(color=UI_THEME["card_solid"], width=2)
                                ),
                                hovertemplate="<b>%{label}</b><br>UnRunsheet (+PRA): %{value:,} AWB<br>Porsi: %{percent}<extra></extra>",
                            )
                            fig_donut.update_layout(
                                title=dict(
                                    text="<b>Komposisi UnRunsheet per Zona</b>",
                                    x=0,
                                    font=dict(
                                        size=15, color=UI_THEME["chart_title"]
                                    ),
                                ),
                                annotations=[
                                    dict(
                                        text=f"<b>{total_unrun_zona:,}</b><br><span style='font-size:11px;color:{UI_THEME['text_muted']}'>Total UnRunsheet</span>",
                                        x=0.5,
                                        y=0.5,
                                        font_size=16,
                                        font_color=UI_THEME["chart_title"],
                                        showarrow=False,
                                    )
                                ],
                                legend=dict(
                                    orientation="h",
                                    yanchor="bottom",
                                    y=-0.22,
                                    xanchor="center",
                                    x=0.5,
                                    font=dict(
                                        size=12, color=UI_THEME["chart_font"]
                                    ),
                                ),
                                paper_bgcolor="rgba(0,0,0,0)",
                                plot_bgcolor="rgba(0,0,0,0)",
                                margin=dict(l=10, r=10, t=42, b=42),
                                height=345,
                            )
                            st.plotly_chart(fig_donut, use_container_width=True)
                        else:
                            st.info(
                                "Tidak ada data UnRunsheet pada Zona A, B, atau C."
                            )

                with chart_c2:
                    with st.container(border=True):
                        if not df_aging.empty:
                            fig_bar = px.bar(
                                df_aging,
                                x="aging_group",
                                y="total_awb",
                                text="total_awb",
                                color="aging_group",
                                color_discrete_map=AGING_COLOR_MAP,
                                labels={"aging_group": "", "total_awb": "Jumlah AWB"},
                            )
                            fig_bar.update_traces(
                                texttemplate="%{text:,}",
                                textposition="outside",
                                textfont=dict(
                                    color=UI_THEME["chart_title"], size=12
                                ),
                                cliponaxis=False,
                            )
                            try:
                                fig_bar.update_traces(marker_cornerradius=8)
                            except Exception:
                                pass
                            fig_bar.update_layout(
                                title=dict(
                                    text="<b>Distribusi Aging UnRunsheet (SLA Scale)</b>",
                                    x=0,
                                    font=dict(
                                        size=15, color=UI_THEME["chart_title"]
                                    ),
                                ),
                                showlegend=False,
                                xaxis=dict(
                                    categoryorder="array",
                                    categoryarray=AGING_ORDER,
                                    tickfont=dict(color=UI_THEME["chart_font"]),
                                ),
                                yaxis=dict(
                                    showgrid=True,
                                    gridcolor=UI_THEME["grid_color"],
                                    tickfont=dict(color=UI_THEME["chart_font"]),
                                ),
                                plot_bgcolor="rgba(0,0,0,0)",
                                paper_bgcolor="rgba(0,0,0,0)",
                                margin=dict(l=12, r=12, t=42, b=18),
                                height=345,
                            )
                            st.plotly_chart(fig_bar, use_container_width=True)

                if not top_kec_df.empty:
                    with st.container(border=True):
                        top_kec_sorted = top_kec_df.sort_values(
                            "total", ascending=True
                        )
                        fig_top = px.bar(
                            top_kec_sorted,
                            x="total",
                            y="Kecamatan",
                            orientation="h",
                            text="total",
                            color="total",
                            color_continuous_scale=[
                                PALETTE["aqua"],
                                PALETTE["cyan"],
                                PALETTE["blue"],
                                PALETTE["navy"],
                            ],
                        )
                        fig_top.update_traces(
                            texttemplate=" %{text:,} AWB",
                            textposition="outside",
                            textfont=dict(color=UI_THEME["chart_title"], size=12),
                            cliponaxis=False,
                        )
                        try:
                            fig_top.update_traces(marker_cornerradius=8)
                        except Exception:
                            pass
                        fig_top.update_layout(
                            title=dict(
                                text="<b>🔥 Top 5 Kecamatan Dengan UnRunsheet Tertinggi</b>",
                                x=0,
                                font=dict(size=14, color=UI_THEME["chart_title"]),
                            ),
                            coloraxis_showscale=False,
                            xaxis=dict(
                                showgrid=True,
                                gridcolor=UI_THEME["grid_color"],
                                title="",
                                tickfont=dict(color=UI_THEME["chart_font"]),
                            ),
                            yaxis=dict(
                                title="",
                                tickfont=dict(
                                    color=UI_THEME["chart_title"], size=12
                                ),
                            ),
                            plot_bgcolor="rgba(0,0,0,0)",
                            paper_bgcolor="rgba(0,0,0,0)",
                            margin=dict(l=12, r=55, t=40, b=15),
                            height=235,
                        )
                        st.plotly_chart(fig_top, use_container_width=True)

                aging_click_clause = (
                    f"AND aging_group = '{selected_aging_filter}'"
                    if selected_aging_filter
                    else ""
                )
                st.markdown("---")

                with st.expander(
                    "📊 Tabel Matrix Status Shipment (Klik untuk Buka/Tutup)",
                    expanded=False,
                ):
                    STATUS_CAT_OPTIONS = ["Monitoring", "Close", "OTS Firstmile"]
                    if "matrix_status_mode" not in st.session_state:
                        st.session_state.matrix_status_mode = None

                    if st.session_state.matrix_status_mode:
                        col_m_title, col_m_opt, col_m_rst = st.columns(
                            [1.7, 1.9, 0.6]
                        )
                    else:
                        col_m_title, col_m_opt = st.columns([1.7, 2.5])
                        col_m_rst = None

                    with col_m_title:
                        st.markdown("#### 📊 Matrix Status Shipment")

                    with col_m_opt:
                        if hasattr(st, "segmented_control"):
                            selected_mode = st.segmented_control(
                                "Kategori Status:",
                                options=STATUS_CAT_OPTIONS,
                                default=st.session_state.matrix_status_mode,
                                label_visibility="collapsed",
                                key="matrix_status_seg",
                            )
                        else:
                            selected_mode = st.radio(
                                "Kategori Status:",
                                options=STATUS_CAT_OPTIONS,
                                index=STATUS_CAT_OPTIONS.index(
                                    st.session_state.matrix_status_mode
                                )
                                if st.session_state.matrix_status_mode
                                in STATUS_CAT_OPTIONS
                                else None,
                                horizontal=True,
                                label_visibility="collapsed",
                                key="matrix_status_radio",
                            )

                        if selected_mode != st.session_state.matrix_status_mode:
                            st.session_state.matrix_status_mode = selected_mode
                            st.rerun()

                    if col_m_rst is not None:
                        with col_m_rst:
                            if st.button(
                                "🔄 Reset",
                                key="btn_reset_matrix_status",
                                use_container_width=True,
                            ):
                                st.session_state.matrix_status_mode = None
                                if "matrix_status_seg" in st.session_state:
                                    del st.session_state["matrix_status_seg"]
                                if "matrix_status_radio" in st.session_state:
                                    del st.session_state["matrix_status_radio"]
                                st.rerun()

                    matrix_cat_clause = (
                        f"AND Status_Category = '{st.session_state.matrix_status_mode}'"
                        if st.session_state.matrix_status_mode
                        else ""
                    )

                    pivot_matrix = run_query(
                        f"""
                        PIVOT (SELECT Status_Shipment, aging_group, AWB FROM v_inbound {where_sql} {matrix_cat_clause})
                        ON aging_group IN ('H+0', 'H+1', 'H+2', 'H+3', 'H+4', 'H+5', 'H+6', 'H+7', '>H+7')
                        USING COUNT(DISTINCT AWB) GROUP BY Status_Shipment
                        """
                    )
                    if not pivot_matrix.empty:
                        pivot_matrix = pivot_matrix.fillna(0)
                        for col in AGING_ORDER:
                            if col not in pivot_matrix.columns:
                                pivot_matrix[col] = 0
                        pivot_matrix = pivot_matrix[["Status_Shipment"] + AGING_ORDER]
                        for col in AGING_ORDER:
                            pivot_matrix[col] = pivot_matrix[col].astype(int)
                        pivot_matrix["Grand Total"] = (
                            pivot_matrix[AGING_ORDER].sum(axis=1).astype(int)
                        )
                        pivot_matrix = pivot_matrix.sort_values(
                            by="Grand Total", ascending=False
                        )

                        def highlight_above_h0_matrix(val):
                            return (
                                "color: #dc2626; font-weight: bold;"
                                if isinstance(val, (int, float)) and val > 0
                                else ""
                            )

                        above_h0_cols_matrix = [
                            c
                            for c in [
                                "H+1",
                                "H+2",
                                "H+3",
                                "H+4",
                                "H+5",
                                "H+6",
                                "H+7",
                                ">H+7",
                            ]
                            if c in pivot_matrix.columns
                        ]
                        fmt_cols_matrix = {
                            c: (
                                lambda v: ""
                                if pd.isna(v) or v == 0
                                else f"{int(v):,}"
                            )
                            for c in AGING_ORDER + ["Grand Total"]
                            if c in pivot_matrix.columns
                        }
                        st.dataframe(
                            pivot_matrix.style.format(fmt_cols_matrix).map(
                                highlight_above_h0_matrix,
                                subset=above_h0_cols_matrix,
                            ),
                            use_container_width=True,
                        )
                    else:
                        st.info("Tidak ada data untuk kategori status tersebut.")

                with st.expander(
                    "🗂️ UnRunsheet By Last Location, Cabang, Zona, Kecamatan",
                    expanded=True,
                ):
                    group_level = st.radio(
                        "📌 Pilih Level Tampilan:",
                        [
                            "Detail (Lokasi, Cabang, Zona, Kecamatan)",
                            "Ringkas per Cabang",
                            "Ringkas per Zona",
                        ],
                        horizontal=True,
                    )
                    group_cols = (
                        ["LAST_LOCATION", "Cabang", "Zona", "Kecamatan"]
                        if group_level == "Detail (Lokasi, Cabang, Zona, Kecamatan)"
                        else (
                            ["Cabang"]
                            if group_level == "Ringkas per Cabang"
                            else ["Cabang", "Zona"]
                        )
                    )
                    select_cols_sql = ", ".join(group_cols)

                    pivot_loc = run_query(
                        f"""
                        PIVOT (SELECT {select_cols_sql}, aging_group, AWB FROM v_inbound {where_sql} {unrunsheet_status_clause} {aging_click_clause})
                        ON aging_group IN ('H+0', 'H+1', 'H+2', 'H+3', 'H+4', 'H+5', 'H+6', 'H+7', '>H+7')
                        USING COUNT(DISTINCT AWB) GROUP BY {select_cols_sql}
                        """
                    )

                    if not pivot_loc.empty:
                        pivot_loc = pivot_loc.fillna(0)
                        for col in AGING_ORDER:
                            if col not in pivot_loc.columns:
                                pivot_loc[col] = 0
                        for col in AGING_ORDER:
                            pivot_loc[col] = pivot_loc[col].astype(int)
                        pivot_loc["Grand Total"] = (
                            pivot_loc[AGING_ORDER].sum(axis=1).astype(int)
                        )
                        pivot_loc = pivot_loc.sort_values(
                            by="Grand Total", ascending=False
                        )

                        def highlight_red_alert(val):
                            return (
                                "color: #dc2626; font-weight: bold;"
                                if isinstance(val, (int, float)) and val > 0
                                else ""
                            )

                        red_alert_cols = [
                            c
                            for c in [
                                "H+1",
                                "H+2",
                                "H+3",
                                "H+4",
                                "H+5",
                                "H+6",
                                "H+7",
                                ">H+7",
                            ]
                            if c in pivot_loc.columns
                        ]
                        fmt_cols_loc = {
                            c: (
                                lambda v: ""
                                if pd.isna(v) or v == 0
                                else f"{int(v):,}"
                            )
                            for c in AGING_ORDER + ["Grand Total"]
                            if c in pivot_loc.columns
                        }
                        st.dataframe(
                            pivot_loc.style.format(fmt_cols_loc).map(
                                highlight_red_alert, subset=red_alert_cols
                            ),
                            use_container_width=True,
                        )

                with st.expander(
                    "📋 Detail AWB UnRunsheet & Export CSV (On-Demand Hemat RAM)",
                    expanded=False,
                ):
                    load_detail_unrun = st.checkbox(
                        "✅ Muat Data Detail AWB ke Memori (Klik untuk menampilkan tabel & CSV)",
                        value=False,
                        key="chk_load_detail_unrun",
                    )
                    if load_detail_unrun:
                        type_col_sql = "Type_Shipment, " if has_new_schema else ""
                        df_detail_full = run_query(
                            f"""
                            SELECT AWB, {type_col_sql}Last_Inbound, WUS_DATE, RUNSHEET_NO, payment_type, age_days AS "Aging (Hari)", LAST_LOCATION, Cabang, Kecamatan, SERVICE, Status_Shipment, HRS, {extra_party_cols_sql}POD_Category, POD_DESC, WUS_REMARKS, RUNSHEET_COURIER_NAME
                            FROM v_inbound {where_sql} {unrunsheet_status_clause} {aging_click_clause}
                            ORDER BY age_days DESC
                            """
                        )
                        if not df_detail_full.empty:
                            st.dataframe(
                                df_detail_full.head(200), use_container_width=True
                            )
                            st.caption(
                                f"ℹ️ Ditampilkan 200 baris teratas di layar. Total data: **{len(df_detail_full):,} AWB**."
                            )
                            st.download_button(
                                label=f"📥 Download CSV Lengkap Detail UnRunsheet ({len(df_detail_full):,} AWB)",
                                data=df_detail_full.to_csv(index=False).encode(
                                    "utf-8"
                                ),
                                file_name="Detail_UnRunsheet_Full.csv",
                                mime="text/csv",
                            )
                            del df_detail_full
                            gc.collect()

            else:
                st.markdown(
                    render_section_banner("⚠️ Detail Data UnInbound"),
                    unsafe_allow_html=True,
                )
                with st.container(border=True):
                    type_col_sql = "Type_Shipment, " if has_new_schema else ""
                    df_uninbound_full = run_query(
                        f"""
                        SELECT AWB, {type_col_sql}Cabang, Zona, Kecamatan, RUNSHEET_NO, payment_type, age_days AS "Aging from OM/HVO (Hari)", SERVICE, Status_Shipment, HRS, {extra_party_cols_sql.rstrip(', ')}
                        FROM v_inbound {where_sql} AND Status_Shipment = 'UnInbound'
                        ORDER BY age_days DESC
                        """
                    )
                    if not df_uninbound_full.empty:
                        st.dataframe(
                            df_uninbound_full.head(200), use_container_width=True
                        )
                        st.caption(
                            f"ℹ️ Ditampilkan 200 baris teratas di layar. Total data UnInbound: **{len(df_uninbound_full):,} AWB**."
                        )
                        st.download_button(
                            label=f"📥 Download CSV Lengkap UnInbound ({len(df_uninbound_full):,} AWB)",
                            data=df_uninbound_full.to_csv(index=False).encode("utf-8"),
                            file_name="UnInbound_Full.csv",
                            mime="text/csv",
                        )
                        del df_uninbound_full
                        gc.collect()
                    else:
                        st.success(
                            "🎉 Tidak ada UnInbound pada filter saat ini."
                        )

    # =========================================================
    # MENU 2: SUMMARY EXEC
    # =========================================================
    else:
        if summary_pass == EXEC_PASSWORD:
            with st.spinner("⏳ Memuat Executive Summary & Analytics..."):
                st.markdown(
                    render_section_banner(
                        "📊 Executive SLA Scorecard &amp; Performance Analytics"
                    ),
                    unsafe_allow_html=True,
                )

                avail_weeks_df = run_query(
                    f"""
                    SELECT DISTINCT wk_num FROM (
                        SELECT TRY_CAST(pod_week_num AS INTEGER) AS wk_num FROM v_inbound {where_sql} AND TRY_CAST(pod_week_num AS INTEGER) IS NOT NULL
                        UNION
                        SELECT CAST(EXTRACT(WEEK FROM TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')) AS INTEGER) AS wk_num
                        FROM v_inbound {where_sql} AND TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M') IS NOT NULL
                    ) t WHERE wk_num IS NOT NULL ORDER BY wk_num DESC
                    """
                )
                week_list = (
                    avail_weeks_df["wk_num"].dropna().astype(int).tolist()
                    if not avail_weeks_df.empty
                    else [43]
                )
                week_options = ["All Week"] + week_list

                col_w_sel, _ = st.columns([1, 2])
                with col_w_sel:
                    selected_week_opt = st.selectbox(
                        "📅 Pilih Minggu Analysis (Week):",
                        options=week_options,
                        index=0,
                        format_func=lambda x: "All Week"
                        if x == "All Week"
                        else f"Week {x}",
                        key="exec_selected_week",
                    )

                week_clause = (
                    "AND pod_week_num IS NOT NULL"
                    if selected_week_opt == "All Week"
                    else f"AND pod_week_num = {int(selected_week_opt)}"
                )

                kpi_batch_df = run_query(
                    f"""
                    SELECT 
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) IN ('A', 'B') THEN AWB END) AS succ_ab_vol,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) IN ('A', 'B') THEN AWB END) AS succ_ab_curr_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) IN ('A', 'B') AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group = 'H+0' THEN AWB END) AS succ_ab_curr_tgt,
                        
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) = 'C' THEN AWB END) AS succ_c_vol,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) = 'C' THEN AWB END) AS succ_c_curr_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) = 'C' AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group IN ('H+0', 'H+1') THEN AWB END) AS succ_c_curr_tgt,

                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) IN ('A', 'B') THEN AWB END) AS undel_ab_vol,
                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) IN ('A', 'B') THEN AWB END) AS undel_ab_curr_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) IN ('A', 'B') AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group = 'H+0' THEN AWB END) AS undel_ab_curr_tgt,

                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL) AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) = 'C' THEN AWB END) AS undel_c_vol,
                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) = 'C' THEN AWB END) AS undel_c_curr_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) = 'C' AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group IN ('H+0', 'H+1') THEN AWB END) AS undel_c_curr_tgt
                    FROM v_inbound {where_sql} {week_clause}
                    """
                )

                if not kpi_batch_df.empty:
                    r = kpi_batch_df.iloc[0]
                    succ_ab_pct = (
                        (r["succ_ab_curr_tgt"] / r["succ_ab_curr_tot"] * 100.0)
                        if r["succ_ab_curr_tot"] > 0
                        else 0.0
                    )
                    succ_c_pct = (
                        (r["succ_c_curr_tgt"] / r["succ_c_curr_tot"] * 100.0)
                        if r["succ_c_curr_tot"] > 0
                        else 0.0
                    )
                    undel_ab_pct = (
                        (r["undel_ab_curr_tgt"] / r["undel_ab_curr_tot"] * 100.0)
                        if r["undel_ab_curr_tot"] > 0
                        else 0.0
                    )
                    undel_c_pct = (
                        (r["undel_c_curr_tgt"] / r["undel_c_curr_tot"] * 100.0)
                        if r["undel_c_curr_tot"] > 0
                        else 0.0
                    )

                    def render_exec_scorecard(title, vol, pct):
                        is_pass = pct >= 95.0
                        accent = PALETTE["blue"] if is_pass else "#dc3545"
                        status_txt = "ON TARGET (≥95%)" if is_pass else "BELOW TARGET"
                        return render_kpi_card(
                            title=title,
                            value_str=f"{int(vol):,} AWB",
                            sub_str=f"Capaian SLA HRS: <b>{pct:.1f}%</b> (Target: 95.0%)",
                            accent_color=accent,
                            pill_text=status_txt,
                            progress_pct=pct,
                        )

                    kc1, kc2, kc3, kc4 = st.columns(4)
                    kc1.markdown(
                        render_exec_scorecard(
                            "Success UnHRS (Zona A&B | H+0)",
                            r["succ_ab_vol"] or 0,
                            succ_ab_pct,
                        ),
                        unsafe_allow_html=True,
                    )
                    kc2.markdown(
                        render_exec_scorecard(
                            "Success UnHRS (Zona C | ≤ H+1)",
                            r["succ_c_vol"] or 0,
                            succ_c_pct,
                        ),
                        unsafe_allow_html=True,
                    )
                    kc3.markdown(
                        render_exec_scorecard(
                            "Undel UnHRS (Zona A&B | H+0)",
                            r["undel_ab_vol"] or 0,
                            undel_ab_pct,
                        ),
                        unsafe_allow_html=True,
                    )
                    kc4.markdown(
                        render_exec_scorecard(
                            "Undel UnHRS (Zona C | ≤ H+1)",
                            r["undel_c_vol"] or 0,
                            undel_c_pct,
                        ),
                        unsafe_allow_html=True,
                    )

                st.markdown("---")

                # =========================================================
                # GRAFIK SLA RUNSHEET & LEAD TIME (% RUNNING IN TOTAL)
                # + HIGHLIGHT CAPAIAN KPI LEAD TIME
                # =========================================================
                active_wk_label = (
                    "All Week"
                    if selected_week_opt == "All Week"
                    else f"Week {int(selected_week_opt)}"
                )
                st.markdown(
                    render_section_banner(
                        f"🎯 Lead Time SLA Runsheet &amp; Delivery (% Running in Total vs Target KPI — Periode: {active_wk_label})"
                    ),
                    unsafe_allow_html=True,
                )

                if not has_new_schema:
                    st.info(
                        "Silakan perbarui file Parquet dengan `convert_to_parquet_2.py` terbaru untuk menampilkan matriks SLA Runsheet & Lead Time."
                    )
                else:
                    col_hl_title, col_hl_zona = st.columns([2.1, 1.3])
                    with col_hl_title:
                        st.markdown(
                            f"#### 🏆 Highlight Capaian KPI Lead Time — `{active_wk_label}`"
                        )
                    with col_hl_zona:
                        hl_zona_opt = st.radio(
                            "Pilih Acuan Zona KPI Card:",
                            ["All Zona", "Zona A", "Zona B", "Zona C"],
                            index=0,
                            horizontal=True,
                            key="hl_zona_selector",
                        )

                    hl_zona_sql = (
                        "AND UPPER(TRIM(COALESCE(Zona, ''))) IN ('A', 'B', 'C')"
                        if hl_zona_opt == "All Zona"
                        else f"AND UPPER(TRIM(COALESCE(Zona, ''))) = '{hl_zona_opt.replace('Zona ', '')}'"
                    )
                    hl_z_ref = (
                        "A"
                        if hl_zona_opt in ("All Zona", "Zona A")
                        else hl_zona_opt.replace("Zona ", "")
                    )

                    if selected_week_opt == "All Week":
                        hl_inb_week_sql = "1=1"
                        hl_ent_week_sql = "1=1"
                    else:
                        wk_int = int(selected_week_opt)
                        hl_inb_week_sql = f"EXTRACT(WEEK FROM TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')) = {wk_int}"
                        hl_ent_week_sql = f"EXTRACT(WEEK FROM COALESCE(TRY_STRPTIME(TGL_ENTRY, '%m/%d/%Y %H:%M'), TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M'))) = {wk_int}"

                    h0_in_sql = "'H+0 jam 00:00-12:00', 'H+0 jam 12:01-17:00', 'H+0 jam 17:01-23:59'"
                    h1_in_sql = f"{h0_in_sql}, 'H+1'"
                    h2_in_sql = f"{h1_in_sql}, 'H+2'"
                    h3_in_sql = f"{h2_in_sql}, 'H+3'"
                    h4_in_sql = f"{h3_in_sql}, 'H+4'"

                    reg_cond = "UPPER(COALESCE(SERVICE, '')) LIKE '%REG%'"
                    jtr_cond = "(UPPER(COALESCE(SERVICE, '')) LIKE '%JTR%' OR UPPER(COALESCE(SERVICE, '')) LIKE '%TRC%')"
                    ctc_cond = "UPPER(COALESCE(SERVICE, '')) LIKE '%CTC%'"
                    yes_cond = "UPPER(COALESCE(SERVICE, '')) LIKE '%YES%'"
                    yes_ctc_cond = f"({ctc_cond} OR {yes_cond})"
                    succ_cond = "Status_Shipment = 'SUCCESS DELIVERY'"
                    ent_valid_sql = (
                        "TRY_STRPTIME(TGL_ENTRY, '%m/%d/%Y %H:%M') IS NOT NULL"
                    )

                    if has_runsheet_lt_schema:
                        runsheet_hl_cols_sql = f"""
                            -- 1. SLA Runsheet: YES (TGL_ENTRY -> 1st Runsheet, Target 100% H+0)
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {yes_cond} THEN AWB END) AS rs_yes_tot,
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {yes_cond} AND lt_entry_1st_runsheet_bucket IN ({h0_in_sql}) THEN AWB END) AS rs_yes_h0,

                            -- 2. SLA Runsheet: CTC (TGL_ENTRY -> 1st Runsheet, Target 100% H+0)
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {ctc_cond} THEN AWB END) AS rs_ctc_tot,
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {ctc_cond} AND lt_entry_1st_runsheet_bucket IN ({h0_in_sql}) THEN AWB END) AS rs_ctc_h0,

                            -- 3. SLA Runsheet: REG (Last_Inbound -> 1st Runsheet, Target 100% H+1)
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {reg_cond} THEN AWB END) AS rs_reg_tot,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {reg_cond} AND lt_inbound_1st_runsheet_bucket IN ({h1_in_sql}) THEN AWB END) AS rs_reg_h1,

                            -- 4. SLA Runsheet: JTR & TRC (Last_Inbound -> 1st Runsheet, Target 100% H+1)
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {jtr_cond} THEN AWB END) AS rs_jtr_tot,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {jtr_cond} AND lt_inbound_1st_runsheet_bucket IN ({h1_in_sql}) THEN AWB END) AS rs_jtr_h1,
                        """
                    else:
                        runsheet_hl_cols_sql = """
                            0 AS rs_yes_tot, 0 AS rs_yes_h0,
                            0 AS rs_ctc_tot, 0 AS rs_ctc_h0,
                            0 AS rs_reg_tot, 0 AS rs_reg_h1,
                            0 AS rs_jtr_tot, 0 AS rs_jtr_h1,
                        """

                    hl_query = f"""
                        SELECT
                            {runsheet_hl_cols_sql}
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {reg_cond} AND payment_type = 'Non COD' THEN AWB END) AS reg_ncod_tot,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h0_in_sql}) THEN AWB END) AS reg_ncod_h0,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h1_in_sql}) THEN AWB END) AS reg_ncod_h1,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h2_in_sql}) THEN AWB END) AS reg_ncod_h2,

                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {reg_cond} AND payment_type = 'COD' THEN AWB END) AS reg_cod_tot,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h1_in_sql}) THEN AWB END) AS reg_cod_h1,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h2_in_sql}) THEN AWB END) AS reg_cod_h2,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h3_in_sql}) THEN AWB END) AS reg_cod_h3,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {reg_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h4_in_sql}) THEN AWB END) AS reg_cod_h4,

                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {jtr_cond} AND payment_type = 'Non COD' THEN AWB END) AS jtr_ncod_tot,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h0_in_sql}) THEN AWB END) AS jtr_ncod_h0,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h1_in_sql}) THEN AWB END) AS jtr_ncod_h1,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h2_in_sql}) THEN AWB END) AS jtr_ncod_h2,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'Non COD' AND lt_inbound_bucket IN ({h3_in_sql}) THEN AWB END) AS jtr_ncod_h3,

                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {jtr_cond} AND payment_type = 'COD' THEN AWB END) AS jtr_cod_tot,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h1_in_sql}) THEN AWB END) AS jtr_cod_h1,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h2_in_sql}) THEN AWB END) AS jtr_cod_h2,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h3_in_sql}) THEN AWB END) AS jtr_cod_h3,
                            COUNT(DISTINCT CASE WHEN {hl_inb_week_sql} AND {succ_cond} AND {jtr_cond} AND payment_type = 'COD' AND lt_inbound_bucket IN ({h4_in_sql}) THEN AWB END) AS jtr_cod_h4,

                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {ctc_cond} THEN AWB END) AS ctc_tot,
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {succ_cond} AND {ctc_cond} AND lt_entry_bucket IN ({h0_in_sql}) THEN AWB END) AS ctc_h0,
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {succ_cond} AND {ctc_cond} AND lt_entry_bucket IN ({h1_in_sql}) THEN AWB END) AS ctc_h1,

                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {yes_cond} THEN AWB END) AS yes_tot,
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {succ_cond} AND {yes_cond} AND lt_entry_bucket IN ({h0_in_sql}) THEN AWB END) AS yes_h0,
                            COUNT(DISTINCT CASE WHEN {hl_ent_week_sql} AND {ent_valid_sql} AND {succ_cond} AND {yes_cond} AND lt_entry_bucket IN ({h1_in_sql}) THEN AWB END) AS yes_h1
                        FROM v_inbound
                        {where_sql}
                          AND Type_Shipment = 'TRANSACTION'
                          AND Last_Inbound IS NOT NULL AND Last_Inbound != '-'
                          AND TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M') IS NOT NULL
                          {hl_zona_sql}
                    """

                    df_hl = run_query(hl_query)
                    if not df_hl.empty:
                        hr = df_hl.iloc[0]

                        def calc_pct(num_col, den_col):
                            den = float(hr[den_col] or 0)
                            num = float(hr[num_col] or 0)
                            return (num / den * 100.0) if den > 0 else 0.0, int(den)

                        if hl_z_ref == "A":
                            reg_ncod_m1 = (
                                "H+0",
                                calc_pct("reg_ncod_h0", "reg_ncod_tot"),
                                95.0,
                            )
                            reg_ncod_m2 = (
                                "H+1",
                                calc_pct("reg_ncod_h1", "reg_ncod_tot"),
                                98.0,
                            )
                            reg_cod_m1 = (
                                "H+1",
                                calc_pct("reg_cod_h1", "reg_cod_tot"),
                                90.0,
                            )
                            reg_cod_m2 = (
                                "H+3",
                                calc_pct("reg_cod_h3", "reg_cod_tot"),
                                95.0,
                            )

                            jtr_ncod_m1 = (
                                "H+0",
                                calc_pct("jtr_ncod_h0", "jtr_ncod_tot"),
                                95.0,
                            )
                            jtr_ncod_m2 = (
                                "H+1",
                                calc_pct("jtr_ncod_h1", "jtr_ncod_tot"),
                                98.0,
                            )
                            jtr_cod_m1 = (
                                "H+1",
                                calc_pct("jtr_cod_h1", "jtr_cod_tot"),
                                90.0,
                            )
                            jtr_cod_m2 = (
                                "H+3",
                                calc_pct("jtr_cod_h3", "jtr_cod_tot"),
                                95.0,
                            )
                        elif hl_z_ref == "B":
                            reg_ncod_m1 = (
                                "H+1",
                                calc_pct("reg_ncod_h1", "reg_ncod_tot"),
                                95.0,
                            )
                            reg_ncod_m2 = (
                                "H+2",
                                calc_pct("reg_ncod_h2", "reg_ncod_tot"),
                                98.0,
                            )
                            reg_cod_m1 = (
                                "H+2",
                                calc_pct("reg_cod_h2", "reg_cod_tot"),
                                90.0,
                            )
                            reg_cod_m2 = (
                                "H+4",
                                calc_pct("reg_cod_h4", "reg_cod_tot"),
                                95.0,
                            )

                            jtr_ncod_m1 = (
                                "H+1",
                                calc_pct("jtr_ncod_h1", "jtr_ncod_tot"),
                                95.0,
                            )
                            jtr_ncod_m2 = (
                                "H+2",
                                calc_pct("jtr_ncod_h2", "jtr_ncod_tot"),
                                98.0,
                            )
                            jtr_cod_m1 = (
                                "H+2",
                                calc_pct("jtr_cod_h2", "jtr_cod_tot"),
                                90.0,
                            )
                            jtr_cod_m2 = (
                                "H+4",
                                calc_pct("jtr_cod_h4", "jtr_cod_tot"),
                                95.0,
                            )
                        else:
                            reg_ncod_m1 = (
                                "H+1",
                                calc_pct("reg_ncod_h1", "reg_ncod_tot"),
                                95.0,
                            )
                            reg_ncod_m2 = (
                                "H+2",
                                calc_pct("reg_ncod_h2", "reg_ncod_tot"),
                                98.0,
                            )
                            reg_cod_m1 = (
                                "H+2",
                                calc_pct("reg_cod_h2", "reg_cod_tot"),
                                90.0,
                            )
                            reg_cod_m2 = (
                                "H+4",
                                calc_pct("reg_cod_h4", "reg_cod_tot"),
                                95.0,
                            )

                            jtr_ncod_m1 = (
                                "H+2",
                                calc_pct("jtr_ncod_h2", "jtr_ncod_tot"),
                                95.0,
                            )
                            jtr_ncod_m2 = (
                                "H+3",
                                calc_pct("jtr_ncod_h3", "jtr_ncod_tot"),
                                98.0,
                            )
                            jtr_cod_m1 = (
                                "H+2",
                                calc_pct("jtr_cod_h2", "jtr_cod_tot"),
                                90.0,
                            )
                            jtr_cod_m2 = (
                                "H+4",
                                calc_pct("jtr_cod_h4", "jtr_cod_tot"),
                                95.0,
                            )

                        def build_hl_card_html(
                            card_title, milestone_lbl, pct_vol_tuple, target_val
                        ):
                            actual_val, vol_cnt = pct_vol_tuple
                            if vol_cnt == 0:
                                return render_kpi_card(
                                    title=f"{card_title} ({milestone_lbl})",
                                    value_str="No Shipment",
                                    sub_str=f"Target: <b>{target_val:.0f}%</b> &nbsp;|&nbsp; Inbound Shipment: <b>0</b> AWB",
                                    accent_color="#64748b",
                                    pill_text="No Shipment",
                                    progress_pct=0.0,
                                    value_color="#94a3b8",
                                    pill_color="#94a3b8",
                                )
                            accent_c, pill_txt, val_c = get_kpi_status_visual(
                                actual_val, target_val
                            )
                            return render_kpi_card(
                                title=f"{card_title} ({milestone_lbl})",
                                value_str=f"{actual_val:.2f}%",
                                sub_str=f"Target: <b>{target_val:.0f}%</b> &nbsp;|&nbsp; Inbound Shipment: <b>{vol_cnt:,}</b> AWB",
                                accent_color=accent_c,
                                pill_text=pill_txt,
                                progress_pct=actual_val,
                                value_color=val_c,
                            )

                        # Baris 0: 4 Card Summary SLA Runsheet (1st Runsheet) — YES & CTC Dipisah
                        rs_c1, rs_c2, rs_c3, rs_c4 = st.columns(4)
                        rs_c1.markdown(
                            build_hl_card_html(
                                "SLA Runsheet YES",
                                "H+0 dari Entry",
                                calc_pct("rs_yes_h0", "rs_yes_tot"),
                                100.0,
                            ),
                            unsafe_allow_html=True,
                        )
                        rs_c2.markdown(
                            build_hl_card_html(
                                "SLA Runsheet CTC",
                                "H+0 dari Entry",
                                calc_pct("rs_ctc_h0", "rs_ctc_tot"),
                                100.0,
                            ),
                            unsafe_allow_html=True,
                        )
                        rs_c3.markdown(
                            build_hl_card_html(
                                "SLA Runsheet REG",
                                "H+1 dari Inbound",
                                calc_pct("rs_reg_h1", "rs_reg_tot"),
                                100.0,
                            ),
                            unsafe_allow_html=True,
                        )
                        rs_c4.markdown(
                            build_hl_card_html(
                                "SLA Runsheet JTR & TRC",
                                "H+1 dari Inbound",
                                calc_pct("rs_jtr_h1", "rs_jtr_tot"),
                                100.0,
                            ),
                            unsafe_allow_html=True,
                        )

                        # Baris 1: Delivery REG
                        r1_c1, r1_c2, r1_c3, r1_c4 = st.columns(4)
                        r1_c1.markdown(
                            build_hl_card_html(
                                "Success Rate REG Non COD",
                                reg_ncod_m1[0],
                                reg_ncod_m1[1],
                                reg_ncod_m1[2],
                            ),
                            unsafe_allow_html=True,
                        )
                        r1_c2.markdown(
                            build_hl_card_html(
                                "Success Rate REG Non COD",
                                reg_ncod_m2[0],
                                reg_ncod_m2[1],
                                reg_ncod_m2[2],
                            ),
                            unsafe_allow_html=True,
                        )
                        r1_c3.markdown(
                            build_hl_card_html(
                                "Success Rate REG COD",
                                reg_cod_m1[0],
                                reg_cod_m1[1],
                                reg_cod_m1[2],
                            ),
                            unsafe_allow_html=True,
                        )
                        r1_c4.markdown(
                            build_hl_card_html(
                                "Success Rate REG COD",
                                reg_cod_m2[0],
                                reg_cod_m2[1],
                                reg_cod_m2[2],
                            ),
                            unsafe_allow_html=True,
                        )

                        # Baris 2: Delivery JTR & TRC
                        r2_c1, r2_c2, r2_c3, r2_c4 = st.columns(4)
                        r2_c1.markdown(
                            build_hl_card_html(
                                "Success Rate JTR Non COD",
                                jtr_ncod_m1[0],
                                jtr_ncod_m1[1],
                                jtr_ncod_m1[2],
                            ),
                            unsafe_allow_html=True,
                        )
                        r2_c2.markdown(
                            build_hl_card_html(
                                "Success Rate JTR Non COD",
                                jtr_ncod_m2[0],
                                jtr_ncod_m2[1],
                                jtr_ncod_m2[2],
                            ),
                            unsafe_allow_html=True,
                        )
                        r2_c3.markdown(
                            build_hl_card_html(
                                "Success Rate JTR COD",
                                jtr_cod_m1[0],
                                jtr_cod_m1[1],
                                jtr_cod_m1[2],
                            ),
                            unsafe_allow_html=True,
                        )
                        r2_c4.markdown(
                            build_hl_card_html(
                                "Success Rate JTR COD",
                                jtr_cod_m2[0],
                                jtr_cod_m2[1],
                                jtr_cod_m2[2],
                            ),
                            unsafe_allow_html=True,
                        )

                        # Baris 3: Delivery CTC & YES
                        r3_c1, r3_c2, r3_c3, r3_c4 = st.columns(4)
                        r3_c1.markdown(
                            build_hl_card_html(
                                "Success Rate CTC Intracity",
                                "H+0",
                                calc_pct("ctc_h0", "ctc_tot"),
                                95.0,
                            ),
                            unsafe_allow_html=True,
                        )
                        r3_c2.markdown(
                            build_hl_card_html(
                                "Success Rate CTC Intracity",
                                "H+1",
                                calc_pct("ctc_h1", "ctc_tot"),
                                99.0,
                            ),
                            unsafe_allow_html=True,
                        )
                        r3_c3.markdown(
                            build_hl_card_html(
                                "YES", "H+0", calc_pct("yes_h0", "yes_tot"), 95.0
                            ),
                            unsafe_allow_html=True,
                        )
                        r3_c4.markdown(
                            build_hl_card_html(
                                "YES", "H+1", calc_pct("yes_h1", "yes_tot"), 99.0
                            ),
                            unsafe_allow_html=True,
                        )

                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

                    # =========================================================
                    # FUNGSI RENDER BLOCK MATRIX (% RUNNING IN TOTAL)
                    # MENDUKUNG SLA RUNSHEET (1ST RUNSHEET) & SLA DELIVERY
                    # =========================================================
                    def render_running_total_sla_block(
                        block_key,
                        section_title,
                        mode,
                        base_ts_col,
                        bucket_col,
                        service_filter_sql,
                        default_expanded=True,
                        is_runsheet_sla=False,
                    ):
                        with st.expander(section_title, expanded=default_expanded):
                            active_mode = mode
                            active_base_ts = base_ts_col
                            active_bucket_col = bucket_col
                            active_svc_filter = service_filter_sql
                            rs_param_choice = None

                            # Jika blok SLA Runsheet, tampilkan 2 pilihan parameter: Tanggal Transaksi atau Tanggal Last_Inbound
                            if is_runsheet_sla:
                                rs_param_choice = st.radio(
                                    "⚙️ Pilih Parameter Dasar Perhitungan 1st Runsheet:",
                                    [
                                        "Tanggal Transaksi",
                                        "Tanggal Last_Inbound",
                                    ],
                                    index=1,
                                    horizontal=True,
                                    key=f"rs_param_{block_key}",
                                )
                                if rs_param_choice == "Tanggal Transaksi":
                                    active_mode = "RUNSHEET_ENTRY"
                                    active_base_ts = "TGL_ENTRY"
                                    active_bucket_col = "lt_entry_1st_runsheet_bucket"
                                    active_svc_filter = ""
                                else:
                                    active_mode = "RUNSHEET_INBOUND"
                                    active_base_ts = "Last_Inbound"
                                    active_bucket_col = "lt_inbound_1st_runsheet_bucket"
                                    active_svc_filter = ""

                            col_p1, col_p2 = st.columns([1.3, 1.7])
                            with col_p1:
                                period_granularity = st.radio(
                                    "📅 Parameter Periode:",
                                    [
                                        "Tanggal (Daily)",
                                        "Week (Weekly)",
                                        "Month (Monthly)",
                                    ],
                                    index=1,
                                    horizontal=True,
                                    key=f"gran_{block_key}_{active_mode}",
                                )

                            if active_mode == "INBOUND":
                                col_d1, col_d2, col_d3 = st.columns([1.45, 0.95, 1.1])
                                with col_d1:
                                    drilldown_mode = st.radio(
                                        "🔎 Drilldown Zona & Kecamatan:",
                                        [
                                            "Periode ▸ Zona",
                                            "Periode ▸ Zona ▸ Kecamatan",
                                            "Destination (Cabang ▸ Zona ▸ Kecamatan)",
                                        ],
                                        index=0,
                                        horizontal=True,
                                        key=f"drill_{block_key}_{active_mode}",
                                    )
                                with col_d2:
                                    pay_type_opt = st.radio(
                                        "💳 Type Kiriman:",
                                        ["Non COD", "COD", "All"],
                                        index=0,
                                        horizontal=True,
                                        key=f"pay_{block_key}_{active_mode}",
                                    )
                                with col_d3:
                                    svc_rute_opt = st.radio(
                                        "🚚 Service (KPI Berbeda):",
                                        ["REG", "JTR (JTR & TRC)", "All"],
                                        index=0,
                                        horizontal=True,
                                        key=f"svc_{block_key}_{active_mode}",
                                    )
                            elif active_mode in ("RUNSHEET_INBOUND", "RUNSHEET_ENTRY"):
                                col_d1, col_d2, col_d3 = st.columns([1.35, 0.90, 1.35])
                                with col_d1:
                                    drilldown_mode = st.radio(
                                        "🔎 Drilldown Zona & Kecamatan:",
                                        [
                                            "Periode ▸ Zona",
                                            "Periode ▸ Zona ▸ Kecamatan",
                                            "Destination (Cabang ▸ Zona ▸ Kecamatan)",
                                        ],
                                        index=0,
                                        horizontal=True,
                                        key=f"drill_{block_key}_{active_mode}",
                                    )
                                with col_d2:
                                    pay_type_opt = st.radio(
                                        "💳 Type Kiriman:",
                                        ["All", "Non COD", "COD"],
                                        index=0,
                                        horizontal=True,
                                        key=f"pay_{block_key}_{active_mode}",
                                    )
                                with col_d3:
                                    svc_rute_opt = st.radio(
                                        "🚚 Service:",
                                        ["All", "YES", "CTC", "REG", "JTR (JTR & TRC)"],
                                        index=0,
                                        horizontal=True,
                                        key=f"svc_{block_key}_{active_mode}",
                                    )
                            else:
                                drilldown_mode = st.radio(
                                    "🔎 Drilldown Zona & Kecamatan:",
                                    [
                                        "Periode ▸ Zona",
                                        "Periode ▸ Zona ▸ Kecamatan",
                                        "Destination (Cabang ▸ Zona ▸ Kecamatan)",
                                    ],
                                    index=0,
                                    horizontal=True,
                                    key=f"drill_{block_key}_{active_mode}",
                                )
                                pay_type_opt = "All"
                                svc_rute_opt = "All"

                            svc_group_key = (
                                "JTR" if svc_rute_opt == "JTR (JTR & TRC)" else "REG"
                            )

                            extra_clauses = [
                                "Type_Shipment = 'TRANSACTION'",
                                "Last_Inbound IS NOT NULL AND Last_Inbound != '-'",
                                "TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M') IS NOT NULL",
                            ]
                            if active_svc_filter:
                                extra_clauses.append(active_svc_filter)
                            if active_mode in (
                                "INBOUND",
                                "RUNSHEET_INBOUND",
                                "RUNSHEET_ENTRY",
                            ):
                                if pay_type_opt in ("Non COD", "COD"):
                                    extra_clauses.append(
                                        f"payment_type = '{pay_type_opt}'"
                                    )
                                if svc_rute_opt == "REG":
                                    extra_clauses.append(
                                        "UPPER(COALESCE(SERVICE, '')) LIKE '%REG%'"
                                    )
                                elif svc_rute_opt == "JTR (JTR & TRC)":
                                    extra_clauses.append(
                                        "(UPPER(COALESCE(SERVICE, '')) LIKE '%JTR%' OR UPPER(COALESCE(SERVICE, '')) LIKE '%TRC%')"
                                    )
                                elif svc_rute_opt == "YES":
                                    extra_clauses.append(
                                        "UPPER(COALESCE(SERVICE, '')) LIKE '%YES%'"
                                    )
                                elif svc_rute_opt == "CTC":
                                    extra_clauses.append(
                                        "UPPER(COALESCE(SERVICE, '')) LIKE '%CTC%'"
                                    )

                            extra_sql = " AND ".join(extra_clauses)
                            # Parameter Periode (Tanggal, Week, Month) SELALU mengacu pada Last_Inbound (tanggal kedatangan)
                            ts_expr = "TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')"

                            if period_granularity == "Tanggal (Daily)":
                                p_label_sql = f"CONCAT(CAST(CAST(EXTRACT(DAY FROM {ts_expr}) AS INTEGER) AS STRING), ' - ', STRFTIME({ts_expr}, '%b'))"
                                p_sort_sql = f"CAST({ts_expr} AS DATE)"
                                period_col_header = "TANGGAL"
                                msel_label = "🗓️ Pilih Tanggal (Default: 3 Hari Terakhir | Kosongkan = All):"
                            elif period_granularity == "Week (Weekly)":
                                p_label_sql = f"CONCAT('Week ', CAST(CAST(EXTRACT(WEEK FROM {ts_expr}) AS INTEGER) AS STRING))"
                                p_sort_sql = f"CAST(EXTRACT(WEEK FROM {ts_expr}) AS INTEGER)"
                                period_col_header = "WEEK of YEAR"
                                msel_label = "🗓️ Pilih Week (Default: 3 Week Terakhir | Kosongkan = All):"
                            else:
                                p_label_sql = f"STRFTIME({ts_expr}, '%B')"
                                p_sort_sql = f"STRFTIME({ts_expr}, '%Y-%m')"
                                period_col_header = "MONTH"
                                msel_label = "🗓️ Pilih Month (Default: 3 Month Terakhir | Kosongkan = All):"

                            if is_runsheet_sla:
                                bucket_case_sql = f"""
                                    CASE 
                                        WHEN {active_bucket_col} IS NOT NULL THEN {active_bucket_col}
                                        ELSE 'NOT_RUNSHEET'
                                    END
                                """
                            else:
                                bucket_case_sql = f"""
                                    CASE 
                                        WHEN Status_Shipment = 'SUCCESS DELIVERY' AND {active_bucket_col} IS NOT NULL THEN {active_bucket_col}
                                        ELSE 'NOT_DELIVERED'
                                    END
                                """

                            df_lt = run_query(
                                f"""
                                SELECT 
                                    {p_label_sql} AS periode,
                                    {p_sort_sql} AS sort_key,
                                    COALESCE(NULLIF(TRIM(Cabang), ''), 'Unknown') AS cabang_name,
                                    UPPER(TRIM(COALESCE(Zona, 'UNKNOWN'))) AS zona_code,
                                    COALESCE(NULLIF(TRIM(Kecamatan), ''), 'Unknown') AS kecamatan_name,
                                    {bucket_case_sql} AS lt_bucket,
                                    COUNT(DISTINCT AWB) AS awb_cnt
                                FROM v_inbound
                                {where_sql}
                                  AND {extra_sql}
                                  AND {ts_expr} IS NOT NULL
                                  AND UPPER(TRIM(COALESCE(Zona, ''))) IN ('A', 'B', 'C')
                                GROUP BY 1, 2, 3, 4, 5, 6
                                ORDER BY sort_key ASC, cabang_name ASC, zona_code ASC, kecamatan_name ASC
                                """
                            )

                            if df_lt.empty:
                                st.info(
                                    "Tidak ada data kiriman `Type_Shipment = TRANSACTION` yang sudah `Last_Inbound` pada filter yang dipilih."
                                )
                                return

                            avail_periods_df = (
                                df_lt[["periode", "sort_key"]]
                                .drop_duplicates()
                                .sort_values("sort_key")
                            )
                            period_opt_list = avail_periods_df["periode"].tolist()
                            default_3_periods = (
                                period_opt_list[-3:]
                                if len(period_opt_list) > 3
                                else period_opt_list
                            )

                            msel_key = f"msel_{block_key}_{active_mode}_{period_granularity}"
                            if msel_key not in st.session_state:
                                st.session_state[msel_key] = default_3_periods
                            elif len(st.session_state[msel_key]) > 0:
                                valid_saved = [
                                    p
                                    for p in st.session_state[msel_key]
                                    if p in period_opt_list
                                ]
                                st.session_state[msel_key] = (
                                    valid_saved if valid_saved else default_3_periods
                                )

                            with col_p2:
                                selected_periods = st.multiselect(
                                    msel_label,
                                    options=period_opt_list,
                                    placeholder="Semua Periode / All (Klik untuk pilih periode tertentu)",
                                    key=msel_key,
                                )

                            if selected_periods:
                                df_lt = df_lt[df_lt["periode"].isin(selected_periods)]

                            if "Kecamatan" in drilldown_mode:
                                col_fz, col_fk = st.columns([1, 2])
                                with col_fz:
                                    avail_z_opts = [
                                        z
                                        for z in ["A", "B", "C"]
                                        if z in df_lt["zona_code"].unique()
                                    ]
                                    sel_drill_zona = st.multiselect(
                                        "⚡ Filter Zona (Drilldown):",
                                        options=avail_z_opts,
                                        default=[],
                                        format_func=lambda z: f"Zona {z}",
                                        placeholder="Semua Zona (A, B, C)",
                                        key=f"dz_{block_key}_{active_mode}",
                                    )
                                if sel_drill_zona:
                                    df_lt = df_lt[
                                        df_lt["zona_code"].isin(sel_drill_zona)
                                    ]

                                with col_fk:
                                    avail_kec_opts = sorted(
                                        df_lt["kecamatan_name"].unique().tolist()
                                    )
                                    sel_drill_kec = st.multiselect(
                                        "📍 Filter Kecamatan (Drilldown):",
                                        options=avail_kec_opts,
                                        default=[],
                                        placeholder="Semua Kecamatan (Klik untuk pilih beberapa)",
                                        key=f"dk_{block_key}_{active_mode}",
                                    )
                                if sel_drill_kec:
                                    df_lt = df_lt[
                                        df_lt["kecamatan_name"].isin(sel_drill_kec)
                                    ]

                            if df_lt.empty:
                                st.info(
                                    "Tidak ada data pada kombinasi filter periode / zona / kecamatan yang dipilih."
                                )
                                return

                            accent_formula_c = (
                                PALETTE["blue"] if not IS_DARK else PALETTE["cyan"]
                            )
                            if active_mode in ("RUNSHEET_ENTRY", "RUNSHEET_INBOUND"):
                                basis_col_label = (
                                    "Tanggal Transaksi (<code>TGL_ENTRY</code>)"
                                    if active_mode == "RUNSHEET_ENTRY"
                                    else "<code>Last_Inbound</code>"
                                )
                                if svc_rute_opt in ("YES", "CTC"):
                                    target_desc = f"<b>Service {svc_rute_opt}:</b> Target <b>100% di H+0</b> dari {basis_col_label}"
                                elif svc_rute_opt == "REG":
                                    target_desc = f"<b>Service REG:</b> Target <b>100% di H+1</b> dari {basis_col_label}"
                                elif svc_rute_opt == "JTR (JTR & TRC)":
                                    target_desc = f"<b>Service JTR &amp; TRC:</b> Target <b>100% di H+1</b> dari {basis_col_label}"
                                else:
                                    target_desc = (
                                        f"<b>Service YES &amp; CTC:</b> Target <b>100% di H+0</b> dari {basis_col_label} &nbsp;|&nbsp; "
                                        f"<b>Service REG, JTR &amp; TRC:</b> Target <b>100% di H+1</b> dari {basis_col_label}"
                                    )
                                kpi_info_html = (
                                    f"🎯 <b>Target KPI SLA Runsheet ({active_base_ts} ➔ 1st Runsheet):</b><br>"
                                    f"&bull; {target_desc}<br>"
                                    f"<span style='color:{accent_formula_c};'>📐 <b>Rumus:</b> (Akumulasi AWB yang sudah <code>1st Runsheet</code> s/d H+ terkait) &divide; "
                                    "(Seluruh kiriman <code>Type_Shipment = TRANSACTION</code> yang sudah memiliki <code>Last_Inbound</code>)</span>"
                                )
                            elif active_mode == "INBOUND":
                                denom_note = (
                                    f"<br><span style='color:{accent_formula_c};'>📐 <b>Rumus:</b> (Akumulasi AWB <code>SUCCESS DELIVERY</code> s/d H+ terkait) &divide; "
                                    "(Total AWB <code>Type_Shipment = TRANSACTION</code> yang sudah memiliki <code>Last_Inbound</code>)</span>"
                                )
                                if svc_group_key == "JTR":
                                    kpi_info_html = (
                                        "🎯 <b>Target KPI Service JTR (JTR &amp; TRC) — Latest Inbound - Delivered:</b><br>"
                                        "&bull; <b>Non COD:</b> Zona A (<b>H+0: 95%</b>, <b>H+1: 98%</b>) &nbsp;|&nbsp; "
                                        "Zona B (<b>H+1: 95%</b>, <b>H+2: 98%</b>) &nbsp;|&nbsp; "
                                        "Zona C (<b>H+2: 95%</b>, <b>H+3: 98%</b>)<br>"
                                        "&bull; <b>COD:</b> Zona A (<b>H+1: 90%</b>, <b>H+3: 95%</b>) &nbsp;|&nbsp; "
                                        "Zona B &amp; C (<b>H+2: 90%</b>, <b>H+4: 95%</b>)"
                                        + denom_note
                                    )
                                else:
                                    kpi_info_html = (
                                        "🎯 <b>Target KPI Service Reguler (REG) — Latest Inbound - Delivered:</b><br>"
                                        "&bull; <b>Non COD:</b> Zona A (<b>H+0: 95%</b>, <b>H+1: 98%</b>) &nbsp;|&nbsp; "
                                        "Zona B &amp; C (<b>H+1: 95%</b>, <b>H+2: 98%</b>)<br>"
                                        "&bull; <b>COD:</b> Zona A (<b>H+1: 90%</b>, <b>H+3: 95%</b>) &nbsp;|&nbsp; "
                                        "Zona B &amp; C (<b>H+2: 90%</b>, <b>H+4: 95%</b>)"
                                        + denom_note
                                    )
                            elif active_mode == "CTC":
                                kpi_info_html = (
                                    "🎯 <b>Target KPI Entry/Handover - Delivered [CTC = Intracity]:</b> "
                                    "All Type Kiriman &amp; All Zone &rarr; <b>H+0: 95%</b> &nbsp;|&nbsp; <b>H+1: 99%</b>"
                                    f"<br><span style='color:{accent_formula_c};'>📐 <b>Rumus:</b> (Akumulasi AWB <code>SUCCESS DELIVERY</code> s/d H+ terkait) &divide; "
                                    "(Total AWB <code>Type_Shipment = TRANSACTION</code> yang sudah memiliki <code>Last_Inbound</code>)</span>"
                                )
                            else:
                                kpi_info_html = (
                                    "🎯 <b>Target KPI Entry/Handover - Delivered [Service YES]:</b> "
                                    "All Type Kiriman &amp; All Zone &rarr; <b>H+0: 95%</b> &nbsp;|&nbsp; <b>H+1: 99%</b>"
                                    f"<br><span style='color:{accent_formula_c};'>📐 <b>Rumus:</b> (Akumulasi AWB <code>SUCCESS DELIVERY</code> s/d H+ terkait) &divide; "
                                    "(Total AWB <code>Type_Shipment = TRANSACTION</code> yang sudah memiliki <code>Last_Inbound</code>)</span>"
                                )

                            st.markdown(
                                f'<div class="kpi-ref-box">{kpi_info_html}</div>',
                                unsafe_allow_html=True,
                            )

                            def compute_running_row(
                                df_slice, label_txt, zona_ref, row_level
                            ):
                                total_vol = int(df_slice["awb_cnt"].sum())
                                bucket_counts = (
                                    df_slice.groupby("lt_bucket")["awb_cnt"]
                                    .sum()
                                    .to_dict()
                                )
                                cum_sum = 0
                                row_vals = {
                                    "Label": label_txt,
                                    "ZonaRef": zona_ref,
                                    "RowLevel": row_level,
                                    "VolAWB": total_vol,
                                }
                                for b in LT_RUNNING_BUCKETS:
                                    cnt = int(bucket_counts.get(b, 0))
                                    cum_sum += cnt
                                    pct = (
                                        (cum_sum / total_vol * 100.0)
                                        if total_vol > 0
                                        else 0.0
                                    )
                                    row_vals[b] = pct
                                row_vals["Total"] = (
                                    (cum_sum / total_vol * 100.0)
                                    if total_vol > 0
                                    else 0.0
                                )
                                return row_vals

                            matrix_rows = []
                            periods_df = (
                                df_lt[["periode", "sort_key"]]
                                .drop_duplicates()
                                .sort_values("sort_key")
                            )

                            if drilldown_mode == "Periode ▸ Zona":
                                first_col_header = period_col_header
                                for _, p_row in periods_df.iterrows():
                                    p_name = p_row["periode"]
                                    df_p = df_lt[df_lt["periode"] == p_name]

                                    matrix_rows.append(
                                        compute_running_row(
                                            df_p, f"▪ {p_name}", "B", row_level=0
                                        )
                                    )
                                    for z_code in ["A", "B", "C"]:
                                        df_pz = df_p[df_p["zona_code"] == z_code]
                                        if not df_pz.empty:
                                            matrix_rows.append(
                                                compute_running_row(
                                                    df_pz,
                                                    f"    └ Zona {z_code}",
                                                    z_code,
                                                    row_level=1,
                                                )
                                            )

                            elif drilldown_mode == "Periode ▸ Zona ▸ Kecamatan":
                                first_col_header = f"{period_col_header} / ZONA / KECAMATAN"
                                for _, p_row in periods_df.iterrows():
                                    p_name = p_row["periode"]
                                    df_p = df_lt[df_lt["periode"] == p_name]

                                    matrix_rows.append(
                                        compute_running_row(
                                            df_p, f"▾ {p_name}", "B", row_level=0
                                        )
                                    )
                                    for z_code in ["A", "B", "C"]:
                                        df_pz = df_p[df_p["zona_code"] == z_code]
                                        if not df_pz.empty:
                                            matrix_rows.append(
                                                compute_running_row(
                                                    df_pz,
                                                    f"  ▾ Zona {z_code}",
                                                    z_code,
                                                    row_level=1,
                                                )
                                            )
                                            kec_list = sorted(
                                                df_pz["kecamatan_name"]
                                                .unique()
                                                .tolist()
                                            )
                                            for kec_name in kec_list:
                                                df_pzk = df_pz[
                                                    df_pz["kecamatan_name"] == kec_name
                                                ]
                                                if not df_pzk.empty:
                                                    matrix_rows.append(
                                                        compute_running_row(
                                                            df_pzk,
                                                            f"      • {kec_name}",
                                                            z_code,
                                                            row_level=2,
                                                        )
                                                    )

                            else:
                                first_col_header = "DESTINATION"
                                cabang_order_df = (
                                    df_lt.groupby("cabang_name")["awb_cnt"]
                                    .sum()
                                    .reset_index()
                                    .sort_values("awb_cnt", ascending=False)
                                )
                                for cab_name in cabang_order_df["cabang_name"].tolist():
                                    df_c = df_lt[df_lt["cabang_name"] == cab_name]
                                    matrix_rows.append(
                                        compute_running_row(
                                            df_c, f"▾ {cab_name}", "B", row_level=0
                                        )
                                    )
                                    for z_code in ["A", "B", "C"]:
                                        df_cz = df_c[df_c["zona_code"] == z_code]
                                        if not df_cz.empty:
                                            matrix_rows.append(
                                                compute_running_row(
                                                    df_cz,
                                                    f"  ▾ Zona {z_code}",
                                                    z_code,
                                                    row_level=1,
                                                )
                                            )
                                            kec_list = sorted(
                                                df_cz["kecamatan_name"]
                                                .unique()
                                                .tolist()
                                            )
                                            for kec_name in kec_list:
                                                df_czk = df_cz[
                                                    df_cz["kecamatan_name"] == kec_name
                                                ]
                                                if not df_czk.empty:
                                                    matrix_rows.append(
                                                        compute_running_row(
                                                            df_czk,
                                                            f"      • {kec_name}",
                                                            z_code,
                                                            row_level=2,
                                                        )
                                                    )

                            gt_row = compute_running_row(
                                df_lt, "TOTAL KESELURUHAN", "B", row_level=0
                            )
                            matrix_rows.append(gt_row)

                            df_matrix_disp = pd.DataFrame(matrix_rows)

                            st.markdown(
                                '<div class="sla-legend">'
                                '<span><i class="dot-green"></i><b>Hijau</b>: Tercapai (≥ Target KPI)</span>'
                                '<span><i class="dot-yellow"></i><b>Kuning</b>: Warning (Mendekati Target, -5%)</span>'
                                '<span><i class="dot-red"></i><b>Merah</b>: Di Bawah Target KPI</span>'
                                '<span><i class="dot-blue"></i><b>Biru</b>: Pasca Target Utama (Target Tercapai)</span>'
                                "</div>",
                                unsafe_allow_html=True,
                            )

                            vol_col_header = "Vol Transaksi" if active_mode == "RUNSHEET_ENTRY" else "Vol Inbound"
                            table_headers = (
                                [first_col_header, vol_col_header]
                                + LT_RUNNING_BUCKETS
                                + ["Total"]
                            )
                            cell_texts = []
                            cell_fills = []
                            cell_fonts = []

                            has_kec_level = "Kecamatan" in drilldown_mode

                            for col_name in table_headers:
                                col_txt_list = []
                                col_fill_list = []
                                col_font_list = []

                                for r_idx, r_data in df_matrix_disp.iterrows():
                                    r_lvl = int(r_data["RowLevel"])
                                    is_grand_total = (
                                        r_idx == len(df_matrix_disp) - 1
                                    )
                                    is_bold_row = (r_lvl == 0) or (
                                        r_lvl == 1 and has_kec_level
                                    )
                                    z_ref = r_data["ZonaRef"]

                                    if col_name == first_col_header:
                                        col_txt_list.append(
                                            f"<b>{r_data['Label']}</b>"
                                            if is_bold_row
                                            else r_data["Label"]
                                        )
                                        if is_grand_total:
                                            col_fill_list.append(PALETTE["navy"])
                                            col_font_list.append(PALETTE["aqua"])
                                        elif r_lvl == 0:
                                            col_fill_list.append(PALETTE["blue"])
                                            col_font_list.append("#FFFFFF")
                                        elif r_lvl == 1 and has_kec_level:
                                            col_fill_list.append(
                                                "#0F294A" if IS_DARK else "#E0F2FE"
                                            )
                                            col_font_list.append(
                                                PALETTE["aqua"]
                                                if IS_DARK
                                                else PALETTE["navy"]
                                            )
                                        else:
                                            col_fill_list.append(
                                                UI_THEME["tbl_zero_bg"]
                                            )
                                            col_font_list.append(
                                                UI_THEME["chart_font"]
                                            )
                                    elif col_name == vol_col_header:
                                        vol_str = f"{int(r_data['VolAWB']):,}"
                                        col_txt_list.append(
                                            f"<b>{vol_str}</b>"
                                            if is_bold_row
                                            else vol_str
                                        )
                                        if is_grand_total:
                                            col_fill_list.append(PALETTE["navy"])
                                            col_font_list.append("#FFFFFF")
                                        elif r_lvl == 0:
                                            col_fill_list.append(PALETTE["blue"])
                                            col_font_list.append("#FFFFFF")
                                        elif r_lvl == 1 and has_kec_level:
                                            col_fill_list.append(
                                                "#0F294A" if IS_DARK else "#E0F2FE"
                                            )
                                            col_font_list.append(
                                                PALETTE["aqua"]
                                                if IS_DARK
                                                else PALETTE["navy"]
                                            )
                                        else:
                                            col_fill_list.append(
                                                UI_THEME["tbl_zero_bg"]
                                            )
                                            col_font_list.append(
                                                UI_THEME["chart_font"]
                                            )
                                    else:
                                        val_num = float(r_data[col_name])
                                        pct_str = f"{val_num:.2f}%"
                                        col_txt_list.append(
                                            f"<b>{pct_str}</b>"
                                            if is_bold_row
                                            else pct_str
                                        )
                                        targets_map = get_kpi_targets_for_row(
                                            active_mode,
                                            z_ref,
                                            pay_type_opt,
                                            svc_group_key,
                                            svc_rute_opt,
                                        )
                                        bg_c, fg_c = evaluate_kpi_cell_style(
                                            val_num,
                                            col_name,
                                            targets_map,
                                            is_parent_row=is_bold_row,
                                        )
                                        col_fill_list.append(bg_c)
                                        col_font_list.append(fg_c)

                                cell_texts.append(col_txt_list)
                                cell_fills.append(col_fill_list)
                                cell_fonts.append(col_font_list)

                            with st.container(border=True):
                                first_col_w = 1.75 if has_kec_level else 1.45
                                col_widths = (
                                    [first_col_w, 0.90]
                                    + [1.05, 1.05, 1.05]
                                    + [0.72] * 8
                                    + [0.80]
                                )
                                fig_lt_table = go.Figure(
                                    data=[
                                        go.Table(
                                            columnwidth=col_widths,
                                            header=dict(
                                                values=[
                                                    f"<b>{h}</b>"
                                                    for h in table_headers
                                                ],
                                                fill_color=PALETTE["navy"],
                                                line_color=PALETTE["cyan"],
                                                align=[
                                                    "left"
                                                    if h == first_col_header
                                                    else "center"
                                                    for h in table_headers
                                                ],
                                                font=dict(color="#FFFFFF", size=11),
                                                height=38,
                                            ),
                                            cells=dict(
                                                values=cell_texts,
                                                fill_color=cell_fills,
                                                line_color="#334155"
                                                if IS_DARK
                                                else "#CBD5E1",
                                                align=[
                                                    "left"
                                                    if h == first_col_header
                                                    else "center"
                                                    for h in table_headers
                                                ],
                                                font=dict(color=cell_fonts, size=11),
                                                height=28,
                                            ),
                                        )
                                    ]
                                )
                                max_tbl_h = 820 if has_kec_level else 620
                                fig_lt_table.update_layout(
                                    margin=dict(l=2, r=2, t=6, b=6),
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    height=min(
                                        max_tbl_h,
                                        max(
                                            250,
                                            (len(df_matrix_disp) + 1) * 30 + 35,
                                        ),
                                    ),
                                )
                                st.plotly_chart(fig_lt_table, use_container_width=True)

                            ordered_periods_chart = periods_df["periode"].tolist()
                            zona_palette = {
                                "A": PALETTE["blue"],
                                "B": PALETTE["cyan"],
                                "C": UI_THEME["zona_c_line"],
                            }
                            fig_curve = go.Figure()
                            target_line_vals = set()
                            has_any_series = False

                            for z_code in ["A", "B", "C"]:
                                df_z_slice = df_lt[df_lt["zona_code"] == z_code]
                                if df_z_slice.empty:
                                    continue

                                m_bucket, m_target, leg_lbl = (
                                    get_final_milestone_info(
                                        mode=active_mode,
                                        zona_code=z_code,
                                        pay_mode=pay_type_opt,
                                        service_group=svc_group_key,
                                        svc_display=svc_rute_opt,
                                    )
                                )
                                target_line_vals.add(m_target)

                                y_vals = []
                                text_vals = []
                                custom_vols = []
                                for p_name in ordered_periods_chart:
                                    df_pz_p = df_z_slice[
                                        df_z_slice["periode"] == p_name
                                    ]
                                    if df_pz_p.empty:
                                        y_vals.append(None)
                                        text_vals.append("")
                                        custom_vols.append(0)
                                    else:
                                        r_calc = compute_running_row(
                                            df_pz_p, p_name, z_code, 1
                                        )
                                        val_pct = round(float(r_calc[m_bucket]), 2)
                                        y_vals.append(val_pct)
                                        text_vals.append(f"{val_pct:.1f}%")
                                        custom_vols.append(int(r_calc["VolAWB"]))

                                has_any_series = True
                                fig_curve.add_trace(
                                    go.Scatter(
                                        x=ordered_periods_chart,
                                        y=y_vals,
                                        mode="lines+markers+text",
                                        name=leg_lbl,
                                        text=text_vals,
                                        textposition="top center",
                                        textfont=dict(
                                            size=10, color=zona_palette[z_code]
                                        ),
                                        line=dict(
                                            width=3.0,
                                            color=zona_palette[z_code],
                                            shape="spline",
                                        ),
                                        marker=dict(
                                            size=7, color=zona_palette[z_code]
                                        ),
                                        customdata=custom_vols,
                                        connectgaps=False,
                                        hovertemplate=(
                                            f"<b>{leg_lbl}</b><br>"
                                            "Periode: %{x}<br>"
                                            f"Capaian {m_bucket}: <b>%{{y:.2f}}%</b><br>"
                                            f"{'Transaksi Shipment' if active_mode == 'RUNSHEET_ENTRY' else 'Inbound Shipment'}: %{{customdata:,}} AWB<extra></extra>"
                                        ),
                                    )
                                )

                            if has_any_series:
                                with st.container(border=True):
                                    for idx_t, t_val in enumerate(
                                        sorted(target_line_vals)
                                    ):
                                        fig_curve.add_hline(
                                            y=t_val,
                                            line_dash="dash" if idx_t == 0 else "dot",
                                            line_color="#f59e0b"
                                            if idx_t == 0
                                            else "#28a745",
                                            annotation_text=f"Target KPI: {t_val:.0f}%",
                                            annotation_font_color="#f59e0b"
                                            if idx_t == 0
                                            else "#28a745",
                                        )

                                    enable_h_scroll = len(ordered_periods_chart) > 10
                                    xaxis_cfg = dict(
                                        categoryorder="array",
                                        categoryarray=ordered_periods_chart,
                                        tickfont=dict(
                                            color=UI_THEME["chart_font"], size=11
                                        ),
                                        showgrid=False,
                                    )
                                    if enable_h_scroll:
                                        xaxis_cfg["range"] = [
                                            len(ordered_periods_chart) - 10,
                                            len(ordered_periods_chart) - 0.5,
                                        ]
                                        xaxis_cfg["rangeslider"] = dict(
                                            visible=True,
                                            thickness=0.06,
                                            bgcolor="rgba(96, 193, 229, 0.15)",
                                        )

                                    chart_title_txt = (
                                        "<b>📈 Progress 1st Runsheet Rate</b>"
                                        if is_runsheet_sla
                                        else "<b>📈 Progress Success Rate</b>"
                                    )
                                    y_axis_title_txt = (
                                        "% Progress 1st Runsheet"
                                        if is_runsheet_sla
                                        else "% Progress Success Rate"
                                    )

                                    fig_curve.update_layout(
                                        title=dict(
                                            text=chart_title_txt,
                                            x=0,
                                            font=dict(
                                                size=15,
                                                color=UI_THEME["chart_title"],
                                            ),
                                        ),
                                        xaxis=xaxis_cfg,
                                        yaxis=dict(
                                            title=y_axis_title_txt,
                                            range=[0, 107],
                                            showgrid=True,
                                            gridcolor=UI_THEME["grid_color"],
                                            tickfont=dict(
                                                color=UI_THEME["chart_font"]
                                            ),
                                            title_font=dict(
                                                color=UI_THEME["chart_font"]
                                            ),
                                        ),
                                        legend=dict(
                                            orientation="h",
                                            yanchor="bottom",
                                            y=1.02,
                                            xanchor="right",
                                            x=1,
                                            font=dict(
                                                color=UI_THEME["chart_title"],
                                                size=11,
                                            ),
                                        ),
                                        plot_bgcolor="rgba(0,0,0,0)",
                                        paper_bgcolor="rgba(0,0,0,0)",
                                        margin=dict(
                                            l=15,
                                            r=15,
                                            t=55,
                                            b=35 if enable_h_scroll else 20,
                                        ),
                                        height=360 if enable_h_scroll else 330,
                                    )
                                    st.plotly_chart(
                                        fig_curve, use_container_width=True
                                    )

                            export_df = df_matrix_disp.drop(
                                columns=["ZonaRef", "RowLevel"]
                            ).rename(
                                columns={
                                    "Label": first_col_header,
                                    "VolAWB": "Vol_Inbound_Shipment",
                                }
                            )
                            st.download_button(
                                label=f"📥 Download CSV {section_title.split('—')[0].strip()}",
                                data=export_df.to_csv(index=False).encode("utf-8"),
                                file_name=f"SLA_Running_Total_{block_key}_{active_mode}_{svc_group_key}.csv",
                                mime="text/csv",
                                key=f"dl_{block_key}_{active_mode}",
                            )

                    # 1. SLA RUNSHEET (DITEMPATKAN DI ATAS / SEBELUM SLA LEAD TIME DELIVERY)
                    if has_runsheet_lt_schema:
                        render_running_total_sla_block(
                            block_key="sla_runsheet_1st",
                            section_title="📊 1. SLA Runsheet (% Running in Total): 1st Runsheet Performance",
                            mode="RUNSHEET_INBOUND",
                            base_ts_col="Last_Inbound",
                            bucket_col="lt_inbound_1st_runsheet_bucket",
                            service_filter_sql="",
                            default_expanded=True,
                            is_runsheet_sla=True,
                        )
                    else:
                        with st.expander(
                            "📊 1. SLA Runsheet (% Running in Total): 1st Runsheet Performance",
                            expanded=True,
                        ):
                            st.info(
                                "Kolom `lt_entry_1st_runsheet_bucket` & `lt_inbound_1st_runsheet_bucket` belum tersedia di file Parquet saat ini. "
                                "Silakan jalankan ulang `convert_to_parquet_2.py` lalu klik **🔄 Refresh & Tarik Data Terbaru** di sidebar."
                            )

                    # 2. Grafik Utama Delivery: Latest Inbound -> TGL_UPDATE_STATUS_POD (REG vs JTR/TRC)
                    render_running_total_sla_block(
                        block_key="inbound_delivered",
                        section_title="📊 2. SLA Lead Time: Latest Inbound - Delivered (REG vs JTR/TRC)",
                        mode="INBOUND",
                        base_ts_col="Last_Inbound",
                        bucket_col="lt_inbound_bucket",
                        service_filter_sql="",
                        default_expanded=True,
                    )

                    # 3. Grafik Khusus CTC (Intracity): TGL_ENTRY -> TGL_UPDATE_STATUS_POD
                    render_running_total_sla_block(
                        block_key="ctc_entry_delivered",
                        section_title="📊 3. SLA Lead Time CTC (Intracity): TGL_ENTRY - Delivered",
                        mode="CTC",
                        base_ts_col="TGL_ENTRY",
                        bucket_col="lt_entry_bucket",
                        service_filter_sql="UPPER(COALESCE(SERVICE, '')) LIKE '%CTC%'",
                        default_expanded=True,
                    )

                    # 4. Grafik Khusus YES: TGL_ENTRY -> TGL_UPDATE_STATUS_POD
                    render_running_total_sla_block(
                        block_key="yes_entry_delivered",
                        section_title="📊 4. SLA Lead Time YES: TGL_ENTRY - Delivered",
                        mode="YES",
                        base_ts_col="TGL_ENTRY",
                        bucket_col="lt_entry_bucket",
                        service_filter_sql="UPPER(COALESCE(SERVICE, '')) LIKE '%YES%'",
                        default_expanded=True,
                    )

                st.markdown("---")

                # =========================================================
                # GRAFIK TREN VOLUME INBOUND + BREAKDOWN SERVICE & COD/NON-COD
                # =========================================================
                c_tr_1, c_tr_2 = st.columns([1.8, 1.4])
                with c_tr_1:
                    st.subheader("📈 Tren Volume Inbound (Tahun 2026)")
                with c_tr_2:
                    period_options = [
                        "Harian (Daily)",
                        "Mingguan (Weekly)",
                        "Bulanan (Monthly)",
                    ]
                    if hasattr(st, "segmented_control"):
                        trend_view_mode = st.segmented_control(
                            "Pilih Periode Grafik:",
                            options=period_options,
                            default="Harian (Daily)",
                            label_visibility="collapsed",
                            key="trend_period_selector",
                        )
                        if not trend_view_mode:
                            trend_view_mode = "Harian (Daily)"
                    else:
                        trend_view_mode = st.radio(
                            "Pilih Periode Grafik:",
                            options=period_options,
                            index=0,
                            horizontal=True,
                            label_visibility="collapsed",
                            key="trend_period_selector_radio",
                        )

                col_bd_mode, col_bd_svc, col_bd_pay = st.columns([1.55, 1.35, 1.0])
                breakdown_options = [
                    "Total (All)",
                    "Per Service",
                    "Per COD/Non-COD",
                    "Service & COD/Non-COD",
                ]
                with col_bd_mode:
                    if hasattr(st, "segmented_control"):
                        trend_breakdown_mode = st.segmented_control(
                            "🔀 Mode Breakdown:",
                            options=breakdown_options,
                            default="Total (All)",
                            key="trend_breakdown_mode_seg",
                        )
                        if not trend_breakdown_mode:
                            trend_breakdown_mode = "Total (All)"
                    else:
                        trend_breakdown_mode = st.radio(
                            "🔀 Mode Breakdown:",
                            options=breakdown_options,
                            index=0,
                            horizontal=True,
                            key="trend_breakdown_mode_radio",
                        )

                with col_bd_svc:
                    selected_trend_svcs = st.multiselect(
                        "🚚 Filter Service (Kosongkan = All):",
                        options=["REG", "JTR", "CTC", "YES", "OTHER"],
                        default=[],
                        placeholder="Semua Service (All)",
                        key="trend_svc_quick_filter",
                    )

                with col_bd_pay:
                    selected_trend_pay = st.radio(
                        "💳 Filter Payment:",
                        options=["All", "Non COD", "COD"],
                        index=0,
                        horizontal=True,
                        key="trend_pay_quick_filter",
                    )

                enable_day_filter = st.checkbox(
                    "📌 Aktifkan Filter Rentang Tanggal (Day Range 1–31)", value=False
                )
                if enable_day_filter:
                    col_d1, col_d2 = st.columns(2)
                    with col_d1:
                        start_day_val = st.number_input(
                            "Dari Tanggal:", min_value=1, max_value=31, value=1
                        )
                    with col_d2:
                        end_day_val = st.number_input(
                            "Sampai Tanggal:", min_value=1, max_value=31, value=31
                        )
                    day_filter_clause = (
                        f"AND EXTRACT(DAY FROM TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')) BETWEEN {start_day_val} AND {end_day_val}"
                        if start_day_val <= end_day_val
                        else ""
                    )
                else:
                    day_filter_clause = ""

                svc_group_sql = """
                    CASE 
                        WHEN UPPER(COALESCE(SERVICE, '')) LIKE '%REG%' THEN 'REG'
                        WHEN UPPER(COALESCE(SERVICE, '')) LIKE '%JTR%' OR UPPER(COALESCE(SERVICE, '')) LIKE '%TRC%' THEN 'JTR'
                        WHEN UPPER(COALESCE(SERVICE, '')) LIKE '%CTC%' THEN 'CTC'
                        WHEN UPPER(COALESCE(SERVICE, '')) LIKE '%YES%' THEN 'YES'
                        ELSE 'OTHER'
                    END
                """
                pay_group_sql = """
                    CASE 
                        WHEN UPPER(TRIM(COALESCE(payment_type, ''))) = 'COD' THEN 'COD'
                        ELSE 'Non COD'
                    END
                """

                quick_filter_clauses = []
                if selected_trend_svcs:
                    svc_in_str = ", ".join(
                        [f"'{s}'" for s in selected_trend_svcs]
                    )
                    quick_filter_clauses.append(
                        f"({svc_group_sql}) IN ({svc_in_str})"
                    )
                if selected_trend_pay in ("Non COD", "COD"):
                    quick_filter_clauses.append(
                        f"({pay_group_sql}) = '{selected_trend_pay}'"
                    )

                quick_filter_sql = (
                    "AND " + " AND ".join(quick_filter_clauses)
                    if quick_filter_clauses
                    else ""
                )

                sql_date_expr = "TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')"

                if trend_view_mode == "Harian (Daily)":
                    sql_period_expr = f"CAST({sql_date_expr} AS DATE)"
                    sql_trend_group = f"STRFTIME({sql_date_expr}, '%d %b %Y') AS periode, {sql_period_expr} as sort_key"
                elif trend_view_mode == "Mingguan (Weekly)":
                    sql_period_expr = f"EXTRACT(WEEK FROM {sql_date_expr})"
                    sql_trend_group = f"CONCAT('Week ', CAST(CAST({sql_period_expr} AS INTEGER) AS STRING)) AS periode, {sql_period_expr} as sort_key"
                else:
                    sql_period_expr = f"STRFTIME({sql_date_expr}, '%Y-%m')"
                    sql_trend_group = f"STRFTIME({sql_date_expr}, '%b %Y') AS periode, {sql_period_expr} as sort_key"

                if trend_breakdown_mode == "Total (All)":
                    df_inbound_trend = run_query(
                        f"""
                        SELECT {sql_trend_group}, COUNT(DISTINCT AWB) AS total_awb
                        FROM v_inbound
                        {where_sql_trend}
                          AND {sql_date_expr} IS NOT NULL
                          AND EXTRACT(YEAR FROM {sql_date_expr}) = 2026
                          {day_filter_clause}
                          {quick_filter_sql}
                        GROUP BY 1, 2
                        ORDER BY sort_key ASC
                        """
                    )

                    if not df_inbound_trend.empty:
                        with st.container(border=True):
                            avg_vol = df_inbound_trend["total_awb"].mean()
                            fig_inbound = px.area(
                                df_inbound_trend,
                                x="periode",
                                y="total_awb",
                                markers=True,
                                line_shape="spline",
                                labels={"periode": "", "total_awb": "Total AWB"},
                            )
                            fig_inbound.update_traces(
                                line=dict(color=UI_THEME["trend_line"], width=3),
                                fillcolor=UI_THEME["trend_fill"],
                                marker=dict(
                                    size=6,
                                    color=UI_THEME["card_solid"],
                                    line=dict(
                                        width=2, color=UI_THEME["trend_marker"]
                                    ),
                                ),
                            )
                            fig_inbound.add_hline(
                                y=avg_vol,
                                line_dash="dash",
                                line_color="#f59e0b",
                                annotation_text=f"Rata-rata: {avg_vol:,.0f} AWB",
                                annotation_font_color="#f59e0b",
                            )
                            fig_inbound.update_layout(
                                plot_bgcolor="rgba(0,0,0,0)",
                                paper_bgcolor="rgba(0,0,0,0)",
                                font=dict(color=UI_THEME["chart_font"]),
                                xaxis=dict(showgrid=False),
                                yaxis=dict(
                                    showgrid=True,
                                    gridcolor=UI_THEME["grid_color"],
                                ),
                                margin=dict(l=15, r=15, t=25, b=15),
                                height=340,
                            )
                            st.plotly_chart(fig_inbound, use_container_width=True)
                    else:
                        st.info(
                            "Tidak ada data tren inbound pada periode yang dipilih."
                        )

                else:
                    if trend_breakdown_mode == "Per Service":
                        bd_col_sql = f"({svc_group_sql})"
                    elif trend_breakdown_mode == "Per COD/Non-COD":
                        bd_col_sql = f"({pay_group_sql})"
                    else:
                        bd_col_sql = (
                            f"CONCAT(({svc_group_sql}), ' - ', ({pay_group_sql}))"
                        )

                    df_inbound_bd = run_query(
                        f"""
                        SELECT
                            {sql_trend_group},
                            {bd_col_sql} AS breakdown_grp,
                            COUNT(DISTINCT AWB) AS total_awb
                        FROM v_inbound
                        {where_sql_trend}
                          AND {sql_date_expr} IS NOT NULL
                          AND EXTRACT(YEAR FROM {sql_date_expr}) = 2026
                          {day_filter_clause}
                          {quick_filter_sql}
                        GROUP BY 1, 2, 3
                        ORDER BY sort_key ASC, total_awb DESC
                        """
                    )

                    if not df_inbound_bd.empty:
                        with st.container(border=True):
                            periods_ordered_chart = (
                                df_inbound_bd[["periode", "sort_key"]]
                                .drop_duplicates()
                                .sort_values("sort_key")["periode"]
                                .tolist()
                            )
                            grp_order = (
                                df_inbound_bd.groupby("breakdown_grp")["total_awb"]
                                .sum()
                                .sort_values(ascending=False)
                                .index.tolist()
                            )

                            bd_color_map = {
                                "REG": PALETTE["blue"],
                                "JTR": PALETTE["cyan"],
                                "CTC": PALETTE["navy"]
                                if not IS_DARK
                                else PALETTE["aqua"],
                                "YES": "#f59e0b",
                                "OTHER": "#94a3b8",
                                "Non COD": PALETTE["blue"],
                                "COD": PALETTE["cyan"],
                                "REG - Non COD": PALETTE["blue"],
                                "REG - COD": PALETTE["cyan"],
                                "JTR - Non COD": PALETTE["navy"]
                                if not IS_DARK
                                else PALETTE["aqua"],
                                "JTR - COD": "#ec4899",
                                "CTC - Non COD": "#22c55e",
                                "CTC - COD": "#14b8a6",
                                "YES - Non COD": "#eab308",
                                "YES - COD": "#ef4444",
                                "OTHER - Non COD": "#94a3b8",
                                "OTHER - COD": "#64748b",
                            }

                            fig_inbound_bd = px.line(
                                df_inbound_bd,
                                x="periode",
                                y="total_awb",
                                color="breakdown_grp",
                                markers=True,
                                line_shape="spline",
                                category_orders={
                                    "periode": periods_ordered_chart,
                                    "breakdown_grp": grp_order,
                                },
                                color_discrete_map=bd_color_map,
                                labels={
                                    "periode": "",
                                    "total_awb": "Total AWB",
                                    "breakdown_grp": "Breakdown",
                                },
                            )
                            fig_inbound_bd.update_traces(
                                line=dict(width=2.8),
                                marker=dict(size=6),
                                hovertemplate="<b>%{fullData.name}</b><br>Periode: %{x}<br>Volume: <b>%{y:,} AWB</b><extra></extra>",
                            )
                            fig_inbound_bd.update_layout(
                                plot_bgcolor="rgba(0,0,0,0)",
                                paper_bgcolor="rgba(0,0,0,0)",
                                font=dict(color=UI_THEME["chart_font"]),
                                hovermode="x unified",
                                xaxis=dict(showgrid=False),
                                yaxis=dict(
                                    showgrid=True,
                                    gridcolor=UI_THEME["grid_color"],
                                ),
                                legend=dict(
                                    orientation="h",
                                    yanchor="bottom",
                                    y=1.02,
                                    xanchor="right",
                                    x=1,
                                    title=dict(text=""),
                                    font=dict(
                                        color=UI_THEME["chart_title"], size=11
                                    ),
                                ),
                                margin=dict(l=15, r=15, t=42, b=15),
                                height=360,
                            )
                            st.plotly_chart(fig_inbound_bd, use_container_width=True)
                    else:
                        st.info(
                            "Tidak ada data tren inbound pada kombinasi filter yang dipilih."
                        )

                st.markdown("---")
                st.subheader(
                    f"📋 Tabel Produktivitas Cabang ({trend_view_mode} — {trend_breakdown_mode})"
                )

                if trend_breakdown_mode == "Total (All)":
                    pivot_select_dims = "Cabang"
                    pivot_group_dims = "Cabang, period_raw"
                elif trend_breakdown_mode == "Per Service":
                    pivot_select_dims = f"Cabang, ({svc_group_sql}) AS Service"
                    pivot_group_dims = f"Cabang, ({svc_group_sql}), period_raw"
                elif trend_breakdown_mode == "Per COD/Non-COD":
                    pivot_select_dims = f"Cabang, ({pay_group_sql}) AS Payment"
                    pivot_group_dims = f"Cabang, ({pay_group_sql}), period_raw"
                else:
                    pivot_select_dims = f"Cabang, ({svc_group_sql}) AS Service, ({pay_group_sql}) AS Payment"
                    pivot_group_dims = (
                        f"Cabang, ({svc_group_sql}), ({pay_group_sql}), period_raw"
                    )

                df_pivot_raw = run_query(
                    f"""
                    SELECT
                        {pivot_select_dims},
                        {sql_period_expr} AS period_raw,
                        COUNT(DISTINCT AWB) AS total_awb
                    FROM v_inbound 
                    {where_sql_trend}
                      AND Cabang IN ('Malang', 'Batu', 'Blitar', 'Kepanjen', 'Bululawang', 'Turen')
                      AND {sql_period_expr} IS NOT NULL
                      AND EXTRACT(YEAR FROM {sql_date_expr}) = 2026
                      {day_filter_clause}
                      {quick_filter_sql}
                    GROUP BY {pivot_group_dims}
                    ORDER BY period_raw ASC
                    """
                )

                if not df_pivot_raw.empty:
                    with st.container(border=True):
                        if trend_view_mode == "Harian (Daily)":
                            df_pivot_raw["periode"] = pd.to_datetime(
                                df_pivot_raw["period_raw"]
                            ).dt.strftime("%d %b %Y")
                        elif trend_view_mode == "Mingguan (Weekly)":
                            df_pivot_raw["periode"] = "Week " + df_pivot_raw[
                                "period_raw"
                            ].astype(int).astype(str)
                        else:
                            df_pivot_raw["periode"] = (
                                pd.to_datetime(
                                    df_pivot_raw["period_raw"].astype(str) + "-01",
                                    errors="coerce",
                                )
                                .dt.strftime("%b %Y")
                                .fillna(df_pivot_raw["period_raw"])
                            )

                        main_cabangs = [
                            "Malang",
                            "Blitar",
                            "Batu",
                            "Kepanjen",
                            "Turen",
                            "Bululawang",
                        ]
                        svc_sort_order = ["REG", "JTR", "CTC", "YES", "OTHER"]
                        pay_sort_order = ["Non COD", "COD"]
                        periods_ordered = df_pivot_raw["periode"].unique().tolist()

                        def append_period_metrics(base_dict, slice_df):
                            prev_val = None
                            for p in periods_ordered:
                                match_val = slice_df[slice_df["periode"] == p][
                                    "total_awb"
                                ].values
                                curr_val = (
                                    int(match_val[0]) if len(match_val) > 0 else 0
                                )
                                base_dict[f"{p} (AWB)"] = curr_val
                                base_dict[f"{p} (% Growth)"] = (
                                    f"{((curr_val - prev_val) / prev_val) * 100.0:+.2f}%"
                                    if prev_val and prev_val > 0
                                    else "0.00%"
                                )
                                prev_val = curr_val if curr_val > 0 else prev_val
                            return base_dict

                        pivot_data = []
                        for cab in main_cabangs:
                            cab_df = df_pivot_raw[df_pivot_raw["Cabang"] == cab]
                            if trend_breakdown_mode == "Total (All)":
                                row_dict = append_period_metrics(
                                    {"Cabang": cab}, cab_df
                                )
                                pivot_data.append(row_dict)

                            elif trend_breakdown_mode == "Per Service":
                                avail_svcs = [
                                    s
                                    for s in svc_sort_order
                                    if s in cab_df["Service"].unique()
                                ]
                                for svc_name in avail_svcs:
                                    sub_df = cab_df[cab_df["Service"] == svc_name]
                                    row_dict = append_period_metrics(
                                        {"Cabang": cab, "Service": svc_name}, sub_df
                                    )
                                    pivot_data.append(row_dict)

                            elif trend_breakdown_mode == "Per COD/Non-COD":
                                avail_pays = [
                                    p
                                    for p in pay_sort_order
                                    if p in cab_df["Payment"].unique()
                                ]
                                for pay_name in avail_pays:
                                    sub_df = cab_df[cab_df["Payment"] == pay_name]
                                    row_dict = append_period_metrics(
                                        {"Cabang": cab, "Payment": pay_name}, sub_df
                                    )
                                    pivot_data.append(row_dict)

                            else:
                                avail_svcs = [
                                    s
                                    for s in svc_sort_order
                                    if s in cab_df["Service"].unique()
                                ]
                                for svc_name in avail_svcs:
                                    svc_df = cab_df[cab_df["Service"] == svc_name]
                                    avail_pays = [
                                        p
                                        for p in pay_sort_order
                                        if p in svc_df["Payment"].unique()
                                    ]
                                    for pay_name in avail_pays:
                                        sub_df = svc_df[
                                            svc_df["Payment"] == pay_name
                                        ]
                                        row_dict = append_period_metrics(
                                            {
                                                "Cabang": cab,
                                                "Service": svc_name,
                                                "Payment": pay_name,
                                            },
                                            sub_df,
                                        )
                                        pivot_data.append(row_dict)

                        df_final_pivot = pd.DataFrame(pivot_data)
                        tbl_height = (
                            265
                            if trend_breakdown_mode == "Total (All)"
                            else min(
                                520, max(280, (len(df_final_pivot) + 1) * 35 + 10)
                            )
                        )
                        st.dataframe(
                            df_final_pivot, use_container_width=True, height=tbl_height
                        )

                        safe_bd_tag = (
                            trend_breakdown_mode.replace(" ", "_")
                            .replace("/", "_")
                            .replace("&", "dan")
                            .replace("(", "")
                            .replace(")", "")
                        )
                        st.download_button(
                            f"📥 Download CSV Produktivitas Cabang ({trend_breakdown_mode})",
                            df_final_pivot.to_csv(index=False).encode("utf-8"),
                            f"Produktivitas_Cabang_{safe_bd_tag}.csv",
                            "text/csv",
                        )
                else:
                    st.info(
                        "Tidak ada data produktivitas cabang pada kombinasi filter yang dipilih."
                    )

                st.markdown("---")

                # =========================================================
                # ANALISIS JENIS ISI KIRIMAN (GOODS_DESCR)
                # =========================================================
                st.markdown(
                    render_section_banner(
                        "📦 Analisis Jenis Isi Kiriman (Berdasarkan GOODS_DESCR)"
                    ),
                    unsafe_allow_html=True,
                )

                if not has_goods_descr:
                    st.info(
                        "ℹ️ Kolom `GOODS_DESCR` belum tersedia di file Parquet saat ini. "
                        "Jalankan ulang `convert_to_parquet_v2.py` lalu klik **🔄 Refresh & Tarik Data Terbaru** di sidebar untuk menampilkan analisis jenis isi kiriman."
                    )
                else:
                    df_goods_total_all = run_query(
                        f"""
                        SELECT COUNT(DISTINCT AWB) AS total_awb_all
                        FROM v_inbound
                        {where_sql_no_goods}
                          AND Last_Inbound IS NOT NULL
                          AND TRIM(CAST(Last_Inbound AS VARCHAR)) NOT IN ('', '-')
                          AND TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M') IS NOT NULL
                        """
                    )
                    total_goods_awb = (
                        int(df_goods_total_all.iloc[0]["total_awb_all"] or 0)
                        if not df_goods_total_all.empty
                        else 0
                    )

                    df_goods_cat = run_query(
                        f"""
                        SELECT
                            {GOODS_CATEGORY_SQL} AS kategori_barang,
                            COUNT(DISTINCT AWB) AS jumlah_awb
                        FROM v_inbound
                        {where_sql}
                          AND Last_Inbound IS NOT NULL
                          AND TRIM(CAST(Last_Inbound AS VARCHAR)) NOT IN ('', '-')
                          AND TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M') IS NOT NULL
                        GROUP BY 1
                        ORDER BY jumlah_awb DESC
                        """
                    )

                    if not df_goods_cat.empty and total_goods_awb > 0:
                        df_goods_cat["persentase"] = (
                            df_goods_cat["jumlah_awb"] / total_goods_awb * 100.0
                        ).round(2)

                        goods_color_map = {
                            "Dokumen": "#1B365D",
                            "Pakaian": "#005A9C",
                            "Peralatan Rumah Tangga": "#60C1E5",
                            "Makanan & Minuman": "#A0E0EF",
                            "Elektronik": "#2563EB",
                            "Aksesoris": "#0D9488",
                            "Kosmetik": "#EC4899",
                            "Lain-lain": "#94A3B8",
                        }

                        g_col1, g_col2 = st.columns([1.15, 1.35])
                        with g_col1:
                            with st.container(border=True):
                                fig_goods_donut = px.pie(
                                    df_goods_cat,
                                    names="kategori_barang",
                                    values="jumlah_awb",
                                    hole=0.58,
                                    color="kategori_barang",
                                    color_discrete_map=goods_color_map,
                                )
                                fig_goods_donut.update_traces(
                                    textposition="inside",
                                    textinfo="percent",
                                    marker=dict(
                                        line=dict(color=UI_THEME["card_solid"], width=2)
                                    ),
                                    hovertemplate="<b>%{label}</b><br>Jumlah: %{value:,} AWB<br>Porsi: %{percent}<extra></extra>",
                                )
                                fig_goods_donut.update_layout(
                                    title=dict(
                                        text="<b>Proporsi Kategori Isi Kiriman</b>",
                                        x=0,
                                        font=dict(
                                            size=15, color=UI_THEME["chart_title"]
                                        ),
                                    ),
                                    annotations=[
                                        dict(
                                            text=f"<b>{total_goods_awb:,}</b><br><span style='font-size:11px;color:{UI_THEME['text_muted']}'>Total AWB</span>",
                                            x=0.5,
                                            y=0.5,
                                            font_size=15,
                                            font_color=UI_THEME["chart_title"],
                                            showarrow=False,
                                        )
                                    ],
                                    legend=dict(
                                        orientation="h",
                                        yanchor="bottom",
                                        y=-0.28,
                                        xanchor="center",
                                        x=0.5,
                                        font=dict(
                                            size=11, color=UI_THEME["chart_font"]
                                        ),
                                    ),
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    margin=dict(l=10, r=10, t=42, b=55),
                                    height=360,
                                )
                                st.plotly_chart(
                                    fig_goods_donut, use_container_width=True
                                )

                        with g_col2:
                            with st.container(border=True):
                                df_goods_bar = df_goods_cat.sort_values(
                                    "jumlah_awb", ascending=True
                                )
                                fig_goods_bar = px.bar(
                                    df_goods_bar,
                                    x="jumlah_awb",
                                    y="kategori_barang",
                                    orientation="h",
                                    text=df_goods_bar.apply(
                                        lambda r: f" {int(r['jumlah_awb']):,} ({r['persentase']:.2f}%)",
                                        axis=1,
                                    ),
                                    color="kategori_barang",
                                    color_discrete_map=goods_color_map,
                                )
                                fig_goods_bar.update_traces(
                                    textposition="outside",
                                    textfont=dict(
                                        color=UI_THEME["chart_title"], size=11
                                    ),
                                    cliponaxis=False,
                                )
                                try:
                                    fig_goods_bar.update_traces(marker_cornerradius=8)
                                except Exception:
                                    pass
                                fig_goods_bar.update_layout(
                                    title=dict(
                                        text="<b>Jumlah &amp; Persentase per Kategori</b>",
                                        x=0,
                                        font=dict(
                                            size=15, color=UI_THEME["chart_title"]
                                        ),
                                    ),
                                    showlegend=False,
                                    xaxis=dict(
                                        showgrid=True,
                                        gridcolor=UI_THEME["grid_color"],
                                        title="",
                                        tickfont=dict(color=UI_THEME["chart_font"]),
                                    ),
                                    yaxis=dict(
                                        title="",
                                        tickfont=dict(
                                            color=UI_THEME["chart_title"], size=12
                                        ),
                                    ),
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    margin=dict(l=12, r=95, t=42, b=18),
                                    height=360,
                                )
                                st.plotly_chart(
                                    fig_goods_bar, use_container_width=True
                                )

                        # Grafik Line Tren Persentase Kedatangan per Kategori (Daily / Weekly / Monthly)
                        with st.container(border=True):
                            gt_col_t, gt_col_p = st.columns([1.75, 1.25])
                            with gt_col_t:
                                st.markdown(
                                    "#### 📈 Tren Persentase Kedatangan per Jenis Isi Kiriman"
                                )
                            with gt_col_p:
                                goods_period_options = [
                                    "Harian (Daily)",
                                    "Mingguan (Weekly)",
                                    "Bulanan (Monthly)",
                                ]
                                if hasattr(st, "segmented_control"):
                                    goods_trend_mode = st.segmented_control(
                                        "Pilih Periode:",
                                        options=goods_period_options,
                                        default="Harian (Daily)",
                                        label_visibility="collapsed",
                                        key="goods_trend_period_seg",
                                    )
                                    if not goods_trend_mode:
                                        goods_trend_mode = "Harian (Daily)"
                                else:
                                    goods_trend_mode = st.radio(
                                        "Pilih Periode:",
                                        options=goods_period_options,
                                        index=0,
                                        horizontal=True,
                                        label_visibility="collapsed",
                                        key="goods_trend_period_radio",
                                    )

                            g_date_expr = "TRY_STRPTIME(Last_Inbound, '%m/%d/%Y %H:%M')"
                            if goods_trend_mode == "Harian (Daily)":
                                g_sort_expr = f"CAST({g_date_expr} AS DATE)"
                                g_period_select = f"STRFTIME({g_date_expr}, '%d %b %Y') AS periode, {g_sort_expr} AS sort_key"
                            elif goods_trend_mode == "Mingguan (Weekly)":
                                g_sort_expr = f"EXTRACT(WEEK FROM {g_date_expr})"
                                g_period_select = f"CONCAT('Week ', CAST(CAST({g_sort_expr} AS INTEGER) AS STRING)) AS periode, {g_sort_expr} AS sort_key"
                            else:
                                g_sort_expr = f"STRFTIME({g_date_expr}, '%Y-%m')"
                                g_period_select = f"STRFTIME({g_date_expr}, '%b %Y') AS periode, {g_sort_expr} AS sort_key"

                            df_goods_denom = run_query(
                                f"""
                                SELECT
                                    {g_period_select},
                                    COUNT(DISTINCT AWB) AS total_periode
                                FROM v_inbound
                                {where_sql_no_goods}
                                  AND Last_Inbound IS NOT NULL
                                  AND TRIM(CAST(Last_Inbound AS VARCHAR)) NOT IN ('', '-')
                                  AND {g_date_expr} IS NOT NULL
                                  AND EXTRACT(YEAR FROM {g_date_expr}) = 2026
                                GROUP BY 1, 2
                                """
                            )

                            df_goods_trend = run_query(
                                f"""
                                SELECT
                                    {g_period_select},
                                    {GOODS_CATEGORY_SQL} AS kategori_barang,
                                    COUNT(DISTINCT AWB) AS jumlah_awb
                                FROM v_inbound
                                {where_sql}
                                  AND Last_Inbound IS NOT NULL
                                  AND TRIM(CAST(Last_Inbound AS VARCHAR)) NOT IN ('', '-')
                                  AND {g_date_expr} IS NOT NULL
                                  AND EXTRACT(YEAR FROM {g_date_expr}) = 2026
                                GROUP BY 1, 2, 3
                                ORDER BY sort_key ASC, jumlah_awb DESC
                                """
                            )

                            if not df_goods_trend.empty and not df_goods_denom.empty:
                                df_goods_trend = df_goods_trend.merge(
                                    df_goods_denom[["periode", "total_periode"]],
                                    on="periode",
                                    how="left",
                                )
                                df_goods_trend["persentase"] = (
                                    df_goods_trend["jumlah_awb"]
                                    / df_goods_trend["total_periode"].replace(0, pd.NA)
                                    * 100.0
                                ).fillna(0).round(2)

                                g_periods_ordered = (
                                    df_goods_trend[["periode", "sort_key"]]
                                    .drop_duplicates()
                                    .sort_values("sort_key")["periode"]
                                    .tolist()
                                )
                                g_cat_order = (
                                    df_goods_trend.groupby("kategori_barang")["jumlah_awb"]
                                    .sum()
                                    .sort_values(ascending=False)
                                    .index.tolist()
                                )

                                fig_goods_line = px.line(
                                    df_goods_trend,
                                    x="periode",
                                    y="persentase",
                                    color="kategori_barang",
                                    markers=True,
                                    line_shape="spline",
                                    category_orders={
                                        "periode": g_periods_ordered,
                                        "kategori_barang": g_cat_order,
                                    },
                                    color_discrete_map=goods_color_map,
                                    custom_data=["jumlah_awb", "total_periode"],
                                    labels={
                                        "periode": "",
                                        "persentase": "Porsi (%)",
                                        "kategori_barang": "Kategori",
                                    },
                                )
                                show_goods_labels = len(chosen_goods_category) in (1, 2)
                                if show_goods_labels:
                                    fig_goods_line.update_traces(
                                        mode="lines+markers+text",
                                        texttemplate="%{customdata[0]:,}",
                                        textposition="top center",
                                        textfont=dict(
                                            size=10, color=UI_THEME["chart_title"]
                                        ),
                                        line=dict(width=2.8),
                                        marker=dict(size=7),
                                        cliponaxis=False,
                                        hovertemplate=(
                                            "<b>%{fullData.name}</b><br>"
                                            "Periode: %{x}<br>"
                                            "Porsi: <b>%{y:.2f}%</b><br>"
                                            "Jumlah: %{customdata[0]:,} / %{customdata[1]:,} AWB"
                                            "<extra></extra>"
                                        ),
                                    )
                                else:
                                    fig_goods_line.update_traces(
                                        line=dict(width=2.6),
                                        marker=dict(size=6),
                                        hovertemplate=(
                                            "<b>%{fullData.name}</b><br>"
                                            "Periode: %{x}<br>"
                                            "Porsi: <b>%{y:.2f}%</b><br>"
                                            "Jumlah: %{customdata[0]:,} / %{customdata[1]:,} AWB"
                                            "<extra></extra>"
                                        ),
                                    )
                                fig_goods_line.update_layout(
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    paper_bgcolor="rgba(0,0,0,0)",
                                    font=dict(color=UI_THEME["chart_font"]),
                                    hovermode="x unified",
                                    xaxis=dict(showgrid=False),
                                    yaxis=dict(
                                        title="Persentase Kedatangan (%)",
                                        ticksuffix="%",
                                        showgrid=True,
                                        gridcolor=UI_THEME["grid_color"],
                                    ),
                                    legend=dict(
                                        orientation="h",
                                        yanchor="bottom",
                                        y=1.02,
                                        xanchor="right",
                                        x=1,
                                        title=dict(text=""),
                                        font=dict(
                                            color=UI_THEME["chart_title"], size=11
                                        ),
                                    ),
                                    margin=dict(l=15, r=15, t=42, b=15),
                                    height=360,
                                )
                                st.plotly_chart(
                                    fig_goods_line, use_container_width=True
                                )
                            else:
                                st.info(
                                    "Tidak ada data tren kategori isi kiriman pada filter yang dipilih."
                                )

                        with st.container(border=True):
                            df_goods_tbl = df_goods_cat.rename(
                                columns={
                                    "kategori_barang": "Kategori Isi Kiriman",
                                    "jumlah_awb": "Jumlah AWB",
                                    "persentase": "Persentase (%)",
                                }
                            )
                            st.dataframe(
                                df_goods_tbl.style.format(
                                    {
                                        "Jumlah AWB": "{:,.0f}",
                                        "Persentase (%)": "{:.2f}%",
                                    }
                                ),
                                use_container_width=True,
                                hide_index=True,
                            )
                            st.download_button(
                                "📥 Download CSV Analisis Jenis Isi Kiriman",
                                df_goods_tbl.to_csv(index=False).encode("utf-8"),
                                "Analisis_Jenis_Isi_Kiriman.csv",
                                "text/csv",
                                key="dl_goods_category_csv",
                            )

                        with st.expander(
                            "📋 Detail AWB Jenis Isi Kiriman & Export CSV (On-Demand Hemat RAM)",
                            expanded=False,
                        ):
                            load_detail_goods = st.checkbox(
                                "✅ Muat Data Detail AWB ke Memori (Klik untuk menampilkan tabel & CSV)",
                                value=False,
                                key="chk_load_detail_goods",
                            )
                            if load_detail_goods:
                                type_col_sql = "Type_Shipment, " if has_new_schema else ""
                                df_goods_detail_full = run_query(
                                    f"""
                                    SELECT AWB, {type_col_sql}GOODS_DESCR, {GOODS_CATEGORY_SQL} AS Kategori_Isi_Kiriman, Last_Inbound, WUS_DATE, RUNSHEET_NO, payment_type, age_days AS "Aging (Hari)", LAST_LOCATION, Cabang, Kecamatan, SERVICE, Status_Shipment, HRS, POD_Category, POD_DESC, WUS_REMARKS, RUNSHEET_COURIER_NAME
                                    FROM v_inbound {where_sql}
                                    ORDER BY age_days DESC
                                    """
                                )
                                if not df_goods_detail_full.empty:
                                    st.dataframe(
                                        df_goods_detail_full.head(200),
                                        use_container_width=True,
                                    )
                                    st.caption(
                                        f"ℹ️ Ditampilkan 200 baris teratas di layar. Total data: **{len(df_goods_detail_full):,} AWB**."
                                    )
                                    st.download_button(
                                        label=f"📥 Download CSV Lengkap Detail AWB Jenis Isi Kiriman ({len(df_goods_detail_full):,} AWB)",
                                        data=df_goods_detail_full.to_csv(
                                            index=False
                                        ).encode("utf-8"),
                                        file_name="Detail_AWB_Jenis_Isi_Kiriman_Full.csv",
                                        mime="text/csv",
                                        key="dl_goods_detail_full_csv",
                                    )
                                    del df_goods_detail_full
                                    gc.collect()
                                else:
                                    st.info(
                                        "Tidak ada data detail AWB pada filter yang dipilih."
                                    )
                    else:
                        st.info(
                            "Tidak ada data jenis isi kiriman pada filter yang dipilih."
                        )

                st.markdown("---")

                # =========================================================
                # MATRIX INFOGRAFIS WARNA BERDASARKAN USIA SLA (H+0..>H+7)
                # =========================================================
                def render_sla_matrix_table(
                    df_raw, title_text, csv_filename, download_label
                ):
                    if df_raw.empty:
                        st.info("Tidak ada data pada filter terpilih.")
                        return

                    pivot = df_raw.pivot(
                        index="Cabang", columns="aging_group", values="total_awb"
                    ).fillna(0)
                    for col in AGING_ORDER:
                        if col not in pivot.columns:
                            pivot[col] = 0

                    pivot = pivot[AGING_ORDER]
                    pivot["Grand Total"] = pivot[AGING_ORDER].sum(axis=1)
                    pivot = pivot.sort_values(by="Grand Total", ascending=False)

                    grand_total_row = pivot.sum(axis=0)
                    grand_total_row.name = "Grand Total"

                    pivot_with_total = (
                        pd.concat([pivot, pd.DataFrame([grand_total_row])])
                        .reset_index()
                        .rename(columns={"index": "Cabang"})
                    )
                    for col in AGING_ORDER + ["Grand Total"]:
                        pivot_with_total[col] = pivot_with_total[col].astype(int)

                    headers = ["Cabang"] + AGING_ORDER + ["Grand Total"]
                    cell_texts = []
                    cell_fills = []
                    cell_fonts = []

                    for col_name in headers:
                        col_txt_list = []
                        col_fill_list = []
                        col_font_list = []
                        for r_idx, row in pivot_with_total.iterrows():
                            is_total_row = row["Cabang"] == "Grand Total"
                            val = row[col_name]
                            if col_name == "Cabang":
                                col_txt_list.append(
                                    f"<b>{val}</b>" if is_total_row else str(val)
                                )
                                col_fill_list.append(
                                    PALETTE["navy"]
                                    if is_total_row
                                    else UI_THEME["card_solid"]
                                )
                                col_font_list.append(
                                    PALETTE["aqua"]
                                    if is_total_row
                                    else UI_THEME["chart_title"]
                                )
                            elif col_name == "Grand Total":
                                col_txt_list.append(f"<b>{val:,}</b>")
                                col_fill_list.append(
                                    PALETTE["navy"]
                                    if is_total_row
                                    else PALETTE["blue"]
                                )
                                col_font_list.append("#FFFFFF")
                            else:
                                if val == 0:
                                    col_txt_list.append("")
                                    col_fill_list.append(
                                        PALETTE["navy"]
                                        if is_total_row
                                        else UI_THEME["tbl_zero_bg"]
                                    )
                                    col_font_list.append(UI_THEME["tbl_zero_fg"])
                                else:
                                    col_txt_list.append(
                                        f"<b>{val:,}</b>"
                                        if is_total_row
                                        else f"{val:,}"
                                    )
                                    if is_total_row:
                                        col_fill_list.append(PALETTE["navy"])
                                        col_font_list.append(PALETTE["aqua"])
                                    elif col_name == "H+0":
                                        col_fill_list.append("#28a745")
                                        col_font_list.append("#FFFFFF")
                                    elif col_name in ["H+1", "H+2"]:
                                        col_fill_list.append("#ffc107")
                                        col_font_list.append("#1B365D")
                                    else:
                                        col_fill_list.append("#dc3545")
                                        col_font_list.append("#FFFFFF")
                        cell_texts.append(col_txt_list)
                        cell_fills.append(col_fill_list)
                        cell_fonts.append(col_font_list)

                    with st.container(border=True):
                        st.markdown(f"#### {title_text}")
                        st.markdown(
                            '<div class="sla-legend">'
                            '<span><i class="dot-zero"></i><b>Kosong</b>: 0 AWB</span>'
                            '<span><i class="dot-green"></i><b>Hijau</b>: H+0 (SLA Aman)</span>'
                            '<span><i class="dot-yellow"></i><b>Kuning</b>: H+1 &amp; H+2 (Warning)</span>'
                            '<span><i class="dot-red"></i><b>Merah</b>: H+3 ke atas (Over SLA)</span>'
                            "</div>",
                            unsafe_allow_html=True,
                        )
                        fig_table = go.Figure(
                            data=[
                                go.Table(
                                    header=dict(
                                        values=[f"<b>{h}</b>" for h in headers],
                                        fill_color=PALETTE["navy"],
                                        line_color=PALETTE["cyan"],
                                        align=[
                                            "left" if h == "Cabang" else "center"
                                            for h in headers
                                        ],
                                        font=dict(color="#FFFFFF", size=12),
                                        height=36,
                                    ),
                                    cells=dict(
                                        values=cell_texts,
                                        fill_color=cell_fills,
                                        line_color="#334155"
                                        if IS_DARK
                                        else "#CBD5E1",
                                        align=[
                                            "left" if h == "Cabang" else "center"
                                            for h in headers
                                        ],
                                        font=dict(color=cell_fonts, size=12),
                                        height=32,
                                    ),
                                )
                            ]
                        )
                        fig_table.update_layout(
                            margin=dict(l=2, r=2, t=4, b=4),
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            height=max(260, (len(pivot_with_total) + 1) * 34 + 25),
                        )
                        st.plotly_chart(fig_table, use_container_width=True)
                        st.download_button(
                            download_label,
                            pivot_with_total.to_csv(index=False).encode("utf-8"),
                            csv_filename,
                            "text/csv",
                        )

                st.subheader("🚨 Matrix SLA Aging UnRunsheet (+PRA) per Cabang")
                df_matrix_unrun = run_query(
                    f"""
                    SELECT Cabang, aging_group, COUNT(DISTINCT AWB) AS total_awb
                    FROM v_inbound {where_sql}
                    AND Status_Shipment IN ('UnRunsheet', 'UnRunsheet with PRA')
                    AND Cabang IN ('Malang', 'Batu', 'Blitar', 'Kepanjen', 'Bululawang', 'Turen')
                    AND aging_group IN ('H+0', 'H+1', 'H+2', 'H+3', 'H+4', 'H+5', 'H+6', 'H+7', '>H+7')
                    GROUP BY Cabang, aging_group
                    """
                )
                render_sla_matrix_table(
                    df_matrix_unrun,
                    "🚨 Infografis Status SLA UnRunsheet per Cabang",
                    "Matrix_SLA_UnRunsheet.csv",
                    "📥 Download CSV Matrix SLA UnRunsheet",
                )

                st.markdown("---")
                st.subheader(
                    "🚚 Matrix SLA Inbound to Success Delivery per Cabang"
                )
                df_matrix_succ = run_query(
                    f"""
                    SELECT Cabang, wus_aging_group AS aging_group, COUNT(DISTINCT AWB) AS total_awb
                    FROM v_inbound {where_sql}
                    AND Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER')
                    AND Cabang IN ('Malang', 'Batu', 'Blitar', 'Kepanjen', 'Bululawang', 'Turen')
                    AND wus_aging_group IN ('H+0', 'H+1', 'H+2', 'H+3', 'H+4', 'H+5', 'H+6', 'H+7', '>H+7')
                    GROUP BY Cabang, wus_aging_group
                    """
                )
                render_sla_matrix_table(
                    df_matrix_succ,
                    "🚚 Infografis SLA Inbound to Success Delivery per Cabang",
                    "Matrix_SLA_Success_Delivery.csv",
                    "📥 Download CSV Matrix SLA Success Delivery",
                )

                st.markdown("---")
                st.subheader(
                    "📊 Matrix SLA Monitoring UnHRS (Success & Undelivery)"
                )
                col_h1, col_h2 = st.columns(2)
                with col_h1:
                    st.markdown("**✅ Success UnHRS (MXG)**")
                    df_unhrs_succ = run_query(
                        f"""
                        SELECT Cabang, aging_group, COUNT(DISTINCT AWB) AS total_awb
                        FROM v_inbound {where_sql}
                        AND Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER')
                        AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL)
                        AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%'
                        AND Cabang IN ('Malang', 'Batu', 'Blitar', 'Kepanjen', 'Bululawang', 'Turen')
                        AND aging_group IN ('H+0', 'H+1', 'H+2', 'H+3', 'H+4', 'H+5', 'H+6', 'H+7', '>H+7')
                        GROUP BY Cabang, aging_group
                        """
                    )
                    render_sla_matrix_table(
                        df_unhrs_succ,
                        "SLA Success UnHRS",
                        "Matrix_SLA_Success_UnHRS.csv",
                        "📥 Download CSV Success UnHRS",
                    )

                with col_h2:
                    st.markdown("**❌ Undel UnHRS (MXG)**")
                    df_unhrs_undel = run_query(
                        f"""
                        SELECT Cabang, aging_group, COUNT(DISTINCT AWB) AS total_awb
                        FROM v_inbound {where_sql}
                        AND Status_Shipment = 'UNDELIVERY'
                        AND (HRS = 'UnHRS' OR HRS = '-' OR HRS IS NULL)
                        AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%'
                        AND Cabang IN ('Malang', 'Batu', 'Blitar', 'Kepanjen', 'Bululawang', 'Turen')
                        AND aging_group IN ('H+0', 'H+1', 'H+2', 'H+3', 'H+4', 'H+5', 'H+6', 'H+7', '>H+7')
                        GROUP BY Cabang, aging_group
                        """
                    )
                    render_sla_matrix_table(
                        df_unhrs_undel,
                        "SLA Undel UnHRS",
                        "Matrix_SLA_Undel_UnHRS.csv",
                        "📥 Download CSV Undel UnHRS",
                    )

                st.markdown("---")
                st.subheader(
                    "⚡ Analisis Trend Kepatuhan SLA HRS (POD Date ➔ WUS Date)"
                )

                df_hrs_trend_all = run_query(
                    f"""
                    SELECT 
                        pod_week_num,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) IN ('A', 'B') THEN AWB END) AS succ_ab_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) IN ('A', 'B') AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group = 'H+0' THEN AWB END) AS succ_ab_tgt,
                        
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) = 'C' THEN AWB END) AS succ_c_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment IN ('SUCCESS DELIVERY', 'SUCCESS RETURN SHIPPER') AND UPPER(COALESCE(RUNSHEET_NO, '')) LIKE '%MXG%' AND UPPER(TRIM(Zona)) = 'C' AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group IN ('H+0', 'H+1') THEN AWB END) AS succ_c_tgt,

                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) IN ('A', 'B') THEN AWB END) AS undel_ab_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) IN ('A', 'B') AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group = 'H+0' THEN AWB END) AS undel_ab_tgt,

                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) = 'C' THEN AWB END) AS undel_c_tot,
                        COUNT(DISTINCT CASE WHEN Status_Shipment = 'UNDELIVERY' AND UPPER(TRIM(Zona)) = 'C' AND HRS IN ('HRS', 'HOC', 'HRI') AND hrs_aging_group IN ('H+0', 'H+1') THEN AWB END) AS undel_c_tgt
                    FROM v_inbound {where_sql}
                    AND pod_week_num IS NOT NULL
                    GROUP BY pod_week_num
                    ORDER BY pod_week_num ASC
                    """
                )

                if not df_hrs_trend_all.empty:
                    df_hrs_trend_all["week_label"] = "Week " + df_hrs_trend_all[
                        "pod_week_num"
                    ].astype(int).astype(str)
                    df_hrs_trend_all["succ_ab_pct"] = (
                        df_hrs_trend_all["succ_ab_tgt"]
                        / df_hrs_trend_all["succ_ab_tot"].replace(0, pd.NA)
                        * 100
                    ).fillna(0)
                    df_hrs_trend_all["succ_c_pct"] = (
                        df_hrs_trend_all["succ_c_tgt"]
                        / df_hrs_trend_all["succ_c_tot"].replace(0, pd.NA)
                        * 100
                    ).fillna(0)
                    df_hrs_trend_all["undel_ab_pct"] = (
                        df_hrs_trend_all["undel_ab_tgt"]
                        / df_hrs_trend_all["undel_ab_tot"].replace(0, pd.NA)
                        * 100
                    ).fillna(0)
                    df_hrs_trend_all["undel_c_pct"] = (
                        df_hrs_trend_all["undel_c_tgt"]
                        / df_hrs_trend_all["undel_c_tot"].replace(0, pd.NA)
                        * 100
                    ).fillna(0)

                    def plot_trend_area(df, y_col, title, color_hex):
                        fig = px.area(
                            df,
                            x="week_label",
                            y=y_col,
                            markers=True,
                            line_shape="spline",
                            text=df[y_col].apply(lambda x: f"{x:.1f}%"),
                        )
                        fig.update_traces(
                            line=dict(color=color_hex, width=2.8),
                            textposition="top center",
                            textfont=dict(
                                color=UI_THEME["chart_title"], size=11
                            ),
                        )
                        fig.add_hline(
                            y=95.0,
                            line_dash="dash",
                            line_color="#28a745",
                            annotation_text="Target: 95%",
                            annotation_font_color="#28a745",
                        )
                        fig.update_layout(
                            title=dict(
                                text=f"<b>{title}</b>",
                                x=0,
                                font=dict(
                                    size=13, color=UI_THEME["chart_title"]
                                ),
                            ),
                            yaxis=dict(
                                range=[0, 108],
                                title="% SLA",
                                showgrid=True,
                                gridcolor=UI_THEME["grid_color"],
                                tickfont=dict(color=UI_THEME["chart_font"]),
                            ),
                            xaxis=dict(
                                title="",
                                tickfont=dict(color=UI_THEME["chart_font"]),
                            ),
                            plot_bgcolor="rgba(0,0,0,0)",
                            paper_bgcolor="rgba(0,0,0,0)",
                            margin=dict(l=12, r=12, t=42, b=16),
                            height=280,
                        )
                        return fig

                    tc1, tc2 = st.columns(2)
                    with tc1:
                        with st.container(border=True):
                            st.plotly_chart(
                                plot_trend_area(
                                    df_hrs_trend_all,
                                    "succ_ab_pct",
                                    "Success UnHRS (Zona A&B | H+0)",
                                    PALETTE["blue"],
                                ),
                                use_container_width=True,
                            )
                    with tc2:
                        with st.container(border=True):
                            st.plotly_chart(
                                plot_trend_area(
                                    df_hrs_trend_all,
                                    "succ_c_pct",
                                    "Success UnHRS (Zona C | ≤H+1)",
                                    PALETTE["cyan"],
                                ),
                                use_container_width=True,
                            )

                    tc3, tc4 = st.columns(2)
                    with tc3:
                        with st.container(border=True):
                            st.plotly_chart(
                                plot_trend_area(
                                    df_hrs_trend_all,
                                    "undel_ab_pct",
                                    "Undel UnHRS (Zona A&B | H+0)",
                                    UI_THEME["zona_c_line"],
                                ),
                                use_container_width=True,
                            )
                    with tc4:
                        with st.container(border=True):
                            st.plotly_chart(
                                plot_trend_area(
                                    df_hrs_trend_all,
                                    "undel_c_pct",
                                    "Undel UnHRS (Zona C | ≤H+1)",
                                    "#dc3545",
                                ),
                                use_container_width=True,
                            )
                else:
                    st.info("Tidak ada data trend mingguan HRS yang tersedia.")
        else:
            st.markdown(
                f'<div class="kpi-card" style="max-width:520px;margin:40px auto;text-align:center;padding:30px;">'
                f'<div style="font-size:36px;margin-bottom:8px;">🔐</div>'
                f'<div style="font-size:18px;font-weight:800;color:{UI_THEME["text_primary"]};">Halaman Executive Terproteksi</div>'
                f'<div style="font-size:13px;color:{UI_THEME["text_secondary"]};margin-top:6px;">'
                f"Masukkan password <b>Summary Exec</b> pada panel sidebar di sebelah kiri untuk membuka Executive SLA Scorecard &amp; Analytics."
                f"</div></div>",
                unsafe_allow_html=True,
            )

except Exception as e:
    st.error(f"Terjadi kesalahan eksekusi: {e}")
