#!/usr/bin/env python3
"""
AGI The A - 통합 검색 스크립트
DC별, 아파트별, 키워드 검색을 지원한다.

Usage:
    python search.py summary                     # 전체 요약
    python search.py dc DC-001                   # DC별 요약
    python search.py search "경비용역 계약"        # 키워드 검색
    python search.py search "승강기" --dc DC-010  # DC 필터링 검색
    python search.py apt "수원역푸르지오자이"       # 아파트별 검색
    python search.py compare DC-001              # DC별 단지간 비교
    python search.py chunk 01_0001               # 특정 청크 조회
"""
import os
import sys
import json
import argparse
from pathlib import Path
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get(
    "AGI_DATA_DIR",
    os.path.join(os.path.dirname(SCRIPT_DIR), "data")
)
# 청크 데이터 경로 (환경변수 AGI_CHUNKS_DIR로 설정)
CHUNKS_BASE = os.environ.get(
    "AGI_CHUNKS_DIR",
    "/sessions/dreamy-keen-albattani/mnt/Apartner DB/agi-the-a-data"
)


def load_index(name):
    """인덱스 파일 로드"""
    path = os.path.join(DATA_DIR, name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def load_chunks(dc_folder):
    """특정 DC 폴더의 청크 로드 (외부 데이터 경로 우선)"""
    # 1차: 외부 청크 데이터
    chunks_dir = os.path.join(CHUNKS_BASE, dc_folder, "chunks")
    # 2차: 스킬 내부 (fallback)
    if not os.path.exists(chunks_dir):
        chunks_dir = os.path.join(DATA_DIR, dc_folder, "chunks")

    chunks = []
    if os.path.exists(chunks_dir):
        for fname in sorted(os.listdir(chunks_dir)):
            if fname.endswith(".json"):
                with open(os.path.join(chunks_dir, fname), encoding="utf-8") as f:
                    chunks.append(json.load(f))
    return chunks


def cmd_summary():
    """전체 요약 출력"""
    dc_index = load_index("dc_index.json")
    apt_index = load_index("apt_index.json")
    taxonomy = load_index("taxonomy.json")

    total_chunks = sum(dc.get("total_chunks", 0) for dc in dc_index.values())
    total_apts = len(apt_index)

    print("=" * 70)
    print("AGI The A - 멀티 아파트 운영 판단 기준 엔진")
    print("=" * 70)
    print(f"\n총 청크: {total_chunks}건")
    print(f"식별된 아파트: {total_apts}개")
    print(f"Decision Case: {len(dc_index)}개")

    print(f"\n{'DC코드':<10} {'명칭':<25} {'청크수':>8} {'단지수':>8}")
    print("-" * 55)
    for dc_code in sorted(dc_index.keys()):
        dc = dc_index[dc_code]
        print(f"{dc_code:<10} {dc['name']:<25} {dc['total_chunks']:>8} {len(dc.get('apartments', [])):>8}")

    print(f"\n상위 10 아파트 (청크 수 기준):")
    top_apts = sorted(apt_index.items(), key=lambda x: -x[1]["total_chunks"])[:10]
    for apt_name, info in top_apts:
        print(f"  {apt_name}: {info['total_chunks']}건, "
              f"DC 커버리지: {len(info.get('dc_coverage', []))}/15, "
              f"평균 품질: {info.get('avg_quality', 0):.0f}")


def cmd_dc(dc_code):
    """특정 DC 상세 정보"""
    dc_index = load_index("dc_index.json")
    taxonomy = load_index("taxonomy.json")

    if dc_code not in dc_index:
        print(f"DC코드 '{dc_code}'를 찾을 수 없습니다.")
        return

    dc = dc_index[dc_code]
    tax = taxonomy.get(dc_code, {})

    print(f"\n{'=' * 60}")
    print(f"{dc_code}: {dc['name']}")
    print(f"{'=' * 60}")
    print(f"총 청크: {dc['total_chunks']}건")
    print(f"관련 단지: {len(dc.get('apartments', []))}개")
    print(f"리스크: {', '.join(dc.get('risk_types', []))}")
    print(f"키워드: {', '.join(tax.get('keywords', []))}")
    print(f"날짜 범위: {' ~ '.join(dc.get('date_range', ['', '']))}")

    # summary.json 로드
    folder = tax.get("folder", "")
    if folder:
        summary_path = os.path.join(DATA_DIR, folder, "summary.json")
        if os.path.exists(summary_path):
            with open(summary_path, encoding="utf-8") as f:
                summary = json.load(f)
            print(f"평균 품질: {summary.get('avg_quality', 0):.1f}")
            qd = summary.get("quality_distribution", {})
            print(f"품질 분포: 높음 {qd.get('high', 0)} / 중간 {qd.get('mid', 0)} / 낮음 {qd.get('low', 0)}")

    if dc.get("apartments"):
        print(f"\n관련 단지 목록:")
        for apt in sorted(dc["apartments"])[:20]:
            print(f"  - {apt}")
        if len(dc["apartments"]) > 20:
            print(f"  ... 외 {len(dc['apartments']) - 20}개")


def cmd_search(keyword, dc_filter=None, limit=20):
    """키워드 검색"""
    taxonomy = load_index("taxonomy.json")
    results = []

    folders = []
    if dc_filter and dc_filter in taxonomy:
        folders.append(taxonomy[dc_filter]["folder"])
    else:
        for dc_code, tax in taxonomy.items():
            folders.append(tax["folder"])

    for folder in folders:
        chunks = load_chunks(folder)
        for chunk in chunks:
            text_to_search = (
                chunk.get("text", "") +
                chunk.get("summary", "") +
                chunk.get("filename", "") +
                " ".join(chunk.get("apartment_names", []))
            )
            if keyword in text_to_search:
                results.append(chunk)

    # 품질점수 기준 정렬
    results.sort(key=lambda x: -x.get("quality_score", 0))

    print(f"\n검색어: '{keyword}'")
    if dc_filter:
        print(f"DC 필터: {dc_filter}")
    print(f"결과: {len(results)}건 (상위 {min(limit, len(results))}건 표시)")
    print("-" * 70)

    for chunk in results[:limit]:
        dc_str = ", ".join(f"{d['code']}" for d in chunk.get("decision_cases", [])[:3])
        apt_str = ", ".join(chunk.get("apartment_names", [])[:2])
        print(f"\n[{chunk['chunk_id']}] 품질:{chunk['quality_score']} DC:[{dc_str}]")
        print(f"  파일: {chunk['filename']}")
        print(f"  단지: {apt_str}")
        print(f"  요약: {chunk.get('summary', '')[:120]}")


def cmd_apt(apt_name):
    """아파트별 검색"""
    apt_index = load_index("apt_index.json")
    taxonomy = load_index("taxonomy.json")

    # 퍼지 매칭
    matches = [k for k in apt_index.keys() if apt_name in k]
    if not matches:
        print(f"'{apt_name}'에 해당하는 아파트를 찾을 수 없습니다.")
        print(f"\n유사 단지:")
        for k in sorted(apt_index.keys()):
            if any(c in k for c in apt_name[:3]):
                print(f"  - {k}")
        return

    for apt in matches:
        info = apt_index[apt]
        print(f"\n{'=' * 60}")
        print(f"아파트: {apt}")
        print(f"{'=' * 60}")
        print(f"총 청크: {info['total_chunks']}건")
        print(f"DC 커버리지: {', '.join(info.get('dc_coverage', []))}")
        print(f"카테고리: {', '.join(info.get('categories', []))}")
        print(f"평균 품질: {info.get('avg_quality', 0):.1f}")

    # 해당 아파트의 청크 상세 검색
    print(f"\n관련 청크:")
    for dc_code, tax in taxonomy.items():
        chunks = load_chunks(tax["folder"])
        apt_chunks = [c for c in chunks
                      if any(apt_name in a for a in c.get("apartment_names", []))]
        if apt_chunks:
            print(f"\n  [{dc_code}] {tax['name']} ({len(apt_chunks)}건)")
            for c in apt_chunks[:3]:
                print(f"    - [{c['chunk_id']}] {c['filename'][:50]}")


def cmd_compare(dc_code):
    """DC별 단지간 비교"""
    taxonomy = load_index("taxonomy.json")
    dc_index = load_index("dc_index.json")

    if dc_code not in taxonomy:
        print(f"DC코드 '{dc_code}'를 찾을 수 없습니다.")
        return

    tax = taxonomy[dc_code]
    chunks = load_chunks(tax["folder"])

    # 아파트별 그룹핑
    apt_groups = defaultdict(list)
    for chunk in chunks:
        for apt in chunk.get("apartment_names", []):
            if apt != "미확인":
                apt_groups[apt].append(chunk)

    print(f"\n{'=' * 60}")
    print(f"단지간 비교: {dc_code} - {tax['name']}")
    print(f"{'=' * 60}")
    print(f"비교 가능 단지: {len(apt_groups)}개")

    # 상위 10개 단지 (문서 수 기준)
    top = sorted(apt_groups.items(), key=lambda x: -len(x[1]))[:10]
    print(f"\n{'단지명':<30} {'문서수':>6} {'평균품질':>8} {'날짜범위':<25}")
    print("-" * 75)
    for apt, chunks_list in top:
        avg_q = sum(c["quality_score"] for c in chunks_list) / max(len(chunks_list), 1)
        dates = []
        for c in chunks_list:
            dates.extend(c.get("dates", []))
        date_range = f"{min(dates)} ~ {max(dates)}" if dates else "N/A"
        print(f"{apt:<30} {len(chunks_list):>6} {avg_q:>8.1f} {date_range:<25}")


def cmd_chunk(chunk_id):
    """특정 청크 전문 조회"""
    taxonomy = load_index("taxonomy.json")

    for dc_code, tax in taxonomy.items():
        chunks = load_chunks(tax["folder"])
        for chunk in chunks:
            if chunk.get("chunk_id") == chunk_id:
                print(json.dumps(chunk, ensure_ascii=False, indent=2))
                return

    print(f"청크 '{chunk_id}'를 찾을 수 없습니다.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AGI The A 검색")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("summary")

    p_dc = subparsers.add_parser("dc")
    p_dc.add_argument("dc_code", help="DC 코드 (예: DC-001)")

    p_search = subparsers.add_parser("search")
    p_search.add_argument("keyword", help="검색 키워드")
    p_search.add_argument("--dc", help="DC 필터")
    p_search.add_argument("--limit", type=int, default=20)

    p_apt = subparsers.add_parser("apt")
    p_apt.add_argument("name", help="아파트명 (부분 일치)")

    p_compare = subparsers.add_parser("compare")
    p_compare.add_argument("dc_code", help="DC 코드")

    p_chunk = subparsers.add_parser("chunk")
    p_chunk.add_argument("chunk_id", help="청크 ID")

    args = parser.parse_args()

    if args.command == "summary":
        cmd_summary()
    elif args.command == "dc":
        cmd_dc(args.dc_code)
    elif args.command == "search":
        cmd_search(args.keyword, args.dc, args.limit)
    elif args.command == "apt":
        cmd_apt(args.name)
    elif args.command == "compare":
        cmd_compare(args.dc_code)
    elif args.command == "chunk":
        cmd_chunk(args.chunk_id)
    else:
        parser.print_help()
