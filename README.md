# 🏢 AGI The A — 아파트 운영 판단 기준 엔진

> 946개 아파트 단지 × 54,000+ 운영 문서 × 15개 Decision Case  
> Claude AI 기반 아파트 운영 의사결정 지원 챗봇

## 개요

AGI The A는 수백 개 아파트 단지의 실제 운영 문서(계약, 회의록, 관리비, 하자, 분쟁 등)를
분석하여 **단지간 비교 기반의 운영 판단 기준선**을 제공하는 AI 챗봇입니다.

**"다른 단지는 어떻게 했나요?"** — 이 질문에 실제 데이터로 답합니다.

### Decision Case (DC) 분류

| DC코드 | 명칭 | 핵심 키워드 |
|--------|------|------------|
| DC-001 | 용역 계약·재계약 | 용역, 계약, 위탁, 입찰 |
| DC-002 | 공사·보수 발주 | 공사, 보수, 시공, 견적 |
| DC-003 | 입주자대표회의 의결 | 입대의, 회의록, 의결 |
| DC-004 | 장기수선충당금 | 장기수선, 충당금, 적립 |
| DC-005 | 관리비 부과·정산 | 관리비, 부과, 정산 |
| DC-006 | 하자·누수 초기 대응 | 하자, 누수, 하자보수 |
| DC-007 | 분쟁·소송 처리 | 소송, 분쟁, 판결 |
| DC-008 | 선거·투표 관리 | 선거, 투표, 선관위 |
| DC-009 | 관리규약·규정 개정 | 관리규약, 개정, 시행세칙 |
| DC-010 | 시설 안전점검 | 안전점검, 승강기, 소방 |
| DC-011 | 회계·감사 | 감사, 재무제표, 예산 |
| DC-012 | 입주민 소통·공고 | 안내문, 공고, 소식지 |
| DC-013 | 보험 가입·관리 | 보험, 화재보험, 배상책임 |
| DC-014 | 사업자 평가·재선정 | 수행평가, 제안서 |
| DC-015 | 대외기관 대응 | 지자체, 공문, 시정명령 |

## 빠른 시작

### 1. 환경 설정

```bash
cp .env.example .env
# .env 파일에 ANTHROPIC_API_KEY 입력
```

### 2. Docker로 실행 (권장)

```bash
docker compose up -d
# http://localhost:8000 접속
```

### 3. 로컬 Python으로 실행

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
cd backend
python app.py
# http://localhost:8000 접속
```

## 환경변수

| 변수명 | 설명 | 기본값 |
|--------|------|--------|
| `ANTHROPIC_API_KEY` | Anthropic API 키 (필수) | — |
| `CLAUDE_MODEL` | 사용할 모델 | `claude-sonnet-4-5` |
| `PORT` | 서버 포트 | `8000` |
| `AGI_DATA_DIR` | 인덱스 JSON 경로 | `./data` |
| `AGI_CHUNKS_DIR` | 실제 청크 데이터 경로 | — |

> **청크 데이터**: `AGI_CHUNKS_DIR`가 설정되지 않으면 인덱스 요약만으로 답변합니다.
> 전체 8,589건 청크 데이터는 별도 제공됩니다.

## 데이터 구조

```
data/
├── dc_index.json       # DC별 통계 인덱스
├── apt_index.json      # 아파트별 통계 인덱스
├── taxonomy.json       # DC 분류 체계
└── dc-001_contract/
    └── summary.json    # DC-001 요약
    ...

# 청크 데이터 (별도 경로)
agi-the-a-data/
└── dc-001_contract/
    └── chunks/
        ├── 01_0001.json
        └── ...
```

## 활용 시나리오

**크로스 단지 비교**
> "경비용역 계약 갱신할 때 다른 단지들은 어떻게 했나요?"

**판단 기준선 제시**
> "장기수선충당금 적립률이 적정한지 비교해주세요"

**리스크 조기 경보**
> "하자 소송으로 가기 전에 어떤 대응이 필요한가요?"

**운영 벤치마크**
> "우리 단지 관리비가 다른 단지 대비 적정한가요?"

## API

| 엔드포인트 | 메서드 | 설명 |
|-----------|--------|------|
| `/` | GET | 웹 챗봇 UI |
| `/chat` | POST | 채팅 API |
| `/summary` | GET | KB 요약 정보 |
| `/health` | GET | 서버 상태 |
| `/docs` | GET | Swagger UI |

### `/chat` 요청 예시

```json
POST /chat
{
  "message": "경비용역 계약 갱신 시 주의사항이 뭔가요?",
  "history": [],
  "dc_filter": "DC-001"
}
```

## 라이선스

© Apartner. All rights reserved.
