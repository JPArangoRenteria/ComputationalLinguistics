from pathlib import Path
import io
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from morphology import (
    REQUIRED_COLUMNS, load_dataset, feature_matrix, language_metrics,
    jaccard_similarity, validate_dataset, split_feature_bundle
)

st.set_page_config(page_title="Linguistic Pattern Explorer", page_icon="🧬", layout="wide")
st.title("🧬 Linguistic Pattern Explorer")
st.caption("Comparative morphology across Romance and Germanic languages — exploratory analysis, not an automatic historical-linguistics authority.")

DEFAULT_DATA = Path(__file__).parent / "data" / "sample_morphology.csv"
DEFAULT_HISTORY = Path(__file__).parent / "data" / "historical_sample.csv"

@st.cache_data
def read_csv_bytes(raw):
    return pd.read_csv(io.BytesIO(raw)).fillna("")

def get_data(uploaded, default_path):
    if uploaded is not None:
        return read_csv_bytes(uploaded.getvalue())
    return pd.read_csv(default_path).fillna("")

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload morphology CSV", type=["csv"])
    st.markdown("Use the included sample data or upload your own annotated paradigms.")
    st.divider()
    st.markdown("**Core columns:** `language`, `family`, `lemma`, `category`, `features`, `form`")
    st.markdown("**Optional:** `period`, `stem`, `prefix`, `suffix`, `source`, `cognate_set`, `notes`")

try:
    raw_df = get_data(uploaded, DEFAULT_DATA)
    df = load_dataset(raw_df)
except Exception as exc:
    st.error(f"Could not load dataset: {exc}")
    st.stop()

issues = validate_dataset(df)
if issues:
    with st.expander("Data validation warnings", expanded=True):
        for issue in issues:
            st.warning(issue)

with st.sidebar:
    languages = sorted(df["language"].unique())
    selected_languages = st.multiselect("Languages", languages, default=languages)
    categories = sorted(df["category"].unique())
    selected_categories = st.multiselect("Categories", categories, default=categories)

view = df[
    df["language"].isin(selected_languages)
    & df["category"].isin(selected_categories)
].copy()

if view.empty:
    st.info("Choose at least one language and category.")
    st.stop()

tab_overview, tab_paradigm, tab_segments, tab_cluster, tab_history, tab_quality = st.tabs([
    "Overview", "Paradigms", "Segmentation", "Language clustering",
    "Historical comparison", "Data & methodology"
])

with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Languages", view["language"].nunique())
    c2.metric("Inflectional records", len(view))
    c3.metric("Lemmas", view["lemma"].nunique())
    c4.metric("Families", view["family"].nunique())
    st.subheader("Dataset composition")
    composition = view.groupby(["language", "category"]).size().reset_index(name="records")
    fig = px.bar(composition, x="language", y="records", color="category",
                 barmode="group", title="Annotated records by language and category")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("### What the measurements mean")
    st.markdown("""
    - **Paradigm size:** number of distinct annotated feature bundles for a lemma/category.
    - **Syncretism candidate:** the same written form appears in multiple feature bundles in one paradigm.
    - **Feature inventory:** distinct values observed for a feature in the supplied dataset.
    - **Similarity:** overlap between encoded feature-value inventories. It is not a measure of genealogical relatedness.
    """)

with tab_paradigm:
    st.subheader("Inflectional paradigm explorer")
    options = view[["language", "lemma", "category"]].drop_duplicates()
    if options.empty:
        st.info("No paradigms in the selected data.")
    else:
        labels = options.apply(lambda r: f'{r["language"]} · {r["lemma"]} · {r["category"]}', axis=1)
        choice = st.selectbox("Select a paradigm", labels)
        chosen = options.iloc[labels.tolist().index(choice)]
        p = view[
            (view.language == chosen.language)
            & (view.lemma == chosen.lemma)
            & (view.category == chosen.category)
        ].copy()
        p["feature_map"] = p["feature_dict"].apply(
            lambda d: " | ".join(f"{k}={v}" for k, v in sorted(d.items()))
        )
        st.dataframe(p[["form", "feature_map", "gloss", "period", "source"]], use_container_width=True)
        # Matrix displays feature values as categorical text, not as quantities.
        feature_names = sorted({k for d in p.feature_dict for k in d})
        if feature_names:
            matrix_rows = []
            for _, row in p.iterrows():
                matrix_rows.append([row.feature_dict.get(f, "—") for f in feature_names])
            matrix = pd.DataFrame(matrix_rows, index=p["form"].astype(str), columns=feature_names)
            st.markdown("#### Feature matrix")
            st.dataframe(matrix, use_container_width=True)
        syn = p.groupby("form")["feature_bundle"].nunique().reset_index(name="feature_cells")
        syn = syn[syn.feature_cells > 1]
        if len(syn):
            st.warning("Potential syncretism candidates in this paradigm:")
            st.dataframe(syn, use_container_width=True)
        else:
            st.success("No repeated written forms across distinct feature bundles were found in this paradigm.")

