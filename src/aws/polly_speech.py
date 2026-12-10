#Amazon Polly 音声合成
# ==========================================
# Amazon Polly 日本語音声合成モジュール
# ==========================================
# AIヘルプデスクが生成した回答テキストをAmazon Polly（Neuralエンジン）で
# 自然な日本語のMP3音声データに変換します。

import logging
import re
import boto3
from botocore.exceptions import ClientError

from src.config import config

logger = logging.getLogger(__name__)

# テキストの音声読み上げ変換を担当するクラス
class PollySpeechSynthesizer:
    # Amazon Polly クライアントと音声設定を初期化します
    def __init__(self, region_name: str | None = None) -> None:
        self.region_name = region_name or config.aws_region
        self.voice_id = config.polly_voice_id
        self.engine = config.polly_engine
        self.client = boto3.client("polly", region_name=self.region_name)

    # 読み上げ用にMarkdown記号や長文を整形します
    def _clean_text_for_speech(self, text: str) -> str:
        # Markdownの見出し記号・太字・箇条書き記号を除去して自然な読み上げにする
        cleaned = re.sub(r"[#*`|>-]", " ", text)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        # Pollyの1リクエスト文字数上限（約3000文字）を考慮して安全な長さに制限
        return cleaned[:2500]

    # 日本語テキストをMP3音声のバイト列に変換して返します
    def synthesize_mp3(self, text: str) -> bytes | None:
        speech_text = self._clean_text_for_speech(text)
        if not speech_text:
            return None

        try:
            response = self.client.synthesize_speech(
                Text=speech_text,
                OutputFormat="mp3",
                VoiceId=self.voice_id,
                Engine=self.engine,
                LanguageCode="ja-JP",
            )
            audio_stream = response.get("AudioStream")
            if audio_stream:
                return audio_stream.read()
            return None
        except ClientError as e:
            logger.error("Amazon Polly 音声合成エラー: %s", e)
            return None
