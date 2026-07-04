import streamlit as st
import json
import os
from datetime import datetime
import time
import io
import csv

# ==========================================
# 0. 초기 설정 및 💾 로컬 데이터베이스 엔진
# ==========================================
st.set_page_config(page_title="교회 통합 행정 시스템", page_icon="🏢", layout="wide")

DB_FILE = "church_admin_db.json"
SETTING_FILE = "church_settings.json"

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except: return []
    return []

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=4)

def load_settings():
    default_settings = {
        "orgs": {
            "스테이크 회장단": ["회장", "1보좌", "2보좌", "서기", "재정서기", "기록서기", "보조서기"],
            "스테이크 역원": ["고등평의원", "상호부조회", "청남", "청녀", "초등회", "선교담당"],
            "신당": ["감독관", "장로정원회", "상호부조회", "선교책임자", "청소년담당", "초등회"],
            "신촌": ["감독관", "장로정원회", "상호부조회", "선교책임자", "청소년담당", "초등회"],
            "녹번": ["감독관", "장로정원회", "상호부조회", "선교책임자", "청소년담당", "초등회"],
            "일산": ["감독관", "장로정원회", "상호부조회", "선교책임자", "청소년담당", "초등회"],
            "파주": ["감독관", "장로정원회", "상호부조회", "선교책임자", "청소년담당", "초등회"]
        },
        "tasks": {
            "회장": ["대회 기획", "접견", "예산 승인"], "1보좌": ["계획 수립", "보고서 검토"], "2보좌": ["활동 기획", "복지"],
            "고등평의원": ["말씀 배정", "와드 방문"], "감독관": ["성찬식 기획", "접견 일정", "예산 관리"],
            "장로정원회": ["성역 배정", "정원회 공과", "활동 기획"], "상호부조회": ["성역 배정", "상호부조회 공과", "봉사 활동", "복지"],
            "선교담당": ["선교사 식사", "구도자 관리", "침례 계획"], "선교책임자": ["선교사 식사", "구도자 관리"],
            "청남": ["청남 활동", "세미나리"], "청녀": ["청녀 활동", "세미나리"], "청소년담당": ["뮤추얼 활동"], 
            "초등회": ["공과 교사 배정", "활동의 날"]
        },
        "passwords": {} # 비밀번호 저장소 추가
    }
    
    if os.path.exists(SETTING_FILE):
        try:
            with open(SETTING_FILE, "r", encoding="utf-8") as f: 
                data = json.load(f)
            
            if "와드" in data.get("orgs", {}):
                ward_roles = data["orgs"].pop("와드")
                for w in ["신당", "신촌", "녹번", "일산", "파주"]:
                    if w not in data["orgs"]:
                        data["orgs"][w] = ward_roles.copy()
                save_settings(data) 
                
            if "passwords" not in data: data["passwords"] = {}
            return data
        except: pass
    return default_settings

def save_settings(data):
    with open(SETTING_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=4)

if "db_records" not in st.session_state: st.session_state.db_records = load_db()
if "settings" not in st.session_state: st.session_state.settings = load_settings()

def set_new(unit_key): 
    st.session_state[f"rec_{unit_key}"] = None

ALL_UNITS = ["스테이크 회장단", "스테이크 역원", "신당", "신촌", "녹번", "일산", "파주"]

# ==========================================
# 1. 🔐 로그인 관문 (실제 비밀번호 연동)
# ==========================================
if "logged_in" not in st.session_state: 
    st.session_state.logged_in = False
    st.session_state.current_unit = None
    st.session_state.current_role = None
    st.session_state.level = 0

