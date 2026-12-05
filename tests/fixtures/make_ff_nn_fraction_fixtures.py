#!/usr/bin/env python3
"""Synthetic NN fraction payloads ``fractions_<prefix><ch>.json.gz`` for the tests of the fake-factor friend with
the fractions of the NN models (way B, ``ff_payloads.read_nn_legs``).

The measurement writes one file per NN model and channel next to the inclusive payload. Until it exists, the tests
derive one from a measured inclusive payload directory: the inputs, syst keys and processes of the fractions of every
leg, and the class -1 node (outside the gate of the NN friend), are those of the inclusive fractions; every class 0..4
gets a binning in the maximum score of the model with 2 to 4 bins (flow "clamp") and synthetic fractions that differ
per model, class, score bin and syst key and sum to one over the processes. Only the structure matters, not the
physics. The inclusive files are copied, so the output directory is a complete payload directory.

    python3 make_ff_nn_fraction_fixtures.py <inclusive payload dir> <output dir> [<prefix> ...]
"""
import copy
import gzip
import json
import shutil
import sys
from pathlib import Path

# the column prefixes of the models of sm_nn_classifier.MODELS
PREFIXES = ("nn_m3abnv1_", "nn_m0k4abnv1_")
SCOPES = ("et", "mt", "tt")
LEG_SUFFIXES = {"et": ("",), "mt": ("",), "tt": ("", "_subleading")}
CLASS_EDGES = [-1.5, -0.5, 0.5, 1.5, 2.5, 3.5, 4.5]
CLASSES = 5


def score_edges(cls):
    """The edges of the maximum score of class ``cls``: 2 to 4 bins between 0.2 (the lowest maximum of five classes)
    and 1."""
    bins = 2 + cls % 3
    return [round(0.2 + 0.8 * i / bins, 6) for i in range(bins + 1)]


def fraction(process, processes, cls, score_bin, key_index, model_index):
    """The synthetic fraction of ``process``: distinct per model, class, score bin and syst key, in (0, 1), summing to
    one over ``processes``."""
    qcd = 0.05 + 0.1 * cls + 0.03 * score_bin + 0.004 * key_index + 0.002 * model_index
    wjets = 0.15 + 0.02 * cls + 0.01 * score_bin + 0.002 * key_index if "Wjets" in processes else 0.0
    return {"QCD": qcd, "Wjets": wjets, "ttbar": 1.0 - qcd - wjets}[process]


def _process_node(inclusive, prefix, key_index, model_index):
    """Below a syst key: the process category of the inclusive fractions with the class binning below every process."""
    class_column, score_column = f"{prefix}predicted_class", f"{prefix}predicted_max_value"
    processes = [item["key"] for item in inclusive["content"]]
    content = []
    for item in inclusive["content"]:
        classes = [copy.deepcopy(item["value"])]  # class -1: the inclusive node
        for cls in range(CLASSES):
            edges = score_edges(cls)
            classes.append(
                {
                    "nodetype": "binning",
                    "input": score_column,
                    "edges": edges,
                    "content": [
                        fraction(item["key"], processes, cls, score_bin, key_index, model_index)
                        for score_bin in range(len(edges) - 1)
                    ],
                    "flow": "clamp",
                }
            )
        content.append(
            {
                "key": item["key"],
                "value": {
                    "nodetype": "binning",
                    "input": class_column,
                    "edges": CLASS_EDGES,
                    "content": classes,
                    "flow": "error",
                },
            }
        )
    return {"nodetype": "category", "input": "process", "content": content}


def model_fractions(inclusive, prefix, model_index):
    """The NN fractions of the model ``prefix`` built on the inclusive fractions correction ``inclusive``."""
    correction = copy.deepcopy(inclusive)
    correction["description"] = f"synthetic fractions per class and maximum score of the NN model {prefix}"
    correction["inputs"] = [
        inclusive["inputs"][0],
        {"name": f"{prefix}predicted_class", "type": "real", "description": "NN class, -1 outside the gate"},
        {"name": f"{prefix}predicted_max_value", "type": "real", "description": "maximum NN score"},
        *inclusive["inputs"][1:],
    ]
    data, inclusive_data = correction["data"], inclusive["data"]
    keys = [item["key"] for item in inclusive_data["content"]]
    for index, item in enumerate(data["content"]):
        item["value"] = _process_node(inclusive_data["content"][index]["value"], prefix, index, model_index)
    nominal = next(
        (i for i, key in enumerate(keys) if key in ("nominal", f"{inclusive['name']}nominal")), len(keys)
    )
    data["default"] = _process_node(inclusive_data["default"], prefix, nominal, model_index)
    return correction


def make(source: Path, target: Path, prefixes=PREFIXES, scopes=SCOPES) -> Path:
    """Copy the inclusive payloads of ``scopes`` from ``source`` to ``target`` and write the NN fraction file of every
    model of ``prefixes`` next to them."""
    source, target = Path(source), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    for scope in scopes:
        for kind in ("fake_factors", "FF_corrections"):
            shutil.copyfile(source / f"{kind}_{scope}.json.gz", target / f"{kind}_{scope}.json.gz")
        with gzip.open(source / f"fake_factors_{scope}.json.gz", "rt") as handle:
            by_name = {c["name"]: c for c in json.load(handle)["corrections"]}
        for model_index, prefix in enumerate(prefixes):
            payload = {
                "schema_version": 2,
                "description": f"synthetic NN fractions of {prefix} in {scope} (tests)",
                "corrections": [
                    model_fractions(by_name[f"process_fractions{suffix}"], prefix, model_index)
                    for suffix in LEG_SUFFIXES[scope]
                ],
            }
            with gzip.open(target / f"fractions_{prefix}{scope}.json.gz", "wt") as handle:
                json.dump(payload, handle)
    return target


if __name__ == "__main__":
    print(make(Path(sys.argv[1]), Path(sys.argv[2]), tuple(sys.argv[3:]) or PREFIXES))