with tab_segments:
    st.subheader("Morphological segmentation")
    st.write("This view uses explicit `prefix`, `stem`, and `suffix` annotations. It deliberately does not guess morpheme boundaries from spelling.")
    seg = view.copy()
    for col in ["prefix", "stem", "suffix"]:
        if col not in seg.columns:
            seg[col] = ""
    seg["has_segmentation"] = (
        seg[["prefix", "stem", "suffix"]].astype(str).apply(
            lambda col: col.str.strip().ne("")
        ).any(axis=1)
    )
    segmented = seg[seg.has_segmentation].copy()
    if segmented.empty:
        st.info("No segmentation annotations yet. Add optional prefix, stem, and suffix columns to your CSV.")
    else:
        segmented["segmented_form"] = (
            segmented["prefix"].astype(str) + "⟦" +
            segmented["stem"].astype(str) + "⟧" +
            segmented["suffix"].astype(str)
        )
        st.dataframe(
            segmented[["language", "lemma", "form", "segmented_form", "features", "gloss"]],
            use_container_width=True
        )
        counts = segmented.groupby("language").agg(
            annotated=("form", "count"),
            distinct_stems=("stem", "nunique"),
            distinct_suffixes=("suffix", "nunique")
        ).reset_index()
        st.plotly_chart(px.bar(counts, x="language",
                               y=["distinct_stems", "distinct_suffixes"],
                               barmode="group", title="Annotated stem and suffix diversity"),
                        use_container_width=True)
        st.caption("These counts depend on the segmentation convention and coverage of the input data.")

with tab_cluster:
    st.subheader("Cross-linguistic morphological profiles")
    st.write("Languages are compared using their observed feature-value inventories. Add more paradigms and balanced samples before interpreting clusters.")
    metrics = language_metrics(view)
    if metrics.empty or len(metrics) < 2:
        st.info("At least two languages are required.")
    else:
        st.dataframe(metrics, use_container_width=True)
        sim = jaccard_similarity(view)
        fig = px.imshow(sim, text_auto=".2f", aspect="auto",
                        color_continuous_scale="Viridis", zmin=0, zmax=1,
                        title="Jaccard similarity of feature-value inventories",
                        labels=dict(x="Language", y="Language", color="Similarity"))
        st.plotly_chart(fig, use_container_width=True)
        try:
            from sklearn.preprocessing import StandardScaler
            from sklearn.decomposition import PCA
            from sklearn.cluster import AgglomerativeClustering
            from sklearn.metrics import silhouette_score

            X, names = feature_matrix(view)
            if len(names) >= 3 and X.shape[1] >= 2:
                Xs = StandardScaler().fit_transform(X)
                coords = PCA(n_components=2).fit_transform(Xs)
                pc = pd.DataFrame(coords, columns=["PC1", "PC2"])
                pc["language"] = names
                st.plotly_chart(px.scatter(pc, x="PC1", y="PC2", text="language",
                                           title="PCA of language feature profiles"),
                                use_container_width=True)
            max_k = min(5, len(names) - 1)
            if max_k >= 2:
                k = st.slider("Exploratory cluster count", 2, max_k, min(2, max_k))
                labels = AgglomerativeClustering(n_clusters=k).fit_predict(X)
                clustered = pd.DataFrame({"language": names, "cluster": labels.astype(str)})
                st.dataframe(clustered.sort_values("cluster"), use_container_width=True)
                st.caption("Clusters are descriptive groupings of this dataset, not a language-family classifier.")
        except ImportError:
            st.info("Install scikit-learn to enable PCA and clustering: pip install scikit-learn")

with tab_history:
    st.subheader("Historical morphology explorer")
    st.write("Compare attested forms across periods when your data includes `period`. This is a timeline and aligned-form browser, not an automatic reconstruction engine.")
    hist = view[view["period"].astype(str).str.strip().ne("")].copy() if "period" in view else pd.DataFrame()
    if hist.empty:
        st.info("No historical period annotations in the selected records.")
    else:
        hlemma = st.selectbox("Historical lemma / comparison set", sorted(hist["lemma"].unique()))
        h = hist[hist.lemma == hlemma].copy()
        if "cognate_set" in h.columns:
            cognates = h[h.cognate_set.astype(str).str.strip().ne("")]
            if not cognates.empty:
                sets = sorted(cognates.cognate_set.unique())
                chosen_set = st.selectbox("Optional cognate-set filter", ["All"] + sets)
                if chosen_set != "All":
                    h = h[h.cognate_set == chosen_set]
        st.dataframe(h[["language", "period", "lemma", "form", "features", "notes", "source"]],
                     use_container_width=True)
        timeline = h.groupby(["period", "language"]).size().reset_index(name="forms")
        st.plotly_chart(px.scatter(timeline, x="period", y="language", size="forms",
                                   color="language", title="Historical records represented in dataset"),
                        use_container_width=True)
        if "notes" in h.columns:
            st.markdown("#### Historical / correspondence notes")
            for _, r in h.iterrows():
                if str(r.get("notes", "")).strip():
                    st.markdown(f"- **{r['language']} ({r['period']}):** {r['notes']}")
        st.caption("Cognate-set labels and sound-correspondence notes must be supplied and sourced by the researcher.")

with tab_quality:
    st.subheader("Data coverage and methodological safeguards")
    st.dataframe(view.groupby(["family", "language", "category"]).agg(
        records=("form", "count"),
        lemmas=("lemma", "nunique"),
        periods=("period", "nunique")
    ).reset_index(), use_container_width=True)
    st.markdown("""
    **Before drawing conclusions**
    1. Record the source, dialect, register, date/period, and spelling convention for each form.
    2. Keep one row per grammatical cell; do not collapse identical spellings.
    3. Use a consistent feature annotation scheme across languages.
    4. Distinguish orthographic identity from phonological identity.
    5. Do not equate a large paradigm with greater overall grammatical complexity.
    6. Do not infer cognacy or sound change from surface resemblance alone.
    7. Balance the number and type of paradigms sampled for each language.
    """)
    csv = view.drop(columns=["feature_dict", "feature_bundle"], errors="ignore").to_csv(index=False).encode("utf-8")
    st.download_button("Download filtered dataset", csv, "filtered_morphology.csv", "text/csv")
