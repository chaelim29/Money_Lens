import streamlit as st
import feedparser
import pandas as pd
from datetime import datetime
from email.utils import parsedate_to_datetime
import requests


# 경제 뉴스 RSS 주소
NEWS_RSS = {
    "경제": "https://www.hankyung.com/feed/economy",
    "금융": "https://www.hankyung.com/feed/finance",
    "부동산": "https://www.hankyung.com/feed/realestate"
}


@st.cache_data(ttl=600)
def get_economy_news():

    import requests
    import feedparser
    from datetime import datetime
    from email.utils import parsedate_to_datetime

    news_list = []

    for category, rss_url in NEWS_RSS.items():

        try:
            # RSS 데이터 요청
            response = requests.get(
                rss_url,
                headers={
                    "User-Agent": "Mozilla/5.0"
                },
                timeout=15
            )

            print(f"{category} 상태 코드:", response.status_code)

            response.raise_for_status()

            # RSS 데이터 분석
            feed = feedparser.parse(response.content)

            print(f"{category} 뉴스 개수:", len(feed.entries))

            for entry in feed.entries:

                title = entry.get("title", "제목 없음")
                link = entry.get("link", "")
                published = entry.get("published", "")

                try:
                    pub_date = parsedate_to_datetime(published)
                except:
                    pub_date = datetime.min

                publisher = feed.feed.get(
                    "title", "언론사"
                )

                news_list.append({
                    "카테고리": category,
                    "제목": title,
                    "언론사": publisher,
                    "날짜": pub_date,
                    "링크": link
                })

        except Exception as e:
            print(f"{category} 수집 오류:", str(e))

    news_df = pd.DataFrame(news_list)

    if not news_df.empty:
        news_df = news_df.sort_values(
            by="날짜",
            ascending=False
        ).reset_index(drop=True)

    return news_df



st.set_page_config(
    page_title="MONEY LENS",
    page_icon="💰",
    layout="wide"
)

st.markdown("""
    <style>
    .stApp {
        background-color: #FFFFFF !important;
        color: #222222 !important;
    }

    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] li,
    label,
    .stCaption {
        color: #222222 !important;
    }

    [data-testid="stSidebar"] {
        background-color: #F7F8FA !important;
    }

    input, textarea,
    [data-baseweb="input"],
    [data-baseweb="textarea"] {
        background-color: #FFFFFF !important;
        color: #222222 !important;
    }

    [data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #222222 !important;
    }

    .stButton > button {
        background-color: #195B43 !important;
        color: #FFFFFF !important;
        border: none !important;
    }

    .stButton > button p,
    .stButton > button span {
        color: #FFFFFF !important;
    }

    .stButton > button:hover {
        background-color: #124632 !important;
        color: #FFFFFF !important;
    }

    .stButton > button:focus {
        color: #FFFFFF !important;
        border-color: #195B43 !important;
    }
    .stFormSubmitButton > button {
    background-color: #16865B !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 10px !important;
    }
    .stFormSubmitButton > button:hover {
    background-color: #10734D !important;
    color: #FFFFFF !important;
    }
    
    </style>
""", unsafe_allow_html=True)


# ==================================================
# 1. 페이지 설정
# ==================================================

# ==================================================
# 2. 디자인
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: #FAFCFA;
}

.block-container {
    max-width: 1100px;
    padding-top: 2rem;
}

.main-title {
    color: #16865B;
    font-size: 38px;
    font-weight: 800;
}

.hero {
    background-color: #EDF7F0;
    padding: 35px;
    border-radius: 18px;
}

.hero-title {
    font-size: 36px;
    font-weight: 800;
    color: #174B35;
}

.hero-text {
    font-size: 16px;
    color: #5C7064;
}

div.stButton > button {
    border-radius: 10px;
    border: 1px solid #DCE9DF;
    min-height: 48px;
}

