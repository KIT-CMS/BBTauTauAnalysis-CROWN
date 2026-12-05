"""Shared bodies of the friend-tree configurations (FastMTT, kinematic fit, fake factors, NN classifier)."""
from __future__ import annotations
import os
from typing import Dict, List, Sequence, Tuple, Union

from code_generation.friend_trees import FriendTreeConfiguration
from code_generation.systematics import SystematicShift

from . import ff_payloads, nn_gate, nn_payloads
from .producers import fakefactors, sm_nn

FRIEND_SCOPES = ["mt", "et", "tt"]
ANALYSIS_DIR = os.path.dirname(os.path.abspath(__file__))


def build_friend_config(
    producers: list,
    outputs: list,
    era: str,
    sample: str,
    scopes: List[str],
    shifts: List[str],
    available_sample_types: List[str],
    available_eras: List[str],
    available_scopes: List[str],
    quantities_map: Union[str, None] = None,
):
    configuration = FriendTreeConfiguration(
        era,
        sample,
        scopes,
        shifts,
        available_sample_types,
        available_eras,
        available_scopes,
        quantities_map,
    )
    configuration.add_producers(FRIEND_SCOPES, producers)
    configuration.add_outputs(FRIEND_SCOPES, outputs)
    return _finish(configuration)


def build_fake_factor_friend(
    payload_dir: str,
    era: str,
    sample: str,
    scopes: List[str],
    shifts: List[str],
    available_sample_types: List[str],
    available_eras: List[str],
    available_scopes: List[str],
    quantities_map: Union[str, None] = None,
    processes: Union[Tuple[str, ...], None] = None,
    nn_models: Sequence[str] = (),
):
    """Fake-factor friend whose inputs and shifts are read from the payloads.

    ``payload_dir`` is relative to the analysis directory, where the payloads
    are read now and from where they are installed next to the executable.
    A friend has a single scope; only that scope's two payload files are read.
    With ``processes``, every leg of the payload must sum exactly these processes
    (in ``ff_payloads.PROCESS_ORDER``), so that the friend of one variant cannot
    be built from the payload of the other.

    Every column prefix of ``nn_models`` (models of the NN classifier friend)
    adds a second set of fake factors that differs from the inclusive one only
    in the fractions, those of ``fractions_<prefix><ch>.json.gz`` in
    ``payload_dir`` (``ff_payloads.read_nn_legs``), binned in the class and the
    maximum score of the model; its outputs are the inclusive ones with the
    prefix in front. The NN columns come from the quantities map of the NN
    classifier friend, which the friend then requires. Without ``nn_models``
    the friend is the inclusive one alone.
    """
    configuration = FriendTreeConfiguration(
        era,
        sample,
        scopes,
        shifts,
        available_sample_types,
        available_eras,
        available_scopes,
        quantities_map,
    )
    (scope,) = scopes
    nn_models = tuple(nn_models)
    ff_payloads.check_nn_prefixes(nn_models)
    directory = os.path.join(ANALYSIS_DIR, payload_dir)
    legs = ff_payloads.read_legs(directory, scope)
    for leg in legs:
        if processes is not None and tuple(leg.processes) != tuple(processes):
            raise ValueError(
                f"Fake-factor payload {payload_dir} sums {list(leg.processes)} in the "
                f"{leg.name} leg of {scope}, this friend expects {list(processes)}."
            )
    # the inclusive legs, then those of every NN model
    sets = [("", legs)] + [
        (prefix, ff_payloads.read_nn_legs(directory, scope, prefix, legs))
        for prefix in nn_models
    ]
    files = ff_payloads.payload_files(payload_dir, scope, nn_models)
    configuration.add_config_parameters(
        [scope],
        {"ff_file": files["fake_factors"], "ff_corr_file": files["FF_corrections"]},
    )
    shifts: Dict[str, Tuple[dict, list]] = {}
    for prefix, set_legs in sets:
        if prefix:
            fraction_file = files[ff_payloads.nn_fractions_kind(prefix)]
            configuration.add_config_parameters(
                [scope], {fakefactors.fraction_file_parameter(prefix): fraction_file}
            )
        for leg in set_legs:
            producers = fakefactors.fake_factor_producers(scope, leg)
            configuration.add_config_parameters([scope], fakefactors.leg_parameters(leg))
            configuration.add_producers(
                [scope], [*producers.inputs, producers.raw, producers.corrected]
            )
            configuration.add_outputs(
                [scope], [*producers.raw.output, *producers.corrected.output]
            )
            _collect_fake_factor_shifts(shifts, leg, producers)
    _add_fake_factor_shifts(configuration, scope, shifts)
    return _finish(configuration)


