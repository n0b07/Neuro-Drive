from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RESULTS = Path(__file__).resolve().parent / "results"
METHODS = ["PPO-Scratch", "PPO-Pretrained", "Evo", "Evo→PPO"]
LIGHT = ["#257de0", "#f47230", "#00b894", "#f2a600"]
DARK = ["#338ced", "#e76624", "#00a888", "#d28e05"]

# column: (chart title, number format, end of the axis, with some room for the labels)
METRICS = {
    "completion_rate": ("Completion rate", ".0%", 1.1),
    "track_progress": ("Average track progress", ".0%", 1.1),
    "collisions": ("Collisions in 20 episodes", "d", 22),
    "training_time": ("Training time (minutes)", "d", 55),
}

st.set_page_config(page_title="NeuroDrive dashboard", layout="wide")
# Each method keeps the same colour in every chart.
colors = DARK if st.context.theme.type == "dark" else LIGHT
method_color = alt.Color("method:N", scale=alt.Scale(domain=METHODS, range=colors))


def bar_chart(data, column):
    title, number_format, top = METRICS[column]
    base = alt.Chart(data, title=title).encode(
        y=alt.Y("method:N", sort=METHODS, title=None),
        x=alt.X(f"{column}:Q", title=None, scale=alt.Scale(domain=[0, top]),
                axis=alt.Axis(format=number_format, tickCount=5)),
        tooltip=["method", alt.Tooltip(f"{column}:Q", title=title, format=number_format)],
    )
    bars = base.mark_bar(size=18, cornerRadiusEnd=4).encode(
        color=method_color.legend(None)
    )
    labels = base.mark_text(align="left", dx=5, color="gray").encode(
        text=alt.Text(f"{column}:Q", format=number_format)
    )
    return (bars + labels).properties(height=200)


def curve_chart(curves):
    return alt.Chart(curves).mark_line(strokeWidth=2).encode(
        x=alt.X("steps:Q", title="Training steps", axis=alt.Axis(format="~s")),
        y=alt.Y("reward:Q", title="Reward"),
        color=method_color.legend(orient="top", title=None),
        tooltip=["method", alt.Tooltip("steps:Q", format=","), "reward"],
    ).properties(height=380).interactive()


results = pd.read_csv(RESULTS / "dummy_results.csv")
curves = pd.read_csv(RESULTS / "dummy_curves.csv")

st.title("NeuroDrive: comparing training methods")
st.warning("Dummy data: every number on this page is made up to show the dashboard. "
           "None of these methods were trained.")

condition = st.radio("Condition", results["condition"].unique(), horizontal=True)
selected = results[results["condition"] == condition]

for pair in (["completion_rate", "track_progress"], ["collisions", "training_time"]):
    for box, column in zip(st.columns(2), pair):
        box.altair_chart(bar_chart(selected, column))

st.subheader("Training curves")
st.caption("Training happens once per method, so these do not change with the condition.")
st.altair_chart(curve_chart(curves))

st.subheader(f"Table: {condition}")
st.dataframe(selected, hide_index=True)
