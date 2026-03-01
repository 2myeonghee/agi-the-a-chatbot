"""
AGI The A - Phase 2: DC 태깅 & 청크 생성기
추출된 텍스트를 Decision Case 단위로 태깅하고 청크를 생성한다.
"""
import os
import re
import json
from datetime import datetime
from config import DC_TAXONOMY, CATEGORY_TO_DC, SUBCATEGORY_TO_DC


def tag_decision_cases(text, category, subcategory, filename):
    """텍스트 + 메타데이터를 기반으로 Decision Case를 태깅한다.

    Returns:
        list of (dc_code, dc_name, confidence) tuples
    """
    results = []

    # 1차: 하위분류 매핑 (신뢰도 높음)
    if subcategory and subcategory in SUBCATEGORY_TO_DC:
        for dc_code in SUBCATEGORY_TO_DC[subcategory]:
            dc_name = DC_TAXONOMY[dc_code]["name"]
            results.append((dc_code, dc_name, "높음"))

    # 2차: 카테고리 매핑 (이미 1차에서 잡힌 것 제외)
    existing_codes = {r[0] for r in results}
    if category and category in CATEGORY_TO_DC:
        for dc_code in CATEGORY_TO_DC[category]:
            if dc_code not in existing_codes:
                dc_name = DC_TAXONOMY[dc_code]["name"]
                results.append((dc_code, dc_name, "중간"))

    # 3차: 키워드 매칭 (본문 + 파일명)
    search_text = (text or "") + " " + (filename or "")
    existing_codes = {r[0] for r in results}
    for dc_code, dc_info in DC_TAXONOMY.items():
        if dc_code in existing_codes:
            continue
        keyword_hits = sum(1 for kw in dc_info["keywords"] if kw in search_text)
        if keyword_hits >= 2:
            results.append((dc_code, dc_info["name"], "중간"))
        elif keyword_hits == 1:
            results.append((dc_code, dc_info["name"], "낮음"))

    # 결과가 없으면 카테고리 기반 기본 태깅
    if not results and category:
        if category in CATEGORY_TO_DC:
            for dc_code in CATEGORY_TO_DC[category]:
                dc_name = DC_TAXONOMY[dc_code]["name"]
                results.append((dc_code, dc_name, "낮음"))

    return results


def extract_apartment_name(text, filepath):
    """텍스트와 파일경로에서 아파트명 추출"""
    names = set()

    # 아파트명 패턴 (정규식)
    apt_patterns = [
        r'([가-힣]+(?:아파트|APT|apt))',
        r'([가-힣]+(?:단지|마을|빌리지|타운|파크|시티|힐|뷰|캐슬|자이|푸르지오|래미안|이편한세상|힐스테이트|롯데캐슬|SK뷰|아이파크|위브|호반|더샵)(?:[가-힣0-9]*(?:아파트|단지)?))',
        r'(\d+단지\s*[가-힣]*아파트)',
        r'([가-힣]+\d+단지)',
    ]

    search_text = (text[:3000] if text else "") + " " + (filepath or "")

    for pattern in apt_patterns:
        matches = re.findall(pattern, search_text)
        for m in matches:
            if len(m) >= 3:  # 최소 3자
                names.add(m.strip())

    return list(names) if names else ["미확인"]


def extract_dates(text):
    """텍스트에서 날짜 추출"""
    dates = set()
    if not text:
        return []

    # 다양한 날짜 형식
    patterns = [
        r'(\d{4})[\.\/\-년]\s*(\d{1,2})[\.\/\-월]\s*(\d{1,2})',
        r'(\d{4})년\s*(\d{1,2})월',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text[:5000])  # 앞부분만
        for m in matches:
            if len(m) >= 2:
                year = int(m[0])
                month = int(m[1])
                if 2000 <= year <= 2030 and 1 <= month <= 12:
                    if len(m) >= 3:
                        day = int(m[2])
                        if 1 <= day <= 31:
                            dates.add(f"{year}.{month:02d}.{day:02d}")
                    else:
                        dates.add(f"{year}.{month:02d}")

    return sorted(list(dates))[:5]  # 최대 5개


