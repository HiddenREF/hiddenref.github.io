from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd
from itables import to_html_datatable
import plotly.express as px


# ---------------------------------------------------------
# Paths
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
INTERACTIVE_DIR = PROJECT_ROOT / "docs" / "interactive"
DOWNLOAD_DIR = PROJECT_ROOT / "docs" / "downloads"

SOURCE_FILE = DATA_DIR / "portfolio_source.html"

SOURCE_URL = (
    "https://raw.githubusercontent.com/"
    "HiddenREF/Portfolios/main/table.html"
)


# ---------------------------------------------------------
# Expected source columns
# ---------------------------------------------------------

EXPECTED_COLUMNS = {
    "output",
    "output_name",
    "uoa",
    "uoa_number",
    "main_panel",
    "institution",
    "count",
}


# ---------------------------------------------------------
# Create directories
# ---------------------------------------------------------

for directory in [DATA_DIR, INTERACTIVE_DIR, DOWNLOAD_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Download the published table
# ---------------------------------------------------------

print("Downloading portfolio results...")

urlretrieve(SOURCE_URL, SOURCE_FILE)


# ---------------------------------------------------------
# Read the first table from the HTML file
# ---------------------------------------------------------

tables = pd.read_html(SOURCE_FILE)

if not tables:
    raise RuntimeError(
        "No HTML tables were found in the downloaded file."
    )

df = tables[0]

print(f"Rows read: {len(df):,}")
print(f"Columns found: {list(df.columns)}")

# ---------------------------------------------------------
# Flatten the HTML table's two-row header
# ---------------------------------------------------------

if isinstance(df.columns, pd.MultiIndex):
    flat_columns = []

    for upper, lower in df.columns:
        upper = str(upper).strip()
        lower = str(lower).strip()

        # In most columns the useful name is on the second level.
        if not lower.startswith("Unnamed:"):
            name = lower

        # "count" is on the first level instead.
        elif not upper.startswith("Unnamed:"):
            name = upper

        else:
            raise ValueError(
                f"Could not determine column name from "
                f"{(upper, lower)}"
            )

        flat_columns.append(name)

    df.columns = flat_columns


# ---------------------------------------------------------
# Normalise column names
# ---------------------------------------------------------

df.columns = (
    pd.Index(df.columns)
    .str.strip()
    .str.lower()
    .str.replace(" ", "_", regex=False)
)

print(f"Normalised columns: {list(df.columns)}")


# ---------------------------------------------------------
# Validate source structure
# ---------------------------------------------------------

missing_columns = EXPECTED_COLUMNS - set(df.columns)

if missing_columns:
    raise ValueError(
        "The source table does not have the expected structure. "
        f"Missing columns: {sorted(missing_columns)}"
    )

# ---------------------------------------------------------
# Clean the data
# ---------------------------------------------------------

SOURCE_COLUMNS = [
    "output",
    "output_name",
    "uoa",
    "uoa_number",
    "main_panel",
    "institution",
    "count",
]

df = df[SOURCE_COLUMNS].copy()

text_columns = [
    "output",
    "output_name",
    "uoa",
    "main_panel",
    "institution",
]

for column in text_columns:
    df[column] = (
        df[column]
        .astype("string")
        .str.strip()
    )

df["uoa_number"] = pd.to_numeric(
    df["uoa_number"],
    errors="raise",
).astype("Int64")

df["count"] = pd.to_numeric(
    df["count"],
    errors="raise",
).astype("Int64")

df = (
    df.drop_duplicates()
    .sort_values(
        [
            "main_panel",
            "uoa_number",
            "institution",
            "output_name",
        ]
    )
    .reset_index(drop=True)
)


# ---------------------------------------------------------
# Rename columns for public display
# ---------------------------------------------------------

display_names = {
    "output": "Output type code",
    "output_name": "Output type",
    "uoa": "Unit of Assessment",
    "uoa_number": "UoA number",
    "main_panel": "Main Panel",
    "institution": "Institution",
    "count": "Number of outputs",
}

records = df.rename(columns=display_names)

# ---------------------------------------------------------
# Dataset for the interactive explorer
# ---------------------------------------------------------

explorer_data = records[
    [
        "Main Panel",
        "UoA number",
        "Unit of Assessment",
        "Institution",
        "Output type code",
        "Output type",
        "Number of outputs",
    ]
].copy()

explorer_data.to_json(
    DOWNLOAD_DIR / "portfolio-explorer.json",
    orient="records",
    indent=2,
)

print(
    "Created: "
    "docs/downloads/portfolio-explorer.json"
)

# ---------------------------------------------------------
# Build summary tables
# ---------------------------------------------------------

by_institution = (
    records.groupby(
        "Institution",
        as_index=False,
        observed=True,
    )["Number of outputs"]
    .sum()
    .sort_values(
        ["Number of outputs", "Institution"],
        ascending=[False, True],)
    .reset_index(drop=True)
)

by_uoa = (
    records.groupby(
        [
            "Main Panel",
            "UoA number",
            "Unit of Assessment",
        ],
        as_index=False,
        observed=True,
    )["Number of outputs"]
    .sum()
    .sort_values(
        ["Number of outputs", "UoA number"],
        ascending=[False, True],)
    .reset_index(drop=True)
)

by_output_type = (
    records.groupby(
        [
            "Output type code",
            "Output type",
        ],
        as_index=False,
        observed=True,
    )["Number of outputs"]
    .sum()
    .sort_values(
        ["Number of outputs", "Output type"],
        ascending=[False, True],)
    .reset_index(drop=True)
)

by_main_panel = (
    records.groupby(
        "Main Panel",
        as_index=False,
        observed=True,
    )["Number of outputs"]
    .sum()
    .sort_values("Main Panel")
    .reset_index(drop=True)
)


# ---------------------------------------------------------
# Interactive output-type chart
# ---------------------------------------------------------

chart_data = (
    records.groupby(
        "Output type",
        as_index=False,
        observed=True,
    )["Number of outputs"]
    .sum()
    .sort_values(
        "Number of outputs",
        ascending=True,
    )
)


fig = px.bar(
    chart_data,
    x="Number of outputs",
    y="Output type",
    orientation="h",
    title="Portfolio outputs by output type",
    labels={
        "Number of outputs": "Number of outputs",
        "Output type": "",
    },
)


fig.update_traces(
    marker_color="#f2622b",
    hovertemplate=(
        "<b>%{y}</b><br>"
        "Outputs: %{x:,}"
        "<extra></extra>"
    ),
)


fig.update_layout(
    template="plotly_white",
    title_x=0,
    margin=dict(
        l=20,
        r=20,
        t=60,
        b=40,
    ),
)


fig.write_html(
    INTERACTIVE_DIR / "portfolio-output-types-chart.html",
    include_plotlyjs="cdn",
    full_html=True,
)

print(
    "Created: "
    "docs/interactive/portfolio-output-types-chart.html"
)


# ---------------------------------------------------------
# Create explanatory statistics
# ---------------------------------------------------------

statistics = {
    "records": len(records),
    "outputs": int(records["Number of outputs"].sum()),
    "institutions": records["Institution"].nunique(),
    "uoas": records["UoA number"].nunique(),
    "output_types": records["Output type"].nunique(),
}

print("\nPortfolio statistics")

for name, value in statistics.items():
    print(f"{name}: {value:,}")

# ---------------------------------------------------------
# Generate headline statistics for the website
# ---------------------------------------------------------

INCLUDES_DIR = PROJECT_ROOT / "docs" / "includes"
INCLUDES_DIR.mkdir(parents=True, exist_ok=True)

statistics_markdown = f"""
<div class="stat-grid">

<div class="stat-card">
<strong>{statistics["outputs"]:,}</strong>
<span>identified outputs</span>
</div>

<div class="stat-card">
<strong>{statistics["institutions"]:,}</strong>
<span>institutions</span>
</div>

<div class="stat-card">
<strong>{statistics["uoas"]:,}</strong>
<span>Units of Assessment</span>
</div>

<div class="stat-card">
<strong>{statistics["output_types"]:,}</strong>
<span>output types</span>
</div>

</div>
"""

statistics_file = (
    INCLUDES_DIR / "portfolio-statistics.md"
)

statistics_file.write_text(
    statistics_markdown.strip(),
    encoding="utf-8",
)

print(
    "Created: "
    "docs/includes/portfolio-statistics.md"
)

# ---------------------------------------------------------
# Generate a complete HTML document around an ITables table
# ---------------------------------------------------------

def write_interactive_table(
    dataframe: pd.DataFrame,
    output_file: Path,
    title: str,
    description: str,
    page_length: int = 25,
) -> None:
    table_html = to_html_datatable(
        dataframe,
        classes="display compact stripe hover nowrap",
        pageLength=page_length,
        lengthMenu=[10, 25, 50, 100],
        scrollX=True,
        autoWidth=False,
    )

    html = f"""<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta
        name="viewport"
        content="width=device-width, initial-scale=1"
    >
    <title>{title}</title>

    <style>
        :root {{
            --hiddenref-red: #e32636;
            --hiddenref-dark: #111111;
            --hiddenref-light: #ffffff;
            --hiddenref-grey: #f3f3f3;
        }}

        body {{
            margin: 0;
            padding: 1rem;
            background: var(--hiddenref-light);
            color: var(--hiddenref-dark);
            font-family:
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                Arial,
                sans-serif;
        }}

        .table-heading {{
            margin-bottom: 1rem;
        }}

        .table-heading h2 {{
            margin: 0 0 0.35rem;
            font-size: 1.35rem;
        }}

        .table-heading p {{
            margin: 0;
            color: #555555;
        }}

        table.dataTable {{
            width: 100% !important;
        }}

        table.dataTable thead th {{
            background: var(--hiddenref-dark);
            color: var(--hiddenref-light);
        }}

        table.dataTable tbody tr:hover {{
            background: var(--hiddenref-grey);
        }}

        .dt-container .dt-paging .dt-paging-button.current {{
            background: var(--hiddenref-red) !important;
            border-color: var(--hiddenref-red) !important;
            color: var(--hiddenref-light) !important;
        }}
    </style>
</head>

<body>
    <div class="table-heading">
        <h2>{title}</h2>
        <p>{description}</p>
    </div>

    {table_html}
</body>
</html>
"""

    output_file.write_text(
        html,
        encoding="utf-8",
    )

    print(f"Created: {output_file.relative_to(PROJECT_ROOT)}")


# ---------------------------------------------------------
# Write interactive tables
# ---------------------------------------------------------

write_interactive_table(
    records,
    INTERACTIVE_DIR / "portfolio-records.html",
    "All identified portfolio records",
    (
        "Search across all columns or select a column heading "
        "to change the sorting."
    ),
    page_length=25,
)

write_interactive_table(
    by_institution,
    INTERACTIVE_DIR / "portfolios-by-institution.html",
    "Portfolios by institution",
    "The total number of identified outputs for each institution.",
    page_length=25,
)

write_interactive_table(
    by_uoa,
    INTERACTIVE_DIR / "portfolios-by-uoa.html",
    "Portfolios by Unit of Assessment",
    (
        "The total number of identified outputs in each "
        "Unit of Assessment."
    ),
    page_length=25,
)

write_interactive_table(
    by_output_type,
    INTERACTIVE_DIR / "portfolios-by-output-type.html",
    "Portfolios by output type",
    "The total number of identified outputs in each output category.",
    page_length=25,
)

write_interactive_table(
    by_main_panel,
    INTERACTIVE_DIR / "portfolios-by-main-panel.html",
    "Portfolios by Main Panel",
    "The total number of identified outputs in each Main Panel.",
    page_length=10,
)


# ---------------------------------------------------------
# Write downloadable CSV files
# ---------------------------------------------------------

records.to_csv(
    DOWNLOAD_DIR / "portfolio-records.csv",
    index=False,
)

by_institution.to_csv(
    DOWNLOAD_DIR / "portfolios-by-institution.csv",
    index=False,
)

by_uoa.to_csv(
    DOWNLOAD_DIR / "portfolios-by-uoa.csv",
    index=False,
)

by_output_type.to_csv(
    DOWNLOAD_DIR / "portfolios-by-output-type.csv",
    index=False,
)

print("\nPortfolio build completed successfully.")