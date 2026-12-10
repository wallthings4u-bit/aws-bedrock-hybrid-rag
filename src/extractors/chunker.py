#テキストのチャンク分割
# ==========================================
# テキストチャンク分割（チャンキング）モジュール
# ==========================================
# 抽出した長文テキストを、ベクトル検索の精度が高まる適切なサイズに分割します。

from src.config import config

# 指定された文字数と重複幅（オーバーラップ）でテキストを分割して返します
def split_text_into_chunks(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[str]:
    size = chunk_size or config.chunk_size
    overlap = chunk_overlap or config.chunk_overlap

    cleaned = text.strip()
    if not cleaned:
        return []

    # 文字数がチャンクサイズ以下なら分割せずそのまま返す
    if len(cleaned) <= size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    text_length = len(cleaned)

    while start < text_length:
        end = start + size
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # 末尾に到達したら終了
        if end >= text_length:
            break

        # オーバーラップ分だけ開始位置を戻して文脈の分断を防ぐ
        start = max(start + 1, end - overlap)

    return chunks
