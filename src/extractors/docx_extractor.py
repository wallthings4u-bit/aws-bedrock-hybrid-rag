#Wordの段落・表・埋め込み画像抽出
# ==========================================
# Word（.docx）ドキュメント抽出モジュール（マルチモーダル対応）
# ==========================================
# python-docxを使用して段落テキスト・表データ・埋め込み画像を抽出し、
# 画像はBedrock Visionで解説文に変換して検索対象に含めます。

from pathlib import Path
from typing import Any
from docx import Document

from src.bedrock.vision import BedrockVision
from src.extractors.chunker import split_text_into_chunks

# Wordファイルを解析し、チャンク情報の辞書リストを返します
def extract_from_docx(file_path: str | Path, vision_client: BedrockVision | None = None) -> list[dict[str, Any]]:
    path = Path(file_path)
    source_name = path.name
    vision = vision_client or BedrockVision()
    results: list[dict[str, Any]] = []

    doc = Document(str(path))

    # 1. 本文の段落テキストを結合してチャンク分割
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    full_text = "\n".join(paragraphs)
    if full_text:
        for chunk in split_text_into_chunks(full_text):
            results.append({
                "source": source_name,
                "location": "本文",
                "content": chunk,
                "content_type": "text",
            })

    # 2. Word内の表（テーブル）をMarkdown形式に変換して抽出
    for table_idx, table in enumerate(doc.tables, start=1):
        rows_text: list[str] = []
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            rows_text.append("| " + " | ".join(cells) + " |")

        if rows_text:
            table_block = f"[表{table_idx}]\n" + "\n".join(rows_text)
            for chunk in split_text_into_chunks(table_block):
                results.append({
                    "source": source_name,
                    "location": f"表{table_idx}",
                    "content": chunk,
                    "content_type": "table",
                })

    # 3. Word内のリレーションシップから埋め込み画像を抽出して解析
    img_counter = 0
    for rel in doc.part.rels.values():
        if "image" not in rel.target_ref:
            continue

        image_bytes = rel.target_part.blob
        # 極小アイコン（3KB未満）はスキップ
        if not image_bytes or len(image_bytes) < 3072:
            continue

        img_counter += 1
        content_type = rel.target_part.content_type
        media_type = content_type if content_type in ("image/png", "image/jpeg") else "image/png"
        hint = f"{source_name} 埋め込み画像{img_counter}"

        description = vision.describe_image(
            image_bytes=image_bytes,
            media_type=media_type,
            context_hint=hint,
        )

        results.append({
            "source": source_name,
            "location": f"埋め込み画像{img_counter}",
            "content": f"[画像解析結果: {hint}]\n{description}",
            "content_type": "image",
        })

    return results
