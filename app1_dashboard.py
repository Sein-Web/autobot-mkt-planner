import os
import re
import json
import datetime
import streamlit as st
import google.generativeai as genai

# ==========================================
# 1. 디렉토리 및 경로 설정
# ==========================================
HOME_DIR = os.path.expanduser("~")
AUTOBOT_DIR = os.path.join(HOME_DIR, "Documents", "AutoBot")
BLOG_DIR = os.path.join(AUTOBOT_DIR, "Blog", "App1")
INSTA_DIR = os.path.join(AUTOBOT_DIR, "Instagram", "App1")
GEMINI_KEY_FILE = os.path.join(AUTOBOT_DIR, "gemini api key", "api key.txt")
HISTORY_FILE = os.path.join(AUTOBOT_DIR, "published_history.json")

for d in [AUTOBOT_DIR, BLOG_DIR, INSTA_DIR, os.path.dirname(GEMINI_KEY_FILE)]:
    os.makedirs(d, exist_ok=True)

# ==========================================
# 2. 유틸리티 함수들
# ==========================================
def sanitize_api_key(key: str) -> str:
    return key.strip() if key else ""

def load_gemini_key() -> str:
    if os.path.exists(GEMINI_KEY_FILE):
        try:
            with open(GEMINI_KEY_FILE, "r", encoding="utf-8") as f:
                return sanitize_api_key(f.read())
        except Exception:
            pass
    return ""

def save_gemini_key(key: str):
    try:
        with open(GEMINI_KEY_FILE, "w", encoding="utf-8") as f:
            f.write(sanitize_api_key(key))
    except Exception as e:
        st.error(f"API 키 저장 중 오류 발생: {e}")

def delete_gemini_key():
    if os.path.exists(GEMINI_KEY_FILE):
        try:
            os.remove(GEMINI_KEY_FILE)
        except Exception as e:
            st.error(f"API 키 삭제 중 오류 발생: {e}")

def load_history() -> list:
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(history: list):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=4)
    except Exception as e:
        st.error(f"히스토리 저장 실패: {e}")

def is_duplicate_keyword(keyword: str) -> bool:
    history = load_history()
    return any(item.get("keyword") == keyword.strip() for item in history)

def get_unique_filename(directory: str, keyword: str, ext: str) -> str:
    today_str = datetime.datetime.now().strftime("%Y%m%d")
    safe_keyword = re.sub(r'[^a-zA-Z0-9가-힣_-]', '_', keyword.strip())
    filename = f"Draft_{today_str}_{safe_keyword}.{ext}"
    full_path = os.path.join(directory, filename)
    if not os.path.exists(full_path):
        return full_path
    counter = 1
    while True:
        filename = f"Draft_{today_str}_{safe_keyword}_{counter}.{ext}"
        full_path = os.path.join(directory, filename)
        if not os.path.exists(full_path):
            return full_path
        counter += 1

# ==========================================
# 3. Streamlit 페이지 설정 및 맞춤형 CSS
# ==========================================
st.set_page_config(page_title="통합 비주얼 마케팅 제어 보드", layout="wide")