def _collect_fake_factor_shifts(shifts, leg, producers) -> None:
    """Add the shifts of ``leg`` to ``shifts`` (shift name -> variation parameters, producers):
    one shift per selected syst key; corrections do not act on the raw fake factor. A name
    that several sets of fake factors share (the inclusive one and those of the NN models)
    gathers the variation parameter and the producers of every set."""
    for correction in leg.corrections:
        if correction.role in fakefactors.RAW_ROLES:
            targets = [producers.raw, producers.corrected]
        else:
            targets = [producers.corrected]
        parameter = fakefactors.variation_parameter(leg, correction)
        for key in correction.shift_keys:
            parameters, affected = shifts.setdefault(ff_payloads.shift_name(key), ({}, []))
            parameters[parameter] = key
            affected += [p for p in targets if not any(p is a for a in affected)]


def _add_fake_factor_shifts(configuration, scope, shifts) -> None:
    """One shift per name of ``shifts``, in the order of their first syst key."""
    for name, (parameters, affected) in shifts.items():
        configuration.add_shift(
            SystematicShift(
                name=name,
                shift_config={(scope,): parameters},
                producers={(scope,): affected},
            )
        )


def build_nn_classifier_friend(
    models: Sequence[nn_payloads.NNModel],
    era: str,
    sample: str,
    scopes: List[str],
    shifts: List[str],
    available_sample_types: List[str],
    available_eras: List[str],
    available_scopes: List[str],
    quantities_map: Union[str, None] = None,
):
    """NN classifier friend (nn spec 3.4): the scores of every model of ``models`` inside the gate.

    The manifest of every model for the era and the scope is read and checked now (``nn_payloads``); its inputs
    are columns of the main n-tuple or of the friends in the quantities maps (the FastMTT friend for
    ``m/pt/eta/phi_fastmtt``), whose absence fails the configuration, or constants of the manifest (such as
    ``era_index`` and ``channel_index`` of a model of all eras and scopes). Every model writes its columns with its
    own prefix; outside the gate (``nn_gate``) every column is -1.
    """
    (scope,) = scopes
    if scope not in FRIEND_SCOPES:
        raise ValueError(f"The NN classifier friend runs in {FRIEND_SCOPES}, not in {scope}.")
    configuration = FriendTreeConfiguration(
        era,
        sample,
        scopes,
        shifts,
        available_sample_types,
        available_eras,
        available_scopes,
        quantities_map,
    )
    if not models:
        raise ValueError("The NN classifier friend has no model: list the models of the production in MODELS.")
    prefixes = [model.prefix for model in models]
    for prefix in prefixes:
        if not prefix.endswith("_") or not prefix[:-1].isidentifier() or prefixes.count(prefix) > 1:
            raise ValueError(f"NN classifier column prefixes {prefixes}: each must be unique, a name ending in '_'.")
    expression, columns = nn_gate.cpp_expression(nn_gate.skim_cuts(scope, era))
    configuration.add_config_parameters([scope], {"nn_gate_expression": expression})
    producers, outputs = [sm_nn.gate_producer(scope, columns)], []
    for model in models:
        payload = nn_payloads.read_payload(ANALYSIS_DIR, model.payload, era, scope)
        classifier = sm_nn.classifier_producers(scope, model.prefix, payload)
        configuration.add_config_parameters([scope], sm_nn.classifier_parameters(model.prefix, payload))
        producers += [*classifier.constants, classifier.inputs, classifier.scores, classifier.outputs]
        outputs += classifier.outputs.output
    configuration.add_producers([scope], producers)
    configuration.add_outputs([scope], outputs)
    return _finish(configuration)


def _finish(configuration: FriendTreeConfiguration):
    configuration.optimize()
    configuration.validate()
    configuration.report()
    return configuration.expanded_configuration()
