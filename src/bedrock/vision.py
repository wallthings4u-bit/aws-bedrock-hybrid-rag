#画像解析・マルチモーダル専用
# ==========================================
# Amazon Bedrock 画像解析（マルチモーダル）モジュール
# ==========================================
# ドキュメント内の埋め込み画像や図表をClaudeマルチモーダルモデルで解析し、
# 検索可能な日本語テキスト（説明文・数値データ・構成要素）に変換します。

import base64
import json
import logging
from typing import Any
import boto3
from botocore.exceptions import ClientError

from src.config import config

logger = logging.getLogger(__name__)

# 画像の言語化処理を担当するクラス
class BedrockVision:
    # Bedrock Runtime クライアントを初期化します
    def __init__(self, region_name: str | None = None) -> None:
        self.region_name = region_name or config.aws_region
        self.client = boto3.client("bedrock-runtime", region_name=self.region_name)

    # 画像バイナリを解析して日本語のテキスト説明を返します
    def describe_image(
        self,
        image_bytes: bytes,
        media_type: str = "image/png",
        context_hint: str = "",
    ) -> str:
        encoded_image = base64.b64encode(image_bytes).decode("utf-8")

        prompt = (
            "あなたは社内ITヘルプデスクのドキュメント解析アシスタントです。\n"
            "添付された画像（システム構成図、画面キャプチャ、グラフ、表など）の内容を、"
            "後からテキスト検索できるように詳細かつ正確に日本語で説明してください。\n"
            "【出力ルール】\n"
            "- 図中の文字、項目名、数値、矢印の流れ、エラーメッセージなどは省略せず書き出してください。\n"
            "- 箇条書きを活用し、構造化して簡潔にまとめてください。\n"
        )
        if context_hint:
            prompt += f"\n補足情報（出典元）: {context_hint}"

        payload: dict[str, Any] = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "temperature": 0.1,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": encoded_image,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt,
                        },
                    ],
                }
            ],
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
            logger.error("Bedrock 画像解析エラー: %s", e)
            return f"[画像解析スキップ: {context_hint}]"
