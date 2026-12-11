# ==============================================================================
# ファイル名: tests/test_query_router.py
# 概要: クエリルーター（QueryRouter）のルールベース判定・LLM判定・フォールバックの単体テスト
# ==============================================================================

from unittest.mock import MagicMock
from src.rag.query_router import QueryRouter


def test_route_structured_for_aggregation() -> None:
    # 集計や人数・平均を尋ねる質問が structured に振り分けられることを確認
    router = QueryRouter(bedrock_client=None)
    result = router.route("部署ごとの社員数の合計と平均を教えてください")
    assert result["route"] == "structured"
    assert result["confidence"] == 0.8


def test_route_structured_for_excel_csv_keywords() -> None:
    # Excel や CSV、売上ランキングなどのキーワードを含む質問が structured になることを確認
    router = QueryRouter(bedrock_client=None)
    result = router.route("月次の売上CSVデータからランキングを抽出してください")
    assert result["route"] == "structured"


def test_route_unstructured_for_rules_and_manual() -> None:
    # 就業規則や申請手順などドキュメント検索を尋ねる質問が unstructured になることを確認
    router = QueryRouter(bedrock_client=None)
    result = router.route("リモートワークの申請手順と社内規程の条件を教えてください")
    assert result["route"] == "unstructured"


def test_route_unstructured_for_diagram() -> None:
    # ワークフロー図や経費精算の手続きを尋ねる質問が unstructured になることを確認
    router = QueryRouter(bedrock_client=None)
    result = router.route("経費精算の承認フロー図について教えてください")
    assert result["route"] == "unstructured"


def test_route_hybrid_for_combined_intent() -> None:
    # 数値データと社内規程の両方のキーワードを含む質問が hybrid になることを確認
    router = QueryRouter(bedrock_client=None)
    result = router.route("営業部の社員数と、有給休暇の社内規程を教えてください")
    assert result["route"] == "hybrid"
    assert result["confidence"] == 0.85


def test_route_hybrid_on_empty_or_general_query() -> None:
    # 空文字やどちらのキーワードも含まない一般的な質問が hybrid になることを確認
    router = QueryRouter(bedrock_client=None)
    empty_result = router.route("   ")
    general_result = router.route("こんにちは、よろしくお願いします")
    assert empty_result["route"] == "hybrid"
    assert general_result["route"] == "hybrid"


def test_route_with_mock_llm_client() -> None:
    # Bedrockクライアントが正常なJSONを返す場合、LLMの判定結果が優先されることを確認
    mock_client = MagicMock()
    mock_client.generate_text.return_value = (
        '{"route": "structured", "reason": "AI判定テスト", "confidence": 0.95}'
    )
    router = QueryRouter(bedrock_client=mock_client)
    result = router.route("何か適当な質問")
    assert result["route"] == "structured"
    assert result["confidence"] == 0.95


def test_route_fallback_when_llm_fails() -> None:
    # Bedrockクライアントで例外が発生した場合、エラーにならずルールベース判定へフォールバックすることを確認
    mock_client = MagicMock()
    mock_client.generate_text.side_effect = RuntimeError("Bedrock接続エラー")
    router = QueryRouter(bedrock_client=mock_client)
    result = router.route("社内規程のマニュアルを探しています")
    assert result["route"] == "unstructured"