def extract_risks(dc_tags, text):
    """DC 태그 기반 리스크 요소 추출"""
    risks = set()
    for dc_code, _, _ in dc_tags:
        if dc_code in DC_TAXONOMY:
            for risk in DC_TAXONOMY[dc_code]["risks"]:
                # 텍스트에 관련 단어가 있으면 리스크 포함
                risk_keywords = risk.replace(" ", "")
                if any(kw in (text or "") for kw in [risk_keywords[:2], risk_keywords[-2:]]):
                    risks.add(risk)
                else:
                    risks.add(risk)  # DC에 정의된 리스크는 기본 포함
    return list(risks)


def generate_summary(text, max_lines=3):
    """텍스트 앞부분에서 요약 추출 (2-3줄)"""
    if not text or len(text.strip()) < 10:
        return "텍스트 추출 불가"

    lines = [l.strip() for l in text.strip().split("\n") if l.strip() and len(l.strip()) > 5]

    # 의미 있는 줄 찾기 (숫자만 있는 줄 제외)
    meaningful = []
    for line in lines[:20]:
        if re.search(r'[가-힣]{3,}', line):  # 한글 3자 이상
            meaningful.append(line[:80])  # 80자까지
            if len(meaningful) >= max_lines:
                break

    return " | ".join(meaningful) if meaningful else lines[0][:200] if lines else "내용 요약 불가"


def create_chunk(file_id, filename, filepath, category, subcategory,
                 extracted_data, chunk_seq):
    """청크 생성 (RAG 튜닝데이터 v2.0 포맷)"""
    text = extracted_data.get("text", "")

    # DC 태깅
    dc_tags = tag_decision_cases(text, category, subcategory, filename)

    # 아파트명 추출
    apt_names = extract_apartment_name(text, filepath)

    # 날짜 추출
    dates = extract_dates(text)

    # 리스크 추출
    risks = extract_risks(dc_tags, text)

    # 요약 생성
    summary = generate_summary(text)

    # 카테고리 코드
    cat_code = category[:2] if category else "99"

    # 청크 데이터
    chunk = {
        "chunk_id": f"{cat_code}_{chunk_seq:04d}",
        "file_id": file_id,
        "filename": filename,
        "filepath": filepath,
        "category": category,
        "subcategory": subcategory or "",
        "quality_score": extracted_data.get("quality", 0),
        "extract_method": extracted_data.get("method", "unknown"),
        "pages": extracted_data.get("pages", 0),
        "decision_cases": [
            {"code": dc[0], "name": dc[1], "confidence": dc[2]}
            for dc in dc_tags
        ],
        "primary_dc": dc_tags[0][0] if dc_tags else "DC-012",  # 기본값: 소통·공고
        "risks": risks,
        "apartment_names": apt_names,
        "dates": dates,
        "summary": summary,
        "text": text,
        "text_length": len(text),
        "has_tables": len(extracted_data.get("tables", [])) > 0,
        "created_at": datetime.now().isoformat()
    }

    return chunk


def format_chunk_text(chunk):
    """청크를 RAG 튜닝데이터 텍스트 포맷으로 변환"""
    dc_str = " | ".join(
        f"{dc['code']}({dc['name']}, 신뢰도:{dc['confidence']})"
        for dc in chunk["decision_cases"]
    )

    return f"""<<CHUNK_START>>
[CHUNK_ID] {chunk['chunk_id']}
[파일명] {chunk['filename']}
[경로] {chunk['filepath']}
[카테고리] {chunk['category']}
[하위분류] {chunk['subcategory']}
[품질점수] {chunk['quality_score']}/100
[Decision Case] {dc_str}
[리스크 요소] {', '.join(chunk['risks'])}
[아파트명] {', '.join(chunk['apartment_names'])}
[날짜] {', '.join(chunk['dates'])}
[요약] {chunk['summary']}
[본문]
{chunk['text'][:5000]}
<<CHUNK_END>>"""
