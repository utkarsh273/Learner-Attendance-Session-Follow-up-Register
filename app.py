"""Streamlit browser interface for the learner attendance register."""

from __future__ import annotations

import csv
import sqlite3
import sys
import tempfile
import time
from datetime import date
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
_tab_auth_marker = components.declare_component(
    "learner_register_tab_auth",
    path=str(PROJECT_ROOT / "components" / "tab_auth"),
)
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from attendance_register.utils.database import DB_PATH
from attendance_register.models import Batch, User

def _apply_styles() -> None:
    """Applies the shared application styles on every Streamlit rerun."""
    st.markdown(
        """
        <style>
        :root {
            --ink: #172844;
            --muted: #6f7d92;
            --line: #e3eaf2;
            --paper: #ffffff;
            --canvas: #f3f6fb;
            --navy: #101b33;
            --teal: #247b83;
            --coral: #d44759;
        }
        .stApp {
            background:
                radial-gradient(ellipse at 95% 0%, rgba(47, 130, 143, .08), transparent 34rem),
                var(--canvas);
            color: var(--ink);
        }
        .stApp, .stApp * { caret-color: transparent; }
        .stApp input:not([type="checkbox"]):not([type="radio"]),
        .stApp textarea, .stApp [contenteditable="true"], .stApp [role="textbox"] {
            caret-color: #172844 !important;
        }
        [data-testid="stMainBlockContainer"] { max-width: 1540px; padding-top: 2rem; }
        [data-testid="stHeader"] { background: rgba(243, 246, 251, .86); }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #101b33 0%, #142746 68%, #173c52 100%);
            border-right: 1px solid rgba(255,255,255,.07);
        }
        [data-testid="stSidebar"] * { color: #edf3ff; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #aebbd3; }
        .sidebar-user-meta {
            margin: .3rem 0 .85rem; color: #dbe8fa !important; font-size: .84rem;
            line-height: 1.55; overflow-wrap: anywhere;
        }
        .sidebar-user-meta span {
            color: #8ff0e2 !important; -webkit-text-fill-color: #8ff0e2 !important;
            font-weight: 750; text-decoration: underline; text-underline-offset: 2px;
        }
        .sidebar-user-meta strong { color: #fff !important; font-weight: 750; }
        .st-key-sidebar-account-actions {
            margin-top: 1rem; padding-top: .85rem;
            border-top: 1px solid rgba(219,232,250,.24);
        }
        .st-key-sidebar-account-actions [data-testid="stHorizontalBlock"] { gap: .55rem; }
        .st-key-sidebar-account-actions button {
            min-height: 2.7rem; white-space: nowrap; font-weight: 700;
            border: 1px solid rgba(219,232,250,.28);
            background: rgba(255,255,255,.12); color: #fff !important;
        }
        .st-key-sidebar-account-actions button:hover {
            border-color: #55c7c1; background: rgba(85,199,193,.2);
        }
        .side-brand {
            display: flex; align-items: center; gap: .8rem; padding: .45rem .15rem 1rem;
        }
        .brand-mark {
            display: grid; place-items: center; width: 43px; height: 43px;
            border-radius: 14px; color: #fff; font-weight: 800; letter-spacing: -.04em;
            background: linear-gradient(145deg, #47b5b1, #267987);
            box-shadow: 0 8px 20px rgba(24, 157, 163, .26);
        }
        .side-brand > div { min-width: 0; }
        .brand-title { font-size: .9rem; font-weight: 750; color: #fff; line-height: 1.25; overflow-wrap: anywhere; }
        .brand-caption { color: #9eacc5; font-size: .73rem; margin-top: .24rem; }
        [data-testid="stSidebar"] div[role="radiogroup"] { gap: .28rem; }
        [data-testid="stSidebar"] div[role="radiogroup"] label {
            padding: .48rem .7rem; border-radius: 11px; transition: background .18s ease;
        }
        [data-testid="stSidebar"] div[role="radiogroup"] label:hover {
            background: rgba(255,255,255,.08);
        }
        [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(100deg, rgba(65,180,181,.25), rgba(65,180,181,.08));
            box-shadow: inset 3px 0 #55c7c1;
        }
        .database-pill {
            padding: .72rem .8rem; border-radius: 12px; background: rgba(231,241,255,.1);
            border: 1px solid rgba(231,241,255,.13); color: #e4edff;
            font-size: .8rem; word-break: break-all;
        }
        .hero {
            position: relative; overflow: hidden; display: flex; align-items: center;
            justify-content: space-between; gap: 1.5rem; min-height: 145px;
            padding: 1.55rem 1.8rem; border-radius: 22px; margin: .15rem 0 1.55rem;
            background: linear-gradient(112deg, #142443 0%, #1a3d62 58%, #24777e 100%);
            color: white; box-shadow: 0 16px 38px rgba(20, 36, 68, .15);
        }
        .hero::after {
            content: ""; position: absolute; width: 250px; height: 250px; right: 8%; top: -145px;
            border-radius: 50%; border: 1px solid rgba(255,255,255,.12);
            box-shadow: 0 0 0 28px rgba(255,255,255,.035), 0 0 0 58px rgba(255,255,255,.025);
        }
        .hero-copy { position: relative; z-index: 1; }
        .hero-eyebrow {
            display: inline-block; color: #84ded5; font-size: .68rem; font-weight: 800;
            letter-spacing: .16em; text-transform: uppercase; margin-bottom: .58rem;
        }
        .hero h1 { color: white; font-size: clamp(1.55rem, 2.3vw, 2.05rem); margin: 0 0 .42rem; letter-spacing: -.035em; }
        .hero p { color: #d4e0f4; margin: 0; font-size: .96rem; }
        .hero-stamp {
            position: relative; z-index: 1; display: grid; place-items: center;
            width: 74px; height: 74px; flex: 0 0 74px; border-radius: 23px;
            background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.16);
            color: #d9fffa; font-size: 1.8rem; box-shadow: inset 0 1px rgba(255,255,255,.12);
        }
        h2, h3 { color: var(--ink); letter-spacing: -.025em; }
        h2 { margin-top: 1.45rem; }
        [data-testid="stSubheader"] { padding-bottom: .55rem; border-bottom: 1px solid var(--line); }
        p, label, [data-testid="stCaptionContainer"] { color: var(--muted); }
        div[data-testid="stMetric"] {
            position: relative; overflow: hidden; min-height: 112px;
            background: linear-gradient(145deg, #fff 15%, #f9fbfe 100%);
            border: 1px solid var(--line); padding: 16px 18px; border-radius: 17px;
            box-shadow: 0 7px 22px rgba(26, 44, 74, .045);
            transition: transform .18s ease, box-shadow .18s ease;
        }
        div[data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: 0 12px 28px rgba(26,44,74,.08); }
        div[data-testid="stMetric"] label { color: var(--muted); font-size: .78rem; font-weight: 650; }
        div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: var(--ink); font-weight: 750; letter-spacing: -.045em; }
        div[data-testid="stForm"] {
            background: var(--paper); border: 1px solid var(--line); padding: 1.25rem;
            border-radius: 17px; box-shadow: 0 8px 24px rgba(26,44,74,.035);
        }
        div[data-testid="stExpander"] {
            background: rgba(255,255,255,.75); border: 1px solid var(--line);
            border-radius: 14px; overflow: hidden;
        }
        [data-testid="stSidebar"] [data-testid="stExpander"] {
            background: #f7f9fc !important; border-color: #b9c8da !important;
            color: #172844 !important;
        }
        [data-testid="stSidebar"] [data-testid="stExpander"] summary,
        [data-testid="stSidebar"] [data-testid="stExpander"] summary *,
        [data-testid="stSidebar"] [data-testid="stExpander"] label,
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stCaptionContainer"] {
            color: #243651 !important; -webkit-text-fill-color: #243651 !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebar"] [data-testid="stExpander"] input,
        [data-testid="stSidebar"] [data-testid="stExpander"] textarea,
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
            background: #fff !important; color: #172844 !important;
            -webkit-text-fill-color: #172844 !important; opacity: 1 !important;
            border-color: #aebdd0 !important;
        }
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-baseweb="select"] *,
        [data-testid="stSidebar"] [data-testid="stExpander"] input::placeholder {
            color: #172844 !important; -webkit-text-fill-color: #172844 !important;
            opacity: 1 !important;
        }
        div[data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: .4rem; background: #eaf0f7; padding: .35rem; border-radius: 13px;
        }
        div[data-testid="stTabs"] button[data-baseweb="tab"] {
            border-radius: 10px; padding: .55rem .9rem; color: #53647b; font-weight: 650;
        }
        div[data-testid="stTabs"] button[aria-selected="true"] {
            background: #fff; color: #18375a; box-shadow: 0 2px 8px rgba(30,50,80,.1);
        }
        [data-testid="stDataFrame"] {
            border: 1px solid var(--line); border-radius: 14px; overflow: hidden;
            box-shadow: 0 5px 18px rgba(26,44,74,.035);
        }
        div[data-testid="stTextInput"] input, div[data-testid="stNumberInput"] input,
        div[data-testid="stDateInput"] input, div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
        div[data-testid="stTextArea"] textarea {
            border-radius: 10px; border-color: #dce4ee; background: #fbfcfe;
        }
        div[data-testid="stTextInput"] input:focus, div[data-testid="stNumberInput"] input:focus,
        div[data-testid="stDateInput"] input:focus, div[data-testid="stTextArea"] textarea:focus {
            border-color: #328c92; box-shadow: 0 0 0 3px rgba(50,140,146,.13);
        }
        div.stButton > button, div.stDownloadButton > button, button[kind="primary"] {
            min-height: 2.65rem; border-radius: 10px; font-weight: 700;
            transition: transform .15s ease, box-shadow .15s ease;
        }
        div.stButton > button:not([kind*="primary"]),
        div.stDownloadButton > button {
            color: #172844 !important; -webkit-text-fill-color: #172844 !important;
            background: #fff !important; border: 1px solid #cbd6e3 !important;
        }
        div.stButton > button:hover, div.stDownloadButton > button:hover {
            transform: translateY(-1px); box-shadow: 0 7px 16px rgba(24,52,79,.12);
        }
        button[kind*="primary"] {
            background: linear-gradient(105deg, #ad263f, #98223a) !important;
            border: 0 !important; color: #fff !important;
            -webkit-text-fill-color: #fff !important;
            opacity: 1 !important;
        }
        button[kind*="primary"] *, button[kind*="primary"] p,
        div[data-testid="stFormSubmitButton"] button,
        div[data-testid="stFormSubmitButton"] button * {
            color: #fff !important; -webkit-text-fill-color: #fff !important;
            opacity: 1 !important; text-shadow: none !important;
        }
        div[data-testid="stFormSubmitButton"] button {
            background: linear-gradient(105deg, #ad263f, #98223a) !important;
            border: 0 !important;
        }
        div[data-testid="stFormSubmitButton"] button:disabled {
            background: #596a80 !important;
        }
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stFormSubmitButton"] button,
        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stFormSubmitButton"] button * {
            color: #fff !important; -webkit-text-fill-color: #fff !important;
            opacity: 1 !important;
        }
        button[kind*="primary"]:disabled {
            background: #596a80 !important; color: #fff !important;
            -webkit-text-fill-color: #fff !important; opacity: 1 !important;
        }
        [data-testid="stAlert"] { border-radius: 13px; border: 1px solid rgba(30,55,85,.08); }
        hr { border-color: var(--line); }
        .app-footer {
            margin-top: 2.2rem; padding: .9rem 0; border-top: 1px solid var(--line);
            color: #8190a4; font-size: .78rem;
        }
        @media (max-width: 700px) {
            [data-testid="stMainBlockContainer"] { padding: 1rem .8rem 2rem; }
            .hero { min-height: 120px; padding: 1.15rem; border-radius: 17px; }
            .hero-stamp { width: 52px; height: 52px; flex-basis: 52px; border-radius: 16px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _database_is_initialized() -> tuple[bool, str]:
    """Checks whether the project database has the tables and columns required by the GUI.

    Args:
        None.

    Returns:
        tuple[bool, str]: Readiness and a message for the user.
    """
    expected_tables = {
        "app_users",
        "learners",
        "batches",
        "sessions",
        "attendance",
        "followups",
        "learner_batch_allocations",
    }
    connection = None
    try:
        connection = sqlite3.connect(DB_PATH)
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        missing_tables = expected_tables - tables
        if missing_tables:
            return False, "Missing tables: " + ", ".join(sorted(missing_tables))
        session_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(sessions)")
        }
        if "attendance_finalized" not in session_columns:
            return False, "The sessions table needs the attendance_finalized migration."
        auth_columns = {row[1] for row in connection.execute("PRAGMA table_info(app_users)")}
        required_auth_columns = {
            "email", "email_verified", "verification_code_hash",
            "verification_expires_at", "verification_sent_at", "verification_attempts",
        }
        missing_auth_columns = required_auth_columns - auth_columns
        if missing_auth_columns:
            return False, "The app_users table needs the email-verification migration. Run python ./scripts/init_db.py."
    except sqlite3.Error as error:
        return False, str(error)
    finally:
        if connection is not None:
            connection.close()
    return True, "Database schema is ready."


ready, database_message = _database_is_initialized()
if not ready:
    st.error("The attendance database is not initialized for this application.")
    st.write(database_message)
    st.markdown("From the project folder, run:")
    st.code("python .\\scripts\\init_db.py", language="powershell")
    st.stop()

from attendance_register.repositories.attendance_repository import (
    list_attendance,
    list_learner_attendance_history,
    search_attendance,
    update_attendance_status,
)
from attendance_register.repositories.learner_repository import (
    get_learner_batch_allocations,
    learner_was_in_batch_on_date,
    list_learners_ever_in_batch,
)
from attendance_register.reports.absence_followup_report import (
    generate_absence_followup_report,
)
from attendance_register.reports.batch_attendance_report import (
    generate_batch_attendance_report,
)
from attendance_register.reports.learner_attendance_report import (
    generate_learner_attendance_report,
)
from attendance_register.services.auth_service import (
    authenticate_user, create_persistent_session, create_user, delete_user,
    get_persistent_session_user, get_user, list_users, register_signup,
    resend_signup_code, reset_user_password, revoke_persistent_session,
    update_user_access, update_username, verify_signup_code,
)
from attendance_register.services.attendance_import_service import (
    export_attendance_csv,
)
from attendance_register.services.attendance_service import (
    calculate_batch_attendance_summary,
    calculate_learner_attendance,
    delete_attendance_record,
)
from attendance_register.services.attendance_workflow_service import (
    import_attendance_with_followup,
    record_attendance_with_followup,
)
from attendance_register.services.batch_service import (
    create_batch,
    delete_batch,
    list_batches,
    search_batch,
    update_batch,
)
from attendance_register.services.dashboard_service import get_dashboard_summary
from attendance_register.services.followup_service import (
    list_followups,
    list_followups_by_batch,
    update_followup_notes,
    update_followup_status,
)
from attendance_register.services.learner_service import (
    assign_learner_to_batch,
    change_learner_batch,
    delete_learner,
    list_learners,
    register_learner,
    search_learners_by_name,
    update_learner_status,
)
from attendance_register.services.session_service import (
    create_session,
    delete_session,
    finalize_session_attendance,
    list_sessions,
    reopen_session_attendance,
    update_session,
)



def _login_screen() -> None:
    """Displays sign-in, self-signup, and email-verification workflows."""
    st.markdown(
        "<div class='hero'><div class='hero-copy'><span class='hero-eyebrow'>SECURE WORKSPACE</span>"
        "<h1>Learner Attendance &amp; Session Follow-up Register</h1><p>Sign in or create an account to manage attendance and follow-ups.</p></div>"
        "<div class='hero-stamp'>🔐</div></div>", unsafe_allow_html=True,
    )
    left, center, right = st.columns([1, 1.2, 1])
    with center:
        st.session_state.setdefault("auth_view", "Sign in")
        pending_email = st.session_state.get("pending_signup_email")
        if pending_email:
            auth_view = "Verify email"
            st.subheader("Verify your email")
        else:
            auth_view = st.radio(
                "Account access", ["Sign in", "Sign up"], horizontal=True,
                label_visibility="collapsed", key="auth_view",
            )
        if auth_view == "Sign in":
            with st.form("login_form"):
                username = st.text_input("Username", autocomplete="username")
                password = st.text_input("Password", type="password", autocomplete="current-password")
                submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
            if submitted:
                try:
                    user = authenticate_user(username, password)
                except Exception as error:
                    st.error(f"Could not sign in: {error}")
                    return
                if user is None:
                    st.error("Username or password is incorrect, or this account is unavailable.")
                else:
                    token, expires_at = create_persistent_session(user.user_id)
                    _tab_auth_marker(
                        mode="set", token=token,
                        key=f"tab_auth_set_{token[:12]}", default=None,
                    )
                    st.session_state.pop("auth_force_signed_out", None)
                    st.session_state.pop("auth_tab_signed_out", None)
                    st.session_state["app_user"] = user
                    st.session_state["auth_session_token"] = token
                    st.session_state["app_auth_last_activity"] = time.monotonic()
                    # The tab component stores the token and triggers the app rerun.
                    st.success("Signed in successfully.")

        elif auth_view == "Sign up":
            st.caption("Use your own details. We will email a one-time verification code.")
            with st.form("signup_form", clear_on_submit=True):
                signup_username = st.text_input("Choose a username", autocomplete="username")
                signup_email = st.text_input("Email address", autocomplete="email")
                signup_password = st.text_input("Choose a password (12+ characters)", type="password", autocomplete="new-password")
                confirm_password = st.text_input("Confirm password", type="password", autocomplete="new-password")
                signup_submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
            if signup_submitted:
                if signup_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        email = register_signup(signup_username, signup_email, signup_password)
                        st.session_state["pending_signup_email"] = email
                        st.session_state["signup_notice"] = "Verification code sent. Enter the code from your email to finish creating your account."
                        st.rerun()
                    except (ValueError, RuntimeError, sqlite3.Error) as error:
                        _show_error(error)

        else:
            st.caption("Enter the latest code sent to your email address. Codes expire after 10 minutes.")
            pending_email = st.session_state.get("pending_signup_email")
            signup_notice = st.session_state.pop("signup_notice", None)
            if signup_notice:
                st.success(signup_notice)
            if pending_email:
                with st.form("verify_signup_form"):
                    verification_code = st.text_input("Six-digit verification code", max_chars=6)
                    verify_submitted = st.form_submit_button("Verify email and sign in", type="primary", use_container_width=True)
                if verify_submitted:
                    try:
                        user = verify_signup_code(pending_email, verification_code)
                        st.session_state.pop("auth_tab_signed_out", None)
                        st.session_state["app_user"] = user
                        st.session_state["app_auth_last_activity"] = time.monotonic()
                        st.session_state.pop("pending_signup_email", None)
                        st.rerun()
                    except (ValueError, RuntimeError, sqlite3.Error) as error:
                        _show_error(error)
            else:
                st.info("Start from Sign up to receive a verification code.")
            if pending_email and st.button("Send a new verification code", key="resend_signup_code"):
                try:
                    resend_signup_code(pending_email)
                    st.success("A new code was sent. Any earlier code is now invalid.")
                except (ValueError, RuntimeError, sqlite3.Error) as error:
                    _show_error(error)
        st.caption(
            "The first account to verify its email becomes Admin. Later self-signups start as Viewer; "
            "an admin can change roles in User accounts."
        )


def _admin_user_panel(acting_user: User) -> None:
    """Provides admin-only account creation, access changes, and password resets."""
    st.markdown(
        "<div class='hero'><div class='hero-copy'><span class='hero-eyebrow'>"
        "ACCESS CONTROL</span><h1>User accounts</h1><p>Manage staff sign-in and permissions.</p></div>"
        "<div class='hero-stamp'>👥</div></div>", unsafe_allow_html=True,
    )
    with st.form("create_app_user_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns([1, 1, 1, .8])
        username = c1.text_input("New username")
        email = c2.text_input("Email address (optional)")
        password = c3.text_input("Initial password (12+ characters)", type="password")
        role = c4.selectbox("Role", ["admin", "trainer", "viewer"], key="new_user_role")
        submitted = st.form_submit_button("Create account", type="primary")
    if submitted:
        try:
            create_user(username, password, role, email=email or None)
            st.success(f"Account '{username.strip()}' created.")
            st.rerun()
        except (ValueError, sqlite3.Error) as error:
            _show_error(error)

    users = list_users()
    if users:
        st.subheader("Registered accounts")
        for account in users:
            verification = (
                "Email verified" if account.email_verified else "Email not verified"
            ) if account.email else "No email on file"
            account_state = "Active" if account.is_active else "Disabled"
            with st.container(border=True):
                st.markdown(f"**{account.username}** · {account.role.title()}")
                st.caption(
                    f"ID {account.user_id} · {account.email or '—'} · "
                    f"{verification} · {account_state}"
                )
        by_id = {u.user_id: u for u in users}
        with st.form("update_app_user_form"):
            target_id = st.selectbox("Account to update", list(by_id), format_func=lambda i: f"{by_id[i].username} · {by_id[i].role}")
            target = by_id[target_id]
            new_username = st.text_input(
                "Username", value=target.username, key=f"account_username_{target_id}",
            )
            c1, c2 = st.columns(2)
            new_role = c1.selectbox(
                "Assigned role", ["admin", "trainer", "viewer"],
                index=["admin", "trainer", "viewer"].index(target.role),
            )
            active = c2.checkbox("Account active", value=target.is_active)
            save_access = st.form_submit_button("Save account")
        if save_access:
            try:
                update_username(target_id, new_username)
                update_user_access(target_id, new_role, active, acting_user.user_id)
                st.success("Username and account access updated. Email remains a separate field.")
                st.rerun()
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)

        with st.form("reset_app_user_password_form"):
            reset_id = st.selectbox("Account for password reset", list(by_id), format_func=lambda i: by_id[i].username)
            new_password = st.text_input("New password (12+ characters)", type="password")
            confirm_password = st.text_input("Confirm new password", type="password")
            reset = st.form_submit_button("Reset password")
        if reset:
            if new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    reset_user_password(reset_id, new_password)
                    st.success("Password reset. Share the new password securely with the account owner.")
                except (ValueError, sqlite3.Error) as error:
                    _show_error(error)

        with st.form("delete_app_user_form"):
            delete_id = st.selectbox(
                "Account to delete", list(by_id),
                format_func=lambda i: f"{by_id[i].username} · {by_id[i].role}",
            )
            confirm_delete = st.checkbox("I understand this permanently deletes the selected account.")
            delete_submitted = st.form_submit_button(
                "Delete account", type="primary", disabled=not confirm_delete,
            )
        if delete_submitted:
            deleting_self = delete_id == acting_user.user_id
            try:
                delete_user(delete_id, acting_user.user_id)
                st.success("Account deleted.")
                if deleting_self:
                    active_token = st.session_state.get("auth_session_token")
                    if active_token:
                        st.session_state["pending_signout_token"] = active_token
                    st.session_state["auth_force_signed_out"] = True
                    st.session_state.pop("app_user", None)
                    st.session_state.pop("auth_session_token", None)
                    st.session_state.pop("app_auth_last_activity", None)
                st.rerun()
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)


LEARNER_COLUMNS = [
    "Learner ID", "Name", "Email", "Contact", "Current batch ID",
    "Withdrawal date", "Status",
]
BATCH_COLUMNS = ["Batch ID", "Batch name", "Timing", "Start date", "Status"]
SESSION_COLUMNS = [
    "Session ID", "Batch ID", "Timing", "Session date", "Topic",
    "Trainer", "Status", "Attendance finalized",
]
ATTENDANCE_COLUMNS = [
    "Attendance ID", "Batch ID", "Learner ID", "Session ID", "Date", "Status",
]
ATTENDANCE_STATUSES = ["Present", "Absent", "Late", "Excused"]
FOLLOWUP_STATUSES = [
    "Pending", "Contacted", "Response Received", "Resolved", "No Response",
]


def _show_centered_table(frame: pd.DataFrame) -> None:
    """Renders a centered, sortable table with the app's existing grid styling."""
    headers = "".join(
        f'<th data-column="{index}" tabindex="0">{escape(str(column))}</th>'
        for index, column in enumerate(frame.columns)
    )
    body_rows = []
    for row in frame.itertuples(index=False, name=None):
        display_values = []
        for value in row:
            is_missing = pd.isna(value)
            display_values.append("None" if is_missing else str(value))
        cells = "".join(
            f"<td>{escape(value)}</td>"
            for value in display_values
        )
        body_rows.append(f"<tr>{cells}</tr>")

    height = min(520, max(110, 48 + len(body_rows) * 36))
    markup = f'''<!doctype html>
<html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: transparent; color: #172844;
  font-family: "Source Sans Pro", "Segoe UI", sans-serif; font-size: 13px; }}
.table-wrap {{ width: 100%; max-height: {height}px; overflow: auto; border: 1px solid #e5e1dc;
  border-radius: 10px; background: #fff; }}
table {{ width: 100%; border-collapse: separate; border-spacing: 0; }}
th, td {{ padding: 8px 9px; text-align: center; border-right: 1px solid #e5e1dc;
  border-bottom: 1px solid #e5e1dc; white-space: nowrap; }}
th:last-child, td:last-child {{ border-right: 0; }}
tbody tr:last-child td {{ border-bottom: 0; }}
th {{ position: sticky; top: 0; z-index: 1; background: #f7f6f4; color: #53647c;
  font-weight: 500; cursor: pointer; user-select: none; }}
th:hover {{ background: #efedea; }}
tbody tr {{ background: #fff; }}
tbody tr:hover {{ background: #f7f9fc; }}
</style></head><body>
<div class="table-wrap"><table><thead><tr>{headers}</tr></thead>
<tbody>{''.join(body_rows)}</tbody></table></div>
<script>
(() => {{
  const table = document.querySelector("table");
  const collator = new Intl.Collator(undefined, {{numeric: true, sensitivity: "base"}});
  table.querySelectorAll("th").forEach((header) => {{
    let ascending = true;
    const sort = () => {{
      const column = Number(header.dataset.column);
      const rows = Array.from(table.tBodies[0].rows);
      rows.sort((left, right) => {{
        const a = left.cells[column].textContent.trim();
        const b = right.cells[column].textContent.trim();
        const order = collator.compare(a, b);
        return (ascending ? order : -order);
      }});
      ascending = !ascending;
      rows.forEach((row) => table.tBodies[0].appendChild(row));
    }};
    header.addEventListener("click", sort);
    header.addEventListener("keydown", (event) => {{
      if (event.key === "Enter" || event.key === " ") {{ event.preventDefault(); sort(); }}
    }});
  }});
}})();
</script></body></html>'''
    components.html(markup, height=height, scrolling=False)


def _show_table(rows, columns: list[str], empty_message: str) -> None:
    """Displays rows in a consistent full-width table.

    Args:
        rows: Iterable of row values.
        columns (list[str]): Display column names.
        empty_message (str): Message shown when there are no rows.

    Returns:
        None: Displays the rows or the empty-state message.
    """
    if rows:
        display_rows = [
            tuple(row) if hasattr(row, "__dataclass_fields__") else row
            for row in rows
        ]
        frame = pd.DataFrame(display_rows, columns=columns)
        _show_centered_table(frame)
    else:
        st.info(empty_message)


def _show_error(error: Exception) -> None:
    """Shows a user-friendly operation error.

    Args:
        error (Exception): Error raised by the application operation.

    Returns:
        None: Displays the error message.
    """
    st.error(str(error))


def _download_csv(label: str, rows: list[dict], filename: str, key: str) -> None:
    """Provides a CSV download for report rows.

    Args:
        label (str): Button label.
        rows (list[dict]): Rows to encode as CSV.
        filename (str): Download filename.
        key (str): Unique Streamlit widget key.

    Returns:
        None: Displays a CSV download button.
    """
    data = pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")
    st.download_button(label, data, file_name=filename, mime="text/csv", key=key)


def _active_batches() -> list[Batch]:
    """Returns batches that can receive learners or sessions.

    Args:
        None.

    Returns:
        list[tuple]: Batch rows whose status is Active.
    """
    return [batch for batch in list_batches() if batch[4] == "Active"]


def _batch_label(batch_id: int) -> str:
    """Formats a batch identifier with its name for a selector.

    Args:
        batch_id (int): Batch identifier.

    Returns:
        str: Batch ID and its display name.
    """
    batch = search_batch(batch_id)
    return f"Batch {batch_id} · {batch[1]}" if batch else f"Batch {batch_id}"


def _hero(title: str, description: str) -> None:
    """Displays the page title and short description.

    Args:
        title (str): Page heading.
        description (str): Short explanation of the page.

    Returns:
        None: Renders the page banner.
    """
    st.markdown(
        f'<div class="hero"><div class="hero-copy">'
        f'<span class="hero-eyebrow">Learner operations · Register · Track · Support</span>'
        f'<h1>{title}</h1><p>{description}</p></div>'
        f'<div class="hero-stamp">✦</div></div>',
        unsafe_allow_html=True,
    )


def _dashboard() -> None:
    """Renders the dashboard summary and current project activity.

    Args:
        None.

    Returns:
        None: Renders dashboard metrics and tables.
    """
    _hero("Attendance overview", "A clear snapshot of learners, batches, and recorded attendance.")
    summary = get_dashboard_summary()
    learners = summary["learners"]
    batches = summary["batches"]
    attendance = summary["attendance"]

    st.subheader("Learners")
    cols = st.columns(5)
    for col, label, value in zip(
        cols,
        ["Total", "Active", "On hold", "Withdrawn", "Completed"],
        [learners["total"], learners["active"], learners["on_hold"], learners["withdrawn"], learners["completed"]],
    ):
        col.metric(label, value)

    st.subheader("Batches")
    cols = st.columns(4)
    for col, label, value in zip(
        cols,
        ["Total", "Active", "On hold", "Completed"],
        [batches["total"], batches["active"], batches["on_hold"], batches["completed"]],
    ):
        col.metric(label, value)

    st.subheader("Attendance records")
    cols = st.columns(5)
    for col, label, key in zip(
        cols,
        ["Total", "Present", "Absent", "Late", "Excused"],
        ["total", "present", "absent", "late", "excused"],
    ):
        col.metric(label, attendance[key])

    st.subheader("Recently added learners")
    _show_table(list_learners()[-8:][::-1], LEARNER_COLUMNS, "No learners registered yet.")


def _learners_page() -> None:
    """Renders learner registration, directory, and batch-transfer workflows.

    Args:
        None.

    Returns:
        None: Renders learner forms and data.
    """
    _hero("Learners", "Register learners, find their records, and manage batch assignments.")
    active_batches = _active_batches()
    batch_ids = [batch[0] for batch in active_batches]

    with st.expander("Register a learner", expanded=True):
        with st.form("register_learner_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Learner name *")
            email = c2.text_input("Email")
            contact = c1.text_input("Contact number")
            batch_id = c2.selectbox(
                "Initial batch",
                [None, *batch_ids],
                format_func=lambda value: "Unassigned" if value is None else _batch_label(value),
            )
            assignment_date = st.date_input("Batch assignment date", value=date.today())
            submitted = st.form_submit_button("Register learner", type="primary")
        if submitted:
            try:
                learner_id = register_learner(
                    name=name.strip(),
                    batch_id=batch_id,
                    email=email.strip() or None,
                    contact=contact.strip() or None,
                    assigned_from=assignment_date.isoformat() if batch_id is not None else None,
                )
                st.success(f"Learner registered. Learner ID: {learner_id}")
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)

    st.subheader("Learner directory")
    query = st.text_input("Search by name", placeholder="Type a learner name")
    learners = search_learners_by_name(query.strip()) if query.strip() else list_learners()
    _show_table(learners, LEARNER_COLUMNS, "No learners match this search.")

    if learners:
        st.subheader("Update learner status")
        learner_by_id = {row[0]: row for row in learners}
        selected_learner = st.selectbox(
            "Learner", list(learner_by_id),
            format_func=lambda value: f"{value} · {learner_by_id[value][1]}",
            key="learner_status_id",
        )
        with st.form("learner_status_form"):
            status = st.selectbox(
                "Status", ["Active", "On Hold", "Withdrawn", "Completed"],
                index=["Active", "On Hold", "Withdrawn", "Completed"].index(learner_by_id[selected_learner][6]),
            )
            withdrawal_date = st.date_input("Withdrawal date (if withdrawing)", value=date.today())
            submitted = st.form_submit_button("Save learner status")
        if submitted:
            try:
                if status == "Withdrawn":
                    from attendance_register.services.learner_service import withdraw_learner
                    withdraw_learner(selected_learner, withdrawal_date.isoformat())
                else:
                    update_learner_status(status, selected_learner)
                st.success("Learner status updated.")
                st.rerun()
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)
        with st.expander("Delete learner"):
            st.caption(
                "Learners with attendance records cannot be deleted. Deleting a learner "
                "also removes their follow-ups and batch assignment history; batches remain."
            )
            deletable_candidates = list_learners()
            delete_learner_by_id = {row[0]: row for row in deletable_candidates}
            delete_learner_id = st.selectbox(
                "Learner ID to delete",
                list(delete_learner_by_id),
                format_func=lambda value: (
                    f"{value} · {delete_learner_by_id[value][1]}"
                ),
                key="delete_learner_id_selector",
            )
            confirm_delete_learner = st.checkbox(
                f"Confirm deletion of learner {delete_learner_id}",
                key="confirm_delete_learner",
            )
            if st.button(
                "Delete learner",
                disabled=not confirm_delete_learner,
                key="delete_learner_button",
            ):
                try:
                    delete_learner(delete_learner_id)
                    st.success("Learner deleted.")
                    st.rerun()
                except (ValueError, sqlite3.Error) as error:
                    _show_error(error)

    unassigned_learners = [
        row
        for row in list_learners()
        if row[4] is None
        and row[6] == "Active"
        and not get_learner_batch_allocations(row[0])
    ]
    if unassigned_learners:
        st.subheader("Assign an existing learner to a batch")
        if not active_batches:
            st.info("Create an Active batch before assigning this learner.")
        else:
            unassigned_by_id = {row[0]: row for row in unassigned_learners}
            with st.form("assign_existing_learner_form"):
                learner_id = st.selectbox(
                    "Unassigned learner",
                    list(unassigned_by_id),
                    format_func=lambda value: (
                        f"{value} · {unassigned_by_id[value][1]}"
                    ),
                )
                batch_id = st.selectbox(
                    "Active batch",
                    batch_ids,
                    format_func=_batch_label,
                )
                assignment_date = st.date_input(
                    "Assignment effective date", value=date.today()
                )
                submitted = st.form_submit_button("Assign learner", type="primary")
            if submitted:
                try:
                    assign_learner_to_batch(
                        learner_id, batch_id, assignment_date.isoformat()
                    )
                    if assignment_date > date.today():
                        st.success(
                            f"Assignment scheduled for {assignment_date:%d %B %Y}. "
                            "The learner will appear in that batch from that date."
                        )
                    else:
                        st.success("Learner assigned to the batch.")
                    st.rerun()
                except (ValueError, sqlite3.Error) as error:
                    _show_error(error)

    current_learners = [row for row in list_learners() if row[4] is not None and row[6] == "Active"]
    if current_learners and active_batches:
        st.subheader("Change learner batch")
        st.caption(
            "Choose a different Active batch and a date no earlier than either batch's "
            "assignment/start date. Transfers cannot be backdated across recorded attendance."
        )
        current_by_id = {row[0]: row for row in current_learners}
        learner_id = st.selectbox(
            "Learner to transfer", list(current_by_id),
            format_func=lambda value: f"{value} · {current_by_id[value][1]} · {_batch_label(current_by_id[value][4])}",
        )
        eligible_targets = [bid for bid in batch_ids if bid != current_by_id[learner_id][4]]
        if eligible_targets:
            with st.form("change_batch_form"):
                new_batch_id = st.selectbox(
                    "New active batch", eligible_targets,
                    format_func=_batch_label,
                )
                effective_date = st.date_input(
                    "Transfer effective date", value=date.today()
                )
                submitted = st.form_submit_button("Transfer learner", type="primary")
            if submitted:
                try:
                    change_learner_batch(learner_id, new_batch_id, effective_date.isoformat())
                    if effective_date > date.today():
                        st.success(
                            f"Batch transfer scheduled for {effective_date:%d %B %Y}. "
                            "The learner stays in the current batch until then."
                        )
                    else:
                        st.success("Batch changed. Previous assignment history was retained.")
                    st.rerun()
                except (ValueError, sqlite3.Error) as error:
                    _show_error(error)
        else:
            st.info("Create another Active batch before transferring a learner.")
    elif not current_learners:
        st.info("There are no Active learners currently assigned to a batch.")


