"""
AGI The A - 파싱 파이프라인 설정
"""
import os

# 경로 설정
BASE_DIR = "/sessions/dreamy-keen-albattani/mnt/Apartner DB"
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(SKILL_DIR, "data")

# 청크 데이터 경로 (스킬 외부, 대용량)
CHUNKS_DIR = "/sessions/dreamy-keen-albattani/mnt/Apartner DB/agi-the-a-data"

# 파싱 워크 디렉토리
WORK_DIR = "/sessions/dreamy-keen-albattani/agi-the-a"

# DC Taxonomy 정의
DC_TAXONOMY = {
    "DC-001": {
        "name": "용역 계약·재계약",
        "folder": "dc-001_contract",
        "keywords": ["용역", "계약", "위탁", "재계약", "입찰", "낙찰", "수의계약", "경쟁입찰"],
        "risks": ["계약 불이행", "비용 과다", "업체 부실"],
        "categories": ["01_계약·용역"],
        "subcategories": ["기타계약", "경비·미화·용역계약", "위탁관리계약", "임대차·매매계약", "계약서", "위탁관리", "임대차"]
    },
    "DC-002": {
        "name": "공사·보수 발주",
        "folder": "dc-002_construction",
        "keywords": ["공사", "보수", "시공", "하도급", "설계", "감리", "견적", "공사일보"],
        "risks": ["하자 발생", "공기 지연", "추가 비용"],
        "categories": ["01_계약·용역"],
        "subcategories": ["공사·보수계약", "견적서", "공사·보수용역"]
    },
    "DC-003": {
        "name": "입주자대표회의 의결",
        "folder": "dc-003_meeting",
        "keywords": ["입주자대표회의", "회의록", "의결", "안건", "표결", "찬반", "정족수"],
        "risks": ["의결 무효", "절차 하자", "분쟁 전환"],
        "categories": ["02_회의·의결"],
        "subcategories": ["안건지·회의자료", "의결서·서면결의", "입대의_회의록", "회의결과공고", "총회", "참석부"]
    },
    "DC-004": {
        "name": "장기수선충당금 집행",
        "folder": "dc-004_reserve",
        "keywords": ["장기수선", "충당금", "적립", "수선계획", "조정"],
        "risks": ["부적정 사용", "감사 지적", "소송"],
        "categories": ["05_회계·감사"],
        "subcategories": ["장기수선충당금", "장기수선"]
    },
    "DC-005": {
        "name": "관리비 부과·정산",
        "folder": "dc-005_fee",
        "keywords": ["관리비", "부과", "정산", "연체", "감면", "부과내역", "명세서"],
        "risks": ["과다 부과", "민원", "불투명"],
        "categories": ["05_회계·감사"],
        "subcategories": ["관리비_부과명세서", "관리비_부과내역서", "관리외수익·잡수입"]
    },
    "DC-006": {
        "name": "하자·누수 초기 대응",
        "folder": "dc-006_defect",
        "keywords": ["하자", "누수", "하자보수", "하자접수", "점검"],
        "risks": ["재발", "소송 전환", "책임 공방"],
        "categories": ["06_하자·민원·분쟁"],
        "subcategories": ["하자접수·보수내역", "하자보수", "민원기록", "민원"]
    },
    "DC-007": {
        "name": "분쟁·소송 처리",
        "folder": "dc-007_dispute",
        "keywords": ["소송", "분쟁", "조정", "판결", "합의", "진정", "시정"],
        "risks": ["패소", "비용 부담", "장기화"],
        "categories": ["06_하자·민원·분쟁"],
        "subcategories": ["분쟁·조정", "소송·판결·합의"]
    },
    "DC-008": {
        "name": "선거·투표 관리",
        "folder": "dc-008_election",
        "keywords": ["선거", "투표", "후보", "당선", "선관위", "동별대표", "선출"],
        "risks": ["선거 무효", "자격 분쟁", "절차 위반"],
        "categories": ["02_회의·의결", "03_공고·안내·양식"],
        "subcategories": ["선거관리위원회", "선관위", "동별대표", "선거·투표_공고·안내", "선거안내"]
    },
    "DC-009": {
        "name": "관리규약·규정 개정",
        "folder": "dc-009_regulation",
        "keywords": ["관리규약", "규정", "개정", "제정", "시행세칙", "세칙"],
        "risks": ["법령 불합치", "효력 분쟁"],
        "categories": ["04_관리규약·규정"],
        "subcategories": ["관리규약", "시행세칙", "선거관리·운영규정", "관련법규"]
    },
    "DC-010": {
        "name": "시설 안전점검·유지보수",
        "folder": "dc-010_facility",
        "keywords": ["안전점검", "정밀진단", "승강기", "소방", "전기", "수질", "점검"],
        "risks": ["안전사고", "법적 책임", "벌과금"],
        "categories": ["08_시설관리·점검"],
        "subcategories": ["승강기", "소방", "안전점검·정밀진단", "수질", "전기", "기계·설비", "환경·폐기물"]
    },
    "DC-011": {
        "name": "회계·감사",
        "folder": "dc-011_audit",
        "keywords": ["감사", "회계", "재무제표", "결산", "예산", "부정", "횡령"],
        "risks": ["감사 지적", "형사 고발", "관리 부실"],
        "categories": ["05_회계·감사"],
        "subcategories": ["감사보고서", "예산·결산", "재무제표", "결산·재무제표", "예산", "세금계산서"]
    },
    "DC-012": {
        "name": "입주민 소통·공고",
        "folder": "dc-012_notice",
        "keywords": ["안내문", "공고", "소식지", "민원", "알림", "게시"],
        "risks": ["정보 불균형", "민원 증가"],
        "categories": ["03_공고·안내·양식"],
        "subcategories": ["입주민_안내문", "입주민안내문", "입찰공고", "소식지·홍보물", "공고", "관리비_공고", "양식"]
    },
    "DC-013": {
        "name": "보험 가입·관리",
        "folder": "dc-013_insurance",
        "keywords": ["보험", "화재보험", "배상책임", "보상", "보험료", "승강기보험"],
        "risks": ["미가입", "보장 부족", "과다 보험료"],
        "categories": ["01_계약·용역"],
        "subcategories": ["보험계약", "보험"]
    },
    "DC-014": {
        "name": "사업자 평가·재선정",
        "folder": "dc-014_evaluation",
        "keywords": ["사업계획", "수행평가", "제안서", "업체평가", "사업자선정"],
        "risks": ["부실 업체", "평가 형식화"],
        "categories": ["09_사업자평가·제안서"],
        "subcategories": ["사업실적평가", "관리방법_제안서", "재산관련"]
    },
    "DC-015": {
        "name": "대외기관 대응",
        "folder": "dc-015_external",
        "keywords": ["지자체", "공문", "시정명령", "행정처분", "질의", "회신"],
        "risks": ["과태료", "행정처분", "시정 불이행"],
        "categories": ["07_대외기관·공문"],
        "subcategories": ["지자체·공공기관", "질의·회신", "지자체_공문", "시정명령·행정통보"]
    }
}

# 카테고리 → DC 매핑 (역방향 조회용)
CATEGORY_TO_DC = {}
SUBCATEGORY_TO_DC = {}
for dc_code, dc_info in DC_TAXONOMY.items():
    for cat in dc_info["categories"]:
        CATEGORY_TO_DC.setdefault(cat, []).append(dc_code)
    for sub in dc_info["subcategories"]:
        SUBCATEGORY_TO_DC.setdefault(sub, []).append(dc_code)

# S등급 상위 10개 단지
TOP_S_APARTMENTS = [
    "수원역푸르지오자이아파트",
    "수원SK스카이뷰아파트",
    "래미안허브리츠아파트",
    "SK뷰아파트",
    "백련산SK뷰아이파크아파트",
    "다산리버펠리체아파트",
    "꽃뫼버들마을",
    "상도역롯데캐슬파크엘아파트",
]
