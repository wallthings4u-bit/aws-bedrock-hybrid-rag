#メインの司令塔クラス
# ==============================================================================
# ファイル名: src/rag/query_router.py
# 概要: ユーザーの質問内容を分析し、LLM判定またはルールベース判定で検索ルートを決定する窓口クラス
# ==============================================================================

import json
import logging
import re
from typing import Any, Dict
from src.rag.router_rules import build_routing_prompt
from src.rag.rule_based_router import route_by_keywords

# ロガーの設定
logger = logging.getLogger(__name__)


class QueryRouter:
    # ユーザーの質問文から検索対象データの種別を自動判定するクラス

    def __init__(self, bedrock_client: Any = None):
        # Bedrockクライアントを受け取る（未指定時はルールベース判定にフォールバック）
        self.bedrock_client = bedrock_client

    def route(self, query: str) -> Dict[str, Any]:
        # 質問文を受け取り、ルーティング結果（route, reason, confidence）を返す
        cleaned_query = query.strip()
        if not cleaned_query:
            return {
                "route": "hybrid",
                "reason": "質問文が空のため、デフォルトでハイブリッド検索を選択しました。",
                "confidence": 0.5
            }

        # Bedrockクライアントが利用可能な場合はLLMによる高精度ルーティングを実行
        if self.bedrock_client is not None:
            try:
                llm_result = self._route_with_llm(cleaned_query)
                if llm_result:
                    logger.info(f"LLMルーティング結果: {llm_result}")
                    return llm_result
            except Exception as e:
                logger.warning(f"LLMルーティングに失敗したため、ルールベース判定へ切り替えます: {e}")

        # フォールバックまたはデモモード時はキーワード判定を実行
        rule_result = route_by_keywords(cleaned_query)
        logger.info(f"ルールベースルーティング結果: {rule_result}")
        return rule_result

    def _route_with_llm(self, query: str) -> Dict[str, Any]:
        # Amazon Bedrock（LLM）を使用して質問の意図を分類する内部メソッド
        prompt = build_routing_prompt(query)

        if hasattr(self.bedrock_client, "generate_text"):
            raw_response = self.bedrock_client.generate_text(prompt)
        elif hasattr(self.bedrock_client, "invoke"):
            raw_response = self.bedrock_client.invoke(prompt)
        else:
            return {}

        json_match = re.search(r"\{.*\}", raw_response, re.DOTALL)
        if not json_match:
            return {}

        parsed = json.loads(json_match.group(0))
        route = parsed.get("route", "hybrid")
        if route not in ("structured", "unstructured", "hybrid"):
            route = "hybrid"

        return {
            "route": route,
            "reason": str(parsed.get("reason", "AIによる意図分類を実行しました。")),
            "confidence": float(parsed.get("confidence", 0.85))
        }
