import json
import pandas as pd
import streamlit as st

st.title("Synthetic regression detection")
base = "telemetry_runs/"
report = json.load(open(base + "comparison.json"))
st.dataframe(pd.DataFrame(report["metrics"]).T)
st.image(base + "comparison.png")
data = pd.read_csv(base + "synthetic.csv")
device = st.selectbox("Holdout device", [15, 16, 17])
rows = data[data.device == device].set_index("second")
st.line_chart(rows[["fps", "temp_c", "gpu_pct"]])
st.caption("Injected slowdown intervals")
st.area_chart(rows["anomaly"])