div.stButton > button[kind="primary"] {
    background-color: #16865B;
    color: white;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. 페이지 이동 함수
# ==================================================

def navigate(name):
    st.session_state.menu = name


def navigate_to_chat(question):
    """HOME 검색 질문을 AI 챗봇으로 전달하고 메뉴를 이동합니다."""
    st.session_state.pending_chat_question = question
    st.session_state.menu = "AI 금융 챗봇"


# ==================================================
# 4. 금융감독원 정기예금 API
# ==================================================

@st.cache_data(ttl=3600)
def get_deposit_products():

    api_key = st.secrets["FSS_API_KEY"]

    url = (
        "https://finlife.fss.or.kr/"
        "finlifeapi/depositProductsSearch.json"
    )

    base_list = []
    option_list = []

    page = 1

    while True:

        params = {
            "auth": api_key,
            "topFinGrpNo": "020000",
            "pageNo": page
        }

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        result = response.json()["result"]

        if result.get("err_cd") != "000":
            raise Exception(
                result.get("err_msg", "API 조회 오류")
            )

        base_list.extend(
            result.get("baseList", [])
        )

        option_list.extend(
            result.get("optionList", [])
        )

        max_page = int(
            result.get("max_page_no", page)
        )

        if page >= max_page:
            break

        page += 1

    base_df = pd.DataFrame(base_list)
    option_df = pd.DataFrame(option_list)

    if base_df.empty or option_df.empty:
        return pd.DataFrame()

    df = pd.merge(
        base_df,
        option_df,
        on=["fin_co_no", "fin_prdt_cd"],
        how="inner"
    )

    columns = [
        "kor_co_nm",
        "fin_prdt_nm",
        "fin_prdt_cd",
        "save_trm",
        "intr_rate_type_nm",
        "intr_rate",
        "intr_rate2",
        "join_way",
        "spcl_cnd",
        "join_member",
        "max_limit"
    ]

    df = df[
        [col for col in columns if col in df.columns]
    ].copy()

    df["save_trm"] = pd.to_numeric(
        df["save_trm"], errors="coerce"
    )

    df["intr_rate"] = pd.to_numeric(
        df["intr_rate"], errors="coerce"
    )

    df["intr_rate2"] = pd.to_numeric(
        df["intr_rate2"], errors="coerce"
    )

    return df
# ==================================================
# 5. 금융감독원 적금 API
# ==================================================

@st.cache_data(ttl=3600)
def get_saving_products():

    api_key = st.secrets["FSS_API_KEY"]

    url = (
        "https://finlife.fss.or.kr/"
        "finlifeapi/savingProductsSearch.json"
    )

    base_list = []
    option_list = []

    page = 1

    while True:

        params = {
            "auth": api_key,
            "topFinGrpNo": "020000",
            "pageNo": page
        }

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        result = response.json()["result"]

        if result.get("err_cd") != "000":
            raise Exception(
                result.get("err_msg", "API 조회 오류")
            )

        base_list.extend(
            result.get("baseList", [])
        )

        option_list.extend(
            result.get("optionList", [])
        )

        max_page = int(
            result.get("max_page_no", page)
        )

        if page >= max_page:
            break

        page += 1

    base_df = pd.DataFrame(base_list)
    option_df = pd.DataFrame(option_list)

    if base_df.empty or option_df.empty:
        return pd.DataFrame()

    df = pd.merge(
        base_df,
        option_df,
        on=["fin_co_no", "fin_prdt_cd"],
        how="inner"
    )

    columns = [
        "kor_co_nm",
        "fin_prdt_nm",
        "fin_prdt_cd",
        "save_trm",
        "intr_rate_type_nm",
        "rsrv_type_nm",
        "intr_rate",
        "intr_rate2",
        "join_way",
        "spcl_cnd",
        "join_member",
        "max_limit"
    ]

    df = df[
        [col for col in columns if col in df.columns]
    ].copy()

    df["save_trm"] = pd.to_numeric(
        df["save_trm"], errors="coerce"
    )

    df["intr_rate"] = pd.to_numeric(
        df["intr_rate"], errors="coerce"
    )

    df["intr_rate2"] = pd.to_numeric(
        df["intr_rate2"], errors="coerce"
    )

    return df

# ==================================================
# 5. 온통청년 청년 정책 API
# ==================================================



@st.cache_data(ttl=3600)
def get_youth_policies(keyword="", category="전체"):

    api_key = st.secrets["YOUTH_POLICY_API_KEY"]

    url = "https://www.youthcenter.go.kr/go/ythip/getPlcy"

    page_size = 100
    all_policies = []
    previous_page = None

    # 전체 페이지 자동 조회
    for page_num in range(1, 101):

        params = {
            "apiKeyNm": api_key,
            "pageNum": page_num,
            "pageSize": page_size,
            "pageType": "1",
            "rtnType": "json"
        }

        # 검색어가 있으면 정책명 기준 검색
        if keyword:
            params["plcyNm"] = keyword

        # 선택한 분야만 조회
        if category != "전체":
            params["lclsfNm"] = category

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        result = data.get("result", {})
        policies = result.get("youthPolicyList", [])

        if isinstance(policies, dict):
            policies = [policies]

        # 더 이상 데이터가 없으면 종료
        if not policies:
            break

        current_page = pd.DataFrame(policies)

        # 페이지 번호가 적용되지 않아 같은 데이터가 반복되면 종료
        if previous_page is not None and current_page.equals(previous_page):
            break

        all_policies.extend(policies)
        previous_page = current_page

        # 마지막 페이지 확인
        if len(policies) < page_size:
            break

    # 데이터프레임 변환
    df = pd.DataFrame(all_policies)

    # 중복 정책 제거
    if not df.empty:

        if "plcyNo" in df.columns:
            df = df.drop_duplicates(
                subset=["plcyNo"]
            )

        else:
            df = df.drop_duplicates()

        df = df.reset_index(drop=True)

    return df


@st.cache_data(ttl=3600)
def get_youth_policy_detail(policy_no):

    api_key = st.secrets["YOUTH_POLICY_API_KEY"]

    url = "https://www.youthcenter.go.kr/go/ythip/getPlcy"

    params = {
        "apiKeyNm": api_key,
        "pageType": "2",
        "plcyNo": policy_no,
        "rtnType": "json"
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    result = data.get("result", {})
    policies = result.get("youthPolicyList", [])

    if isinstance(policies, dict):
        return policies

    return policies[0] if policies else {}


# ==================================================
# 6. MONEY LENS AI - 데이터 검색 및 답변 생성
# ==================================================

def extract_search_keywords(question):
    """질문에서 검색에 활용할 핵심 단어를 추출합니다."""
    stopwords = {
        "추천", "알려줘", "알려", "해주세요", "해줘", "있을까",
        "어떤", "무엇", "뭐야", "궁금", "싶어", "하고", "하면",
        "에서", "으로", "에게", "하는", "대한", "관련", "정보",
        "상품", "정책", "금융", "지원", "받을", "받고", "싶은",
        "나에게", "맞는", "찾아줘", "비교해", "비교", "가능한"
    }

    words = []
    for word in question.replace(",", " ").replace(".", " ").split():
        cleaned = word.strip("?!.,~·()[]{}\"' ")
        if len(cleaned) >= 2 and cleaned not in stopwords:
            words.append(cleaned)

    return list(dict.fromkeys(words))


def search_deposit_data(question, limit=5):
    """기존 금융감독원 정기예금 데이터를 질문과 관련된 순서로 검색합니다."""
    df = get_deposit_products()

    if df.empty:
        return []

    search_columns = [
        "kor_co_nm", "fin_prdt_nm", "spcl_cnd",
        "join_member", "join_way", "intr_rate_type_nm"
    ]
    available_columns = [c for c in search_columns if c in df.columns]

    if not available_columns:
        return []

    keywords = extract_search_keywords(question)
    searchable = df[available_columns].fillna("").astype(str)

    if keywords:
        df = df.copy()
        df["_score"] = searchable.apply(
            lambda row: sum(
                row.str.contains(keyword, case=False, regex=False).sum()
                for keyword in keywords
            ),
            axis=1
        )
        df = df[df["_score"] > 0]
        df = df.sort_values(
            by=["_score", "intr_rate2"],
            ascending=[False, False],
            na_position="last"
        )
    else:
        df = df.sort_values(
            by="intr_rate2",
            ascending=False,
            na_position="last"
        )

    fields = [
        "kor_co_nm", "fin_prdt_nm", "save_trm",
        "intr_rate_type_nm", "intr_rate", "intr_rate2",
        "join_way", "spcl_cnd", "join_member", "max_limit"
    ]
    fields = [c for c in fields if c in df.columns]

    return (
        df.head(limit)[fields]
        .where(pd.notna(df.head(limit)[fields]), None)
        .to_dict(orient="records")
    )


def search_youth_policy_data(question, limit=5):
    """온통청년 데이터에서 질문 의도와 대상자 표현을 확장해 정책을 검색합니다."""
    df = get_youth_policies()
    if df.empty:
        return []

    search_columns = [
        "plcyNm", "plcyExplnCn", "plcyKywdNm", "plcySprtCn",
        "lclsfNm", "mclsfNm", "rgtrInstCdNm", "sprvsnInstCdNm",
        "sprtTrgtAge", "sprtTrgtCndCn", "earnCndSeCd", "earnEtcCn",
        "majrCndSeCd", "empmSttsCn", "empmSttsSeCd", "sbizCd",
        "addAplyQlfcCndCn", "plcyAplyMthdCn"
    ]
    available_columns = [c for c in search_columns if c in df.columns]
    if not available_columns:
        return []

    q = question.replace(" ", "")
    keywords = extract_search_keywords(question)

    # 사용자의 일상 표현을 정책 데이터에 자주 쓰이는 대상자 표현으로 확장
    synonym_groups = {
        "employment": ["취업", "재직", "근로자", "직장인", "중소기업", "중소기업재직", "청년근로자", "고용", "일자리", "근속", "근로", "재직자", "취업자"],
        "jobseeker": ["구직", "취업준비", "미취업", "실업", "구직자", "취업지원", "일경험"],
        "housing": ["주거", "월세", "전세", "임대", "주택"],
        "business": ["창업", "창업자", "소상공인", "사업"],
    }
    expanded = list(keywords)
    if any(term in q for term in ["취업중", "취업한", "재직", "직장인", "회사다니", "근로자", "중소기업"]):
        expanded.extend(synonym_groups["employment"])
    if any(term in q for term in ["취업준비", "구직", "미취업", "취업을준비"]):
        expanded.extend(synonym_groups["jobseeker"])
    if any(term in q for term in ["월세", "전세", "주거", "자취"]):
        expanded.extend(synonym_groups["housing"])
    if "창업" in q:
        expanded.extend(synonym_groups["business"])
    expanded = list(dict.fromkeys(k for k in expanded if len(k) >= 2))

    searchable = df[available_columns].fillna("").astype(str)
    df = df.copy()
    df["_score"] = 0
    for keyword in expanded:
        # 너무 일반적인 단어는 점수에 포함하지 않음
        if keyword in {"청년", "정책", "지원", "알려줘", "해주세요"}:
            continue
        matches = searchable.apply(
            lambda col: col.str.contains(keyword, case=False, regex=False).astype(int),
            axis=0
        ).sum(axis=1)
        df["_score"] += matches

    # 재직 청년 질문은 재직/근로/중소기업 관련 정책을 우선 노출
    if any(term in q for term in ["취업중", "취업한", "재직", "직장인", "회사다니", "근로자", "중소기업"]):
        employment_text = searchable.apply(
            lambda row: any(term in " ".join(row.tolist()) for term in synonym_groups["employment"]),
            axis=1
        )
        df.loc[employment_text, "_score"] += 5

    df = df[df["_score"] > 0].sort_values("_score", ascending=False)

    fields = [
        "plcyNo", "plcyNm", "plcyExplnCn", "plcySprtCn",
        "lclsfNm", "mclsfNm", "aplyYmd",
        "sprvsnInstCdNm", "rgtrInstCdNm",
        "sprtTrgtMinAge", "sprtTrgtMaxAge", "sprtTrgtCndCn",
        "earnEtcCn", "plcyAplyMthdCn", "aplyUrlAddr",
        "refUrlAddr1", "refUrlAddr2"
    ]
    fields = [c for c in fields if c in df.columns]
    selected = df.head(limit)
    return selected[fields].where(pd.notna(selected[fields]), None).to_dict(orient="records")


def build_financial_context(question):
    """질문 유형에 따라 기존 API 데이터를 검색해 AI에 전달합니다."""
    q = question.lower()
    context_parts = []

    policy_terms = [
        "청년", "정책", "지원금", "월세", "취업", "창업",
        "구직", "주거", "지원", "장학", "일자리"
    ]
    deposit_terms = [
        "예금", "적금", "저축", "금리", "이자", "은행",
        "목돈", "가입", "예치", "정기예금", "상품"
    ]

    # 맞춤 추천 또는 범위가 넓은 질문은 두 데이터 모두 검색
    if any(term in q for term in policy_terms):
        try:
            policies = search_youth_policy_data(question)
            context_parts.append(
                "[온통청년 API 검색 결과]\n"
                + (str(policies) if policies else "관련 정책 검색 결과가 없습니다.")
            )
        except Exception as e:
            context_parts.append(f"[청년정책 데이터 조회 오류] {e}")

    if any(term in q for term in deposit_terms):
        try:
            deposits = search_deposit_data(question)
            context_parts.append(
                "[금융감독원 정기예금 API 검색 결과]\n"
                + (str(deposits) if deposits else "관련 정기예금 검색 결과가 없습니다.")
            )
        except Exception as e:
            context_parts.append(f"[정기예금 데이터 조회 오류] {e}")

    if not context_parts:
        context_parts.append(
            "이번 질문은 일반 금융 상식 질문으로 판단했습니다. "
            "외부 금융 데이터 조회 결과는 제공되지 않았습니다."
        )

    return "\n\n".join(context_parts)


def extract_amount_won(question):
    """질문에서 월 저축액을 원 단위로 추출합니다."""
    import re
    q = question.replace(",", "")
    patterns = [
        (r"(\d+(?:\.\d+)?)\s*만원", 10000),
        (r"(\d+(?:\.\d+)?)\s*천원", 1000),
        (r"(\d+(?:\.\d+)?)\s*억", 100000000),
        (r"(\d+(?:\.\d+)?)\s*만", 10000),
    ]
    for pattern, multiplier in patterns:
        match = re.search(pattern, q)
        if match:
            return int(float(match.group(1)) * multiplier)
    match = re.search(r"월\s*(\d{5,})\s*원?", q)
    return int(match.group(1)) if match else None


def extract_period_months(question):
    """질문에서 저축 기간(개월)을 추출합니다."""
    import re
    q = question.replace(" ", "")
    match = re.search(r"(\d+)개월", q)
    if match:
        return int(match.group(1))
    match = re.search(r"(\d+)년", q)
    if match:
        return int(match.group(1)) * 12
    return None


def calculate_monthly_saving(monthly_amount, months, annual_rate=0.0):
    """매월 말 납입하는 적금의 단리 근사 계산(세전/세후)을 반환합니다."""
    principal = monthly_amount * months
    # 매월 말 납입 기준: 첫 납입금은 (개월-1)개월, 마지막 납입금은 이자 없음
    interest = monthly_amount * (annual_rate / 100) / 12 * (months * (months - 1) / 2)
    tax = interest * 0.154
    return {
        "principal": int(principal),
        "interest_before_tax": int(round(interest)),
        "interest_after_tax": int(round(interest - tax)),
        "total_after_tax": int(round(principal + interest - tax)),
    }


def format_won(value):
    return f"{int(value):,}원"


def recommend_term_deposits(question, limit=5):
    """현재 연동된 금융감독원 정기예금 데이터에서 기간·금리 기준으로 조회합니다."""
    try:
        df = get_deposit_products()
    except Exception as exc:
        return [], f"금융상품 데이터를 불러오지 못했습니다: {exc}"
    if df.empty:
        return [], "현재 조회 가능한 정기예금 데이터가 없습니다."

    months = extract_period_months(question)
    result = df.copy()
    if months and "save_trm" in result.columns:
        result = result[result["save_trm"] == months]
    if result.empty:
        return [], f"{months}개월에 해당하는 정기예금 상품을 찾지 못했습니다." if months else "조건에 맞는 상품을 찾지 못했습니다."

    result = result.sort_values("intr_rate2", ascending=False, na_position="last")
    cols = [c for c in ["kor_co_nm", "fin_prdt_nm", "save_trm", "intr_rate", "intr_rate2", "join_way", "spcl_cnd", "join_member", "max_limit"] if c in result.columns]
    return result.head(limit)[cols].where(pd.notna(result.head(limit)[cols]), None).to_dict("records"), None


def explain_financial_term(question):
    """자주 묻는 금융 용어를 규칙 기반으로 설명합니다."""
    q = question.replace(" ", "")
    glossary = [
        (("우대금리", "기본금리"), "**기본금리**는 별도 우대조건 없이 적용되는 금리이고, **우대금리**는 급여이체·자동이체·카드 실적 등 금융회사가 정한 조건을 충족했을 때 추가로 받을 수 있는 금리예요. 최고금리만 보지 말고 내가 실제로 충족할 수 있는 조건인지 확인하세요."),
        (("예금과적금", "예금적금차이", "정기예금", "정기적금"), "**정기예금**은 목돈을 한 번에 맡기는 상품이고, **정기적금**은 매월 일정 금액을 납입해 목돈을 만드는 상품이에요. 매달 저축할 계획이라면 적금의 월 납입 한도와 우대조건을 확인하고, 이미 목돈이 있다면 예금의 금리와 예치 기간을 비교해 보세요."),
        (("단리", "복리"), "**단리**는 원금에 대해서만 이자를 계산하고, **복리**는 원금과 이전에 발생한 이자에도 이자가 붙는 방식이에요. 상품 설명서에서 이자 계산 방식과 실제 적용 주기를 확인하세요."),
        (("중도해지", "중도해지이율"), "**중도해지**는 약정한 만기 전에 상품을 해지하는 것이에요. 이때 약정금리보다 낮은 중도해지이율이 적용될 수 있으므로, 자금이 필요한 시점과 비상금 규모를 고려해 가입 기간을 정하는 것이 좋아요."),
        (("세후이자", "이자소득세", "이자세금"), "일반적인 이자소득에는 이자소득세와 지방소득세를 합해 15.4%가 원천징수될 수 있어요. 다만 비과세·세금우대 등 가입 조건에 따라 달라질 수 있으니 실제 상품의 과세 조건을 확인하세요."),
    ]
    for keys, answer in glossary:
        if any(key in q for key in keys):
            return answer
    return None


def answer_money_lens(question):
    """외부 생성형 AI 없이 질문 유형을 분류해 금융 데이터와 계산 로직으로 답변합니다."""
    q = question.lower()

    # 청년정책 검색
    policy_terms = ["청년", "청년정책", "청년 정책", "지원정책", "지원 정책", "지원금", "지원", "월세", "취업", "재직", "직장인", "근로자", "중소기업", "창업", "구직", "주거", "장학금", "일자리"]
    if any(term in q for term in policy_terms):
        try:
            policies = search_youth_policy_data(question, limit=5)
        except Exception as exc:
            return f"청년정책 데이터를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.\n\n상세 오류: {exc}"
        if not policies:
            return "질문과 일치하는 청년정책을 찾지 못했어요. 지역이나 정책 분야를 조금 더 구체적으로 입력해 주세요."
        lines = ["### 질문과 관련된 청년정책을 찾았어요", "온통청년 API에서 조회한 정보예요. 신청 자격과 기간은 반드시 공식 공고에서 확인해 주세요."]
        for i, item in enumerate(policies, 1):
            lines.append(f"**{i}. {item.get('plcyNm', '정책명 미제공')}**")
            if item.get("plcyExplnCn"):
                lines.append(str(item["plcyExplnCn"])[:500])
            if item.get("plcyAplyMthdCn"):
                lines.append(f"- 신청 방법: {item['plcyAplyMthdCn']}")
            url = item.get("aplyUrlAddr") or item.get("refUrlAddr1")
            if url:
                lines.append(f"- 자세히 보기: {url}")
        return "\n\n".join(lines)

    # 월 저축액/적금 이자 계산 또는 저축 계획 질문
    amount = extract_amount_won(question)
    months = extract_period_months(question)
    saving_terms = ["저축", "적금", "매달", "매월", "월납입", "월  ", "저금"]
    if amount is not None and months is not None and any(term in q for term in saving_terms):
        result = calculate_monthly_saving(amount, months)
        return (
            f"### 저축 계획을 계산해 봤어요\n\n"
            f"- 월 납입액: **{format_won(amount)}**\n"
            f"- 저축 기간: **{months}개월**\n"
            f"- 총 납입 원금: **{format_won(result['principal'])}**\n\n"
            "아직 적용할 적금 금리가 정해지지 않아 이자는 제외했어요. 실제 적금은 매월 납입 시점, 금리, 우대조건, 세금에 따라 만기 금액이 달라져요.\n\n"
            "현재 머니랜즈에 연결된 금융감독원 데이터는 **정기예금 상품 데이터**이므로, 월 납입형 정기적금 상품을 실제 상품 추천처럼 안내하지는 않아요. 적금 상품 데이터가 추가되면 금리별 만기 예상액까지 비교할 수 있어요."
        )

    # 예금 상품 실제 조회
    deposit_terms = ["정기예금", "예금 상품", "예금추천", "예금 추천", "금리 높은 예금", "예금 비교"]
    if any(term in q for term in deposit_terms):
        products, error = recommend_term_deposits(question)
        if error:
            return error
        lines = ["### 금융감독원 정기예금 조회 결과", "현재 연동된 정기예금 데이터에서 최고 기본/우대 금리 순으로 정리했어요. 우대조건 충족 여부에 따라 실제 금리는 달라질 수 있어요."]
        for i, item in enumerate(products, 1):
            rate = item.get("intr_rate")
            max_rate = item.get("intr_rate2")
            lines.append(
                f"**{i}. {item.get('kor_co_nm', '금융회사 정보 없음')} – {item.get('fin_prdt_nm', '상품명 정보 없음')}**\n"
                f"- 가입 기간: {item.get('save_trm', '정보 없음')}개월\n"
                f"- 기본금리: {rate if rate is not None else '정보 없음'}% / 최고금리: {max_rate if max_rate is not None else '정보 없음'}%\n"
                f"- 가입 방법: {item.get('join_way') or '정보 없음'}\n"
                f"- 우대조건: {item.get('spcl_cnd') or '별도 정보 없음'}"
            )
        return "\n\n".join(lines)

    # 금융용어
    explanation = explain_financial_term(question)
    if explanation:
        return explanation

    # 월 저축액만 말하고 기간이 없는 경우 비교 기준 안내
    if amount is not None and any(term in q for term in saving_terms):
        return (
            f"월 **{format_won(amount)}**씩 저축할 계획이시군요!\n\n"
            "상품을 비교할 때는 다음 항목을 확인해 보세요.\n"
            "1. **적금 기본금리와 최고금리**: 우대금리를 제외한 기본금리도 확인하기\n"
            "2. **우대금리 조건**: 급여이체·카드 실적·자동이체 등 내가 충족할 수 있는지 확인하기\n"
            "3. **월 납입 한도**: 매월 계획한 금액을 모두 납입할 수 있는지 확인하기\n"
            "4. **가입 기간**: 자금이 필요한 시점과 만기를 맞추기\n"
            "5. **중도해지 이율과 세후 만기액**: 중도해지 가능성과 세금을 함께 고려하기\n\n"
            "희망 기간을 알려주시면 총 납입 원금을 계산해 드릴게요. 예: 12개월"
        )

    return (
        "안녕하세요! MONEY LENS 금융 상담이에요. 아래 주제에 대해 도와드릴 수 있어요.\n\n"
        "- **정기예금 검색**: '12개월 정기예금 추천해 줘'\n"
        "- **저축 계획 계산**: '월 50만 원씩 12개월 저축하면?'\n"
        "- **상품 비교 기준**: '월 50만 원씩 저축할 때 뭘 비교해야 해?'\n"
        "- **청년정책 검색**: '취업 준비 청년 지원 정책 알려줘', '취업 중인 청년 지원정책 알려줘'\n"
        "- **금융 용어 설명**: '우대금리와 기본금리 차이가 뭐야?'\n\n"
        "현재 챗봇은 정해진 규칙과 연동된 데이터로 답변하며, 자유 형식의 모든 질문을 이해하는 생성형 AI는 사용하지 않아요."
    )


# ==================================================
# 7. 상단 메뉴
# ==================================================

menu_list = [
    "HOME",
    "AI 금융 챗봇",
    "청년 정책",
    "예·적금",
    "경제 뉴스"
]

if "menu" not in st.session_state:
    st.session_state.menu = "HOME"

st.markdown(
    '<div class="main-title">💰 MONEY LENS</div>',
    unsafe_allow_html=True
)

menu = st.radio(
    "메뉴",
    menu_list,
    horizontal=True,
    label_visibility="collapsed",
    key="menu"
)

st.divider()


# ==================================================
# 7. HOME
# ==================================================

if menu == "HOME":

    st.markdown("""
    <div class="hero">
        <div class="hero-title">
            청년의 금융생활,<br>
            더 똑똑하게.
        </div>
        <p class="hero-text">
            복잡한 금융정보를 한곳에서 확인하고<br>
            나에게 맞는 정보를 찾아보세요.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.subheader("어떤 금융정보를 찾고 있나요?")

    categories = [
        ("🏛️", "청년 정책"),
        ("💰", "예·적금"),
        ("📰", "경제 뉴스")
    ]

    cols = st.columns(3)

    for i, (icon, name) in enumerate(categories):

        with cols[i]:

            st.button(
                f"{icon}\n{name}",
                use_container_width=True,
                on_click=navigate,
                args=(name,)
            )

    st.write("")
    st.divider()

    st.subheader("🤖 AI 금융정보 검색")

    question = st.text_input(
        "궁금한 내용을 입력하세요.",
        placeholder="예: 사회초년생에게 적합한 적금이 있을까?"
    )

    if st.button(
        "금융정보 탐색하기",
        type="primary",
        on_click=navigate_to_chat if question.strip() else None,
        args=(question,) if question.strip() else None
    ):
        if not question.strip():
            st.warning("질문을 입력해 주세요.")



# ==================================================
# 7. 청년 정책 페이지
# ==================================================

elif menu == "AI 금융 챗봇":

    st.title("🤖 MONEY LENS 금융 상담")
    st.write(
        "예·적금 상품과 청년정책을 검색하고, "
        "저축 계획과 금융 용어를 확인해 보세요."
    )
    st.caption(
        "Python 규칙 기반 상담 기능으로 작동하며 별도의 OpenAI API 키나 크레딧이 필요하지 않습니다. "
        "실제 상품·정책 정보는 연동된 API 조회 결과를 활용합니다."
    )
    st.divider()

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    top_col1, top_col2 = st.columns([5, 1])
    with top_col1:
        st.subheader("💬 금융 상담")
    with top_col2:
        if st.button("새 대화", use_container_width=True):
            st.session_state.chat_history = []
            st.session_state.pop("pending_chat_question", None)
            st.rerun()

    st.markdown("**이런 질문을 해보세요.**")
    examples = [
        "월 50만 원씩 12개월 저축하면 얼마를 모을까?",
        "월 50만 원씩 저축할 때 어떤 점을 비교해야 해?",
        "12개월 정기예금 중 금리가 높은 상품을 알려줘",
        "우대금리와 기본금리의 차이를 설명해 줘",
        "취업 준비 중인 청년이 받을 수 있는 정책이 있을까?"
    ]
    example_cols = st.columns(2)
    for i, example in enumerate(examples):
        with example_cols[i % 2]:
            if st.button(example, key=f"rule_example_{i}", use_container_width=True):
                st.session_state.pending_chat_question = example
                st.rerun()

    st.divider()
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    pending_question = st.session_state.pop("pending_chat_question", None)
    typed_question = st.chat_input("궁금한 금융정보를 입력하세요.")
    question = pending_question or typed_question

    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("질문 유형을 확인하고 관련 정보를 찾고 있어요..."):
                answer = answer_money_lens(question)
            st.markdown(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})

    st.divider()
    st.caption(
        "안내: 현재 금융감독원 API 연동 범위는 정기예금이며, 정기적금 상품 데이터와는 구분됩니다. "
        "계산 결과는 참고용이며 실제 이자와 만기 금액은 금융회사 상품설명서를 확인하세요."
    )


elif menu == "청년 정책":

    st.title("🏛️ 청년 지원 정책")

    st.write(
        "중앙정부와 지자체의 다양한 청년 지원 정책을 확인하세요."
    )

    st.divider()

    # ------------------------------------------
    # 정책 데이터 자동 불러오기
    # ------------------------------------------

    if "youth_policy_data" not in st.session_state:

        try:
            with st.spinner("최신 청년 정책을 불러오고 있습니다..."):

                df = get_youth_policies()

                st.session_state.youth_policy_data = df
                st.session_state.youth_show_count = 20

        except Exception as e:

            st.error(f"정책 조회에 실패했습니다: {e}")
            st.stop()

    # ------------------------------------------
    # 정책 데이터 확인
    # ------------------------------------------

    df = st.session_state.youth_policy_data.copy()

    if df.empty:

        st.warning("조회된 청년 정책이 없습니다.")

    else:

        st.success(
            f"총 {len(df):,}개의 청년 정책을 확인할 수 있습니다."
        )

        st.divider()

        # ------------------------------------------
        # 검색 및 필터
        # ------------------------------------------

        st.subheader("🔎 나에게 맞는 정책 찾기")

        col1, col2 = st.columns(2)

        with col1:

            keyword = st.text_input(
                "정책 검색",
                placeholder="예: 취업, 월세, 창업, 금융지원",
                key="youth_keyword"
            )

        with col2:

            categories = ["전체"] + sorted(
                df["lclsfNm"].dropna().unique().tolist()
            ) if "lclsfNm" in df.columns else ["전체"]

            selected_category = st.selectbox(
                "정책 분야",
                categories,
                key="youth_category"
            )

        col3, col4 = st.columns(2)

        with col3:

            sort_option = st.selectbox(
                "정렬 기준",
                ["최신순", "오래된순"],
                key="youth_sort"
            )

        # ------------------------------------------
        # 검색 조건 적용
        # ------------------------------------------

        filtered = df.copy()

        # 키워드 검색
        if keyword.strip():

            search_columns = [
                "plcyNm",
                "plcyExplnCn",
                "plcyKywdNm",
                "plcySprtCn"
            ]

            search_columns = [
                col for col in search_columns
                if col in filtered.columns
            ]

            if search_columns:

                search_text = filtered[
                    search_columns
                ].fillna("").astype(str)

                mask = search_text.apply(
                    lambda row: row.str.contains(
                        keyword.strip(),
                        case=False,
                        regex=False
                    ).any(),
                    axis=1
                )

                filtered = filtered[mask]

        # 정책 분야 필터
        if selected_category != "전체" and "lclsfNm" in filtered.columns:

            filtered = filtered[
                filtered["lclsfNm"] == selected_category
            ]

        # ------------------------------------------
        # 날짜순 정렬
        # ------------------------------------------

        date_candidates = [
            "lastMdfcnDt",
            "frstRegDt",
            "plcyRegDt"
        ]

        date_col = next(
            (
                col for col in date_candidates
                if col in filtered.columns
            ),
            None
        )

        if date_col:

            filtered["_sort_date"] = pd.to_datetime(
                filtered[date_col],
                errors="coerce"
            )

            filtered = filtered.sort_values(
                by="_sort_date",
                ascending=(sort_option == "오래된순"),
                na_position="last"
            ).drop(columns=["_sort_date"])

        else:

            st.info(
                "API에서 등록일 또는 수정일 정보를 제공하지 않아 "
                "날짜순 정렬을 적용할 수 없습니다."
            )

        # ------------------------------------------
        # 더 보기 설정
        # ------------------------------------------

        filter_signature = (
            keyword,
            selected_category,
            sort_option
        )

        if (
            st.session_state.get("youth_filter_signature")
            != filter_signature
        ):

            st.session_state.youth_filter_signature = filter_signature
            st.session_state.youth_show_count = 20

        if "youth_show_count" not in st.session_state:

            st.session_state.youth_show_count = 20

        st.caption(
            f"검색 결과: {len(filtered):,}개 정책"
        )

        st.divider()

        # ------------------------------------------
        # 정책 목록 출력
        # ------------------------------------------

        if filtered.empty:

            st.warning(
                "검색 조건에 맞는 정책이 없습니다."
            )

        else:

            display_filtered = filtered.head(
                st.session_state.youth_show_count
            )

            for _, policy in display_filtered.iterrows():

                policy_name = policy.get(
                    "plcyNm",
                    "정책명 없음"
                )

                policy_no = policy.get(
                    "plcyNo",
                    ""
                )

                institution = policy.get(
                    "sprvsnInstCdNm",
                    "기관 정보 없음"
                )

                category = policy.get(
                    "lclsfNm",
                    "분류 없음"
                )

                period = policy.get(
                    "aplyYmd",
                    "신청기간 확인 필요"
                )

                with st.expander(
                    f"📌 {policy_name}"
                ):

                    col1, col2 = st.columns(2)

                    col1.write(
                        f"**분야:** {category}"
                    )

                    col2.write(
                        f"**주관기관:** {institution}"
                    )

                    st.write(
                        "**정책 설명:**",
                        policy.get("plcyExplnCn") or "정보 없음"
                    )

                    st.write(
                        "**지원 내용:**",
                        policy.get("plcySprtCn") or "정보 없음"
                    )

                    st.write(
                        "**신청 기간:**",
                        period
                    )

                    st.divider()

                    # 상세정보 조회
                    if st.button(
                        "상세 자격 및 신청방법 확인",
                        key=f"youth_detail_{policy_no}"
                    ):

                        try:

                            with st.spinner(
                                "상세정보를 불러오는 중입니다..."
                            ):

                                detail = get_youth_policy_detail(
                                    str(policy_no)
                                )

                            if not detail:

                                st.warning(
                                    "상세정보가 없습니다."
                                )

                            else:

                                st.markdown("#### 👤 지원 자격")

                                st.write(
                                    "**연령:**",
                                    f"{detail.get('sprtTrgtMinAge', '-')}"
                                    f" ~ {detail.get('sprtTrgtMaxAge', '-')}세"
                                )

                                st.write(
                                    "**소득 조건:**",
                                    detail.get("earnEtcCn")
                                    or "별도 내용 확인 필요"
                                )

                                st.write(
                                    "**추가 자격 조건:**",
                                    detail.get("addAplyQlfcCndCn")
                                    or "정보 없음"
                                )

                                st.write(
                                    "**참여 제한 대상:**",
                                    detail.get("ptcpPrpTrgtCn")
                                    or "정보 없음"
                                )

                                st.markdown("#### 📝 신청 안내")

                                st.write(
                                    "**신청 방법:**",
                                    detail.get("plcyAplyMthdCn")
                                    or "정보 없음"
                                )

                                st.write(
                                    "**제출 서류:**",
                                    detail.get("sbmsnDcmntCn")
                                    or "정보 없음"
                                )

                                st.write(
                                    "**심사 방법:**",
                                    detail.get("srngMthdCn")
                                    or "정보 없음"
                                )

                                # 신청 URL 또는 참고 URL
                                apply_url = (
                                    detail.get("aplyUrlAddr")
                                    or detail.get("refUrlAddr1")
                                    or detail.get("refUrlAddr2")
                                )

                                if apply_url:

                                    apply_url = str(
                                        apply_url
                                    ).strip()

                                    if apply_url and not apply_url.startswith(
                                        ("https://", "http://")
                                    ):

                                        apply_url = (
                                            "https://" + apply_url
                                        )

                                    if apply_url:

                                        st.link_button(
                                            "정책 신청·공고 페이지 이동 ↗",
                                            apply_url
                                        )

                        except Exception as e:

                            st.error(
                                f"상세정보 조회 실패: {e}"
                            )

            # --------------------------------------
            # 더 보기 버튼
            # --------------------------------------

            st.divider()

            current_count = min(
                st.session_state.youth_show_count,
                len(filtered)
            )

            st.caption(
                f"{current_count:,}개 / {len(filtered):,}개 표시 중"
            )

            if current_count < len(filtered):

                if st.button(
                    "더 보기 ↓",
                    use_container_width=True,
                    key="youth_load_more"
                ):

                    st.session_state.youth_show_count += 20
                    st.rerun()

            else:

                st.caption(
                    "모든 정책을 확인했습니다."
                )

        st.divider()

        st.caption(
            "정책 정보 출처: 온통청년 OPEN API | "
            "실제 신청 전 공식 공고에서 자격 및 기간을 확인하세요."
        )


# ==================================================
# 9. 예·적금 페이지
# ==================================================

elif menu == "예·적금":

    st.title("💰 예·적금 비교")

    st.write(
        "금융감독원에 등록된 은행별 예·적금 상품을 비교합니다."
    )

    st.divider()

    # 상품 유형 선택
    product_type = st.radio(
        "상품 유형을 선택하세요.",
        ["정기예금", "적금"],
        horizontal=True
    )

    # ==================================================
    # 9-1. 정기예금
    # ==================================================

    if product_type == "정기예금":

        st.subheader("🏦 정기예금 상품 조회")

        period = st.selectbox(
            "저축 기간을 선택하세요.",
            ["6개월", "12개월", "24개월", "36개월"],
            key="deposit_period"
        )

        months = int(
            period.replace("개월", "")
        )

        if st.button(
            "정기예금 조회하기",
            type="primary"
        ):

            try:

                with st.spinner(
                    "금융감독원에서 정기예금 데이터를 가져오고 있습니다..."
                ):

                    df = get_deposit_products()

                st.session_state.deposit_data = df

            except Exception as e:

                st.error(
                    f"데이터 조회에 실패했습니다: {e}"
                )

        if "deposit_data" in st.session_state:

            df = st.session_state.deposit_data.copy()

            if df.empty:

                st.warning("조회된 정기예금 상품이 없습니다.")

            else:

                filtered = df[
                    df["save_trm"] == months
                ].copy()

                filtered = filtered.sort_values(
                    by="intr_rate2",
                    ascending=False,
                    na_position="last"
                ).reset_index(drop=True)

                st.divider()

                st.subheader(
                    f"📊 {period} 정기예금 비교 결과"
                )

                st.write(
                    f"조회된 금리 옵션: {len(filtered)}개"
                )

                if not filtered.empty:

                    col1, col2 = st.columns(2)

                    with col1:

                        bank_list = ["전체 은행"] + sorted(
                            filtered["kor_co_nm"]
                            .dropna()
                            .unique()
                            .tolist()
                        )

                        selected_bank = st.selectbox(
                            "은행 선택",
                            bank_list,
                            key="deposit_bank"
                        )

                    with col2:

                        search_name = st.text_input(
                            "상품명 검색",
                            placeholder="예: 정기예금",
                            key="deposit_search"
                        )

                    search_df = filtered.copy()

                    if selected_bank != "전체 은행":

                        search_df = search_df[
                            search_df["kor_co_nm"] == selected_bank
                        ]

                    if search_name.strip():

                        search_df = search_df[
                            search_df["fin_prdt_nm"].str.contains(
                                search_name.strip(),
                                case=False,
                                na=False
                            )
                        ]

                    search_df = search_df.sort_values(
                        by="intr_rate2",
                        ascending=False,
                        na_position="last"
                    ).reset_index(drop=True)

                    st.caption(
                        f"검색 결과: {len(search_df)}개 상품"
                    )

                    if not search_df.empty:

                        display_df = search_df[
                            [
                                "kor_co_nm",
                                "fin_prdt_nm",
                                "intr_rate",
                                "intr_rate2",
                                "intr_rate_type_nm"
                            ]
                        ].copy()

                        display_df.columns = [
                            "은행명",
                            "상품명",
                            "기본금리(%)",
                            "최고우대금리(%)",
                            "이자계산방식"
                        ]

                        st.dataframe(
                            display_df,
                            use_container_width=True,
                            hide_index=True
                        )

                        st.divider()

                        st.subheader("🔎 상품 상세정보")

                        product_index = st.selectbox(
                            "상세정보를 확인할 상품을 선택하세요.",
                            options=list(range(len(search_df))),
                            format_func=lambda i: (
                                f"{search_df.iloc[i]['kor_co_nm']} | "
                                f"{search_df.iloc[i]['fin_prdt_nm']}"
                            ),
                            key="deposit_product_detail"
                        )

                        product = search_df.iloc[product_index]

                        st.markdown(
                            f"### {product['fin_prdt_nm']}"
                        )

                        st.write(
                            "**금융회사:**",
                            product["kor_co_nm"]
                        )

                        col1, col2 = st.columns(2)

                        col1.metric(
                            "기본금리",
                            f"{product['intr_rate']}%"
                            if pd.notna(product["intr_rate"])
                            else "-"
                        )

                        col2.metric(
                            "최고우대금리",
                            f"{product['intr_rate2']}%"
                            if pd.notna(product["intr_rate2"])
                            else "-"
                        )

                        st.divider()

                        st.write(
                            "**저축 기간:**",
                            f"{int(product['save_trm'])}개월"
                        )

                        st.write(
                            "**이자 계산 방식:**",
                            product["intr_rate_type_nm"]
                        )

                        st.write(
                            "**가입 방법:**",
                            product["join_way"]
                        )

                        st.write(
                            "**가입 대상:**",
                            product["join_member"]
                        )

                        st.write(
                            "**우대 조건:**",
                            product["spcl_cnd"]
                        )

                        st.write(
                            "**최고 가입 한도:**",
                            product["max_limit"]
                        )

                    else:

                        st.warning(
                            "검색 조건에 맞는 정기예금 상품이 없습니다."
                        )

                else:

                    st.warning(
                        "선택한 저축 기간의 정기예금 상품이 없습니다."
                    )

                st.caption(
                    "금리 및 상품 조건은 금융회사 공시 기준이며 "
                    "실제 가입 전 해당 금융회사에서 확인해야 합니다."
                )

    # ==================================================
    # 9-2. 적금
    # ==================================================

    else:

        st.subheader("🏦 적금 상품 조회")

        period = st.selectbox(
            "저축 기간을 선택하세요.",
            ["6개월", "12개월", "24개월", "36개월"],
            key="saving_period"
        )

        months = int(
            period.replace("개월", "")
        )

        if st.button(
            "적금 조회하기",
            type="primary"
        ):

            try:

                with st.spinner(
                    "금융감독원에서 적금 데이터를 가져오고 있습니다..."
                ):

                    df = get_saving_products()

                st.session_state.saving_data = df

            except Exception as e:

                st.error(
                    f"데이터 조회에 실패했습니다: {e}"
                )

        if "saving_data" in st.session_state:

            df = st.session_state.saving_data.copy()

            if df.empty:

                st.warning("조회된 적금 상품이 없습니다.")

            else:

                filtered = df[
                    df["save_trm"] == months
                ].copy()

                filtered = filtered.sort_values(
                    by="intr_rate2",
                    ascending=False,
                    na_position="last"
                ).reset_index(drop=True)

                st.divider()

                st.subheader(
                    f"📊 {period} 적금 비교 결과"
                )

                st.write(
                    f"조회된 금리 옵션: {len(filtered)}개"
                )

                if not filtered.empty:

                    col1, col2 = st.columns(2)

                    with col1:

                        bank_list = ["전체 은행"] + sorted(
                            filtered["kor_co_nm"]
                            .dropna()
                            .unique()
                            .tolist()
                        )

                        selected_bank = st.selectbox(
                            "은행 선택",
                            bank_list,
                            key="saving_bank"
                        )

                    with col2:

                        search_name = st.text_input(
                            "상품명 검색",
                            placeholder="예: 청년 적금",
                            key="saving_search"
                        )

                    search_df = filtered.copy()

                    if selected_bank != "전체 은행":

                        search_df = search_df[
                            search_df["kor_co_nm"] == selected_bank
                        ]

                    if search_name.strip():

                        search_df = search_df[
                            search_df["fin_prdt_nm"].str.contains(
                                search_name.strip(),
                                case=False,
                                na=False
                            )
                        ]

                    search_df = search_df.sort_values(
                        by="intr_rate2",
                        ascending=False,
                        na_position="last"
                    ).reset_index(drop=True)

                    st.caption(
                        f"검색 결과: {len(search_df)}개 상품"
                    )

                    if not search_df.empty:

                        display_columns = [
                            "kor_co_nm",
                            "fin_prdt_nm",
                            "intr_rate",
                            "intr_rate2",
                            "intr_rate_type_nm"
                        ]

                        if "rsrv_type_nm" in search_df.columns:
                            display_columns.append("rsrv_type_nm")

                        display_df = search_df[
                            display_columns
                        ].copy()

                        display_df.columns = [
                            "은행명",
                            "상품명",
                            "기본금리(%)",
                            "최고우대금리(%)",
                            "이자계산방식"
                        ] + (
                            ["적립 유형"]
                            if "rsrv_type_nm" in search_df.columns
                            else []
                        )

                        st.dataframe(
                            display_df,
                            use_container_width=True,
                            hide_index=True
                        )

                        st.divider()

                        st.subheader("🔎 상품 상세정보")

                        product_index = st.selectbox(
                            "상세정보를 확인할 상품을 선택하세요.",
                            options=list(range(len(search_df))),
                            format_func=lambda i: (
                                f"{search_df.iloc[i]['kor_co_nm']} | "
                                f"{search_df.iloc[i]['fin_prdt_nm']}"
                            ),
                            key="saving_product_detail"
                        )

                        product = search_df.iloc[product_index]

                        st.markdown(
                            f"### {product['fin_prdt_nm']}"
                        )

                        st.write(
                            "**금융회사:**",
                            product["kor_co_nm"]
                        )

                        col1, col2 = st.columns(2)

                        col1.metric(
                            "기본금리",
                            f"{product['intr_rate']}%"
                            if pd.notna(product["intr_rate"])
                            else "-"
                        )

                        col2.metric(
                            "최고우대금리",
                            f"{product['intr_rate2']}%"
                            if pd.notna(product["intr_rate2"])
                            else "-"
                        )

                        st.divider()

                        st.write(
                            "**저축 기간:**",
                            f"{int(product['save_trm'])}개월"
                        )

                        st.write(
                            "**이자 계산 방식:**",
                            product["intr_rate_type_nm"]
                        )

                        if "rsrv_type_nm" in product.index:

                            st.write(
                                "**적립 유형:**",
                                product["rsrv_type_nm"]
                            )

                        st.write(
                            "**가입 방법:**",
                            product["join_way"]
                        )

                        st.write(
                            "**가입 대상:**",
                            product["join_member"]
                        )

                        st.write(
                            "**우대 조건:**",
                            product["spcl_cnd"]
                        )

                        st.write(
                            "**최고 가입 한도:**",
                            product["max_limit"]
                        )

                    else:

                        st.warning(
                            "검색 조건에 맞는 적금 상품이 없습니다."
                        )

                else:

                    st.warning(
                        "선택한 저축 기간의 적금 상품이 없습니다."
                    )

                st.caption(
                    "금리 및 상품 조건은 금융회사 공시 기준이며 "
                    "실제 가입 전 해당 금융회사에서 확인해야 합니다."
                )

# ==================================================
# 11. 경제 뉴스 페이지
# ==================================================

elif menu == "경제 뉴스":

    st.title("📰 오늘의 경제 뉴스")

    st.write(
        "최신 경제·금융 뉴스를 한눈에 확인하세요."
    )

    # 뉴스 가져오기
    news_df = get_economy_news()

    if news_df.empty:

        st.info("현재 수집된 뉴스가 없습니다.")

    else:

        # 카테고리 필터
        category = st.selectbox(
            "뉴스 카테고리",
            ["전체", "경제", "금융","부동산"]
        )

        if category != "전체":
            filtered_df = news_df[
                news_df["카테고리"] == category
            ]
        else:
            filtered_df = news_df

        st.caption(
            f"총 {len(filtered_df)}개의 뉴스"
        )

        # 뉴스 목록 표시
        for _, row in filtered_df.iterrows():

            with st.container(border=True):

                st.caption(
                    f"{row['카테고리']} | {row['언론사']}"
                )

                st.markdown(
                    f"**{row['제목']}**"
                )

                st.caption(
                    row["날짜"].strftime("%Y-%m-%d %H:%M")
                    if row["날짜"] != datetime.min
                    else "날짜 정보 없음"
                )

                st.link_button(
                    "기사 원문 보기 ↗",
                    row["링크"]
                )

        # 캐시 초기화 버튼
        if st.button("🔄 뉴스 새로고침"):
            get_economy_news.clear()
            st.rerun()


# ==================================================
# 12. 하단
# ==================================================

st.divider()

st.caption(
    "MONEY LENS | 청년 맞춤형 금융정보 큐레이터"
)
