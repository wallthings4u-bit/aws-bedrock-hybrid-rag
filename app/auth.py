# ==============================================================================
# ファイル名: app/auth.py
# 概要: .env / 環境変数に定義された利用者ID・パスワードおよび管理者ID・パスワードを検証する認証モジュール
# ==============================================================================

import hmac
import os
from dotenv import load_dotenv
import streamlit as st

# 起動時に .env ファイルから認証設定を読み込む
load_dotenv()

def _verify_secret(input_value: str, expected_value: str) -> bool:
    # タイミング攻撃を防ぐため定数時間比較（hmac.compare_digest）で文字列を検証する
    if not input_value or not expected_value:
        return False
    return hmac.compare_digest(input_value.encode("utf-8"), expected_value.encode("utf-8"))

def verify_credentials(
    input_id: str,
    input_password: str,
    expected_id: str,
    expected_password: str
) -> bool:
    # ID とパスワードの両方が一致した場合のみ True を返す
    id_ok = _verify_secret(input_id.strip(), expected_id.strip())
    pw_ok = _verify_secret(input_password, expected_password)
    return id_ok and pw_ok

def check_user_authentication() -> bool:
    # 一般使用者向けの画面アクセス認証をチェックする（.env未設定時は安全のため拒否）
    expected_id = os.getenv("APP_USER_ID", "")
    expected_password = os.getenv("APP_PASSWORD", "")

    if st.session_state.get("authenticated", False):
        return True

    st.title("🔐 社内AIヘルプデスク ログイン")
    st.caption("Amazon Bedrock & Polly マルチモーダル・ハイブリッドRAG基盤")

    if not expected_id or not expected_password:
        st.error("⚠️ システム設定エラー: `.env` に `APP_USER_ID` と `APP_PASSWORD` が設定されていません。管理者に連絡してください。")
        return False

    with st.form("user_login_form"):
        user_id = st.text_input("利用者ID")
        password = st.text_input("パスワード", type="password")
        submitted = st.form_submit_button("ログイン", use_container_width=True)

        if submitted:
            if verify_credentials(user_id, password, expected_id, expected_password):
                st.session_state["authenticated"] = True
                st.session_state["current_user_id"] = user_id.strip()
                st.rerun()
            else:
                st.error("利用者IDまたはパスワードが正しくありません。")

    return False

def render_admin_auth_toggle() -> bool:
    # サイドバー内に管理者モードのID・パスワード認証UIを表示し、認証状態を返す
    expected_admin_id = os.getenv("ADMIN_USER_ID", "")
    expected_admin_pw = os.getenv("ADMIN_PASSWORD", "")

    if st.session_state.get("is_admin", False):
        st.success("🛠️ 管理者モード：有効")
        if st.button("管理者モードを終了", use_container_width=True):
            st.session_state["is_admin"] = False
            st.rerun()
        return True

    with st.expander("🛠️ 管理者ログイン（ナレッジ登録用）"):
        if not expected_admin_id or not expected_admin_pw:
            st.warning("⚠️ `.env` に `ADMIN_USER_ID` と `ADMIN_PASSWORD` が未設定のため、管理者モードは無効です。")
            return False

        admin_id = st.text_input("管理者ID", key="admin_id_input")
        admin_pw = st.text_input("管理者パスワード", type="password", key="admin_pw_input")
        if st.button("管理者認証", use_container_width=True):
            if verify_credentials(admin_id, admin_pw, expected_admin_id, expected_admin_pw):
                st.session_state["is_admin"] = True
                st.rerun()
            else:
                st.error("管理者IDまたはパスワードが一致しません。")

    return False
