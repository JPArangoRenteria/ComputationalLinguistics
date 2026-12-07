# Computational Linguistics

A small, open Python project for exploring poetic language: meter, rhyme, and alliteration. The main tool reads a plain-text poem and produces a structured report plus optional visualizations.

## Features

- Detects iambic, trochaic, anapestic, dactylic, spondaic, and pyrrhic stress patterns
- Assigns a simple rhyme letter to each line
- Counts alliterative consonant groups
- Generates meter and rhyme transition graphs
- Supports human-readable text and JSON output

## Project structure

```text
src/computational_linguistics/  installable Python package
  poetry.py                     poem analysis functions
  cli.py                        command-line interface
poetry_analyzer_draft.py        compatibility entry point
metre_graph.py                  meter graph compatibility entry point
sample_poem.txt                 example input
requirements.txt                 direct runtime dependencies
tests/                          pytest coverage
```

## Installation

Python 3.9 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

The first analysis downloads the CMU Pronouncing Dictionary used for English stress patterns.

## Usage

Analyze the included example:

```bash
python -m computational_linguistics.cli sample_poem.txt
```

Or with the installed command:

```bash
poetry-analyze sample_poem.txt
```

Write machine-readable results:

```bash
poetry-analyze sample_poem.txt --json results.json
```

Skip generated images:

```bash
poetry-analyze sample_poem.txt --no-images
```

For help:

```bash
poetry-analyze --help
```

## Output

The text report includes a stress pattern and detected foot sequence for every poem line. JSON output includes the same information plus rhyme labels and alliteration counts.

Image output is written to `rhyme_network.png`, `meter_network.png`, and `alliteration.png` by default. Use `--output-dir` to choose another location.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
``>
