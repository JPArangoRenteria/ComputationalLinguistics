"""Command-line interface for poem analysis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from .poetry import analyze_poem


def save_networks(report: dict, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []

    rhyme_graph = nx.DiGraph()
    rhyme = report["rhyme_results"]
    for label in set(rhyme.values()):
        rhyme_graph.add_node(label)
    for first, second in zip(sorted(rhyme), sorted(rhyme)[1:]):
        if rhyme[first] != rhyme[second]:
            rhyme_graph.add_edge(rhyme[first], rhyme[second], label=f"{rhyme[first]} → {rhyme[second]}")
    plt.figure(figsize=(9, 6))
    nx.draw(rhyme_graph, nx.spring_layout(rhyme_graph, seed=42), with_labels=True, node_color="#90cdf4", edge_color="#718096", node_size=1800, font_size=10)
    rhyme_path = output_dir / "rhyme_network.png"
    plt.savefig(rhyme_path, bbox_inches="tight")
    plt.close()
    outputs.append(rhyme_path)

    meter_graph = nx.DiGraph()
    meter = report["meter_results"]
    for result in meter.values():
        for foot in result["meter"]:
            meter_graph.add_node(foot)
    for result in meter.values():
        feet = result["meter"]
        for first, second in zip(feet, feet[1:]):
            if meter_graph.has_edge(first, second):
                meter_graph[first][second]["weight"] += 1
            else:
                meter_graph.add_edge(first, second, weight=1)
    if meter_graph.nodes:
        plt.figure(figsize=(9, 6))
        layout = nx.spring_layout(meter_graph, seed=42)
        nx.draw(meter_graph, layout, with_labels=True, node_color="#9ae6b4", edge_color="#718096", node_size=1800)
        edge_labels = {(u, v): data["weight"] for u, v, data in meter_graph.edges(data=True)}
        nx.draw_networkx_edge_labels(meter_graph, layout, edge_labels=edge_labels)
        meter_path = output_dir / "meter_network.png"
        plt.savefig(meter_path, bbox_inches="tight")
        plt.close()
        outputs.append(meter_path)

    alliteration = report["alliteration_results"]
    counts = {}
    for groups in alliteration.values():
        for sound, count in groups.items():
            counts[sound] = counts.get(sound, 0) + count
    plt.figure(figsize=(9, 5))
    if counts:
        plt.bar(list(counts), list(counts.values()), color="#ed8936")
        plt.xlabel("Consonant group")
        plt.ylabel("Occurrences")
    else:
        plt.text(0.5, 0.5, "No repeated initials found", ha="center", va="center")
        plt.axis("off")
    plt.title("Alliteration Frequency")
    alliteration_path = output_dir / "alliteration.png"
    plt.savefig(alliteration_path, bbox_inches="tight")
    plt.close()
    outputs.append(alliteration_path)
    return outputs


def print_report(report: dict) -> None:
    print("Poem analysis")
    print("=============")
    print("Rhyme schemes:", " ".join(report["rhyme_schemes"] or ["—"]))
    for number, line in report["lines"].items():
        meter = report["meter_results"][number]
        rhyme = report["rhyme_results"][number]
        feet = ", ".join(meter["meter"]) or "No recognized feet"
        print(f"{number:>3}. [{rhyme}] {line}")
        print(f"     Stress: {meter['stress_pattern'] or '—'}")
        print(f"     Meter:  {feet}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze meter, rhyme, and alliteration in a poem")
    parser.add_argument("poem", type=Path, help="path to a plain-text poem")
    parser.add_argument("--json", type=Path, help="write the structured report to a JSON file")
    parser.add_argument("--no-images", action="store_true", help="do not generate PNG visualizations")
    parser.add_argument("--output-dir", type=Path, default=Path("."), help="directory for generated PNG files")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.poem.is_file():
        raise SystemExit(f"Poem file not found: {args.poem}")

    report = analyze_poem(args.poem)
    print_report(report)

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nJSON report: {args.json}")

    if not args.no_images:
        paths = save_networks(report, args.output_dir)
        print("\nGenerated:")
        for path in paths:
            print(f"  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
