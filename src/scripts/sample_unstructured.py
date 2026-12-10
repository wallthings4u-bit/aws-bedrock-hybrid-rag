# ==============================================================================
# ファイル名: src/scripts/sample_unstructured.py
# 概要: デモ用の非構造化サンプルデータ（社内規程Word・セキュリティガイドラインPDF）を生成するモジュール
# ==============================================================================

from pathlib import Path
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

def create_sample_word(output_dir: Path) -> Path:
    # 社内規程・マニュアル文書（Word）を生成
    file_path = output_dir / "work_and_expense_rules.docx"
    doc = Document()

    doc.add_heading("社内勤務および経費精算規程（2026年度版）", level=1)

    doc.add_heading("第1条（リモートワーク勤務制度）", level=2)
    doc.add_paragraph(
        "正社員および契約社員は、上長の事前承認を得ることで週3日までリモートワーク（在宅勤務）を実施できる。"
        "なお、情報システム部が特別に許可した業務形態の社員については、フルリモート勤務を認める。"
        "リモートワーク実施時は、始業時および終業時に社内チャットツールで勤怠報告を行うこと。"
    )

    doc.add_heading("第2条（経費精算の申請期限と承認フロー）", level=2)
    doc.add_paragraph(
        "業務上発生した交通費・出張費・備品購入費の精算は、原則として利用日の翌月5営業日までに経費精算システムへ申請すること。"
        "1件あたり3万円未満の経費は所属部署の課長承認、3万円以上の経費は部長承認および経理部の確認が必要となる。"
    )

    doc.add_heading("第3条（資格取得支援制度）", level=2)
    doc.add_paragraph(
        "会社が指定するクラウド資格（AWS認定資格など）や情報処理技術者試験に合格した場合、"
        "受験料の全額補助および合格一時金（上限5万円）を支給する。申請時は合格証書のPDFを人事部へ提出すること。"
    )

    table = doc.add_table(rows=4, cols=3)
    table.style = "Table Grid"
    headers = ["申請区分", "申請期限", "最終承認者"]
    rows_data = [
        ["通常交通費・備品（3万円未満）", "翌月5営業日まで", "所属課長"],
        ["高額経費・出張申請（3万円以上）", "事前申請（出発3日前まで）", "所属部長・経理部"],
        ["リモートワーク申請", "前日17時まで", "所属上長"],
    ]

    for col_idx, text in enumerate(headers):
        table.rows[0].cells[col_idx].text = text
    for row_idx, row_vals in enumerate(rows_data, start=1):
        for col_idx, val in enumerate(row_vals):
            table.rows[row_idx].cells[col_idx].text = val

    doc.save(str(file_path))
    print(f"[生成完了] Word: {file_path}")
    return file_path

def create_sample_pdf(output_dir: Path) -> Path:
    # 情報セキュリティ・AI利用ガイドライン（PDF）を生成
    file_path = output_dir / "security_and_ai_guideline.pdf"

    pdfmetrics.registerFont(UnicodeCIDFont("HeiseiKakuGo-W5"))

    c = canvas.Canvas(str(file_path), pagesize=A4)
    width, height = A4

    c.setFont("HeiseiKakuGo-W5", 16)
    c.drawString(50, height - 60, "情報セキュリティおよび生成AI利用ガイドライン")

    lines = [
        "1. 目的",
        "本ガイドラインは、社内業務における情報資産の保護および生成AI（Amazon Bedrock等）の安全な利活用を目的とする。",
        "",
        "2. 生成AI利用時の禁止事項",
        "・顧客の個人情報（氏名・住所・電話番号・マイナンバー等）をプロンプトに直接入力してはならない。",
        "・社外秘の未公開決算情報や認証情報（APIキー・パスワード）を外部のパブリックAIサービスへ送信してはならない。",
        "・社内承認済みのプライベートRAG環境（AWSアカウント内構築基盤）のみ業務データの検索に利用すること。",
        "",
        "3. PC紛失・セキュリティインシデント発生時の連絡窓口",
        "貸与PCの紛失や不審なメールの開封が発生した場合は、発覚から30分以内に情報システム部ヘルプデスクへ電話連絡すること。",
        "夜間・休日の場合は緊急連絡用チャットチャンネルへ即時報告し、対象アカウントの一時ロックを依頼すること。"
    ]

    c.setFont("HeiseiKakuGo-W5", 10)
    y_position = height - 100
    for line in lines:
        c.drawString(50, y_position, line)
        y_position -= 22

    c.save()
    print(f"[生成完了] PDF: {file_path}")
    return file_path