def _batches_page() -> None:
    """Renders batch creation, editing, and listing workflows.

    Args:
        None.

    Returns:
        None: Renders batch forms and data.
    """
    _hero("Batches", "Create and maintain the learning groups used by sessions and attendance.")
    with st.form("create_batch_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        batch_name = c1.text_input("Batch name *")
        batch_timing = c2.text_input("Timing", placeholder="e.g. 09:00 AM")
        start_date = c3.date_input("Start date", value=date.today())
        submitted = st.form_submit_button("Create batch", type="primary")
    if submitted:
        try:
            batch_id = create_batch(batch_name.strip(), batch_timing.strip(), start_date.isoformat())
            st.success(f"Batch created. Batch ID: {batch_id}")
        except (ValueError, sqlite3.Error) as error:
            _show_error(error)

    batches = list_batches()
    st.subheader("Batch directory")
    _show_table(batches, BATCH_COLUMNS, "No batches created yet.")
    if batches:
        st.subheader("Edit a batch")
        batch_by_id = {row[0]: row for row in batches}
        selected = st.selectbox(
            "Batch to edit", list(batch_by_id),
            format_func=lambda value: f"{value} · {batch_by_id[value][1]}",
        )
        batch = batch_by_id[selected]
        try:
            initial_date = date.fromisoformat(batch[3]) if batch[3] else date.today()
        except ValueError:
            initial_date = date.today()
        with st.form("update_batch_form"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Batch name", value=batch[1])
            timing = c2.text_input("Batch timing", value=batch[2] or "")
            start = c1.date_input("Batch start date", value=initial_date)
            statuses = ["Active", "On Hold", "Completed"]
            status = c2.selectbox("Batch status", statuses, index=statuses.index(batch[4]))
            submitted = st.form_submit_button("Save batch changes")
        if submitted:
            try:
                update_batch(selected, name.strip(), timing.strip(), start.isoformat(), status)
                st.success("Batch updated.")
                st.rerun()
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)
        with st.expander("Dissolve batch"):
            st.caption(
                "A batch with attendance records cannot be dissolved. Without attendance, "
                "its sessions, follow-ups, and assignment history are removed; learners remain."
            )
            delete_batch_id = st.selectbox(
                "Batch ID to dissolve",
                list(batch_by_id),
                format_func=lambda value: (
                    f"{value} · {batch_by_id[value][1]}"
                ),
                key="delete_batch_id_selector",
            )
            confirm_delete_batch = st.checkbox(
                f"Confirm dissolution of batch {delete_batch_id}",
                key="confirm_delete_batch",
            )
            if st.button(
                "Dissolve batch",
                disabled=not confirm_delete_batch,
                key="delete_batch_button",
            ):
                try:
                    delete_batch(delete_batch_id)
                    st.success("Batch dissolved.")
                    st.rerun()
                except (ValueError, sqlite3.Error) as error:
                    _show_error(error)


def _sessions_page() -> None:
    """Renders session creation, status updates, and attendance finalization.

    Args:
        None.

    Returns:
        None: Renders session controls and data.
    """
    _hero("Sessions", "Schedule sessions and finalize their attendance when the roster is complete.")
    batches = _active_batches()
    if batches:
        with st.form("create_session_form", clear_on_submit=True):
            batch_id = st.selectbox("Active batch", [row[0] for row in batches], format_func=_batch_label)
            c1, c2 = st.columns(2)
            topic = c1.text_input("Session topic *")
            timing = c2.text_input("Session timing *", placeholder="e.g. 09:00 AM")
            session_date = c1.date_input("Session date", value=date.today())
            trainer = c2.text_input("Trainer name")
            submitted = st.form_submit_button("Create session", type="primary")
        if submitted:
            try:
                session_id = create_session(
                    batch_id, session_date.isoformat(), topic.strip(), timing.strip(), trainer.strip() or None
                )
                st.success(f"Session created. Session ID: {session_id}")
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)
    else:
        st.info("Create an active batch before scheduling a session.")

    sessions = list_sessions()
    st.subheader("Session schedule")
    _show_table(sessions, SESSION_COLUMNS, "No sessions created yet.")
    if sessions:
        by_id = {row[0]: row for row in sessions}
        selected = st.selectbox(
            "Session actions", list(by_id),
            format_func=lambda value: f"{value} · {_batch_label(by_id[value][1])} · {by_id[value][4]} · {by_id[value][3]}",
        )
        session = by_id[selected]
        c1, c2 = st.columns([2, 1])
        with c1:
            st.subheader("Edit a session")
            edit_batch_ids = [row[0] for row in batches]
            if session[1] not in edit_batch_ids:
                edit_batch_ids.append(session[1])
            statuses = ["Active", "On Hold", "Completed"]
            with st.form("edit_session_form"):
                batch_id = st.selectbox(
                    "Batch",
                    edit_batch_ids,
                    index=edit_batch_ids.index(session[1]),
                    format_func=_batch_label,
                )
                field1, field2 = st.columns(2)
                topic = field1.text_input("Session topic", value=session[4] or "")
                timing = field2.text_input("Session timing", value=session[2] or "")
                session_date = field1.date_input(
                    "Session date", value=date.fromisoformat(session[3])
                )
                trainer_name = field2.text_input(
                    "Trainer name", value=session[5] or ""
                )
                status = st.selectbox(
                    "Session status", statuses, index=statuses.index(session[6])
                )
                submitted = st.form_submit_button("Save session changes", type="primary")
            if submitted:
                try:
                    update_session(
                        selected,
                        batch_id,
                        topic.strip(),
                        timing.strip(),
                        session_date.isoformat(),
                        trainer_name.strip() or None,
                        status,
                    )
                    st.success("Session details updated.")
                    st.rerun()
                except (ValueError, sqlite3.Error) as error:
                    _show_error(error)
        with c2:
            st.write("**Attendance state**")
            if session[7]:
                st.success("Finalized")
                if st.button("Reopen for corrections", key=f"reopen_{selected}"):
                    try:
                        reopen_session_attendance(selected)
                        st.success("Attendance reopened. Existing rows remain editable.")
                        st.rerun()
                    except (ValueError, sqlite3.Error) as error:
                        _show_error(error)
            elif session[6] == "Completed":
                st.warning("Not finalized")
                if st.button("Finalize attendance", type="primary", key=f"finalize_{selected}"):
                    try:
                        result = finalize_session_attendance(selected)
                        st.success(
                            f"Finalized. {result['absent_rows_added']} missing learner(s) marked Absent; "
                            f"{len(result['followups_created'])} follow-up(s) created."
                        )
                        st.rerun()
                    except (ValueError, sqlite3.Error) as error:
                        _show_error(error)
            else:
                st.info("Mark the session Completed before finalizing attendance.")
        if st.session_state["app_user"].role == "admin":
            with st.expander("Delete session"):
                st.caption("A session can only be deleted when it has no attendance records.")
                delete_session_id = st.selectbox(
                    "Session ID to delete",
                    list(by_id),
                    format_func=lambda value: (
                        f"{value} · {by_id[value][4]} · {by_id[value][3]}"
                    ),
                    key="delete_session_id_selector",
                )
                confirm_delete_session = st.checkbox(
                    f"Confirm deletion of session {delete_session_id}",
                    key="confirm_delete_session",
                )
                if st.button(
                    "Delete session",
                    disabled=not confirm_delete_session,
                    key="delete_session_button",
                ):
                    try:
                        delete_session(delete_session_id)
                        st.success("Session deleted.")
                        st.rerun()
                    except (ValueError, sqlite3.Error) as error:
                        _show_error(error)


