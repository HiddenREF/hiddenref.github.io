from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
INTERACTIVE_DIR = PROJECT_ROOT / "docs" / "interactive"
INCLUDES_DIR = PROJECT_ROOT / "docs" / "includes"
DOWNLOAD_DIR = PROJECT_ROOT / "docs" / "downloads"

SOURCE_URL = (
    "https://raw.githubusercontent.com/"
    "HiddenREF/NTO-vs-TO-relative-scoring/main/"
    "GPA_difference_scores.csv")

SOURCE_FILE = DATA_DIR / "GPA_difference_scores.csv"

PERCENTAGE_THRESHOLD = 5


for directory in [
    DATA_DIR,
    INTERACTIVE_DIR,
    INCLUDES_DIR,
    DOWNLOAD_DIR,]:
    directory.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Download source data
# ---------------------------------------------------------

print("Downloading NTO vs TO results...")

urlretrieve(SOURCE_URL, SOURCE_FILE)


# ---------------------------------------------------------
# Load and validate
# ---------------------------------------------------------

df = pd.read_csv(SOURCE_FILE)

# Remove CSV index columns such as "Unnamed: 0"
df = df.loc[:,
    ~df.columns.str.contains(r"^Unnamed")].copy()


EXPECTED_COLUMNS = {
    "institution",
    "overall_GPA",
    "outputs_GPA",
    "GPA_difference",
    "total_outputs",
    "nto_outputs",
    "nto_percentage",}

missing = EXPECTED_COLUMNS - set(df.columns)

if missing:
    raise ValueError(
        "Missing expected columns: "
        + ", ".join(sorted(missing)))


# ---------------------------------------------------------
# Clean
# ---------------------------------------------------------

df["institution"] = (
    df["institution"]
    .astype("string")
    .str.strip())

numeric_columns = [
    "overall_GPA",
    "outputs_GPA",
    "GPA_difference",
    "total_outputs",
    "nto_outputs",
    "nto_percentage",]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column], errors="raise",)


# ---------------------------------------------------------
# Groups
# ---------------------------------------------------------

threshold = PERCENTAGE_THRESHOLD

df["NTO_group"] = np.where(
    df["nto_percentage"] < threshold,
    f"Below {threshold}%",
    f"{threshold}% or more",)


# ---------------------------------------------------------
# Summary statistics
# ---------------------------------------------------------

below = df[df["nto_percentage"] < threshold]
above = df[df["nto_percentage"] >= threshold]

statistics = {
    "institutions": df["institution"].nunique(),
    "below_count": len(below),
    "above_count": len(above),
    "below_median": below["GPA_difference"].median(),
    "above_median": above["GPA_difference"].median(),}

print("\nNTO vs TO statistics")

for name, value in statistics.items():
    print(f"{name}: {value}")


# ---------------------------------------------------------
# Beeswarm positioning
# ---------------------------------------------------------

def beeswarm_positions(
    values,
    centre,
    point_spacing=0.055,
    vertical_bin=0.025,):
    """
    Calculate deterministic horizontal offsets for observations
    with similar y values.

    The position is only for displaying points without excessive
    overlap. It has no analytical meaning.
    """

    values = np.asarray(values)

    positions = np.full(
        len(values),
        float(centre),)

    order = np.argsort(values)

    bins = {}

    for index in order:
        value = values[index]

        bin_number = round(
            value / vertical_bin)

        used = bins.setdefault(
            bin_number,
            0,)

        if used == 0:
            offset = 0
        else:
            level = (used + 1) // 2

            direction = (
                1 if used % 2 else -1)

            offset = (
                direction
                * level
                * point_spacing)

        positions[index] = centre + offset

        bins[bin_number] += 1

    return positions


# ---------------------------------------------------------
# Plot
# ---------------------------------------------------------

group_config = [{
        "name": f"Below {threshold}%",
        "centre": 0,
        "colour": "#56B4E9",},
        {"name": f"{threshold}% or more",
        "centre": 1,
        "colour": "#E32636",},]


fig = go.Figure()


