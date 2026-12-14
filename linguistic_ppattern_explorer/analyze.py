#!/usr/bin/env python3
"""Generate basic morphology summaries from a CSV dataset."""
import argparse
from pathlib import Path
import pandas as pd
import plotly.express as px
from morphology import load_dataset, language_metrics, jaccard_similarity

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", default="reports")
    args = parser.parse_args()
    df = load_dataset(pd.read_csv(args.input).fillna(""))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    language_metrics(df).to_csv(out / "language_metrics.csv", index=False)
    sim = jaccard_similarity(df)
    sim.to_csv(out / "jaccard_similarity.csv")
    fig = px.imshow(sim, text_auto=".2f", aspect="auto",
                    title="Jaccard similarity of morphological feature inventories",
                    zmin=0, zmax=1)
    fig.write_html(out / "jaccard_similarity.html")
    print(f"Reports written to {out.resolve()}")

if __name__ == "__main__":
    main()
