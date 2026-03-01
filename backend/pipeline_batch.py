#!/usr/bin/env python3
"""
AGI The A - 배치 파싱 (메모리 효율)
카테고리별로 순차 처리하며, 결과를 즉시 디스크에 저장한다.
"""
import os, sys, json, time, gc
from pathlib import Path
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
from config import BASE_DIR, WORK_DIR, DATA_DIR, DC_TAXONOMY
from extractor import extract_text
from tagger import create_chunk

CATEGORIES = ["01_계약·용역", "02_회의·의결", "03_공고·안내·양식", "04_관리규약·규정",
              "05_회계·감사", "06_하자·민원·분쟁", "07_대외기관·공문",
              "08_시설관리·점검", "09_사업자평가·제안서", "99_분류보류"]

def scan_category(base_dir, category):
    files = []
    cat_path = os.path.join(base_dir, category)
    if not os.path.exists(cat_path):
        return files
    for root, dirs, filenames in os.walk(cat_path):
        for fname in sorted(filenames):
            if fname.startswith('.') or fname.startswith('~'):
                continue
            ext = Path(fname).suffix.lower()
            if ext not in ('.pdf', '.xlsx', '.xls', '.docx', '.hwp', '.hwpx', '.txt'):
                continue
            filepath = os.path.join(root, fname)
            rel_path = os.path.relpath(filepath, base_dir)
            parts = rel_path.split(os.sep)
            subcategory = parts[1] if len(parts) > 2 else ""
            file_id = fname.split("_")[0] if fname[0].isdigit() else ""
            files.append({
                "filepath": filepath, "rel_path": rel_path,
                "filename": fname, "file_id": file_id,
                "category": category, "subcategory": subcategory,
                "ext": ext, "size": os.path.getsize(filepath)
            })
    return files


def process_category(category, global_seq):
    """카테고리 하나를 처리하고 청크를 즉시 디스크에 저장"""
    files = scan_category(BASE_DIR, category)
    print(f"\n  [{category}] {len(files)}건 스캔")

    stats = {"ok": 0, "fail": 0, "skip": 0, "text": 0}
    chunk_meta = []  # 청크 메타데이터만 보관 (text 제외)
    seq = global_seq
    start = time.time()

    for i, fi in enumerate(files):
        if (i+1) % 500 == 0:
            elapsed = time.time() - start
            rate = (i+1) / max(elapsed, 0.1)
            print(f"    [{i+1}/{len(files)}] {rate:.1f}/s 추출:{stats['ok']} 실패:{stats['fail']}")

        if fi["size"] > 10 * 1024 * 1024:
            stats["skip"] += 1
            continue

        try:
            ex = extract_text(fi["filepath"])
        except Exception:
            stats["fail"] += 1
            continue

        if ex["quality"] == 0 and not ex["text"]:
            stats["fail"] += 1
            continue

        stats["ok"] += 1
        stats["text"] += len(ex.get("text", ""))
        seq += 1

        chunk = create_chunk(
            file_id=fi["file_id"], filename=fi["filename"],
            filepath=fi["rel_path"], category=fi["category"],
            subcategory=fi["subcategory"], extracted_data=ex,
            chunk_seq=seq
        )

        # 즉시 디스크에 저장
        primary_dc = chunk["primary_dc"]
        dc_folder = DC_TAXONOMY.get(primary_dc, {}).get("folder", "dc-012_notice")
        chunks_dir = os.path.join(DATA_DIR, dc_folder, "chunks")
        os.makedirs(chunks_dir, exist_ok=True)

        save = dict(chunk)
        if len(save.get("text", "")) > 5000:
            save["text_truncated"] = True
            save["text"] = save["text"][:5000]

        with open(os.path.join(chunks_dir, f"{save['chunk_id']}.json"), "w", encoding="utf-8") as f:
            json.dump(save, f, ensure_ascii=False, indent=2)

        # 메타데이터만 보관 (메모리 절약)
        chunk_meta.append({
            "chunk_id": chunk["chunk_id"],
            "primary_dc": chunk["primary_dc"],
            "decision_cases": chunk["decision_cases"],
            "apartment_names": chunk["apartment_names"],
            "quality_score": chunk["quality_score"],
            "category": chunk["category"],
            "dates": chunk.get("dates", [])
        })

        # 100개마다 가비지 컬렉션
        if seq % 100 == 0:
            gc.collect()

    elapsed = time.time() - start
    print(f"    완료: {stats['ok']}/{len(files)} 추출 ({elapsed:.0f}s)")

    return chunk_meta, seq, stats


