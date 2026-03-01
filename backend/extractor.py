"""
AGI The A - Phase 1: 텍스트 추출기
PDF, HWP, XLSX, DOCX 파일에서 텍스트를 추출한다.
"""
import os
import json
import re
from pathlib import Path


def extract_pdf(filepath):
    """PDF에서 텍스트 추출 (메모리 효율)"""
    try:
        import pdfplumber
        text_parts = []
        page_count = 0

        with pdfplumber.open(filepath) as pdf:
            page_count = len(pdf.pages)
            # 최대 20페이지만 처리 (메모리 절약)
            for page in pdf.pages[:20]:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                page.flush_cache()  # 페이지별 캐시 해제

        full_text = "\n".join(text_parts)
        return {
            "text": full_text,
            "tables": [],
            "pages": page_count,
            "method": "pdfplumber",
            "quality": _calc_quality(full_text, page_count)
        }
    except Exception as e:
        return {
            "text": "",
            "tables": [],
            "pages": 0,
            "method": "pdfplumber_failed",
            "quality": 0,
            "error": str(e)
        }


def extract_xlsx(filepath):
    """XLSX/XLS에서 텍스트 추출"""
    try:
        import pandas as pd
        text_parts = []

        xls = pd.ExcelFile(filepath)
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name=sheet_name, header=None)
            text_parts.append(f"[시트: {sheet_name}]")
            # 행 단위로 텍스트화
            for _, row in df.iterrows():
                vals = [str(v) for v in row.values if pd.notna(v) and str(v).strip()]
                if vals:
                    text_parts.append(" | ".join(vals))

        full_text = "\n".join(text_parts)
        return {
            "text": full_text,
            "tables": [],
            "pages": len(xls.sheet_names),
            "method": "pandas",
            "quality": _calc_quality(full_text, 1)
        }
    except Exception as e:
        return {
            "text": "",
            "tables": [],
            "pages": 0,
            "method": "pandas_failed",
            "quality": 0,
            "error": str(e)
        }


def extract_docx(filepath):
    """DOCX에서 텍스트 추출"""
    try:
        from docx import Document
        doc = Document(filepath)
        text_parts = [p.text for p in doc.paragraphs if p.text.strip()]
        full_text = "\n".join(text_parts)
        return {
            "text": full_text,
            "tables": [],
            "pages": 1,
            "method": "python-docx",
            "quality": _calc_quality(full_text, 1)
        }
    except Exception:
        return {"text": "", "tables": [], "pages": 0, "method": "docx_failed", "quality": 0}


def extract_hwp(filepath):
    """HWP에서 텍스트 추출 시도 (hwp5txt)"""
    try:
        import subprocess
        result = subprocess.run(
            ["hwp5txt", filepath],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            full_text = result.stdout.strip()
            return {
                "text": full_text,
                "tables": [],
                "pages": 1,
                "method": "hwp5txt",
                "quality": _calc_quality(full_text, 1)
            }
    except Exception:
        pass

    # pyhwp가 없으면 메타데이터만
    return {
        "text": "",
        "tables": [],
        "pages": 0,
        "method": "hwp_unavailable",
        "quality": 0
    }


def extract_text(filepath):
    """파일 유형에 따라 적절한 추출기 호출"""
    ext = Path(filepath).suffix.lower()

    if ext == ".pdf":
        return extract_pdf(filepath)
    elif ext in (".xlsx", ".xls"):
        return extract_xlsx(filepath)
    elif ext == ".docx":
        return extract_docx(filepath)
    elif ext in (".hwp", ".hwpx"):
        return extract_hwp(filepath)
    elif ext == ".txt":
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()
            return {"text": text, "tables": [], "pages": 1, "method": "plain", "quality": _calc_quality(text, 1)}
        except Exception:
            return {"text": "", "tables": [], "pages": 0, "method": "txt_failed", "quality": 0}
    else:
        return {"text": "", "tables": [], "pages": 0, "method": "unsupported", "quality": 0}


def _calc_quality(text, page_count):
    """텍스트 품질 점수 산정 (0~100)"""
    if not text or len(text.strip()) < 10:
        return 0

    score = 0
    text_len = len(text.strip())

    # 텍스트 길이 (max 30점)
    if text_len > 5000:
        score += 30
    elif text_len > 1000:
        score += 25
    elif text_len > 200:
        score += 15
    elif text_len > 50:
        score += 5

    # 한글 비율 (max 25점) - 아파트 문서는 한글이 많아야 정상
    korean_chars = len(re.findall(r'[가-힣]', text))
    korean_ratio = korean_chars / max(text_len, 1)
    if korean_ratio > 0.3:
        score += 25
    elif korean_ratio > 0.15:
        score += 15
    elif korean_ratio > 0.05:
        score += 5

    # 구조화 키워드 존재 (max 20점)
    structure_keywords = ["제", "조", "항", "호", "일시", "장소", "안건", "결의",
                          "계약", "금액", "기간", "업체", "관리비", "감사", "보고"]
    found = sum(1 for kw in structure_keywords if kw in text)
    score += min(found * 3, 20)

    # 줄바꿈 구조 (max 15점) - 적절히 구조화된 문서
    lines = text.strip().split("\n")
    if 5 < len(lines) < 500:
        score += 15
    elif len(lines) >= 500:
        score += 10
    elif len(lines) > 2:
        score += 5

    # 깨진 문자 감점 (max -10점)
    broken_chars = len(re.findall(r'[�□■▣▪]', text))
    if broken_chars > 20:
        score -= 10
    elif broken_chars > 5:
        score -= 5

    return max(0, min(100, score))