def _attendance_page() -> None:
    """Renders attendance entry, editing, CSV import, and export workflows.

    Args:
        None.

    Returns:
        None: Renders attendance controls and data.
    """
    _hero("Attendance", "Enter, correct, or import attendance. Duplicate learner-session entries are blocked.")
    record_tab, update_tab, import_tab = st.tabs(["Enter attendance", "Update a record", "CSV import / export"])

    with record_tab:
        sessions = list_sessions()
        if not sessions:
            st.info("Create a session before entering attendance.")
        else:
            session_by_id = {row[0]: row for row in sessions}
            selected_session = st.selectbox(
                "Session", list(session_by_id),
                format_func=lambda value: f"{value} · {_batch_label(session_by_id[value][1])} · {session_by_id[value][4]} · {session_by_id[value][3]}",
            )
            session = session_by_id[selected_session]
            if session[7]:
                st.warning("This session is finalized. Reopen it from Sessions before entering or editing attendance.")
            else:
                roster = [
                    learner for learner in list_learners_ever_in_batch(session[1])
                    if session[3]
                    and learner_was_in_batch_on_date(learner[0], session[1], session[3])
                    and (
                        learner[6] != "Withdrawn"
                        or learner[5] is not None and session[3] < learner[5]
                    )
                ]
                if not roster:
                    st.info("No learners are allocated to this batch on the session date.")
                else:
                    learner_by_id = {row[0]: row for row in roster}
                    with st.form("record_attendance_form"):
                        learner_id = st.selectbox(
                            "Learner", list(learner_by_id),
                            format_func=lambda value: f"{value} · {learner_by_id[value][1]}",
                        )
                        status = st.selectbox("Attendance status", ATTENDANCE_STATUSES)
                        submitted = st.form_submit_button("Save attendance", type="primary")
                    if submitted:
                        try:
                            attendance_id, followup_id = record_attendance_with_followup(
                                learner_id, selected_session, status
                            )
                            message = f"Attendance saved. Record ID: {attendance_id}."
                            if followup_id is not None:
                                message += f" Follow-up created: {followup_id}."
                            st.success(message)
                        except (ValueError, sqlite3.Error) as error:
                            _show_error(error)

    with update_tab:
        records = list_attendance()
        _show_table(records, ATTENDANCE_COLUMNS, "No attendance records to update yet.")
        if records:
            record_by_id = {row[0]: row for row in records}
            selected_record = st.selectbox(
                "Attendance record", list(record_by_id),
                format_func=lambda value: (
                    f"Record {value} · Learner {record_by_id[value][2]} · "
                    f"Session {record_by_id[value][3]} · {record_by_id[value][5]}"
                ),
            )
            record = search_attendance(selected_record)
            if record is None:
                st.warning("This attendance record is no longer available. Refresh the page and try again.")
            else:
                session = next(
                    (row for row in list_sessions() if row[0] == record.session_id),
                    None,
                )
                if session and session[7]:
                    st.warning("This record belongs to a finalized session. Reopen the session first.")
                else:
                    with st.form("update_attendance_form"):
                        new_status = st.selectbox(
                            "New status", ATTENDANCE_STATUSES,
                            index=ATTENDANCE_STATUSES.index(record.attendance_status),
                        )
                        submitted = st.form_submit_button("Update attendance", type="primary")
                    if submitted:
                        try:
                            update_attendance_status(selected_record, new_status)
                            st.success("Attendance updated.")
                            st.rerun()
                        except (ValueError, sqlite3.Error) as error:
                            _show_error(error)
                if st.session_state["app_user"].role == "admin":
                    with st.expander("Delete attendance record"):
                        st.caption(
                            "This permanently removes the selected attendance row. "
                            "Any existing follow-up records remain unchanged."
                        )
                        delete_record_id = st.selectbox(
                            "Attendance ID to delete",
                            list(record_by_id),
                            format_func=lambda value: (
                                f"{value} · Learner {record_by_id[value][2]} · "
                                f"Session {record_by_id[value][3]}"
                            ),
                            key="delete_attendance_id_selector",
                        )
                        delete_record = record_by_id[delete_record_id]
                        delete_record_session = next(
                            (row for row in list_sessions() if row[0] == delete_record[3]),
                            None,
                        )
                        confirm_delete = st.checkbox(
                            f"Confirm deletion of attendance record {delete_record_id}",
                            key="confirm_delete_attendance",
                        )
                        delete_session_is_finalized = bool(
                            delete_record_session and delete_record_session[7]
                        )
                        if delete_session_is_finalized:
                            st.warning("Reopen the session before deleting its attendance.")
                        if st.button(
                            "Delete attendance record",
                            disabled=not confirm_delete or delete_session_is_finalized,
                            key="delete_attendance_button",
                        ):
                            try:
                                delete_attendance_record(delete_record_id)
                                st.success("Attendance record deleted.")
                                st.rerun()
                            except (ValueError, sqlite3.Error) as error:
                                _show_error(error)

    with import_tab:
        st.caption("CSV columns: learner_id, session_id, attendance_status")
        uploaded = st.file_uploader("Choose an attendance CSV", type=["csv"], key="attendance_csv_upload")
        if uploaded is not None and st.button("Validate and import CSV", type="primary"):
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(mode="wb", suffix=".csv", delete=False) as temp_file:
                    temp_file.write(uploaded.getvalue())
                    temp_path = Path(temp_file.name)
                report = import_attendance_with_followup(str(temp_path))
                st.session_state["last_import_report"] = report
                st.rerun()
            except (ValueError, sqlite3.Error, OSError) as error:
                _show_error(error)
            finally:
                if temp_path is not None:
                    temp_path.unlink(missing_ok=True)

        report = st.session_state.get("last_import_report")
        if report:
            if report.get("import_aborted"):
                st.error("Import stopped because validation errors were found.")
            else:
                st.success(
                    f"Imported {report.get('imported_rows', 0)} attendance row(s)."
                )
            c1, c2, c3 = st.columns(3)
            c1.metric("Rows checked", report.get("rows_checked", 0))
            c2.metric("Valid rows", report.get("valid_rows", 0))
            c3.metric("Invalid rows", report.get("invalid_rows", 0))
            errors = report.get("errors", [])
            if errors:
                error_frame = pd.DataFrame(errors)
                _show_centered_table(error_frame)
            else:
                st.success("All CSV rows passed validation.")

        st.divider()
        st.subheader("Export attendance")
        st.caption("Exports learner_id, session_id, and attendance_status, including finalized absences.")
        if st.button("Prepare attendance export"):
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as temp_file:
                    temp_path = Path(temp_file.name)
                export_attendance_csv(str(temp_path))
                st.session_state["attendance_export_bytes"] = temp_path.read_bytes()
            except (sqlite3.Error, OSError) as error:
                _show_error(error)
            finally:
                if temp_path is not None:
                    temp_path.unlink(missing_ok=True)
        if st.session_state.get("attendance_export_bytes"):
            st.download_button(
                "Download attendance.csv",
                st.session_state["attendance_export_bytes"],
                file_name="attendance.csv",
                mime="text/csv",
                key="download_attendance_csv",
            )


