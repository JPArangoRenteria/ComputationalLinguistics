"""Poetry analysis using the CMU Pronouncing Dictionary."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, Mapping

import nltk
from nltk.corpus import cmudict

_cmu_dict = None


def ensure_cmu_dictionary() -> Mapping[str, list]:
    """Load CMUdict, downloading it once when needed."""
    global _cmu_dict
    if _cmu_dict is None:
        nltk.download("cmudict", quiet=True)
        _cmu_dict = cmudict.dict()
    return _cmu_dict


def poem_to_dict(poem: str | Path) -> dict[int, str]:
    """Read a poem file or split supplied text into numbered lines."""
    path = Path(poem)
    if path.is_file():
        text = path.read_text(encoding="utf-8")
    else:
        text = str(poem)
    return {
        number: line.strip()
        for number, line in enumerate(text.strip().splitlines(), start=1)
        if line.strip()
    }


def get_stress_pattern(word: str) -> list[int]:
    """Return CMUdict stress markers (0, 1, or 2) for an English word."""
    dictionary = ensure_cmu_dictionary()
    clean_word = re.sub(r"[^a-z]", "", word.lower())
    pronunciation = dictionary.get(clean_word)
    if not pronunciation:
        return []
    return [int(marker[-1]) for marker in pronunciation[0] if marker[-1].isdigit()]


def process_line_with_stress(line: str) -> list[int]:
    pattern: list[int] = []
    for word in re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", line):
        pattern.extend(get_stress_pattern(word))
    return pattern


def identify_meter(stress_pattern: Iterable[int]) -> list[str]:
    """Recognize complete two- and three-syllable metric feet."""
    pattern = list(stress_pattern)
    feet: list[str] = []
    i = 0
    while i < len(pattern):
        pair = pattern[i:i + 2]
        triplet = pattern[i:i + 3]
        if pair == [0, 1]:
            feet.append("Iamb")
            i += 2
        elif pair == [1, 0]:
            feet.append("Trochee")
            i += 2
        elif triplet == [0, 0, 1]:
            feet.append("Anapest")
            i += 3
        elif triplet in ([1, 0, 0], [1, 0, 1]):
            feet.append("Dactyl")
            i += 3
        elif pair == [1, 1]:
            feet.append("Spondee")
            i += 2
        elif pair == [0, 0]:
            feet.append("Pyrrhic")
            i += 2
        else:
            i += 1
    return feet


def analyze_metre(poem_dict: Mapping[int, str]) -> dict[int, dict]:
    results: dict[int, dict] = {}
    for line_number, line in poem_dict.items():
        stress_pattern = process_line_with_stress(line)
        results[line_number] = {
            "stress_pattern": stress_pattern,
            "meter": identify_meter(stress_pattern),
        }
    return results


def analyze_rhyme_scheme(poem_dict: Mapping[int, str]) -> tuple[dict[int, str], list[str]]:
    """Assign rhyme labels by exact end-word match and summarize in stanzas."""
    labels: dict[str, str] = {}
    results: dict[int, str] = {}

    for line_number, line in sorted(poem_dict.items()):
        end_word = re.sub(r"[^a-z]", "", line.lower().split()[-1]) if line.split() else ""
        if end_word not in labels:
            labels[end_word] = chr(ord("A") + len(labels))
        results[line_number] = labels[end_word]

    scheme_chunks: list[str] = []
    for start in range(0, len(results), 4):
        chunk_numbers = sorted(results)[start:start + 4]
        scheme_chunks.append("".join(results[number] for number in chunk_numbers))
    return results, scheme_chunks


def analyze_alliteration(poem_dict: Mapping[int, str]) -> dict[int, dict[str, int]]:
    results: dict[int, dict[str, int]] = {}
    for line_number, line in poem_dict.items():
        initials = []
        for word in re.findall(r"[A-Za-z]+", line):
            match = re.match(r"[^aeiouAEIOU]+", word)
            if match:
                initials.append(match.group(0).lower())
        results[line_number] = dict(Counter(initials))
        results[line_number] = {
            sound: count
            for sound, count in results[line_number].items()
            if count > 1
        }
    return results


def analyze_poem(poem: str | Path) -> dict:
    poem_dict = poem_to_dict(poem)
    rhyme, schemes = analyze_rhyme_scheme(poem_dict)
    return {
        "lines": poem_dict,
        "rhyme_results": rhyme,
        "rhyme_schemes": schemes,
        "meter_results": analyze_metre(poem_dict),
        "alliteration_results": analyze_alliteration(poem_dict),
    }
