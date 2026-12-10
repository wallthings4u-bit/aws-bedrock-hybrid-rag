#ベクトル検索＋キーワード検索エンジン
# ==========================================
# ハイブリッドRAG検索エンジンモジュール
# ==========================================
# FAISSによるベクトル類似度検索（意味検索）と、キーワード一致度スコアを
# 組み合わせて高精度なドキュメント検索を行い、結果をローカルへ永続化します。

import json
import logging
from pathlib import Path
from typing import Any
import faiss
import numpy as np

from src.bedrock.embedder import BedrockEmbedder
from src.config import config

logger = logging.getLogger(__name__)

# ベクトル検索とキーワード検索を統合するハイブリッド検索クラス
class HybridSearchEngine:
    # 埋め込みクライアントとインデックス保存先パスを初期化します
    def __init__(
        self,
        embedder: BedrockEmbedder | None = None,
        index_dir: str | Path | None = None,
    ) -> None:
        self.embedder = embedder or BedrockEmbedder()
        self.index_dir = Path(index_dir or config.index_dir)
        self.index_file = self.index_dir / "docs.faiss"
        self.meta_file = self.index_dir / "metadata.json"

        # 1024次元の内積（コサイン類似度相当）インデックス
        self.dimension = 1024
        self.index: faiss.IndexFlatIP = faiss.IndexFlatIP(self.dimension)
        self.chunks: list[dict[str, Any]] = []

    # 既存の保存済みインデックスがあればディスクから読み込みます
    def load_index(self) -> bool:
        if not self.index_file.exists() or not self.meta_file.exists():
            return False

        try:
            self.index = faiss.read_index(str(self.index_file))
            with open(self.meta_file, "r", encoding="utf-8") as f:
                self.chunks = json.load(f)
            logger.info("FAISSインデックスを読み込みました（チャンク数: %d）", len(self.chunks))
            return True
        except Exception as e:
            logger.error("インデックス読み込みエラー: %s", e)
            return False

    # 現在のインデックスとメタデータをディスクに保存します
    def save_index(self) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_file))
        with open(self.meta_file, "w", encoding="utf-8") as f:
            json.dump(self.chunks, f, ensure_ascii=False, indent=2)

    # 抽出済みチャンクのリストをベクトル化してインデックスに登録します
    def add_chunks(self, new_chunks: list[dict[str, Any]]) -> int:
        if not new_chunks:
            return 0

        vectors: list[list[float]] = []
        valid_chunks: list[dict[str, Any]] = []

        for chunk in new_chunks:
            content = chunk.get("content", "").strip()
            if not content:
                continue

            vec = self.embedder.get_embedding(content)
            if vec:
                vectors.append(vec)
                valid_chunks.append(chunk)

        if not vectors:
            return 0

        # numpy配列（float32）に変換してFAISSへ追加
        matrix = np.array(vectors, dtype="float32")
        self.index.add(matrix)
        self.chunks.extend(valid_chunks)
        self.save_index()
        return len(valid_chunks)

    # インデックスとメタデータをすべてリセットします
    def clear_index(self) -> None:
        self.index = faiss.IndexFlatIP(self.dimension)
        self.chunks = []
        if self.index_file.exists():
            self.index_file.unlink()
        if self.meta_file.exists():
            self.meta_file.unlink()

    # クエリ文字列に含まれるキーワードが対象テキストにどれだけ含まれるか（0.0〜1.0）を計算します
    def _calc_keyword_score(self, query: str, text: str) -> float:
        # 空白や全角スペースで検索語を分割
        tokens = [t.lower() for t in query.replace("　", " ").split() if len(t) >= 2]
        if not tokens:
            # 単語分割できない場合はクエリ全体の部分一致を判定
            return 1.0 if query.strip().lower() in text.lower() else 0.0

        target_lower = text.lower()
        matched = sum(1 for token in tokens if token in target_lower)
        return matched / len(tokens)

    # ベクトル類似度（70%）とキーワード一致度（30%）を合算したハイブリッド検索を実行します
    def search(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        k = top_k or config.top_k_results
        if self.index.ntotal == 0 or not self.chunks:
            return []

        query_vec = self.embedder.get_embedding(query)
        if not query_vec:
            return []

        # 再ランキングのため上位候補を多めに取得
        candidate_count = min(self.index.ntotal, max(k * 3, 10))
        q_matrix = np.array([query_vec], dtype="float32")
        scores, indices = self.index.search(q_matrix, candidate_count)

        ranked_results: list[dict[str, Any]] = []
        for vec_score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue

            chunk = self.chunks[idx]
            kw_score = self._calc_keyword_score(query, chunk.get("content", ""))

            # ベクトルスコア（重み0.7）とキーワードスコア（重み0.3）を統合
            hybrid_score = float(vec_score) * 0.7 + kw_score * 0.3

            result_item = dict(chunk)
            result_item["score"] = round(hybrid_score, 4)
            result_item["vector_score"] = round(float(vec_score), 4)
            result_item["keyword_score"] = round(kw_score, 4)
            ranked_results.append(result_item)

        # 統合スコアの高い順に並べ替えて上位k件を返す
        ranked_results.sort(key=lambda x: x["score"], reverse=True)
        return ranked_results[:k]