if not st.session_state.logged_in:
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>🏢 교회 통합 행정 시스템</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray;'>자신의 소속 구역과 직책을 선택하고 로그인해 주세요.</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        with st.container(border=True):
            login_unit = st.selectbox("📍 1. 소속 구역", ALL_UNITS)
            available_roles = st.session_state.settings["orgs"].get(login_unit, [])
            login_role = st.selectbox("👤 2. 직책", available_roles)
            password_input = st.text_input("🔑 3. 비밀번호 (초기: 1234)", type="password")
            
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("로그인", type="primary", use_container_width=True):
                # 저장된 비밀번호 확인 (없으면 기본값 1234)
                pwd_key = f"{login_unit}_{login_role}"
                correct_pwd = st.session_state.settings["passwords"].get(pwd_key, "1234")
                
                if password_input == correct_pwd:
                    st.session_state.logged_in = True
                    st.session_state.current_unit = login_unit
                    st.session_state.current_role = login_role
                    
                    if login_unit == "스테이크 회장단": st.session_state.level = 3
                    elif login_unit in ["신당", "신촌", "녹번", "일산", "파주"] and login_role == "감독관": st.session_state.level = 2
                    else: st.session_state.level = 1
                    st.rerun()
                else:
                    st.error("비밀번호가 일치하지 않습니다.")
    st.stop()

