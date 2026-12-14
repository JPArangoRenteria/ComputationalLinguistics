
#!/usr/bin/env python3

"""
LINGUISTIC PATTERN EXPLORER
--------------------------
Comparative morphology visualization for Romance
and Germanic languages.

Features:
1. Inflectional paradigm heatmaps
2. Syncretism analysis
3. Grammatical feature inventories
4. Romance vs Germanic feature comparison
5. Dataset summaries

Requirements:
pip install pandas plotly
"""

import argparse
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


REQUIRED_COLUMNS = {
    "language", "family", "lemma",
    "category", "features", "form"
}


def parse_features(value):

    result = {}

    if pd.isna(value):
        return result

    for item in str(value).split(";"):

        item = item.strip()

        if not item:
            continue

        if "=" in item:

            key, val = item.split("=", 1)

            result[key.strip()] = val.strip()

        else:
            result[item] = "yes"

    return result


def load_data(path):

    df = pd.read_csv(path).fillna("")

    missing = REQUIRED_COLUMNS - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    df["feature_dict"] = df["features"].apply(
        parse_features
    )

    df["feature_bundle"] = df["feature_dict"].apply(
        lambda d: " | ".join(
            f"{k}={v}"
            for k, v in sorted(d.items())
        )
    )

    if "gloss" not in df.columns:
        df["gloss"] = ""

    return df


def safe_name(value):

    return re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        str(value)
    ).strip("_")


# --------------------------------------------------
# 1. INFLECTIONAL PARADIGM HEATMAPS
# --------------------------------------------------

def paradigm_heatmaps(df, output):

    for (language, lemma, category), group in df.groupby(
        ["language", "lemma", "category"]
    ):

        features = sorted({
            key
            for dictionary in group["feature_dict"]
            for key in dictionary
        })

        if not features:
            continue

        rows = []
        labels = []

        for _, record in group.iterrows():

            dictionary = record["feature_dict"]

            rows.append([
                dictionary.get(feature, "—")
                for feature in features
            ])

            labels.append(record["form"])

        values = sorted({
            value
            for row in rows
            for value in row
        })

        mapping = {
            value: index
            for index, value in enumerate(values)
        }

        z = [
            [mapping[value] for value in row]
            for row in rows
        ]

        fig = go.Figure(
            data=go.Heatmap(
                z=z,
                x=features,
                y=labels,
                text=rows,
                texttemplate="%{text}",
                colorscale="Viridis",
                colorbar=dict(
                    title="Feature value"
                )
            )
        )

        fig.update_layout(
            title=f"{language}: {lemma} ({category})",
            xaxis_title="Grammatical features",
            yaxis_title="Inflected forms",
            height=max(420, len(labels) * 38 + 180)
        )

        filename = (
            f"paradigm_{safe_name(language)}_"
            f"{safe_name(lemma)}_"
            f"{safe_name(category)}.html"
        )

        fig.write_html(
            output / filename
        )


# --------------------------------------------------
# 2. SYNCRETISM ANALYSIS
# --------------------------------------------------

def syncretism_analysis(df, output):

    counts = (
        df.groupby([
            "language",
            "lemma",
            "category",
            "form"
        ])["feature_bundle"]
        .nunique()
        .reset_index(name="feature_cells")
    )

    syncretic = counts[
        counts["feature_cells"] > 1
    ]

    summary = (
        syncretic.groupby("language")["form"]
        .count()
        .reset_index(
            name="syncretic_forms"
        )
    )

    fig = px.bar(
        summary,
        x="language",
        y="syncretic_forms",
        color="language",
        title="Potential Syncretism Across Languages",
        labels={
            "language": "Language",
            "syncretic_forms": "Forms used in multiple feature cells"
        }
    )

    fig.update_layout(
        showlegend=False
    )

    fig.write_html(
        output / "syncretism_analysis.html"
    )


# --------------------------------------------------
# 3. GRAMMATICAL FEATURE INVENTORY
# --------------------------------------------------

def feature_inventory(df, output):

    records = []

    for language, group in df.groupby("language"):

        feature_values = {}

        for dictionary in group["feature_dict"]:

            for feature, value in dictionary.items():

                feature_values.setdefault(
                    feature, set()
                ).add(value)

        for feature, values in feature_values.items():

            records.append({
                "language": language,
                "feature": feature,
                "distinct_values": len(values)
            })

    inventory = pd.DataFrame(records)

    fig = px.bar(
        inventory,
        x="feature",
        y="distinct_values",
        color="language",
        barmode="group",
        title="Grammatical Feature Inventory",
        labels={
            "feature": "Feature",
            "distinct_values": "Distinct values"
        }
    )

    fig.write_html(
        output / "feature_inventory.html"
    )


# --------------------------------------------------
# 4. ROMANCE VS GERMANIC COMPARISON
# --------------------------------------------------

def family_comparison(df, output):

    records = []

    for family, group in df.groupby("family"):

        features = sorted({
            feature
            for dictionary in group["feature_dict"]
            for feature in dictionary
        })

        for feature in features:

            records.append({
                "family": family,
                "feature": feature,
                "present": 1
            })

    coverage = pd.DataFrame(records)

    if coverage.empty:
        return

    matrix = coverage.pivot_table(
        index="family",
        columns="feature",
        values="present",
        fill_value=0
    )

    fig = px.imshow(
        matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="Blues",
        title="Romance vs Germanic Feature Coverage",
        labels={
            "x": "Grammatical feature",
            "y": "Language family",
            "color": "Present"
        }
    )

    fig.write_html(
        output / "family_comparison.html"
    )


# --------------------------------------------------
# 5. DATASET SUMMARY
# --------------------------------------------------

def dataset_summary(df, output):

    summary = (
        df.groupby([
            "family",
            "language",
            "category"
        ])
        .agg(
            lemmas=("lemma", "nunique"),
            forms=("form", "count"),
            feature_bundles=(
                "feature_bundle",
                "nunique"
            )
        )
        .reset_index()
    )

    summary.to_csv(
        output / "dataset_summary.csv",
        index=False
    )


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Comparative Linguistic Pattern Explorer"
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Input CSV dataset"
    )

    parser.add_argument(
        "--out",
        default="linguistic_visualizations",
        help="Output directory"
    )

    parser.add_argument(
        "--language",
        help="Filter by language"
    )

    parser.add_argument(
        "--lemma",
        help="Filter by lemma"
    )

    parser.add_argument(
        "--category",
        help="Filter by grammatical category"
    )

    args = parser.parse_args()

    df = load_data(
        Path(args.input)
    )

    if args.language:

        df = df[
            df["language"].str.lower()
            == args.language.lower()
        ]

    if args.lemma:

        df = df[
            df["lemma"].str.lower()
            == args.lemma.lower()
        ]

    if args.category:

        df = df[
            df["category"].str.lower()
            == args.category.lower()
        ]

    if df.empty:

        raise SystemExit(
            "No data available after filtering."
        )

    output = Path(args.out)

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    paradigm_heatmaps(df, output)

    syncretism_analysis(df, output)

    feature_inventory(df, output)

    family_comparison(df, output)

    dataset_summary(df, output)

    print("\nLINGUISTIC PATTERN EXPLORER")
    print("--------------------------")

    print(
        f"Languages: {df['language'].nunique()}"
    )

    print(
        f"Inflectional cells: {len(df)}"
    )

    print(
        f"Language families: {df['family'].nunique()}"
    )

    print(
        f"\nVisualizations saved to: {output.resolve()}"
    )


if __name__ == "__main__":

    main()
