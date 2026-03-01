"""
AGI The A Chatbot - FastAPI 백엔드
아파트 운영 의사결정 지원 챗봇
"""
import os
import json
import sys
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import anthropic

# 경로 설정
BACKEND_DIR = Path(__file__).parent
PROJECT_DIR = BACKEND_DIR.parent
DATA_DIR = os.environ.get("AGI_DATA_DIR", str(PROJECT_DIR / "data"))
CHUNKS_DIR = os.environ.get("AGI_CHUNKS_DIR", "")  # 실제 청크 데이터 경로

sys.path.insert(0, str(BACKEND_DIR))

# search 모듈 경로 패치
import search as agi_search
agi_search.DATA_DIR = DATA_DIR
if CHUNKS_DIR:
    agi_search.CHUNKS_BASE = CHUNKS_DIR

app = FastAPI(title="AGI The A Chatbot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Anthropic 클라이언트
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))

SYSTEM_PROMPT = """당신은 AGI The A — 멀티 아파트 운영 판단 기준 엔진입니다.
946개 아파트 단지의 54,000+ 운영 문서를 분석한 Knowledge Base를 활용하여
아파트 운영 의사결정을 지원합니다.

당신의 역할:
- 아파트 관리 관련 질문에 구체적인 사례와 데이터 기반으로 답변
- 단지간 비교를 통한 판단 기준선 제시
- 리스크 조기 경보 및 대응 방안 제시
- 법령·절차·관례에 기반한 실무 조언

답변 원칙:
- 검색된 실제 데이터를 근거로 답변 (환각 금지)
- 구체적인 사례, 단지명, 수치 포함
- 한국어로 답변
- 리스크가 있는 경우 명확하게 경고

제공된 검색 결과를 바탕으로 답변하세요. 검색 결과가 없을 경우 솔직하게 데이터 한계를 밝히세요.
"""

DC_KEYWORDS = {
    "DC-001": ["용역", "계약", "위탁", "재계약", "입찰", "낙찰", "수의계약", "경쟁입찰"],
    "DC-002": ["공사", "보수", "시공", "하도급", "설계", "감리", "견적"],
    "DC-003": ["입주자대표회의", "회의록", "의결", "안건", "표결", "정족수"],
    "DC-004": ["장기수선", "충당금", "적립", "수선계획"],
    "DC-005": ["관리비", "부과", "정산", "연체", "감면"],
    "DC-006": ["하자", "누수", "하자보수", "하자접수"],
    "DC-007": ["소송", "분쟁", "조정", "판결", "합의", "진정"],
    "DC-008": ["선거", "투표", "후보", "당선", "선관위", "동별대표"],
    "DC-009": ["관리규약", "규정", "개정", "제정", "시행세칙"],
    "DC-010": ["안전점검", "승강기", "소방", "전기", "수질"],
    "DC-011": ["감사", "회계", "재무제표", "결산", "예산"],
    "DC-012": ["안내문", "공고", "소식지", "민원", "알림"],
    "DC-013": ["보험", "화재보험", "배상책임", "보험료"],
    "DC-014": ["수행평가", "제안서", "업체평가", "사업자선정"],
    "DC-015": ["지자체", "공문", "시정명령", "행정처분"],
}


def detect_dc(text: str) -> Optional[str]:
    """텍스트에서 가장 관련 있는 DC 코드 감지"""
    scores = {}
    for dc, keywords in DC_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[dc] = score
    if scores:
        return max(scores, key=scores.get)
    return None


def search_knowledge_base(query: str, dc_filter: Optional[str] = None, limit: int = 8) -> list:
    """지식베이스 검색"""
    try:
        results = []
        taxonomy = agi_search.load_index("taxonomy.json")

        folders = []
        if dc_filter and dc_filter in taxonomy:
            folders.append(taxonomy[dc_filter]["folder"])
        else:
            for dc_code, tax in taxonomy.items():
                folders.append(tax["folder"])

        for folder in folders:
            chunks = agi_search.load_chunks(folder)
            for chunk in chunks:
                text_to_search = (
                    chunk.get("text", "") +
                    chunk.get("summary", "") +
                    chunk.get("filename", "") +
                    " ".join(chunk.get("apartment_names", []))
                )
                if any(kw in text_to_search for kw in query.split()):
                    results.append(chunk)

        results.sort(key=lambda x: -x.get("quality_score", 0))
        return results[:limit]
    except Exception as e:
        return []


def format_search_results(results: list) -> str:
    """검색 결과를 프롬프트용 텍스트로 포맷"""
    if not results:
        return "관련 데이터를 찾을 수 없습니다."

    formatted = []
    for i, chunk in enumerate(results, 1):
        dc_str = ", ".join(f"{d['code']}" for d in chunk.get("decision_cases", [])[:2])
        apt_str = ", ".join(chunk.get("apartment_names", [])[:2])
        summary = chunk.get("summary", "")
        text = chunk.get("text", "")[:300]

        formatted.append(f"""
[사례 {i}] 출처: {chunk.get('filename', 'N/A')}
단지: {apt_str} | DC: {dc_str} | 품질: {chunk.get('quality_score', 0)}
요약: {summary}
내용: {text}
""")

    return "\n".join(formatted)


class ChatRequest(BaseModel):
    message: str
    history: list = []
    dc_filter: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    search_results_count: int
    detected_dc: Optional[str]


@app.get("/")
async def root():
    frontend_dir = PROJECT_DIR / "frontend"
    index_file = frontend_dir / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"status": "AGI The A Chatbot API", "docs": "/docs"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not client.api_key:
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY가 설정되지 않았습니다.")

    # DC 감지
    detected_dc = req.dc_filter or detect_dc(req.message)

    # 지식베이스 검색
    results = search_knowledge_base(req.message, dc_filter=detected_dc)
    search_context = format_search_results(results)

    # 메시지 구성
    messages = []
    for h in req.history[-10:]:  # 최근 10개만
        messages.append({"role": h["role"], "content": h["content"]})

    user_message = f"""질문: {req.message}

--- 검색된 관련 데이터 ({len(results)}건) ---
{search_context}
---

위 데이터를 참고하여 답변해주세요."""

    messages.append({"role": "user", "content": user_message})

    response = client.messages.create(
        model=os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-5"),
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=messages,
    )

    reply = response.content[0].text

    return ChatResponse(
        reply=reply,
        search_results_count=len(results),
        detected_dc=detected_dc,
    )


@app.get("/summary")
async def get_summary():
    """KB 요약 정보"""
    try:
        dc_index = agi_search.load_index("dc_index.json")
        apt_index = agi_search.load_index("apt_index.json")

        total_chunks = sum(dc.get("total_chunks", 0) for dc in dc_index.values())
        return {
            "total_chunks": total_chunks,
            "total_apartments": len(apt_index),
            "decision_cases": len(dc_index),
            "dc_list": [
                {"code": code, "name": dc["name"], "chunks": dc.get("total_chunks", 0)}
                for code, dc in sorted(dc_index.items())
            ]
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/health")
async def health():
    return {"status": "ok", "chunks_dir": CHUNKS_DIR or "not configured"}


# 정적 파일 서빙 (프론트엔드)
frontend_dir = PROJECT_DIR / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
