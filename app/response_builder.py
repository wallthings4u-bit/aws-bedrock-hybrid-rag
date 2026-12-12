# ==============================================================================
# ファイル名: app/response_builder.py
# 概要: Bedrock回答生成と、AWS未接続時の構造化レコード・要点抽出フォールバックを担当
# ==============================================================================

import logging
import re
from typing import Any, Dict, List
from src.bedrock.generator import BedrockGenerator

logger = logging.getLogger(__name__)

def _extract_tokens(query: str) -> List[str]:
    raw_tokens = [w for w in re.split(r"[\s、。？?はのがをにでとっていますか]+", query) if len(w) >= 2]
    stop_words = {"人数", "件数", "何人", "何件", "合計", "一覧", "教えて", "ください", "申請", "期限", "方法", "詳細", "いくら"}
    return [w for w in raw_tokens if w not in stop_words] or raw_tokens

def _find_matching_rows(query: str, search_results: List[Dict[str, Any]]) -> List[str]:
    keywords = _extract_tokens(query)
    if not keywords:
        return []
    seen = set()
    matched = []
    for item in search_results:
        content = item.get("content") or item.get("text", "")
        for rec in re.findall(r"行\d+:\s*[^\n]+", content):
            clean = rec.strip()
            if clean not in seen and all(kw in clean for kw in keywords):
                seen.add(clean)
                matched.append(clean)
    return matched

def _extract_concise_fallback(query: str, search_results: List[Dict[str, Any]]) -> str:
    matched_rows = _find_matching_rows(query, search_results)
    if matched_rows:
        details = "\n".join([f"- {r}" for r in matched_rows])
        if any(kw in query for kw in ("人数", "件数", "何人", "何件")):
            return f"該当件数は **{len(matched_rows)}名（件）** です。\n\n{details}"
        return f"はい、該当するデータが **{len(matched_rows)}件** 見つかりました。\n\n{details}"

    keywords = _extract_tokens(query)
    top_content = search_results[0].get("content") or search_results[0].get("text", "")

    if "|" in top_content:
        cells = [c.strip() for c in top_content.split("|") if c.strip() and not c.startswith("[表")]
        for idx, cell in enumerate(cells):
            if any(kw in cell for kw in keywords) and cell not in ("申請区分", "申請期限", "最終承認者", "部署", "氏名"):
                if idx + 1 < len(cells):
                    extra = f"（承認者：{cells[idx + 2]}）" if idx + 2 < len(cells) else ""
                    return f"**{cells[idx + 1]}** です。{extra}\n（対象項目：`{cell}`）"

    for item in search_results:
        content = item.get("content") or item.get("text", "")
        for sent in [s.strip() for s in content.split("。") if s.strip()]:
            if any(kw in sent for kw in keywords):
                return f"{sent}。"

    first_sent = top_content.split("。")[0].strip()
    return f"{first_sent}。" if first_sent else top_content

def build_ai_response(
    generator: BedrockGenerator,
    query: str,
    search_results: List[Dict[str, Any]],
    history: List[Dict[str, Any]]
) -> str:
    if not search_results:
        return "該当する社内ドキュメントやデータが見つかりませんでした。管理者にナレッジデータの登録を依頼するか、別のキーワードでお試しください。"

    try:
        chat_history = [{"role": m["role"], "content": m["content"]} for m in history[-4:]]
        answer = generator.generate_answer(question=query, contexts=search_results, chat_history=chat_history)
        if answer and answer.strip() and "モック" not in answer and "設定されていません" not in answer:
            return answer.strip()
    except Exception as e:
        logger.warning(f"Bedrock回答生成をスキップし、ローカル要点抽出を使用します: {e}")

    return _extract_concise_fallback(query, search_results)
