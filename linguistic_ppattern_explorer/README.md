# Linguistic Pattern Explorer

An interactive computational morphology workbench for comparing inflectional patterns in Romance and Germanic languages.

## Features

- **Paradigm explorer:** inspect conjugation and declension cells, feature bundles, and potential syncretism.
- **Morphological segmentation:** visualize manually annotated prefixes, stems, and suffixes. The tool does not guess morpheme boundaries from spelling.
- **Language profiles:** compare feature-value inventories using Jaccard similarity.
- **PCA and clustering:** explore language profiles using scikit-learn.
- **Historical comparison:** browse forms by period and researcher-supplied cognate-set labels.
- **Data validation:** flag missing sources, missing feature annotations, and duplicate records.
- **CSV export:** download filtered data for further analysis.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser. Use the sample dataset or upload a CSV.

## Data schema

Required columns:

| Column | Meaning | Example |
|---|---|---|
| `language` | Language name | Spanish |
| `family` | Family / subgroup label | Romance |
| `lemma` | Dictionary form or comparison label | hablar |
| `category` | verb, noun, adjective, determiner, pronoun | verb |
| `features` | Semicolon-separated feature bundle | `person=1;number=singular;tense=present` |
| `form` | Attested surface form | hablo |

Optional columns:

| Column | Meaning |
|---|---|
| `gloss` | English gloss |
| `period` | Historical period / stage |
| `prefix`, `stem`, `suffix` | Manually annotated segmentation |
| `source` | Dictionary, grammar, corpus, edition, URL, page |
| `cognate_set` | Researcher-defined cognate-set identifier |
| `notes` | Dialect, spelling, sound correspondence, uncertainty |

One row represents one grammatical cell. Preserve repeated spellings in separate rows: they may be relevant to syncretism.

## Analysis notes

- Jaccard similarity measures overlap among observed `feature=value` labels. It is sensitive to dataset coverage and annotation choices.
- PCA and clustering are exploratory summaries of the supplied feature inventory, not language-family discovery.
- The syncretism measure detects repeated written forms in distinct feature cells. It does not establish phonological identity or explain historical origin.
- Segmentation is manual because orthographic splitting is not equivalent to morphological analysis.
- Historical forms, cognate sets, and sound correspondences require source verification. The included historical rows are teaching placeholders, not a publication-ready dataset.
- A language with more records may appear to have a richer feature inventory simply because it is better sampled. Balance samples before comparing languages.

## Suggested research workflow

1. Choose a narrow comparison (e.g. present indicative of regular verbs, or definite articles).
2. Define a shared feature schema before collecting forms.
3. Record source, dialect, date, register, and orthographic conventions.
4. Annotate segmentation and cognate sets only when supported by a linguistic source.
5. Compare balanced samples and report coverage alongside every metric.
6. Treat historical correspondences as hypotheses to test, not conclusions from resemblance.

## Roadmap

- Add Universal Dependencies import adapters.
- Add phonological transcription (IPA) as a separate field from spelling.
- Add configurable morphological feature ontology.
- Add paradigmatic entropy and inflection-class comparisons.
- Add exportable research reports with source traceability.
