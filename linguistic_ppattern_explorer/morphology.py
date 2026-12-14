import re
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {"language", "family", "lemma", "category", "features", "form"}

def split_feature_bundle(value):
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

def load_dataset(data):
    df = data.copy()
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
    for col in REQUIRED_COLUMNS:
        df[col] = df[col].fillna("").astype(str).str.strip()
    df = df[(df.language != "") & (df.lemma != "") & (df.form != "")]
    for col in ["gloss", "period", "prefix", "stem", "suffix", "source",
                "cognate_set", "notes"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("").astype(str)
    df["feature_dict"] = df.features.apply(split_feature_bundle)
    df["feature_bundle"] = df.feature_dict.apply(
        lambda d: ";".join(f"{k}={v}" for k, v in sorted(d.items()))
    )
    return df

def validate_dataset(df):
    warnings = []
    if df.empty:
        return ["Dataset has no usable rows."]
    duplicates = df.duplicated(["language", "lemma", "category", "features", "form"]).sum()
    if duplicates:
        warnings.append(f"{duplicates} exact duplicate rows detected.")
    missing_source = (df.source.str.strip() == "").sum()
    if missing_source:
        warnings.append(f"{missing_source} rows have no source citation.")
    missing_features = (df.features.str.strip() == "").sum()
    if missing_features:
        warnings.append(f"{missing_features} rows have no grammatical feature annotation.")
    families = df.groupby("language").family.nunique()
    if (families > 1).any():
        warnings.append("At least one language is assigned to multiple family labels.")
    return warnings

def _language_feature_sets(df):
    result = {}
    for language, group in df.groupby("language"):
        values = set()
        for d in group.feature_dict:
            values.update(f"{k}={v}" for k, v in d.items())
        result[language] = values
    return result

def jaccard_similarity(df):
    sets = _language_feature_sets(df)
    names = sorted(sets)
    matrix = []
    for a in names:
        row = []
        for b in names:
            union = sets[a] | sets[b]
            row.append(len(sets[a] & sets[b]) / len(union) if union else 1.0)
        matrix.append(row)
    return pd.DataFrame(matrix, index=names, columns=names)

def language_metrics(df):
    rows = []
    for language, group in df.groupby("language"):
        feature_values = set()
        for d in group.feature_dict:
            feature_values.update(f"{k}={v}" for k, v in d.items())
        paradigm_sizes = group.groupby(["lemma", "category"]).feature_bundle.nunique()
        syn = group.groupby(["lemma", "category", "form"]).feature_bundle.nunique()
        rows.append({
            "language": language,
            "family": group.family.mode().iloc[0] if not group.family.mode().empty else "",
            "records": len(group),
            "lemmas": group.lemma.nunique(),
            "feature_value_types": len(feature_values),
            "mean_paradigm_cells": round(float(paradigm_sizes.mean()), 2) if len(paradigm_sizes) else 0,
            "syncretism_candidates": int((syn > 1).sum())
        })
    return pd.DataFrame(rows)

def feature_matrix(df):
    sets = _language_feature_sets(df)
    names = sorted(sets)
    vocabulary = sorted(set().union(*sets.values())) if sets else []
    X = np.array([[1 if f in sets[name] else 0 for f in vocabulary]
                  for name in names], dtype=float)
    return X, names