# UI 극대화 및 미세 조정 CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap');
    
    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Noto Sans KR', sans-serif !important;
        background-color: #F8FAFC !important;
    }
    
    /* 메인 화면 950px 중앙 정렬 */
    [data-testid="stAppViewContainer"] > section:nth-child(2) > div:nth-child(1),
    .block-container {
        max-width: 950px !important;
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        margin: 0 auto !important;
    }
    
    /* 사이드바 스타일 */
    [data-testid="stSidebar"] {
        background-color: #1E293B !important;
        color: #F1F5F9 !important;
    }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3, [data-testid="stSidebar"] p, [data-testid="stSidebar"] label {
        color: #F1F5F9 !important;
    }
    
    /* 사이드바 가로 정렬 라디오 버튼 */
    div.row-widget.stRadio > div[role="radiogroup"] {
        display: flex !important;
        flex-direction: row !important;
        gap: 15px !important;
        align-items: center !important;
        margin-top: 5px !important;
    }
    div.row-widget.stRadio > div[role="radiogroup"] label {
        background-color: rgba(255, 255, 255, 0.08) !important;
        padding: 8px 14px !important;
        border-radius: 6px !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        cursor: pointer !important;
        transition: all 0.2s ease !important;
    }
    div.row-widget.stRadio > div[role="radiogroup"] label:hover {
        background-color: rgba(255, 255, 255, 0.15) !important;
    }
    
    /* 텍스트 입력 및 버튼 균일 높이 (48px) */
    div[data-testid="stTextInput"] input {
        height: 48px !important;
        border-radius: 8px !important;
        border: 1px solid #CBD5E1 !important;
        font-size: 15px !important;
        padding: 0 16px !important;
    }
    
    /* 주황색 버튼 교정 */
    div.stButton > button {
        width: 100% !important;
        height: 48px !important;
        min-height: 48px !important;
        background: linear-gradient(135deg, #FF6B35 0%, #E0531F 100%) !important;
        color: #FFFFFF !important;
        font-size: 15px !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 8px !important;
        box-shadow: 0 4px 15px rgba(255, 107, 53, 0.25) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 0 !important;
        margin: 0 !important;
        line-height: 48px !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(255, 107, 53, 0.4) !important;
    }
    
    /* 성공 알림창 크기 축소 (주황 버튼 규격에 완벽 고정) */
    div[data-testid="stNotification"] {
        height: 48px !important;
        min-height: 48px !important;
        border-radius: 8px !important;
        padding: 0 16px !important;
        display: flex !important;
        align-items: center !important;
        margin-top: 8px !important;
        margin-bottom: 12px !important;
        border: 1px solid #D1FAE5 !important;
        background-color: #ECFDF5 !important;
    }
    div[data-testid="stNotification"] div[role="status"] {
        display: flex !important;
        align-items: center !important;
        font-size: 14px !important;
        color: #065F46 !important;
        font-weight: 600 !important;
        line-height: 1.2 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    
    /* 추천 제목 후보군 디자인 교정 (가로 100% 일치, 세로 간격 조밀하게) */
    .title-candidate-container {
        display: flex !important;
        flex-direction: column !important;
        gap: 8px !important;
        width: 100% !important;
        margin-top: 10px !important;
        margin-bottom: 20px !important;
    }
    .title-candidate-box {
        width: 100% !important;
        height: 48px !important;
        background: #EFF6FF !important;
        border-left: 5px solid #3B82F6 !important;
        border-top: 1px solid #DBEAFE !important;
        border-right: 1px solid #DBEAFE !important;
        border-bottom: 1px solid #DBEAFE !important;
        border-radius: 0 8px 8px 0 !important;
        padding: 0 18px !important;
        display: flex !important;
        align-items: center !important;
        box-sizing: border-box !important;
    }
    .title-candidate-text {
        font-size: 14px !important;
        color: #1E40AF !important;
        font-weight: 600 !important;
        margin: 0 !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }

    /* AOPA 프리미엄 마케팅 제안서 스타일링 */
    .aopa-wrapper {
        display: flex !important;
        flex-direction: column !important;
        gap: 20px !important;
        margin-top: 15px !important;
    }
    .aopa-card {
        background: #FFFFFF !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03) !important;
        padding: 24px 28px !important;
        position: relative !important;
        overflow: hidden !important;
        border: 1px solid #E2E8F0 !important;
    }
    .aopa-badge {
        display: inline-flex !important;
        align-items: center !important;
        padding: 6px 14px !important;
        border-radius: 50px !important;
        font-size: 12px !important;
        font-weight: 800 !important;
        letter-spacing: 0.05em !important;
        text-transform: uppercase !important;
        margin-bottom: 16px !important;
    }
    .badge-attention { background-color: #FEE2E2 !important; color: #EF4444 !important; border-left: 4px solid #EF4444 !important; }
    .badge-opinion { background-color: #FEF3C7 !important; color: #F59E0B !important; border-left: 4px solid #F59E0B !important; }
    .badge-proof { background-color: #D1FAE5 !important; color: #10B981 !important; border-left: 4px solid #10B981 !important; }
    .badge-action { background-color: #F3E8FF !important; color: #8B5CF6 !important; border-left: 4px solid #8B5CF6 !important; }
    
    .aopa-content {
        font-size: 15px !important;
        line-height: 1.7 !important;
        color: #334155 !important;
        font-weight: 400 !important;
        margin: 0 !important;
        word-break: keep-all !important;
    }

    /* 인스타그램 프리미엄 그리드 정렬 */
    .insta-grid-4, .insta-grid-3 {
        display: grid !important;
        gap: 16px !important;
        width: 100% !important;
        margin-bottom: 16px !important;
    }
    .insta-grid-4 { grid-template-columns: repeat(4, 1fr) !important; }
    .insta-grid-3 { grid-template-columns: repeat(3, 1fr) !important; }
    
    .insta-card {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 12px !important;
        padding: 20px !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05) !important;
        display: flex !important;
        flex-direction: column !important;
        min-height: 220px !important;
        justify-content: space-between !important;
    }
    .insta-card-header {
        font-size: 11px !important;
        font-weight: 800 !important;
        color: #4F46E5 !important;
        letter-spacing: 0.05em !important;
        margin-bottom: 8px !important;
    }
    .insta-card-title {
        font-size: 14px !important;
        font-weight: 700 !important;
        color: #1E293B !important;
        margin-bottom: 10px !important;
        line-height: 1.4 !important;
    }
    .insta-card-body {
        font-size: 12.5px !important;
        line-height: 1.6 !important;
        color: #475569 !important;
        margin: 0 !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 4. 세션 상태 및 API 키 핸들링
# ==========================================
if "api_key" not in st.session_state:
    st.session_state["api_key"] = load_gemini_key()
if "remember_key" not in st.session_state:
    st.session_state["remember_key"] = True if load_gemini_key() else False
if "generated_data" not in st.session_state:
    st.session_state["generated_data"] = None

# ==========================================
# 5. Gemini API 핵심 기획 생성 엔진 (gemini-2.5-flash)
# ==========================================
def generate_draft_with_gemini(platform_type: str, keyword: str, api_key: str):
    if not api_key:
        return {"error": "API_KEY_MISSING"}
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        if platform_type == "블로그":
            system_prompt = (
                "You are an expert copywriter and marketing planner. "
                "Generate a premium blog draft based on the target keyword in valid JSON format. "
                "The JSON must have this exact schema:\n"
                "{\n"
                "  \"hashtags\": [\"#tag1\", \"#tag2\", ...],\n"
                "  \"titles\": [\n"
                "    \"후보 1순위: [Title]\",\n"
                "    \"후보 2순위: [Title]\",\n"
                "    \"후보 3순위: [Title]\",\n"
                "    \"후보 4순위: [Title]\",\n"
                "    \"후보 5순위: [Title]\"\n"
                "  ],\n"
                "  \"attention\": \"[Hooking Attention section content, approx 400 chars, write in refined Korean]\",\n"
                "  \"opinion\": \"[Core Opinion section content, approx 400 chars, write in refined Korean]\",\n"
                "  \"proof\": \"[Logical Proof and statistics section content, approx 400 chars, write in refined Korean]\",\n"
                "  \"action\": \"[Call to Action section content, approx 400 chars, write in refined Korean]\"\n"
                "}\n"
                "Respond ONLY with valid JSON. Do not include markdown code block syntax (like ```json) in the response."
            )
        else:
            system_prompt = (
                "You are a visual storytelling expert for Instagram/Threads. "
                "Generate a structured 7-slide storyboard in valid JSON format based on the keyword. "
                "The JSON must have this exact schema:\n"
                "{\n"
                "  \"hashtags\": [\"#tag1\", \"#tag2\", ...],\n"
                "  \"titles\": [\n"
                "    \"후보 1순위: [Title]\",\n"
                "    \"후보 2순위: [Title]\",\n"
                "    \"후보 3순위: [Title]\",\n"
                "    \"후보 4순위: [Title]\",\n"
                "    \"후보 5순위: [Title]\"\n"
                "  ],\n"
                "  \"slides\": [\n"
                "    {\"slide_num\": 1, \"title\": \"[Slide 1 Hooking Title]\", \"content\": \"[Description]\"},\n"
                "    {\"slide_num\": 2, \"title\": \"[Slide 2 Concept]\", \"content\": \"[Description]\"},\n"
                "    {\"slide_num\": 3, \"title\": \"[Slide 3 Problem]\", \"content\": \"[Description]\"},\n"
                "    {\"slide_num\": 4, \"title\": \"[Slide 4 Solution]\", \"content\": \"[Description]\"},\n"
                "    {\"slide_num\": 5, \"title\": \"[Slide 5 Core Benefit]\", \"content\": \"[Description]\"},\n"
                "    {\"slide_num\": 6, \"title\": \"[Slide 6 Proof/Review]\", \"content\": \"[Description]\"},\n"
                "    {\"slide_num\": 7, \"title\": \"[Slide 7 Call to Action]\", \"content\": \"[Description]\"}\n"
                "  ]\n"
                "}\n"
                "Respond ONLY with valid JSON. Do not include markdown code blocks."
            )
        
        user_prompt = f"Target Keyword: {keyword}"
        response = model.generate_content(f"{system_prompt}\n\n{user_prompt}")
        
        raw_text = response.text.strip()
        if raw_text.startswith("```"):
            lines = raw_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_text = "\n".join(lines).strip()
            
        return json.loads(raw_text)
    except Exception as e:
        if "401" in str(e) or "API key" in str(e):
            return {"error": "UNAUTHORIZED"}
        return {"error": str(e)}

# ==========================================
# 6. 사이드바 UI 구성
# ==========================================
with st.sidebar:
    st.markdown("### 🔑 API 키 설정")
    st.markdown("<p style='font-size:12px; color:#94A3B8; margin-top:-10px;'>충전하신 Gemini API 키를 안전하게 연동합니다.</p>", unsafe_allow_html=True)
    
    input_key = st.text_input(
        label="Gemini API Key",
        value=st.session_state["api_key"],
        type="password",
        label_visibility="collapsed"
    )
    
    chk = st.checkbox("입력한 API 키 로컬에 기억하기", value=st.session_state["remember_key"])
    st.session_state["remember_key"] = chk
    
    if input_key != st.session_state["api_key"]:
        st.session_state["api_key"] = sanitize_api_key(input_key)
        if chk:
            save_gemini_key(input_key)
        else:
            delete_gemini_key()
            
    if st.session_state["api_key"]:
        st.markdown("""
        <div style="background-color:rgba(16, 185, 129, 0.15); border-left: 4px solid #10B981; padding: 10px 14px; border-radius: 4px; margin-top: 10px;">
            <p style="color:#A7F3D0; font-size:12.5px; font-weight:bold; margin:0;">✓ API 키가 안전하게 등록되었습니다.</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background-color:rgba(239, 68, 68, 0.15); border-left: 4px solid #EF4444; padding: 10px 14px; border-radius: 4px; margin-top: 10px;">
            <p style="color:#FCA5A5; font-size:12.5px; font-weight:bold; margin:0;">⚠️ API 키 입력이 필요합니다.</p>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<hr style='border-color: rgba(255,255,255,0.1); margin: 20px 0;'>", unsafe_allow_html=True)
    st.markdown("### 플랫폼 선택")
    
    platform_sel = st.radio(
        label="플랫폼 선택 라디오",
        options=["블로그 / 티스토리", "인스타그램 / 스레드"],
        label_visibility="collapsed"
    )
    platform_mode = "블로그" if "블로그" in platform_sel else "인스타그램"

# ==========================================
# 7. 메인 화면 UI 구성
# ==========================================
st.markdown("## 📊 통합 비주얼 마케팅 제어 보드")
st.markdown("<p style='font-size:14px; color:#64748B; margin-top:-10px;'>실시간 키워드 분석부터 타겟 맞춤형 마케팅 기획 초안 수립을 한 화면에서 완벽하게 시작합니다.</p>", unsafe_allow_html=True)

st.markdown("<p style='font-size:13px; font-weight:700; color:#E2E8F0; margin-bottom:6px;'>⚠️ 기획 및 집필할 타겟 키워드를 입력하세요.</p>", unsafe_allow_html=True)
keyword_input = st.text_input("키워드 입력창", placeholder="예: 페이스북 마케팅, 인공지능 트렌드", label_visibility="collapsed")

col_btn = st.columns([1])[0]
with col_btn:
    btn_click = st.button("🚀 초안 생성", use_container_width=True)

if btn_click:
    if not keyword_input.strip():
        st.error("타겟 키워드를 입력해 주세요.")
    elif not st.session_state["api_key"]:
        st.error("사이드바에 Gemini API 키를 입력해 주세요.")
    else:
        with st.spinner("최고 지능 AI가 고품격 기획안을 도출하는 중..."):
            result = generate_draft_with_gemini(platform_mode, keyword_input, st.session_state["api_key"])
            
            if "error" in result:
                if result["error"] == "UNAUTHORIZED":
                    st.error("입력된 API 키가 만료되었거나 유효하지 않습니다. 올바른 키를 입력해 주세요.")
                else:
                    st.error(f"기획안 생성 실패: {result['error']}")
            else:
                st.session_state["generated_data"] = {
                    "platform": platform_mode,
                    "keyword": keyword_input.strip(),
                    "payload": result
                }
                if not is_duplicate_keyword(keyword_input):
                    history = load_history()
                    history.append({
                        "keyword": keyword_input.strip(),
                        "platform": platform_mode,
                        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
                    save_history(history)

# ==========================================
# 8. 생성 결과 출력 및 프리미엄 뷰어
# ==========================================
if st.session_state["generated_data"]:
    data = st.session_state["generated_data"]
    plat = data["platform"]
    keyword = data["keyword"]
    payload = data["payload"]
    
    st.success("고품격 기획안 수립이 성공적으로 완료되었습니다!")
    
    st.markdown(f"### 📈 1단계: 실시간 트렌드 마케팅 기획기 ({plat})")
    tags_html = " ".join([f"<span style='background-color:#E2E8F0; color:#1E293B; padding:4px 10px; border-radius:4px; font-size:12px; font-weight:700; margin-right:6px;'>{t}</span>" for t in payload.get("hashtags", [])])
    st.markdown(f"<div style='margin-bottom: 20px;'>{tags_html}</div>", unsafe_allow_html=True)
    
    st.markdown("#### 💡 추천 제목 후보군")
    
    # [파서 에러 수정] 줄바꿈과 공백을 완전히 한 줄로 정리하여 소스코드 노출 버그를 원천 차단
    candidates_html = "<div class='title-candidate-container'>"
    for title in payload.get("titles", []):
        clean_title = str(title).replace('"', '&quot;').strip()
        candidates_html += f"<div class='title-candidate-box'><p class='title-candidate-text'>{clean_title}</p></div>"
    candidates_html += "</div>"
    
    # 렌더링 시작
    st.markdown(candidates_html, unsafe_allow_html=True)
    
    if plat == "블로그":
        st.markdown("#### ✍️ 2단계: 설득 뼈대 구성 (AOPA 프리미엄 제안서)")
        st.markdown(f"""
        <div class="aopa-wrapper">
            <div class="aopa-card">
                <span class="aopa-badge badge-attention">Attention (주의 집중)</span>
                <p class="aopa-content">{payload.get('attention', '')}</p>
            </div>
            <div class="aopa-card">
                <span class="aopa-badge badge-opinion">Opinion (핵심 주장)</span>
                <p class="aopa-content">{payload.get('opinion', '')}</p>
            </div>
            <div class="aopa-card">
                <span class="aopa-badge badge-proof">Proof (논리적 근거)</span>
                <p class="aopa-content">{payload.get('proof', '')}</p>
            </div>
            <div class="aopa-card">
                <span class="aopa-badge badge-action">Action (행동 유도)</span>
                <p class="aopa-content">{payload.get('action', '')}</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        save_path = get_unique_filename(BLOG_DIR, keyword, "json")
        try:
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=4)
            st.markdown(f"""
            <div style="background-color:#EFF6FF; border: 1px solid #BFDBFE; border-radius: 8px; padding: 15px 20px; margin-top:25px;">
                <p style="color:#1E40AF; font-size:13.5px; font-weight:700; margin:0 0 5px 0;">💾 파일이 로컬 디스크에 안전하게 마스터링되었습니다.</p>
                <p style="color:#1E3A8A; font-size:12.5px; margin:0; font-family: monospace;"><b>저장 경로:</b> {save_path}</p>
            </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"로컬 파일 저장 오류: {e}")
            
    else:
        st.markdown("#### 🎨 2단계: 프리미엄 카드뉴스 스토리보드 (7단계 구조)")
        slides = payload.get("slides", [])
        
        if len(slides) >= 7:
            st.markdown("<div class='insta-grid-4'>", unsafe_allow_html=True)
            col1, col2, col3, col4 = st.columns(4)
            for idx, col in enumerate([col1, col2, col3, col4]):
                s = slides[idx]
                col.markdown(f"""
                <div class="insta-card">
                    <div>
                        <div class="insta-card-header">SLIDE {s['slide_num']}</div>
                        <div class="insta-card-title">{s['title']}</div>
                    </div>
                    <p class="insta-card-body">{s['content']}</p>
                </div>
                """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("<div class='insta-grid-3'>", unsafe_allow_html=True)
            col5, col6, col7 = st.columns(3)
            for idx, col in enumerate([col5, col6, col7]):
                s = slides[idx + 4]
                col.markdown(f"""
                <div class="insta-card">
                    <div>
                        <div class="insta-card-header">SLIDE {s['slide_num']}</div>
                        <div class="insta-card-title">{s['title']}</div>
                    </div>
                    <p class="insta-card-body">{s['content']}</p>
                </div>
                """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        save_path = get_unique_filename(INSTA_DIR, keyword, "json")
        try:
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=4)
            st.markdown(f"""
            <div style="background-color:#EFF6FF; border: 1px solid #BFDBFE; border-radius: 8px; padding: 15px 20px; margin-top:25px;">
                <p style="color:#1E40AF; font-size:13.5px; font-weight:700; margin:0 0 5px 0;">💾 파일이 로컬 디스크에 안전하게 마스터링되었습니다.</p>
                <p style="color:#1E3A8A; font-size:12.5px; margin:0; font-family: monospace;"><b>저장 경로:</b> {save_path}</p>
            </div>
            """, unsafe_allow_html=True)
        except Exception as e:
            st.error(f"로컬 파일 저장 오류: {e}")
