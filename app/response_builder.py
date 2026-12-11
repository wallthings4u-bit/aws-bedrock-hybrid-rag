#回答生成＆構造化集計フォールバック担当
# ==============================================================================
# ファイル名: app/response_builder.py
# 概要: Bedrockによる回答生成と、AWS未接続時の構造化集計・要点抽出フォールバックを担当するモジュール
# ==============================================================================

import logging
import re
from typing import Any, Dict, List
from src.bedrock.generator import BedrockGenerator

logger = logging.getLogger(__name__)

def _count_structured_records(query: str, search_results: List[Dict[str, Any]]) -> str:
    # 「〜の人数は」「〜は何件」などの集計質問に対し、検索チャンク内の該当行を数えて回答する
    raw_tokens = [w for w in re.split(r"[\s、。？?はのがをにでと]+", query) if len(w) >= 2]
    stop_words = {"人数", "件数", "何人", "何件", "合計", "一覧", "教えて", "ください"}
    target_keywords = [w for w in raw_tokens if w not in stop_words]
    if not target_keywords:
        return ""

    # 全検索チャンクから「行N: ...」形式のレコードを重複なく抽出
    seen_rows = set()
    matched_rows = []
    for item in search_results:
        content = item.get("content") or item.get("text", "")
        records = re.findall(r"行\d+:\s*[^\n]+", content)
        for rec in records:
            clean_rec = rec.strip()
            if clean_rec not in seen_rows and any(kw in clean_rec for kw in target_keywords):
                seen_rows.add(clean_rec)
                matched_rows.append(clean_rec)

    if matched_rows:
        target_label = "・".join(target_keywords)
        details = "\n".join([f"- {r}" for r in matched_rows])
        return f"**{target_label}** の該当件数は **{len(matched_rows)}名（件）** です。\n\n{details}"

    return ""

def _extract_concise_fallback(query: str, search_results: List[Dict[str, Any]]) -> str:
    # Bedrock未接続（ローカルデモ環境）時に、根拠データから質問に直結する項目だけを簡潔に抽出する
    # 1. 「人数」「件数」「何人」「何件」などの集計質問を優先処理
    if any(kw in query for kw in ("人数", "件数", "何人", "何件")):
        count_answer = _count_structured_records(query, search_results)
        if count_answer:
            return count_answer

    raw_tokens = [w for w in re.split(r"[\s、。？?はのがをにでと]+", query) if len(w) >= 2]
    stop_words = {"申請", "期限", "人数", "方法", "詳細", "教えて", "ください", "何人", "いくら"}
    core_keywords = [w for w in raw_tokens if w not in stop_words] or raw_tokens

    top_content = search_results[0].get("content") or search_results[0].get("text", "")

    # 2. パイプ区切りの表データ（Wordの表など）が含まれる場合
    if "|" in top_content:
        cells = [c.strip() for c in top_content.split("|") if c.strip() and not c.startswith("[表")]
        for idx, cell in enumerate(cells):
            if any(kw in cell for kw in core_keywords):
                if cell in ("申請区分", "申請期限", "最終承認者", "部署", "氏名"):
                    continue
                if idx + 1 < len(cells):
                    next_val = cells[idx + 1]
                    extra = f"（承認者：{cells[idx + 2]}）" if idx + 2 < len(cells) else ""
                    return f"**{next_val}** です。{extra}\n（対象項目：`{cell}`）"

    # 3. 文章データの場合：コアキーワードを含む1文だけを抜き出す
    for item in search_results:
        content = item.get("content") or item.get("text", "")
        sentences = [s.strip() for s in content.split("。") if s.strip()]
        for sent in sentences:
            if any(kw in sent for kw in core_keywords):
                return f"{sent}。"

    first_sent = top_content.split("。")[0].strip()
    return f"{first_sent}。" if first_sent else top_content

def build_ai_response(
    generator: BedrockGenerator,
    query: str,
    search_results: List[Dict[str, Any]],
    history: List[Dict[str, Any]]
) -> str:
    # Amazon Bedrock（Claude）で端的な回答を生成し、未接続時はローカル要点抽出へフォールバックする
    if not search_results:
        return (
            "該当する社内ドキュメントやデータが見つかりませんでした。\n"
            "管理者にナレッジデータの登録を依頼するか、別のキーワードでお試しください。"
        )

    # 1. Amazon Bedrock による回答生成を試行
    try:
        chat_history = [{"role": m["role"], "content": m["content"]} for m in history[-4:]]
        answer = generator.generate_answer(
            question=query,
            contexts=search_results,
            chat_history=chat_history
        )
        if answer and answer.strip() and "モック" not in answer and "設定されていません" not in answer:
            return answer.strip()
    except Exception as e:
        logger.warning(f"Bedrock回答生成をスキップし、ローカル要点抽出を使用します: {e}")

    # 2. Bedrock未接続時の簡潔な要点抽出・集計
    return _extract_concise_fallback(query, search_results)