# ==========================================
# 2. 🎨 공간 최적화 맞춤형 CSS
# ==========================================
st.markdown("""
<style>
div[role="radiogroup"] { gap: 12px !important; } 
div[role="radiogroup"] > label { display: flex !important; justify-content: center !important; align-items: center !important; border-radius: 6px !important; background-color: rgba(128, 128, 128, 0.1) !important; border: 1px solid rgba(128, 128, 128, 0.2) !important; cursor: pointer; transition: 0.2s; padding: 12px 5px !important; }
div[role="radiogroup"] > label > div:first-of-type { display: none !important; }
div[role="radiogroup"] > label p { margin: 0 !important; font-size: 14px !important; text-align: center !important; }
div[role="radiogroup"] > label:hover { background-color: rgba(128, 128, 128, 0.2) !important; }
div[role="radiogroup"] > label:has(input:checked) { background-color: #3B82F6 !important; border: 1px solid #2563EB !important;}
div[role="radiogroup"] > label:has(input:checked) p { color: #FFFFFF !important; font-weight: bold !important; }
div[aria-orientation="horizontal"] { flex-wrap: wrap !important; gap: 10px !important; width: 100% !important; }
div[aria-orientation="horizontal"] > label { width: auto !important; flex: 0 1 auto !important; padding: 10px 25px !important; margin: 0 !important; }
div[data-testid="column"]:nth-child(2), div[data-testid="column"]:nth-child(3) { border-left: 2px dashed rgba(128, 128, 128, 0.5) !important; padding-left: 15px !important;}
div[data-testid="stForm"] div[data-testid="column"] { border-left: none !important; padding-left: 0 !important; }
button[kind="primaryFormSubmit"], button[kind="primary"] { background-color: #0F766E !important; border-color: #0F766E !important; color: white !important;}
button[kind="primaryFormSubmit"]:hover, button[kind="primary"]:hover { background-color: #115E59 !important; border-color: #115E59 !important; }
button[kind="secondaryFormSubmit"], button[kind="secondary"] { color: #DC2626 !important; border-color: rgba(220,38,38,0.3) !important; }
button[kind="secondaryFormSubmit"]:hover, button[kind="secondary"]:hover { border-color: #DC2626 !important; background-color: rgba(220,38,38,0.05) !important;}
.menu-header { height: 40px; display: flex; align-items: center; font-weight: bold; color: #1E40AF !important; font-size: 15px; margin-bottom: 15px;}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. 🏢 메인 화면 구축 
# ==========================================
c_unit = st.session_state.current_unit
c_role = st.session_state.current_role
c_level = st.session_state.level

head_col1, head_col2, head_col3 = st.columns([6.5, 3.5, 1.5])

with head_col1:
    st.markdown("<h3 style='color: #1E3A8A; font-weight: bold; margin-top: 10px;'>🏢 교회 통합 행정 및 조직 자원 관리 시스템</h3>", unsafe_allow_html=True)

with head_col2:
    st.markdown(f"<div style='text-align: right; margin-top: 15px; font-size: 15px;'>👤 접속 중: <b>[{c_unit}] {c_role}</b></div>", unsafe_allow_html=True)

with head_col3:
    st.markdown("<div style='margin-top: 5px;'></div>", unsafe_allow_html=True)
    if st.button("🚪 로그아웃", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()
        
# 💡 [기능 추가 2] 최고 권한자(레벨 3)를 위한 엑셀(CSV) 다운로드 버튼

if c_level == 3 and st.session_state.db_records:
    csv_buffer = io.StringIO()
    
    # 💡 [버그 픽스] extrasaction='ignore'를 추가하여 과거 데이터(예: importance)가 섞여 있어도 무시하고 안전하게 변환합니다.
    writer = csv.DictWriter(
        csv_buffer, 
        fieldnames=["id", "unit", "org", "task", "date", "title", "content", "owner_unit", "owner_role"],
        extrasaction='ignore' 
    )
    writer.writeheader()
    writer.writerows(st.session_state.db_records)
    
    st.download_button(
        label="📊 엑셀(CSV) 전체 데이터 백업 다운로드",
        data=csv_buffer.getvalue().encode('utf-8-sig'), # 한글 깨짐 방지
        file_name=f"church_backup_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        type="secondary"
    )


st.markdown("<hr style='margin: 0px 0px 15px 0px; border-color: rgba(128,128,128,0.2);'>", unsafe_allow_html=True)

if c_level == 3: visible_units = ALL_UNITS
else: visible_units = [c_unit] 

tab_titles = [f"🏰 {u}" if u == "스테이크 회장단" else f"🏛️ {u}" if u == "스테이크 역원" else f"⛪ {u}" for u in visible_units]
tabs = st.tabs(tab_titles)

for i, unit in enumerate(visible_units):
    with tabs[i]:
        with st.container(border=True):
            org_type = unit
            base_orgs = st.session_state.settings["orgs"].get(org_type, [])
            
            if c_level == 3: display_orgs = base_orgs 
            elif c_level == 2 and unit == c_unit: display_orgs = base_orgs 
            else: display_orgs = [c_role] if c_role in base_orgs else [] 

            if not display_orgs:
                st.info("이 구역에는 열람 가능한 조직이 없습니다.")
                continue

            c_head1, c_head2 = st.columns([8, 2])
            with c_head1:
                st.markdown("<div style='color: #475569; font-weight: bold; font-size: 15px; margin-bottom: 8px;'>👥 소속 조직 선택</div>", unsafe_allow_html=True)
                sel_org = st.radio(f"{unit}_org", display_orgs, key=f"org_{unit}", horizontal=True, label_visibility="collapsed")
            
            can_edit_org = (c_role == "회장") or (c_role == "감독관" and c_unit == unit)
            
            if can_edit_org:
                with c_head2:
                    with st.expander("⚙️ 조직 및 보안 설정", expanded=False):
                        # 조직 관리
                        st.markdown("**📁 조직 구성**")
                        new_org = st.text_input("새 조직 이름", key=f"new_org_{unit}")
                        c_btn1, c_btn2 = st.columns(2)
                        with c_btn1:
                            if st.button("➕ 추가", key=f"add_org_{unit}") and new_org:
                                if new_org not in st.session_state.settings["orgs"][org_type]:
                                    st.session_state.settings["orgs"][org_type].append(new_org)
                                if new_org not in st.session_state.settings["tasks"]:
                                    st.session_state.settings["tasks"][new_org] = ["기본 업무"]
                                save_settings(st.session_state.settings)
                                st.rerun()
                        with c_btn2:
                            if st.button("➖ 삭제", key=f"del_org_{unit}") and sel_org:
                                if sel_org in st.session_state.settings["orgs"][org_type]:
                                    st.session_state.settings["orgs"][org_type].remove(sel_org)
                                    save_settings(st.session_state.settings)
                                    st.rerun()
                        
                        st.markdown("<hr style='margin: 10px 0;'>", unsafe_allow_html=True)
                        
                        # 💡 [기능 추가 3] 비밀번호 관리 시스템
                        st.markdown("**🔐 비밀번호 변경**")
                        target_role = st.selectbox("직책 선택", base_orgs, key=f"pw_role_{unit}")
                        new_pwd = st.text_input("새 비밀번호", type="password", key=f"pw_new_{unit}")
                        if st.button("🔄 변경 적용", key=f"pw_btn_{unit}") and new_pwd:
                            pwd_key = f"{unit}_{target_role}"
                            st.session_state.settings["passwords"][pwd_key] = new_pwd
                            save_settings(st.session_state.settings)
                            st.success(f"'{target_role}'의 비밀번호 변경 완료!")

            st.markdown("<hr style='margin: 15px 0px 20px 0px; border-color: rgba(128,128,128,0.2);'>", unsafe_allow_html=True)

            col_h1, col_h2, col_h3 = st.columns([1.5, 2.5, 6])
            with col_h1: st.markdown("<div class='menu-header'>📋 1. 업무 분류</div>", unsafe_allow_html=True)
            with col_h2: st.markdown("<div class='menu-header'>📅 2. 기록 목록 및 검색</div>", unsafe_allow_html=True)
            with col_h3: st.markdown("<div class='menu-header'>📝 3. 기록 관리</div>", unsafe_allow_html=True)

            c1, c2, c3 = st.columns([1.5, 2.5, 6])
            
            with c1:
                with st.container(height=500, border=False):
                    org_tasks = st.session_state.settings["tasks"].get(sel_org, []) if sel_org else []
                    sel_task = st.radio(f"{unit}_task", org_tasks, key=f"task_{unit}", label_visibility="collapsed") if sel_org and org_tasks else None
                
                if sel_org and (c_unit == unit and c_role == sel_org or can_edit_org):
                    with st.expander("⚙️ 업무 설정", expanded=False):
                        new_task = st.text_input("새 업무 이름", key=f"new_task_{unit}")
                        if st.button("➕ 추가", key=f"add_task_{unit}") and new_task:
                            if new_task not in st.session_state.settings["tasks"][sel_org]:
                                st.session_state.settings["tasks"][sel_org].append(new_task)
                            save_settings(st.session_state.settings)
                            st.rerun()
                        if st.button("➖ 삭제", key=f"del_task_{unit}") and sel_task:
                            st.session_state.settings["tasks"][sel_org].remove(sel_task)
                            save_settings(st.session_state.settings)
                            st.rerun()
            
            can_edit = (c_unit == unit) and (c_role == sel_org)
            
            with c2:
                # 💡 [기능 추가 1] 돋보기 검색 기능
                search_q = st.text_input("검색", placeholder="🔍 검색어 입력...", label_visibility="collapsed", key=f"search_{unit}")
                st.markdown("<div style='height: 5px;'></div>", unsafe_allow_html=True) 
                
                rec_key = f"rec_{unit}"
                if rec_key not in st.session_state: st.session_state[rec_key] = None

                with st.container(height=490, border=False):
                    if sel_org and sel_task:
                        filtered = [d for d in st.session_state.db_records if d["unit"] == unit and d["org"] == sel_org and d["task"] == sel_task]
                        
                        # 검색어가 있으면 필터링
                        if search_q:
                            search_q = search_q.lower()
                            filtered = [d for d in filtered if search_q in d["title"].lower() or search_q in d["content"].lower()]
                            
                        if filtered:
                            filtered.sort(key=lambda x: x["date"], reverse=True)
                            options_map = {d['id']: f"{d['date']} | {d['title']}" for d in filtered}
                            options_list = list(options_map.keys())
                            
                            sel_rec_id = st.radio("목록", options_list, key=rec_key, index=None, format_func=lambda x: options_map.get(x, x), label_visibility="collapsed")
                        else:
                            st.info("검색 결과나 기록이 없습니다.")
                            sel_rec_id = None
                    else: 
                        sel_rec_id = None
                
                if can_edit and sel_rec_id:
                    st.markdown("<hr style='margin: 5px 0; border: none;'>", unsafe_allow_html=True)
                    if st.button("🗑️ 선택된 기록 삭제", key=f"btn_list_del_{unit}", type="secondary", use_container_width=True):
                        st.session_state.db_records = [d for d in st.session_state.db_records if d["id"] != sel_rec_id]
                        save_db(st.session_state.db_records)
                        st.rerun()
            
            with c3:
                if not sel_org or not sel_task:
                    st.info("좌측에서 조직과 업무를 먼저 선택해 주세요.")
                else:
                    if sel_rec_id is None:
                        c_title, c_content = "", ""
                        c_date = datetime.now().strftime("%Y-%m-%d")
                        uid_suffix = "new"
                    else:
                        rec = next((d for d in st.session_state.db_records if d["id"] == sel_rec_id), None)
                        if rec:
                            c_title, c_content, c_date = rec["title"], rec["content"], rec["date"]
                            uid_suffix = str(sel_rec_id)
                        else:
                            c_title, c_content = "", ""
                            c_date = datetime.now().strftime("%Y-%m-%d")
                            uid_suffix = "new"
                        
                    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                    if can_edit:
                        st.button("➕ 새 기록 작성", key=f"btn_new_{unit}", on_click=set_new, args=(unit,))
                    else:
                        st.markdown("<div style='padding:7px; background:rgba(0,0,0,0.05); border-radius:5px; color:#DC2626; font-weight:bold;'>👀 열람 전용 모드 (수정 불가)</div>", unsafe_allow_html=True)
                    st.markdown("<div style='height: 5px;'></div>", unsafe_allow_html=True)
                    
                    with st.form(key=f"form_{unit}"):
                        input_date = st.date_input("작성일(완료일)", value=datetime.strptime(c_date, "%Y-%m-%d").date(), disabled=not can_edit, key=f"date_{unit}_{uid_suffix}")
                        input_title = st.text_input("제목", value=c_title, disabled=not can_edit, placeholder="(제목을 입력하세요)", key=f"title_{unit}_{uid_suffix}")
                        input_content = st.text_area("내용", value=c_content, height=450, disabled=not can_edit, placeholder="(업무 내용, 회의록, 계획 등을 상세히 기록하세요.)", key=f"content_{unit}_{uid_suffix}")
                        
                        st.markdown("<hr style='margin: 10px 0; border: none;'>", unsafe_allow_html=True) 
                        
                        btn_save = st.form_submit_button("💾 저장(수정)하기", type="primary", use_container_width=True, disabled=not can_edit)
                        
                        if btn_save and can_edit:
                            if not input_title: st.warning("제목을 입력해 주세요.")
                            else:
                                if sel_rec_id is None:
                                    new_id = f"doc_{int(time.time())}"
                                    st.session_state.db_records.append({
                                        "id": new_id, "unit": unit, "org": sel_org, "task": sel_task,
                                        "date": input_date.strftime("%Y-%m-%d"), "title": input_title, "content": input_content,
                                        "owner_unit": c_unit, "owner_role": c_role
                                    })
                                else: 
                                    for d in st.session_state.db_records:
                                        if d["id"] == sel_rec_id:
                                            d["date"] = input_date.strftime("%Y-%m-%d")
                                            d["title"] = input_title
                                            d["content"] = input_content
                                            break
                                save_db(st.session_state.db_records)
                                st.success("성공적으로 저장/수정되었습니다!")
                                st.rerun()