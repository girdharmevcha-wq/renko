import io
import pandas as pd
import streamlit as st


st.set_page_config(page_title="Reverse Renko Builder", layout="wide")

st.title("Reverse Renko Builder")
st.caption("Upload OHLC CSV, choose brick size, and generate Reverse Renko output.")


def build_renko(df: pd.DataFrame, brick_size: float) -> pd.DataFrame:
    required_cols = ["Date", "Open", "High", "Low", "Close"]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"], format="mixed", dayfirst=True, errors="coerce")
    for c in ["Open", "High", "Low", "Close"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.sort_values("Date").reset_index(drop=True)

    renko_data = []
    last_brick_close = round(df.loc[0, "Close"] / brick_size) * brick_size

    for i in range(len(df)):
        high = df.loc[i, "High"]
        low = df.loc[i, "Low"]
        date = df.loc[i, "Date"]

        while high >= last_brick_close + brick_size:
            new_close = last_brick_close + brick_size
            renko_data.append([date, last_brick_close, new_close, "UP"])
            last_brick_close = new_close

        while low <= last_brick_close - brick_size:
            new_close = last_brick_close - brick_size
            renko_data.append([date, last_brick_close, new_close, "DOWN"])
            last_brick_close = new_close

    renko_df = pd.DataFrame(
        renko_data,
        columns=["Date", "Brick Open", "Brick Close", "Renko"],
    )
    renko_df["Reverse Renko"] = renko_df["Renko"].apply(
        lambda x: "DOWN" if x == "UP" else "UP"
    )
    return renko_df


with st.sidebar:
    st.header("Settings")
    brick_size = st.number_input(
        "Brick size",
        min_value=0.01,
        value=20.0,
        step=1.0,
    )
    st.caption("CSV columns required: Date, Open, High, Low, Close")


uploaded = st.file_uploader("Upload CSV file", type=["csv"])

if uploaded is None:
    st.info("Upload a CSV to get started.")
    st.stop()

try:
    df = pd.read_csv(uploaded)
except Exception as exc:
    st.error(f"Failed to read CSV: {exc}")
    st.stop()

if df.empty:
    st.error("CSV is empty.")
    st.stop()

try:
    renko_df = build_renko(df, brick_size)
except Exception as exc:
    st.error(str(exc))
    st.stop()

st.subheader("Renko Output")
st.dataframe(renko_df, width="stretch")

csv_bytes = renko_df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download CSV",
    data=csv_bytes,
    file_name=f"RENKO_{brick_size:g}_POINT.csv",
    mime="text/csv",
)
