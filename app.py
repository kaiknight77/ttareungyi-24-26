import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="따릉이 2개년 상반기 이용 변화 분석", layout="wide")
st.title("🚲 서울시 따릉이 일별 대여건수 비교 (2024 vs 2026 상반기)")

FILE_24 = "서울특별시 공공자전거 일별 대여건수_24.1-6.csv"
FILE_26 = "서울특별시 공공자전거 일별 대여건수_26.1-6.csv"


def load_csv_smart(path: str) -> pd.DataFrame:
    for enc in ("cp949", "utf-8-sig", "utf-8"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path)


def prep_df(df: pd.DataFrame, year_label: str) -> pd.DataFrame:
    out = df.copy()
    out["대여일자"] = pd.to_datetime(out["대여일자"], errors="coerce")
    out["대여건수"] = pd.to_numeric(out["대여건수"], errors="coerce")
    out = out.dropna(subset=["대여일자", "대여건수"]).copy()
    out["대여건수"] = out["대여건수"].astype(int)

    out["연도"] = year_label
    out["월"] = out["대여일자"].dt.month
    out["월_라벨"] = out["월"].astype(str) + "월"
    out["월일"] = out["대여일자"].dt.strftime("%m-%d")

    dow_map = {0: "월", 1: "화", 2: "수", 3: "목", 4: "금", 5: "토", 6: "일"}
    out["요일"] = pd.Categorical(
        out["대여일자"].dt.dayofweek.map(dow_map),
        categories=["월", "화", "수", "목", "금", "토", "일"],
        ordered=True,
    )
    return out


try:
    raw_24 = load_csv_smart(FILE_24)
    raw_26 = load_csv_smart(FILE_26)
except FileNotFoundError:
    st.warning("같은 폴더에 CSV 파일이 없어 파일 업로더로 전환합니다.")
    up_24 = st.file_uploader("2024년 1~6월 CSV 업로드", type=["csv"])
    up_26 = st.file_uploader("2026년 1~6월 CSV 업로드", type=["csv"])
    if not (up_24 and up_26):
        st.stop()
    raw_24 = pd.read_csv(up_24, encoding="cp949")
    raw_26 = pd.read_csv(up_26, encoding="cp949")

# 데이터 정제 요약 출력
st.subheader("2. 데이터 정제 현황")
c1, c2, c3, c4 = st.columns(4)
c1.metric("2024년 행 수(결측 제거 후)", f"{len(raw_24.dropna())}일")
c2.metric("2026년 행 수(결측 제거 후)", f"{len(raw_26.dropna())}일")
c3.metric("2024년 일평균 대여건수", f"{int(raw_24['대여건수'].mean()):,}건")
c4.metric("2026년 일평균 대여건수", f"{int(raw_26['대여건수'].mean()):,}건")

df_24 = prep_df(raw_24, "2024년")
df_26 = prep_df(raw_26, "2026년")
df_all = pd.concat([df_24, df_26], ignore_index=True)

st.divider()
st.subheader("3. 핵심 시각화 (3종)")

# 시각화 1: 월별 일평균 대여건수 (좌우 나란히 비교)
st.markdown("#### 시각화 1. 월별 일평균 대여건수 비교 (2024 vs 2026)")
month_order = [f"{m}월" for m in range(1, 7)]
m_df = (
    df_all.groupby(["월", "월_라벨", "연도"], observed=False)["대여건수"]
    .mean()
    .reset_index()
)

month_chart = (
    alt.Chart(m_df)
    .mark_bar()
    .encode(
        x=alt.X("연도:N", title=None, axis=alt.Axis(labels=False, ticks=False)),
        y=alt.Y("대여건수:Q", title="일평균 대여건수(건)"),
        color=alt.Color("연도:N", title="연도"),
        tooltip=[
            alt.Tooltip("월_라벨:N", title="월"),
            alt.Tooltip("연도:N", title="연도"),
            alt.Tooltip("대여건수:Q", title="일평균 대여건수", format=",.0f"),
        ],
    )
    .properties(width=75, height=280)
    .facet(
        column=alt.Column("월_라벨:N", title="월", sort=month_order, header=alt.Header(labelAngle=0))
    )
)
st.altair_chart(month_chart)

# 시각화 2: 1~6월 일별 대여건수 추이
st.markdown("#### 시각화 2. 1~6월 일별 대여건수 추이 비교")
daily_pivot = df_all.pivot_table(
    index="월일", columns="연도", values="대여건수", aggfunc="mean"
).sort_index()
st.line_chart(daily_pivot)

# 시각화 3: 요일별 일평균 대여건수 (좌우 나란히 비교)
st.markdown("#### 시각화 3. 요일별 일평균 대여건수 비교 (2024 vs 2026)")
dow_order = ["월", "화", "수", "목", "금", "토", "일"]
d_df = (
    df_all.groupby(["요일", "연도"], observed=False)["대여건수"]
    .mean()
    .reset_index()
)
d_df["요일_str"] = d_df["요일"].astype(str)

dow_chart = (
    alt.Chart(d_df)
    .mark_bar()
    .encode(
        x=alt.X("연도:N", title=None, axis=alt.Axis(labels=False, ticks=False)),
        y=alt.Y("대여건수:Q", title="일평균 대여건수(건)"),
        color=alt.Color("연도:N", title="연도"),
        tooltip=[
            alt.Tooltip("요일_str:N", title="요일"),
            alt.Tooltip("연도:N", title="연도"),
            alt.Tooltip("대여건수:Q", title="일평균 대여건수", format=",.0f"),
        ],
    )
    .properties(width=75, height=280)
    .facet(
        column=alt.Column("요일_str:N", title="요일", sort=dow_order, header=alt.Header(labelAngle=0))
    )
)
st.altair_chart(dow_chart)
