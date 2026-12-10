#テキストのベクトル変換専用
# ==========================================
# Amazon Bedrock テキスト埋め込み（Embedding）モジュール
# ==========================================
# 入力テキストをAmazon Titan Text Embeddings V2で
# 1024次元の数値ベクトルに変換します。

import json
import logging
import boto3
from botocore.exceptions import ClientError

from src.config import config

logger = logging.getLogger(__name__)

# テキストのベクトル化を担当するクラス
class BedrockEmbedder:
    # Bedrock Runtime クライアントを初期化します
    def __init__(self, region_name: str | None = None) -> None:
        self.region_name = region_name or config.aws_region
        self.client = boto3.client("bedrock-runtime", region_name=self.region_name)

    # 入力テキストを数値ベクトル（1024次元）に変換して返します
    def get_embedding(self, text: str) -> list[float]:
        # 空文字や空白のみの場合はAPIエラーを防ぐため空リストを返す
        cleaned_text = text.strip()
        if not cleaned_text:
            return []

        payload = {
            "inputText": cleaned_text,
            "dimensions": 1024,
            "normalize": True,
        }

        try:
            response = self.client.invoke_model(
                modelId=config.embed_model_id,
                body=json.dumps(payload),
                contentType="application/json",
                accept="application/json",
            )
            response_body = json.loads(response["body"].read())
            return response_body["embedding"]
        except ClientError as e:
            logger.error("Bedrock Embedding生成エラー: %s", e)
            raise