def build_indexes(all_meta):
    """메타데이터로부터 인덱스 구축"""
    # DC 인덱스
    dc_data = defaultdict(lambda: {"chunks": 0, "apts": set(), "dates": []})
    apt_data = defaultdict(lambda: {"chunks": 0, "dcs": set(), "cats": set(), "quals": []})

    for m in all_meta:
        dc = m["primary_dc"]
        dc_data[dc]["chunks"] += 1
        for a in m["apartment_names"]:
            if a != "미확인":
                dc_data[dc]["apts"].add(a)
                apt_data[a]["chunks"] += 1
                apt_data[a]["dcs"].add(dc)
                apt_data[a]["cats"].add(m["category"])
                apt_data[a]["quals"].append(m["quality_score"])
        dc_data[dc]["dates"].extend(m.get("dates", []))

        for dc_tag in m["decision_cases"]:
            code = dc_tag["code"]
            dc_data[code]["chunks"] += 0  # don't double count, just ensure key exists

    # DC index
    dc_index = {}
    for dc_code, dc_info in DC_TAXONOMY.items():
        d = dc_data.get(dc_code, {"chunks": 0, "apts": set(), "dates": []})
        # primary_dc 기준 카운트
        primary_count = sum(1 for m in all_meta if m["primary_dc"] == dc_code)
        all_dates = d["dates"]
        dc_index[dc_code] = {
            "name": dc_info["name"],
            "total_chunks": primary_count,
            "apartments": sorted(list(d["apts"])),
            "apartment_count": len(d["apts"]),
            "risk_types": dc_info["risks"],
            "date_range": [min(all_dates, default=""), max(all_dates, default="")]
        }

    with open(os.path.join(DATA_DIR, "dc_index.json"), "w", encoding="utf-8") as f:
        json.dump(dc_index, f, ensure_ascii=False, indent=2)

    # Apt index
    apt_index = {}
    for apt, info in apt_data.items():
        apt_index[apt] = {
            "total_chunks": info["chunks"],
            "dc_coverage": sorted(list(info["dcs"])),
            "dc_coverage_count": len(info["dcs"]),
            "categories": sorted(list(info["cats"])),
            "avg_quality": sum(info["quals"]) / max(len(info["quals"]), 1)
        }
    with open(os.path.join(DATA_DIR, "apt_index.json"), "w", encoding="utf-8") as f:
        json.dump(apt_index, f, ensure_ascii=False, indent=2)

    # DC별 summary.json
    for dc_code, dc_info in DC_TAXONOMY.items():
        folder = os.path.join(DATA_DIR, dc_info["folder"])
        chunks_dir = os.path.join(folder, "chunks")
        os.makedirs(chunks_dir, exist_ok=True)

        dc_meta = [m for m in all_meta if m["primary_dc"] == dc_code]
        apt_set = set()
        for m in dc_meta:
            apt_set.update(a for a in m["apartment_names"] if a != "미확인")

        summary = {
            "dc_code": dc_code,
            "dc_name": dc_info["name"],
            "total_chunks": len(dc_meta),
            "apartments": sorted(list(apt_set)),
            "apartment_count": len(apt_set),
            "avg_quality": sum(m["quality_score"] for m in dc_meta) / max(len(dc_meta), 1),
            "risk_types": dc_info["risks"],
            "keywords": dc_info["keywords"],
        }
        with open(os.path.join(folder, "summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

    # Taxonomy
    with open(os.path.join(DATA_DIR, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(DC_TAXONOMY, f, ensure_ascii=False, indent=2)

    return dc_index, apt_index


def main():
    print("=" * 70)
    print("AGI The A - 배치 파싱 (메모리 효율)")
    print(f"시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 기존 청크 클리어
    print("\n기존 데이터 초기화...")
    for dc_code, dc_info in DC_TAXONOMY.items():
        chunks_dir = os.path.join(DATA_DIR, dc_info["folder"], "chunks")
        os.makedirs(chunks_dir, exist_ok=True)
        for f in os.listdir(chunks_dir):
            os.remove(os.path.join(chunks_dir, f))

    all_meta = []
    total_stats = {"ok": 0, "fail": 0, "skip": 0, "text": 0, "files": 0}
    global_seq = 0
    start = time.time()

    for category in CATEGORIES:
        meta, global_seq, stats = process_category(category, global_seq)
        all_meta.extend(meta)
        total_stats["ok"] += stats["ok"]
        total_stats["fail"] += stats["fail"]
        total_stats["skip"] += stats["skip"]
        total_stats["text"] += stats["text"]
        gc.collect()

    elapsed = time.time() - start

    # 인덱스 빌드
    print(f"\n인덱스 생성 중...")
    dc_index, apt_index = build_indexes(all_meta)

    # 최종 리포트
    print("\n" + "=" * 70)
    print("최종 결과")
    print("=" * 70)
    print(f"  추출 성공: {total_stats['ok']}건")
    print(f"  추출 실패: {total_stats['fail']}건")
    print(f"  총 텍스트: {total_stats['text']:,}자")
    print(f"  생성 청크: {len(all_meta)}건")
    print(f"  식별 아파트: {len(apt_index)}개")
    print(f"  소요 시간: {elapsed:.0f}초 ({elapsed/60:.1f}분)")

    print(f"\n  DC별:")
    for dc_code in sorted(dc_index.keys()):
        di = dc_index[dc_code]
        print(f"    {dc_code} ({di['name']}): {di['total_chunks']}건 / {di['apartment_count']}개 단지")

    # 상위 아파트
    top = sorted(apt_index.items(), key=lambda x: -x[1]["total_chunks"])[:15]
    print(f"\n  상위 15 아파트:")
    for apt, info in top:
        print(f"    {apt}: {info['total_chunks']}건 (DC {info['dc_coverage_count']}/15)")

    report = {
        "timestamp": datetime.now().isoformat(),
        "extracted": total_stats["ok"],
        "failed": total_stats["fail"],
        "total_text_chars": total_stats["text"],
        "total_chunks": len(all_meta),
        "apartments_found": len(apt_index),
        "elapsed_seconds": elapsed,
    }
    with open(os.path.join(DATA_DIR, "parsing_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("\n완료!")


if __name__ == "__main__":
    main()
