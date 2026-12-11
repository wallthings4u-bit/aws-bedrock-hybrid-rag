#RAG回答生成専用→AIの回答の口調・ルール・指示の設定
# ==========================================
# Amazon Bedrock RAG回答生成モジュール
# ==========================================
# 検索された社内ドキュメント（テキスト・画像解析結果・表データ）を根拠に、
# ユーザーの質問に対する回答をClaudeモデルで生成します。

import json
import logging
from typing import Any
import boto3
from botocore.exceptions import ClientError

from src.config import config

logger = logging.getLogger(__name__)

# 検索コンテキストに基づく回答生成を担当するクラス
class BedrockGenerator:
    # Bedrock Runtime クライアントを初期化します
    def __init__(self, region_name: str | None = None) -> None:
        self.region_name = region_name or config.aws_region
        self.client = boto3.client("bedrock-runtime", region_name=self.region_name)

    # 質問文と検索結果リストを受け取り、根拠付きの回答テキストを返します
    def generate_answer(
        self,
        question: str,
        contexts: list[dict[str, Any]],
        chat_history: list[dict[str, str]] | None = None,
    ) -> str:
        # 検索コンテキストをプロンプト用に整形
        formatted_contexts = []
        for idx, ctx in enumerate(contexts, start=1):
            source = ctx.get("source", "不明なソース")
            location = ctx.get("location", "")
            content = ctx.get("content", "")
            loc_str = f" ({location})" if location else ""
            formatted_contexts.append(f"--- [参考資料 {idx}: {source}{loc_str}] ---\n{content}")

        context_block = (
            "\n\n".join(formatted_contexts)
            if formatted_contexts
            else "（該当する社内資料が見つかりませんでした）"
        )

        system_prompt = (
            "あなたは企業の社内IT・業務ヘルプデスクAIアシスタントです。\n"
            "提供された【参考資料】の内容のみを根拠として、社員の質問に丁寧かつ正確に日本語で回答してください。\n\n"
            "【厳守事項】\n"
            "1. 参考資料に記載がない事項については推測で答えず、「提供された社内資料には該当する情報がありません」と正直に伝えてください。\n"
            "2. 回答の根拠となった資料名やページ・シート名を明記してください（例：『〇〇マニュアル.pdf（3ページ）』）。\n"
            "3. 手順や数値が含まれる場合は、箇条書きや表を使って分かりやすく整理してください。"
        )

        messages: list[dict[str, Any]] = []

        # 直近の会話履歴があれば最大4ターン（8メッセージ）まで引き継ぐ
        if chat_history:
            for msg in chat_history[-8:]:
                messages.append({"role": msg["role"], "content": msg["content"]})

        user_prompt = (
            f"【参考資料】\n{context_block}\n\n"
            f"【質問】\n{question}"
        )
        messages.append({"role": "user", "content": user_prompt})

        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2048,
            "temperature": 0.2,
            "system": system_prompt,
            "messages": messages,
        }

        try:
            response = self.client.invoke_model(
                modelId=config.llm_model_id,
                body=json.dumps(payload),
                contentType="application/json",
                accept="application/json",
            )
            response_body = json.loads(response["body"].read())
            return response_body["content"][0]["text"]
        except ClientError as e:
            logger.error("Bedrock 回答生成エラー: %s", e)
            raise
