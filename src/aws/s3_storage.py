#S3ファイル保存・同期
# ==========================================
# Amazon S3 ドキュメントストレージ連携モジュール
# ==========================================
# アップロードされた社内資料をS3バケットへ保存・一覧取得・ダウンロードします。
# S3バケット名が未設定（ローカル検証時など）の場合は安全にスキップします。

import logging
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

from src.config import config

logger = logging.getLogger(__name__)

# S3バケットとのファイル連携を担当するクラス
class S3DocumentStorage:
    # S3クライアントと対象バケット名を初期化します
    def __init__(self, bucket_name: str | None = None, region_name: str | None = None) -> None:
        self.bucket_name = bucket_name or config.s3_bucket_name
        self.region_name = region_name or config.aws_region
        self.enabled = bool(self.bucket_name)
        self.client = boto3.client("s3", region_name=self.region_name) if self.enabled else None

    # ローカルファイルをS3の documents/ プレフィックス配下へアップロードします
    def upload_document(self, local_path: str | Path) -> bool:
        if not self.enabled or not self.client:
            logger.info("S3バケット未設定のためアップロードをスキップしました")
            return False

        path = Path(local_path)
        s3_key = f"documents/{path.name}"

        try:
            self.client.upload_file(str(path), self.bucket_name, s3_key)
            logger.info("S3へアップロード完了: s3://%s/%s", self.bucket_name, s3_key)
            return True
        except ClientError as e:
            logger.error("S3アップロードエラー: %s", e)
            return False

    # S3バケット内の documents/ 配下にあるファイル名一覧を返します
    def list_documents(self) -> list[str]:
        if not self.enabled or not self.client:
            return []

        try:
            response = self.client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix="documents/",
            )
            contents = response.get("Contents", [])
            files = []
            for obj in contents:
                key = obj["Key"]
                if not key.endswith("/"):
                    files.append(Path(key).name)
            return files
        except ClientError as e:
            logger.error("S3一覧取得エラー: %s", e)
            return []
