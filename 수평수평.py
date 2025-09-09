# -*- coding: utf-8 -*-
import run
import streamlit as st
import requests
import datetime
import re
import pandas as pd
from io import BytesIO
import calendar

# =======================================
# 기본 설정
# =======================================
st.set_page_config(
    page_title="상암고 급식 조회 시스템 🍱",
    page_icon="🍙",
    layout="wide",
    initial_sidebar_state="expanded"
)

KST = datetime.timezone(datetime.timedelta(hours=9))
오늘 = datetime.datetime.now(KST).date()

# =======================================
# 급식 데이터 가져오기
# =======================================
def fetch_meal(date):
    ymd = date.strftime("%Y%m%d")
    url = f"https://open.neis.go.kr/hub/mealServiceDietInfo?ATPT_OFCDC_SC_CODE=B10&SD_SCHUL_CODE=7010806&Type=json&MLSV_YMD={ymd}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        if "mealServiceDietInfo" not in data:
            return []
        return data["mealServiceDietInfo"][1]["row"]
    except Exception:
        return []

def clean_menu(dish_str):
    clean = dish_str.replace('<br/>', ', ')
    clean2 = re.sub(r'\d', '', clean)
    final = clean2.replace('(', '').replace(')', '').replace('.', '')
    return final.strip()

# =======================================
# 급식 평가 (한줄평 + 티어)
# =======================================
def evaluate_meal(menu_text):
    # 기본 점수
    score = 0
    comments = []

    # 포인트 키워드
    high_tier = ["불고기", "제육", "돈까스", "치킨", "볶음밥", "김치찌개", "라면", "탕수육"]
    mid_tier = ["김치", "두부", "계란", "국", "잡채", "비빔밥"]
    
    # 점수 계산
    for word in high_tier:
        if word in menu_text:
            score += 3
            comments.append(f"{word} 등장!")
    for word in mid_tier:
        if word in menu_text:
            score += 1
    
    # 한줄평 생성
    if score >= 7:
        tier = "S"
        comment = "최고의 조합! 밥 먹으러 등교하고 싶을 수준 🍖🔥"
    elif score >= 5:
        tier = "A"
        comment = "든든하고 인기 메뉴가 꽤 있어요 😋"
    elif score >= 3:
        tier = "B"
        comment = "무난한 구성이지만 약간 아쉽네요 🥗"
    else:
        tier = "C"
        comment = "심심한 구성… 김치로만 버티는 날 😢"

    return tier, comment + (" " + " ".join(comments) if comments else "")

# =======================================
# 사이드바
# =======================================
st.sidebar.title("⚙️ 설정 메뉴")
start_date = st.sidebar.date_input("📅 시작일", 오늘)
end_date = st.sidebar.date_input("📅 종료일", 오늘 + datetime.timedelta(days=6))

if start_date > end_date:
    st.sidebar.error("❌ 시작일이 종료일보다 늦습니다!")

# =======================================
# 데이터 수집
# =======================================
all_meals = []
cur = start_date
while cur <= end_date:
    rows = fetch_meal(cur)
    for row in rows:
        메뉴 = clean_menu(row["DDISH_NM"])
        티어, 한줄평 = evaluate_meal(메뉴)
        all_meals.append({
            "날짜": cur.strftime("%Y-%m-%d"),
            "구분": row["MMEAL_SC_NM"],
            "메뉴": 메뉴,
            "칼로리": row.get("CAL_INFO", "정보 없음"),
            "영양": row.get("NTR_INFO", "정보 없음"),
            "티어": 티어,
            "한줄평": 한줄평
        })
    cur += datetime.timedelta(days=1)

df = pd.DataFrame(all_meals)

# =======================================
# 메인 UI
# =======================================
st.title("🍱 상암고 급식 조회 시스템")
st.markdown(f"### 📅 {start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")

if df.empty:
    st.error("🥲 조회된 급식 데이터가 없습니다.")
else:
    cols = st.columns(2)
    for i, (_, row) in enumerate(df.iterrows()):
        with cols[i % 2]:
            st.markdown(f"""
            <div style='background-color:#ffffff; border:1px solid #eaeaea; padding:20px; 
                        border-radius:15px; margin-bottom:20px; 
                        box-shadow:2px 2px 10px rgba(0,0,0,0.05); transition:0.3s;'>
                <h3 style='color:#2C3E50; margin-bottom:10px;'>🍴 {row['구분']} ({row['날짜']})</h3>
                <p style='font-size:15px; line-height:1.6; color:#34495E;'>{row['메뉴'].replace(",", " | ")}</p>
                <p style='font-size:13px; color:#7F8C8D; margin-top:8px;'>🔥 칼로리: {row['칼로리']}</p>
                <p style='font-size:14px; margin-top:10px;'>✨ 한줄평: <b>{row['한줄평']}</b></p>
                <h4 style='color:#8E44AD;'>🏆 티어: {row['티어']}</h4>
            </div>
            """, unsafe_allow_html=True)

    # =======================================
    # 캘린더 시각화
    # =======================================
    st.markdown("---")
    st.subheader("📅 급식 티어 달력")

    month = start_date.month
    year = start_date.year
    cal = calendar.Calendar()

    days = list(cal.itermonthdays(year, month))
    meal_map = df.set_index("날짜")["티어"].to_dict()

    # 티어 색상
    tier_colors = {"S": "#FFD700", "A": "#7CFC00", "B": "#87CEFA", "C": "#FF7F7F"}

    table = "<table style='border-collapse:collapse; width:100%; text-align:center;'>"
    table += "<tr>" + "".join([f"<th>{d}</th>" for d in ["월","화","수","목","금","토","일"]]) + "</tr>"

    week = ""
    for i, day in enumerate(days):
        if day == 0:
            week += "<td></td>"
        else:
            date_str = f"{year}-{month:02d}-{day:02d}"
            tier = meal_map.get(date_str, "")
            color = tier_colors.get(tier, "#F0F0F0")
            week += f"<td style='border:1px solid #ccc; padding:10px; background:{color};'>{day}<br>{tier}</td>"
        if (i+1) % 7 == 0:
            table += f"<tr>{week}</tr>"
            week = ""
    table += "</table>"

    st.markdown(table, unsafe_allow_html=True)
