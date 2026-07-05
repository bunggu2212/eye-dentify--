import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import os
from datetime import timedelta

# =========================================================
# 경로 설정 (레포 기준 상대경로 — 어느 PC에서든 동작)
#   app.py 와 같은 폴더의 detection_log_3.csv 를 읽는다.
#   캡처 이미지가 있으면 ./image 폴더에 두면 함께 표시됨(선택).
# =========================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "detection_log_3.csv")
IMAGE_DIR = os.path.join(BASE_DIR, "image")
BASE_DATE = "2025-12-25"

st.set_page_config(layout="wide")
st.title("🚦 Eye-Dentify")

# ---------------------------------------------------------
# 데이터 로드 + Time 파싱
# ---------------------------------------------------------
if not os.path.exists(CSV_PATH):
    st.error(f"CSV 파일을 찾을 수 없어: {CSV_PATH}")
    st.stop()

df = pd.read_csv(CSV_PATH)
df["Time"] = pd.to_datetime(
    BASE_DATE + " " + df["Time"].astype(str),
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce",
)
df = df.dropna(subset=["Time"])
df = df.sort_values("Time").reset_index(drop=True)

# ---------------------------------------------------------
# 사이드바
# ---------------------------------------------------------
st.sidebar.header("⚙️ Control Panel")

start_time, end_time = st.sidebar.slider(
    "Time range",
    min_value=df["Time"].min().to_pydatetime(),
    max_value=df["Time"].max().to_pydatetime(),
    value=(df["Time"].min().to_pydatetime(), df["Time"].max().to_pydatetime()),
    step=timedelta(seconds=5),
    format="HH:mm:ss",
)

show_person = st.sidebar.checkbox("👤 Person", True)
show_car = st.sidebar.checkbox("🚗 Car", True)
show_bus = st.sidebar.checkbox("🚌 Bus", True)
show_truck = st.sidebar.checkbox("🚚 Truck", True)
show_cycle = st.sidebar.checkbox("🚲 Cycle", True)

# ---------------------------------------------------------
# 시간 범위 필터
# ---------------------------------------------------------
filtered = df[(df["Time"] >= start_time) & (df["Time"] <= end_time)].reset_index(drop=True)

if filtered.empty:
    st.warning("선택한 시간 구간에 해당하는 데이터가 없습니다")
    st.stop()

# ---------------------------------------------------------
# 그래프
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(16, 5))
bar_width = 0.8 / (24 * 60 * 60)
bottom = pd.Series(0, index=filtered.index)

for col, show in [("Person", show_person), ("Car", show_car), ("Bus", show_bus),
                  ("Truck", show_truck), ("Cycle", show_cycle)]:
    if show:
        ax.bar(filtered["Time"], filtered[col], width=bar_width, bottom=bottom, label=col, alpha=0.85)
        bottom += filtered[col]

ax.plot(filtered["Time"], filtered["Total"], color="black", linewidth=2.2, label="Total", zorder=10)
ax.xaxis.set_major_locator(mdates.SecondLocator(interval=30))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
plt.xticks(rotation=45)
y_max = max(10, min(30, int(filtered["Total"].max() * 1.3)))
ax.set_ylim(0, y_max)
ax.grid(axis="y", alpha=0.3)
ax.legend()
st.pyplot(fig)

# ---------------------------------------------------------
# 시간 선택
# ---------------------------------------------------------
st.subheader("🕒 시간 선택")
selected_idx = st.selectbox(
    "시간", filtered.index,
    format_func=lambda i: filtered.loc[i, "Time"].strftime("%H:%M:%S"),
)
selected_row = filtered.loc[selected_idx]

# ---------------------------------------------------------
# 탐지 요약 카드
# ---------------------------------------------------------
st.subheader("📊 요약 (CSV 기반)")

def safe_int(v):
    return int(v) if pd.notna(v) else 0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("👤 Person", safe_int(selected_row["Person"]))
c2.metric("🚗 Car", safe_int(selected_row["Car"]))
c3.metric("🚌 Bus", safe_int(selected_row["Bus"]))
c4.metric("🚚 Truck", safe_int(selected_row["Truck"]))
c5.metric("🚲 Cycle", safe_int(selected_row["Cycle"]))
c6.metric("📊 Total", safe_int(selected_row["Total"]))

# ---------------------------------------------------------
# 이미지 탐색 함수 (폴더 없으면 None → 앱 안 죽음)
# ---------------------------------------------------------
def find_closest_image(time, image_dir, max_diff=5):
    if not os.path.isdir(image_dir):
        return None
    files = os.listdir(image_dir)
    for diff in range(max_diff + 1):
        for sign in [0, -1, 1]:
            t = time + timedelta(seconds=sign * diff)
            hms = t.strftime("%H%M%S")
            for fname in files:
                if fname.lower().endswith(".bmp") and hms in fname:
                    return os.path.join(image_dir, fname)
    return None

# ---------------------------------------------------------
# 이미지 표시
# ---------------------------------------------------------
st.subheader("🖼️ 이미지")
img_path = find_closest_image(selected_row["Time"], IMAGE_DIR)
if img_path:
    st.image(img_path, caption=f"{selected_row['Time'].strftime('%H:%M:%S')} 촬영", use_container_width=True)
else:
    st.info("해당 시간 이미지가 없습니다. (image 폴더가 없거나 파일이 없음)")

# ---------------------------------------------------------
# CSV 원본
# ---------------------------------------------------------
with st.expander("📄 CSV 원본 데이터 (선택된 시간)"):
    st.dataframe(selected_row.to_frame(name="Value"))
