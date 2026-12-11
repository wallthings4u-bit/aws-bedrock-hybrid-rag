# ==============================================================================
# ファイル名: tests/test_app_logic.py
# 概要: ID・パスワード検証ロジック（auth.py）およびAI回答生成・フォールバック（response_builder.py）の単体テスト
# ==============================================================================

from unittest.mock import MagicMock
from app.auth import verify_credentials
from app.response_builder import build_ai_response

def test_verify_credentials_matches_and_rejects() -> None:
    # 正しいID・パスワードのペアのみ True を返し、不一致や空文字は False を返すことを確認
    assert verify_credentials("staff01", "secret-pass-123", "staff01", "secret-pass-123") is True
    assert verify_credentials("wrong-id", "secret-pass-123", "staff01", "secret-pass-123") is False
    assert verify_credentials("staff01", "wrong-pass", "staff01", "secret-pass-123") is False
    assert verify_credentials("", "secret-pass-123", "staff01", "secret-pass-123") is False
    assert verify_credentials("staff01", "", "staff01", "secret-pass-123") is False

def test_build_ai_response_empty_search_results() -> None:
    # 検索結果が0件の場合、該当なしメッセージを返すことを確認
    mock_generator = MagicMock()
    answer = build_ai_response(
        generator=mock_generator,
        query="存在しない規程について",
        search_results=[],
        history=[]
    )
    assert "見つかりませんでした" in answer
    mock_generator.generate_answer.assert_not_called()

def test_build_ai_response_uses_bedrock_when_available() -> None:
    # Bedrockが正常な回答を返した場合、そのまま回答として採用されることを確認
    mock_generator = MagicMock()
    mock_generator.generate_answer.return_value = "有給休暇は入社6ヶ月後に10日付与されます。"

    results = [{"content": "入社6ヶ月継続勤務で10日の有給休暇を付与する。", "source": "rules.docx"}]
    answer = build_ai_response(
        generator=mock_generator,
        query="有給休暇は何日付与されますか？",
        search_results=results,
        history=[]
    )
    assert answer == "有給休暇は入社6ヶ月後に10日付与されます。"

def test_build_ai_response_fallback_structured_count() -> None:
    # Bedrock未接続（例外発生）時でも、検索結果の該当行を自動集計して回答できることを確認
    mock_generator = MagicMock()
    mock_generator.generate_answer.side_effect = RuntimeError("AWS認証情報なし")

    results = [
        {
            "content": "行1: 社員ID=E001, 氏名=山田太郎, 部署=営業部\n行2: 社員ID=E002, 氏名=佐藤花子, 部署=営業部\n行3: 社員ID=E003, 氏名=鈴木一郎, 部署=開発部",
            "source": "employees.csv"
        }
    ]
    answer = build_ai_response(
        generator=mock_generator,
        query="営業部の人数は何人ですか？",
        search_results=results,
        history=[]
    )
    assert "2名（件）" in answer
    assert "山田太郎" in answer
    assert "佐藤花子" in answer

def test_build_ai_response_fallback_table_cell() -> None:
    # Bedrock未接続時でも、パイプ区切りの表データから申請期限を抽出できることを確認
    mock_generator = MagicMock()
    mock_generator.generate_answer.return_value = "モック応答のためスキップ"

    results = [
        {
            "content": "[表データ] | 申請区分 | 申請期限 | 最終承認者 | 経費精算 | 翌月10日まで | 経理部長 |",
            "source": "manual.docx"
        }
    ]
    answer = build_ai_response(
        generator=mock_generator,
        query="経費精算の申請期限を教えてください",
        search_results=results,
        history=[]
    )
    assert "翌月10日まで" in answer
