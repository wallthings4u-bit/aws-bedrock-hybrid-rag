# ==============================================================================
# ファイル名: tests/test_ingestor.py
# 概要: テキストチャンク分割（chunker）および取り込みパイプライン（IngestPipeline）の単体テスト
# ==============================================================================

from pathlib import Path
from unittest.mock import MagicMock
import pytest
from src.extractors.chunker import split_text_into_chunks
from src.rag.ingest_pipeline import IngestPipeline


def test_split_text_into_chunks_short_and_empty() -> None:
    # 空文字は空リストになり、チャンクサイズ以下の短文は分割されないことを確認
    assert split_text_into_chunks("   ") == []
    assert split_text_into_chunks("社内規程のテスト文です。", chunk_size=50, chunk_overlap=10) == [
        "社内規程のテスト文です。"
    ]


def test_split_text_into_chunks_with_overlap() -> None:
    # 長文が指定サイズとオーバーラップ幅に従って複数チャンクに分割されることを確認
    text = "あいうえおかきくけこさしすせそたちつてと"
    chunks = split_text_into_chunks(text, chunk_size=10, chunk_overlap=3)
    assert len(chunks) >= 2
    assert chunks[0] == "あいうえおかきくけこ"
    # 1つ目の末尾3文字（くけこ）が2つ目の先頭に含まれていることを確認
    assert chunks[1].startswith("くけこ")


def test_ingest_csv_file_and_s3_upload(tmp_path: Path) -> None:
    # CSVファイルの取り込みとS3アップロード連携が正常に完了することを確認
    csv_file = tmp_path / "employees.csv"
    csv_file.write_text("社員ID,氏名,部署\nE001,山田太郎,営業部\nE002,佐藤花子,開発部\n", encoding="utf-8")

    mock_engine = MagicMock()
    mock_engine.add_chunks.return_value = 3
    mock_s3 = MagicMock()
    mock_s3.upload_file.return_value = "s3://test-bucket/raw/employees.csv"

    pipeline = IngestPipeline(hybrid_engine=mock_engine, s3_client=mock_s3)
    result = pipeline.ingest_file(str(csv_file), upload_to_s3=True)

    assert result["status"] == "success"
    assert result["file_type"] == ".csv"
    assert result["s3_uri"] == "s3://test-bucket/raw/employees.csv"
    assert "3 チャンク" in result["message"]
    mock_engine.add_chunks.assert_called_once()


def test_ingest_unsupported_extension_skipped(tmp_path: Path) -> None:
    # 未対応の拡張子（.txtなど）はエラーにならず skipped として処理されることを確認
    txt_file = tmp_path / "memo.txt"
    txt_file.write_text("対象外のメモファイル", encoding="utf-8")

    mock_engine = MagicMock()
    pipeline = IngestPipeline(hybrid_engine=mock_engine)
    result = pipeline.ingest_file(str(txt_file))

    assert result["status"] == "skipped"
    mock_engine.add_chunks.assert_not_called()


def test_ingest_directory_not_found() -> None:
    # 存在しないディレクトリを指定した場合は FileNotFoundError が発生することを確認
    pipeline = IngestPipeline(hybrid_engine=MagicMock())
    with pytest.raises(FileNotFoundError):
        pipeline.ingest_directory("/non_existent_directory_for_test")

