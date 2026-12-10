#PDFのテキスト＋埋め込み画像抽出
# ==========================================
# PDF ドキュメント抽出モジュール（マルチモーダル対応）
# ==========================================
# PyMuPDF（fitz）を使用してPDFからテキストと埋め込み画像を抽出し、
# 画像はBedrock Visionで解説文に変換して検索対象に含めます。

from pathlib import Path
from typing import Any
import fitz

from src.bedrock.vision import BedrockVision
from src.extractors.chunker import split_text_into_chunks

# PDFファイルを解析し、チャンク情報の辞書リストを返します
def extract_from_pdf(file_path: str | Path, vision_client: BedrockVision | None = None) -> list[dict[str, Any]]:
    path = Path(file_path)
    source_name = path.name
    vision = vision_client or BedrockVision()
    results: list[dict[str, Any]] = []

    with fitz.open(path) as doc:
        for page_index, page in enumerate(doc):
            page_num = page_index + 1
            location_label = f"{page_num}ページ"

            # 1. ページ内の通常テキストを抽出してチャンク分割
            page_text = page.get_text("text").strip()
            if page_text:
                for chunk in split_text_into_chunks(page_text):
                    results.append({
                        "source": source_name,
                        "location": location_label,
                        "content": chunk,
                        "content_type": "text",
                    })

            # 2. ページ内の埋め込み画像を抽出してマルチモーダル解析
            image_list = page.get_images(full=True)
            for img_idx, img_info in enumerate(image_list, start=1):
                xref = img_info[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image.get("image")
                ext = base_image.get("ext", "png").lower()

                # アイコン等の極小画像（3KB未満）はノイズ防止のためスキップ
                if not image_bytes or len(image_bytes) < 3072:
                    continue

                media_type = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
                hint = f"{source_name} {location_label} 図{img_idx}"
                description = vision.describe_image(
                    image_bytes=image_bytes,
                    media_type=media_type,
                    context_hint=hint,
                )

                results.append({
                    "source": source_name,
                    "location": f"{location_label}（画像{img_idx}）",
                    "content": f"[画像解析結果: {hint}]\n{description}",
                    "content_type": "image",
                })

    return results
