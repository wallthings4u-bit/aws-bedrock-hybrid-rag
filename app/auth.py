#一般使用者と管理者の2段階パスワード認証を担当するモジュール
# ==============================================================================
# ファイル名: app/auth.py
# 概要: 一般使用者ログインおよび管理者モードのパスワード認証を安全に管理するモジュール
# ==============================================================================

import hmac
import os
import streamlit as st

def _verify_password(input_password: str, expected_password: str) -> bool:
    # タイミング攻撃を防ぐため定数時間比較（hmac.compare_digest）でパスワードを検証する
    if not input_password or not expected_password:
        return False
    return hmac.compare_digest(input_password.encode("utf-8"), expected_password.encode("utf-8"))

def check_user_authentication() -> bool:
    # 一般使用者向けの画面アクセス認証をチェックする（環境変数未設定時は安全のため拒否）
    expected_password = os.getenv("APP_PASSWORD", "")

    if st.session_state.get("authenticated", False):
        return True

    st.title("🔐 社内AIヘルプデスク ログイン")
    st.caption("Amazon Bedrock & Polly マルチモーダル・ハイブリッドRAG基盤")

    if not expected_password:
        st.error("⚠️ システム設定エラー: 環境変数 `APP_PASSWORD` が設定されていません。管理者に連絡してください。")
        return False

    with st.form("user_login_form"):
        password = st.text_input("アクセスパスワードを入力してください", type="password")
        submitted = st.form_submit_button("ログイン", use_container_width=True)

        if submitted:
            if _verify_password(password, expected_password):
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("パスワードが正しくありません。")

    return False

def render_admin_auth_toggle() -> bool:
    # サイドバー内に管理者モードの認証切り替えUIを表示し、認証状態を返す
    expected_admin_pw = os.getenv("ADMIN_PASSWORD", "")

    if st.session_state.get("is_admin", False):
        st.success("🛠️ 管理者モード：有効")
        if st.button("管理者モードを終了", use_container_width=True):
            st.session_state["is_admin"] = False
            st.rerun()
        return True

    with st.expander("🛠️ 管理者ログイン（ナレッジ登録用）"):
        if not expected_admin_pw:
            st.warning("⚠️ 環境変数 `ADMIN_PASSWORD` が未設定のため、管理者モードは無効です。")
            return False

        admin_pw = st.text_input("管理者パスワード", type="password", key="admin_pw_input")
        if st.button("管理者認証", use_container_width=True):
            if _verify_password(admin_pw, expected_admin_pw):
                st.session_state["is_admin"] = True
                st.rerun()
            else:
                st.error("管理者パスワードが一致しません。")

    return False