for config in group_config:

    group = df[
        df["NTO_group"] == config["name"]].copy()

    group["swarm_x"] = beeswarm_positions(
        group["GPA_difference"].to_numpy(),
        centre=config["centre"],)

    customdata = np.column_stack(
        [   group["nto_percentage"],
            group["nto_outputs"],
            group["total_outputs"],
            group["outputs_GPA"],
            group["overall_GPA"],])

    fig.add_trace(
        go.Scatter(
            x=group["swarm_x"],
            y=group["GPA_difference"],
            mode="markers",
            name=config["name"],

            text=group["institution"],

            customdata=customdata,

            marker=dict(
                size=9,
                color=config["colour"],
                opacity=0.8,
                line=dict(
                    color="white",
                    width=0.6,),),

            hovertemplate=(
                "<b>%{text}</b>"
                "<br><br>"
                "NTO percentage: "
                "%{customdata[0]:.2f}%"
                "<br>"
                "NTO outputs: "
                "%{customdata[1]:,.0f}"
                " / "
                "%{customdata[2]:,.0f}"
                "<br>"
                "Outputs GPA: "
                "%{customdata[3]:.3f}"
                "<br>"
                "Overall GPA: "
                "%{customdata[4]:.3f}"
                "<br>"
                "GPA difference: "
                "%{y:+.3f}"
                "<extra></extra>"),))


# ---------------------------------------------------------
# Zero reference line
# ---------------------------------------------------------

fig.add_hline(y=0,
    line_width=1.2,
    line_color="grey",)


fig.add_annotation(x=0.5, y=0,
    text="No difference",
    showarrow=False,
    yshift=12,
    font=dict(color="grey",
        size=12,),)


# ---------------------------------------------------------
# Layout
# ---------------------------------------------------------

fig.update_layout(
    title={"text": (
            "GPA scores of institutions with less or more "
            f"than {threshold}% NTO submissions"),
        "x": 0.5,
        "xanchor": "center",},

    template="plotly_white",

    showlegend=False,

    hovermode="closest",

    height=650,

    margin=dict(
        l=80,
        r=30,
        t=80,
        b=80,),)


fig.update_xaxes(
    tickmode="array",
    tickvals=[0, 1],
    ticktext=[
        f"Below {threshold}%",
        f"{threshold}% or more",],
    title="Percentage of NTO submissions (%)",
    range=[-0.65, 1.65,],
    fixedrange=True,
    showgrid=False,)


fig.update_yaxes(
    title="GPA difference",
    range=[-0.55, 0.55,],
    zeroline=False,
    gridcolor="rgba(0,0,0,0.12)",
    griddash="dash",)


# ---------------------------------------------------------
# Save interactive chart
# ---------------------------------------------------------

output_file = (
    INTERACTIVE_DIR
    / "nto-beeswarm.html")

fig.write_html(
    output_file,
    include_plotlyjs="cdn",
    full_html=True,

    config={
        "responsive": True,
        "displaylogo": False, },)

print("\nCreated: "
    "docs/interactive/nto-beeswarm.html")


# ---------------------------------------------------------
# Generate website statistics
# ---------------------------------------------------------

statistics_markdown = f"""
<div class="stat-grid">

<div class="stat-card">
<strong>{statistics["institutions"]:,}</strong>
<span>institutions</span>
</div>

<div class="stat-card">
<strong>{statistics["below_median"]:+.2f}</strong>
<span>median GPA difference below {threshold}% NTO</span>
</div>

<div class="stat-card">
<strong>{statistics["above_median"]:+.2f}</strong>
<span>median GPA difference at least {threshold}% NTO</span>
</div>

</div>
"""

(
    INCLUDES_DIR
    / "nto-statistics.md"
).write_text(
    statistics_markdown.strip(),
    encoding="utf-8",)


# ---------------------------------------------------------
# Downloadable data
# ---------------------------------------------------------

df.to_csv(
    DOWNLOAD_DIR
    / "GPA_difference_scores.csv",
    index=False,)


print(
    "Created: "
    "docs/includes/nto-statistics.md")

print(
    "Created: "
    "docs/downloads/GPA_difference_scores.csv")

print("\nNTO beeswarm build completed successfully.")