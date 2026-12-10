#全体制御窓口
# ==============================================================================
# ファイル名: src/rag/ingest_pipeline.py
# 概要: 共有フォルダ（data/documents/）やアップロードファイルを一括読込し、3種の格納先へ振り分ける窓口クラス
# ==============================================================================

import logging
from pathlib import Path
from typing import Any, Dict, Optional
from src.rag.structured_ingestor import ingest_structured_file
from src.rag.unstructured_ingestor import ingest_unstructured_file

logger = logging.getLogger(__name__)

class IngestPipeline:
    # フォルダ内の全ファイルをスキャンし、種別ごとの登録モジュールへ振り分けるクラス

    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".csv"}

    def __init__(
        self,
        hybrid_engine: Any,
        s3_client: Any = None,
        extractors: Optional[Dict[str, Any]] = None
    ):
        self.hybrid_engine = hybrid_engine
        self.s3_client = s3_client
        self.extractors = extractors or {}

    def ingest_directory(self, directory_path: str = "data/documents", upload_to_s3: bool = False) -> Dict[str, Any]:
        # 指定ディレクトリ配下の対応ファイルを一括取り込みする
        base_dir = Path(directory_path)
        if not base_dir.exists() or not base_dir.is_dir():
            raise FileNotFoundError(f"指定されたディレクトリが存在しません: {directory_path}")

        results = {"total_files": 0, "success_count": 0, "failed_count": 0, "details": []}
        target_files = sorted([
            p for p in base_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in self.SUPPORTED_EXTENSIONS
        ])

        results["total_files"] = len(target_files)
        for file_path in target_files:
            file_result = self.ingest_file(str(file_path), upload_to_s3=upload_to_s3)
            results["details"].append(file_result)
            if file_result["status"] == "success":
                results["success_count"] += 1
            else:
                results["failed_count"] += 1

        return results

    def ingest_file(self, file_path: str, upload_to_s3: bool = False) -> Dict[str, Any]:
        # 単一ファイルを種別に応じて構造化/非構造化モジュールへ振り分ける
        path_obj = Path(file_path)
        ext = path_obj.suffix.lower()
        file_name = path_obj.name

        if ext not in self.SUPPORTED_EXTENSIONS:
            return {"file_name": file_name, "status": "skipped", "message": f"未対応の拡張子です: {ext}"}

        try:
            # 必要に応じて原本ファイルをS3へ保存
            s3_uri = None
            if upload_to_s3 and self.s3_client is not None and hasattr(self.s3_client, "upload_file"):
                s3_uri = self.s3_client.upload_file(str(path_obj), f"raw/{file_name}")

            if ext in (".xlsx", ".csv"):
                msg = ingest_structured_file(path_obj, self.hybrid_engine, self.extractors)
            else:
                msg = ingest_unstructured_file(path_obj, self.hybrid_engine, self.extractors)

            logger.info(f"取り込み完了: {file_name} -> {msg}")
            return {"file_name": file_name, "file_type": ext, "status": "success", "s3_uri": s3_uri, "message": msg}

        except Exception as e:
            logger.error(f"取り込みエラー ({file_name}): {e}", exc_info=True)
            return {"file_name": file_name, "file_type": ext, "status": "error", "message": str(e)}