def _reports_page() -> None:
    """Renders learner history, batch summaries, follow-up lists, and report downloads.

    Args:
        None.

    Returns:
        None: Renders report views and downloads.
    """
    _hero("Reports & follow-ups", "Review learner progress, batch attendance, and follow-up workload.")
    learner_tab, batch_tab, followup_tab = st.tabs(
        ["Learner history", "Batch summary", "Follow-up list"]
    )

    with learner_tab:
        learners = list_learners()
        if not learners:
            st.info("Register a learner to view attendance history.")
        else:
            learner_by_id = {row[0]: row for row in learners}
            learner_id = st.selectbox(
                "Learner", list(learner_by_id),
                format_func=lambda value: f"{value} · {learner_by_id[value][1]}",
            )
            try:
                report = generate_learner_attendance_report(learner_id)
                summary = calculate_learner_attendance(learner_id)
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Applicable sessions", report["total_applicable_sessions"])
                c2.metric("Attendance", f"{report['attendance_percentage']:.1f}%" if report["attendance_percentage"] is not None else "N/A")
                c3.metric("Consecutive absences", summary["current_absence_streak"])
                c4.metric("Current batch", report["batch_name"] or "Unassigned")
                st.subheader("Attendance history")
                history = list_learner_attendance_history(learner_id)
                history_columns = ["Session ID", "Session date", "Timing", "Topic", "Status"]
                _show_table(history, history_columns, "No attendance history is available yet.")
                if history:
                    _download_csv(
                        "Download learner history CSV",
                        [dict(zip(history_columns, row)) for row in history],
                        f"learner_{learner_id}_attendance.csv",
                        f"learner_history_{learner_id}",
                    )
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)

    with batch_tab:
        batches = list_batches()
        if not batches:
            st.info("Create a batch to view its attendance report.")
        else:
            batch_by_id = {row[0]: row for row in batches}
            batch_id = st.selectbox(
                "Batch", list(batch_by_id), format_func=_batch_label, key="report_batch_id"
            )
            try:
                report = generate_batch_attendance_report(batch_id)
                totals = calculate_batch_attendance_summary(batch_id)
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Learners (current + past)", report["total_learners"])
                c2.metric("Sessions", report["total_sessions"])
                c3.metric("Completed sessions", report["completed_sessions"])
                pct = totals["attendance_percentage"]
                c4.metric("Attendance", f"{pct:.1f}%" if pct is not None else "N/A")
                st.subheader("Attendance by status")
                status_frame = pd.DataFrame(
                    [{"Status": status, "Count": count} for status, count in report["attendance_status_summary"].items()]
                )
                _show_centered_table(status_frame)
                learner_rows = list_learners_ever_in_batch(batch_id)
                detail = []
                for learner in learner_rows:
                    summary = calculate_learner_attendance(learner[0], batch_id=batch_id)
                    detail.append({
                        "learner_id": learner[0],
                        "learner_name": learner[1],
                        "applicable_sessions": summary["applicable_sessions"],
                        "present": summary["present_sessions"],
                        "late": summary["late_sessions"],
                        "absent": summary["absent_sessions"],
                        "attendance_percentage": summary["attendance_percentage"],
                    })
                st.subheader("Learner breakdown")
                if detail:
                    detail_frame = pd.DataFrame(detail)
                    _show_centered_table(detail_frame)
                    _download_csv("Download batch report CSV", detail, f"batch_{batch_id}_attendance.csv", f"batch_report_{batch_id}")
                else:
                    st.info("No learners have been allocated to this batch.")
            except (ValueError, sqlite3.Error) as error:
                _show_error(error)

    with followup_tab:
        batches = list_batches()
        if not batches:
            st.info("No batches are available.")
        else:
            batch_by_id = {row[0]: row for row in batches}
            batch_id = st.selectbox(
                "Follow-ups for batch", list(batch_by_id),
                format_func=_batch_label, key="followup_batch_id",
            )
            active_report = generate_absence_followup_report(batch_id)
            report_columns = [
                "Follow-up ID", "Learner ID", "Learner", "Batch ID", "Batch",
                "Consecutive absences", "Last attendance date", "Status",
            ]
            active_report_rows = [
                (
                    row["followup_id"], row["learner_id"], row["learner_name"],
                    row["batch_id"], row["batch_name"],
                    row["consecutive_absence_count"], row["last_attendance_date"],
                    row["followup_status"],
                )
                for row in active_report
            ]
            st.subheader("Active absence follow-up report")
            _show_table(
                active_report_rows, report_columns,
                "No active follow-ups for this batch.",
            )
            if active_report:
                _download_csv(
                    "Download active follow-up report",
                    [
                        {
                            "followup_id": row["followup_id"],
                            "learner_id": row["learner_id"],
                            "learner_name": row["learner_name"],
                            "batch_id": row["batch_id"],
                            "batch_name": row["batch_name"],
                            "consecutive_absence_count": row["consecutive_absence_count"],
                            "last_attendance_date": row["last_attendance_date"],
                            "followup_status": row["followup_status"],
                        }
                        for row in active_report
                    ],
                    f"batch_{batch_id}_active_followups.csv",
                    f"active_followup_export_{batch_id}",
                )

            followups = list_followups_by_batch(batch_id)
            with st.expander("All follow-up records and updates"):
                followup_columns = [
                    "Follow-up ID", "Learner ID", "Learner", "Batch ID", "Batch",
                    "Absence count", "Last status", "Last attendance date", "Follow-up date",
                    "Status", "Notes",
                ]
                _show_table(followups, followup_columns, "No follow-up records for this batch.")
                if followups:
                    _download_csv(
                        "Download all follow-up records",
                        [dict(zip(followup_columns, row)) for row in followups],
                        f"batch_{batch_id}_followups.csv",
                        f"followup_export_{batch_id}",
                    )
                    if st.session_state["app_user"].role != "viewer":
                        st.subheader("Update a follow-up")
                        rows = list_followups()
                        batch_rows = [row for row in rows if row[2] == batch_id]
                        followup_by_id = {row[0]: row for row in batch_rows}
                        followup_id = st.selectbox(
                            "Follow-up record", list(followup_by_id),
                            format_func=lambda value: f"{value} · Learner {followup_by_id[value][1]} · {followup_by_id[value][7]}",
                        )
                        current = followup_by_id[followup_id]
                        with st.form("update_followup_form"):
                            status = st.selectbox(
                                "Follow-up status", FOLLOWUP_STATUSES,
                                index=FOLLOWUP_STATUSES.index(current[7]),
                            )
                            notes = st.text_area("Follow-up notes", value=current[8] or "")
                            submitted = st.form_submit_button("Save follow-up")
                        if submitted:
                            try:
                                update_followup_status(followup_id, status)
                                update_followup_notes(followup_id, notes.strip() or None)
                                st.success("Follow-up updated.")
                                st.rerun()
                            except (ValueError, sqlite3.Error) as error:
                                _show_error(error)




