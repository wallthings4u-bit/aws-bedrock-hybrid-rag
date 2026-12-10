#キーワード判定ロジック
# ==============================================================================
# ファイル名: src/rag/rule_based_router.py
# 概要: キーワード一致による軽量・高速なクエリルーティング判定モジュール
# ==============================================================================

from typing import Any, Dict
from src.rag.router_rules import STRUCTURED_KEYWORDS, UNSTRUCTURED_KEYWORDS


def route_by_keywords(query: str) -> Dict[str, Any]:
    # 質問文に含まれるキーワードを照合し、最適な検索ルートを返す
    lower_query = query.lower()

    structured_hits = [kw for kw in STRUCTURED_KEYWORDS if kw in lower_query]
    unstructured_hits = [kw for kw in UNSTRUCTURED_KEYWORDS if kw in lower_query]

    s_score = len(structured_hits)
    u_score = len(unstructured_hits)

    # 構造化キーワードのみヒットした場合
    if s_score > 0 and u_score == 0:
        return {
            "route": "structured",
            "reason": f"数値・表データ関連キーワード（{', '.join(structured_hits[:3])}）を検知したため、Excel/CSV検索を選択しました。",
            "confidence": 0.8
        }

    # 非構造化キーワードのみヒットした場合
    if u_score > 0 and s_score == 0:
        return {
            "route": "unstructured",
            "reason": f"規程・ドキュメント関連キーワード（{', '.join(unstructured_hits[:3])}）を検知したため、Word/PDF検索を選択しました。",
            "confidence": 0.8
        }

    # 両方のキーワードを含む場合
    if s_score > 0 and u_score > 0:
        return {
            "route": "hybrid",
            "reason": "表データと社内規程の両方のキーワードを含むため、ハイブリッド検索を選択しました。",
            "confidence": 0.85
        }

    # どちらにも当てはまらない一般的な質問の場合
    return {
        "route": "hybrid",
        "reason": "特定カテゴリに限定されない一般的な質問のため、全データソースを横断検索します。",
        "confidence": 0.6
    }