def _open_user_accounts() -> None:
    """Routes to admin account management without adding it to Workspace."""
    st.session_state["admin_page"] = "User accounts"


def _select_workspace_page() -> None:
    """Returns navigation to the chosen Workspace page."""
    st.session_state.pop("admin_page", None)

def _begin_sign_out() -> None:
    """Marks the current browser session for revocation before the next rerun."""
    token = st.session_state.get("auth_session_token")
    if token:
        st.session_state["pending_signout_token"] = token
    st.session_state["auth_force_signed_out"] = True
    st.session_state.pop("app_user", None)
    st.session_state.pop("auth_session_token", None)
    st.session_state.pop("app_auth_last_activity", None)
    st.session_state.pop("workspace_page", None)
    st.session_state.pop("admin_page", None)

def main() -> None:
    """Runs the application and restores authentication for this browser tab.

    Args:
        None.

    Returns:
        None: Renders the selected application page.
    """
    _apply_styles()
    tab_token = _tab_auth_marker(
        mode="get", key="tab_auth_get", default=None,
    )
    if tab_token is None:
        st.info("Checking this tab's sign-in…")
        return
    if not isinstance(tab_token, str) or not tab_token:
        tab_token = None

    if st.session_state.get("auth_force_signed_out"):
        token_to_revoke = st.session_state.pop("pending_signout_token", None) or tab_token
        if token_to_revoke:
            revoke_persistent_session(token_to_revoke)
        _tab_auth_marker(mode="clear", key="tab_auth_clear", default=None)
        st.session_state.pop("workspace_page", None)
        st.session_state.pop("admin_page", None)
        try:
            st.session_state.pop("app_user", None)
            st.session_state.pop("auth_session_token", None)
            st.session_state.pop("app_auth_last_activity", None)
            st.session_state.pop("auth_force_signed_out", None)
            st.session_state.pop("auth_tab_signed_out", None)
            st.session_state.pop("pending_signout_user_id", None)
            st.session_state.pop("pending_signout_token", None)
        finally:
            _login_screen()
        return

    session_token = tab_token or st.session_state.get("auth_session_token")
    user = st.session_state.get("app_user")
    if user is None and session_token:
        user = get_persistent_session_user(session_token)
        if user is not None:
            st.session_state["app_user"] = user
            st.session_state["auth_session_token"] = session_token
        else:
            revoke_persistent_session(session_token)
            _tab_auth_marker(mode="clear", key="tab_auth_clear_invalid", default=None)
            session_token = None
    if user is not None:
        refreshed_user = get_user(user.user_id)
        if refreshed_user is None or not refreshed_user.is_active:
            revoke_persistent_session(session_token)
            _tab_auth_marker(mode="clear", key="tab_auth_clear_inactive", default=None)
            st.session_state.pop("app_user", None)
            st.session_state.pop("auth_session_token", None)
            st.session_state.pop("app_auth_last_activity", None)
            user = None
        else:
            user = refreshed_user
            st.session_state["app_user"] = user
            if not session_token:
                session_token, expires_at = create_persistent_session(user.user_id)
                _tab_auth_marker(
                    mode="set", token=session_token,
                    key=f"tab_auth_set_{session_token[:12]}", default=None,
                )
            elif session_token != tab_token:
                _tab_auth_marker(
                    mode="set", token=session_token,
                    key=f"tab_auth_set_{session_token[:12]}", default=None,
                )
            st.session_state["auth_session_token"] = session_token

    if user is None:
        _login_screen()
        return

    all_pages = ["Overview", "Learners", "Batches", "Sessions", "Attendance", "Reports & follow-ups"]
    if user.role == "admin":
        available_pages = all_pages
    elif user.role == "trainer":
        available_pages = ["Overview", "Sessions", "Attendance", "Reports & follow-ups"]
    else:
        available_pages = ["Overview", "Reports & follow-ups"]

    if st.session_state.get("workspace_page") not in available_pages:
        st.session_state.pop("workspace_page", None)

    with st.sidebar:
        st.markdown(
            "<div class='side-brand'><div class='brand-mark'>LR</div>"
            "<div><div class='brand-title'>Learner Attendance &amp; Session Follow-up Register</div>"
            "<div class='brand-caption'>Attendance · Sessions · Follow-ups</div></div></div>",
            unsafe_allow_html=True,
        )
        signed_in_identity = user.username
        st.markdown(
            f"<div class='sidebar-user-meta'>Signed in: "
            f"<span>{escape(signed_in_identity)}</span> · "
            f"<strong>{escape(user.role.title())}</strong></div>",
            unsafe_allow_html=True,
        )
        st.divider()
        st.caption("WORKSPACE")
        workspace_page = st.radio(
            "Workspace", available_pages, label_visibility="collapsed",
            key="workspace_page", on_change=_select_workspace_page,
        )
        page = st.session_state.get("admin_page") or workspace_page
        st.divider()
        st.caption("CONNECTED DATABASE")
        st.markdown(
            f"<div class='database-pill'>"
            f"{DB_PATH.name}</div>",
            unsafe_allow_html=True,
        )
        with st.container(key="sidebar-account-actions"):
            if user.role == "admin":
                st.button(
                    "User accounts", key="open_user_accounts",
                    use_container_width=True, on_click=_open_user_accounts,
                )
            st.button(
                "Sign out", key="sign_out_button", use_container_width=True,
                on_click=_begin_sign_out,
            )

    page_map = {
        "Overview": _dashboard,
        "Learners": _learners_page,
        "Batches": _batches_page,
        "Sessions": _sessions_page,
        "Attendance": _attendance_page,
        "Reports & follow-ups": _reports_page,
        "User accounts": lambda: _admin_user_panel(user),
    }
    page_map[page]()
    st.markdown(
        "<div class='app-footer'>Learner Attendance Register "
        "<span style='float:right'>Local workspace · SQLite database</span></div>",
        unsafe_allow_html=True,
    )


