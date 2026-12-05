"""Fake-factor producers of one leg, built from its payload description.

``ff_payloads`` reads the corrections of a leg (processes, inputs in payload
order, syst keys); this module turns them into CROWN producers: one
``BuildFloatVector`` per correction, the raw fake factor (fractions and fake
factors only) and the corrected one (times DR->SR and closure corrections),
both ``fakefactors::xyh::FakeFactor`` summed over the processes of the payload
(QCD + ttbar or QCD + W + ttbar, v7 spec C15).

A leg with the fractions of an NN model (``FakeFactorLeg.nn_prefix``, the column
prefix of the model, ``ff_payloads.read_nn_legs``) gives a second set of these
producers: its config parameters, input vectors, producer names and outputs
carry the prefix in front (``<prefix>fake_factor``, ``<prefix>ff_qcd_name``,
...), its fractions are read from the NN fraction file of the model (parameter
``<prefix>ff_fraction_file``) and binned in the class and the maximum score of
the model, the columns of the NN classifier friend.
"""
from typing import Dict, List, NamedTuple, Tuple

from code_generation.producer import Producer
from code_generation.quantity import Quantity

from ..ff_payloads import FakeFactorCorrection, FakeFactorLeg, nn_columns
from ..quantities import output as q

# Leg -> prefix of its config parameters and input-vector quantities.
LEG_PREFIXES = {"lt": "ff_", "leading": "ff_1_", "subleading": "ff_2_"}
# Leg -> (raw, corrected) fake-factor outputs.
LEG_OUTPUTS = {
    "lt": (q.fake_factor_raw, q.fake_factor),
    "leading": (q.fake_factor_1_raw, q.fake_factor_1),
    "subleading": (q.fake_factor_2_raw, q.fake_factor_2),
}


class _Wiring(NamedTuple):
    name: str  # parameter holding the correction name
    variation: str  # parameter holding the syst key
    input: str  # input-vector quantity


# Role (ff_payloads.ROLES) -> names without the leg prefix.
ROLE_WIRING = {
    "ff_qcd": _Wiring("qcd_name", "qcd_variation", "input_qcd"),
    "ff_wjets": _Wiring("wjets_name", "wjets_variation", "input_wjets"),
    "ff_ttbar": _Wiring("tt_name", "tt_variation", "input_tt"),
    "fractions": _Wiring("fraction_name", "fraction_variation", "input_fraction"),
    "dr_sr_qcd": _Wiring(
        "corr_dr_sr_qcd_name", "dr_sr_corr_qcd_variation", "corr_dr_sr_input_qcd"
    ),
    "dr_sr_wjets": _Wiring(
        "corr_dr_sr_wjets_name", "dr_sr_corr_wjets_variation", "corr_dr_sr_input_wjets"
    ),
    "closure_qcd": _Wiring(
        "corr_closure_qcd_name", "closure_corr_qcd_variation", "corr_closure_input_qcd"
    ),
    "closure_wjets": _Wiring(
        "corr_closure_wjets_name",
        "closure_corr_wjets_variation",
        "corr_closure_input_wjets",
    ),
    "closure_ttbar": _Wiring(
        "corr_closure_tt_name", "closure_corr_tt_variation", "corr_closure_input_tt"
    ),
}
# The roles of the raw fake factor; the others are corrections.
RAW_ROLES = ("ff_qcd", "ff_wjets", "ff_ttbar", "fractions")

BUILD_FLOAT_VECTOR_CALL = """
    fakefactors::BuildFloatVector(
        {df},
        {output},
        {vec_open}{input}{vec_close}
    )
    """


class FakeFactorProducers(NamedTuple):
    inputs: List[Producer]
    raw: Producer
    corrected: Producer


def fake_factor_producers(scope: str, leg: FakeFactorLeg) -> FakeFactorProducers:
    """The input-vector, raw and corrected fake-factor producers of ``leg``."""
    fake_factors = list(leg.fake_factors)
    corrections = list(leg.process_corrections)
    raw_output, corrected_output = leg_outputs(leg)
    label = leg.nn_prefix + leg.name
    return FakeFactorProducers(
        inputs=[
            Producer(
                name=f"FakeFactorInput_{label}_{c.role}",
                call=BUILD_FLOAT_VECTOR_CALL,
                input=[_payload_input(name, c, leg.nn_prefix) for name in c.inputs],
                output=[_input_vector(leg, c)],
                scopes=[scope],
            )
            for c in leg.corrections
        ],
        raw=Producer(
            name=f"RawFakeFactor_{label}",
            call=_call(leg, fake_factors, []),
            input=[_input_vector(leg, c) for c in [leg.fractions, *fake_factors]],
            output=[raw_output],
            scopes=[scope],
        ),
        corrected=Producer(
            name=f"FakeFactor_{label}",
            call=_call(leg, fake_factors, corrections),
            input=[
                _input_vector(leg, c)
                for c in [leg.fractions, *fake_factors, *corrections]
            ],
            output=[corrected_output],
            scopes=[scope],
        ),
    )


def leg_parameters(leg: FakeFactorLeg) -> Dict[str, str]:
    """Correction names and the nominal variation of every correction of ``leg``."""
    parameters = {}
    for c in leg.corrections:
        parameters[_parameter(leg, c, "name")] = c.name
        parameters[_parameter(leg, c, "variation")] = "nominal"
    return parameters


def variation_parameter(leg: FakeFactorLeg, correction: FakeFactorCorrection) -> str:
    return _parameter(leg, correction, "variation")


def fraction_file_parameter(prefix: str) -> str:
    """The parameter holding the NN fraction file of the model with column prefix ``prefix``."""
    return f"{prefix}ff_fraction_file"


def leg_outputs(leg: FakeFactorLeg) -> Tuple[Quantity, Quantity]:
    """The (raw, corrected) fake-factor outputs of ``leg``: those of ``LEG_OUTPUTS``,
    with the column prefix of its NN model in front."""
    if not leg.nn_prefix:
        return LEG_OUTPUTS[leg.name]
    return tuple(
        q.nn_fake_factor_quantity(leg.nn_prefix + output.name)
        for output in LEG_OUTPUTS[leg.name]
    )


def _parameter(leg: FakeFactorLeg, correction: FakeFactorCorrection, kind: str) -> str:
    return leg.nn_prefix + LEG_PREFIXES[leg.name] + getattr(ROLE_WIRING[correction.role], kind)


def _input_vector(leg: FakeFactorLeg, correction: FakeFactorCorrection) -> Quantity:
    name = LEG_PREFIXES[leg.name] + ROLE_WIRING[correction.role].input
    if leg.nn_prefix:
        return q.nn_fake_factor_quantity(leg.nn_prefix + name)
    return getattr(q, name)


def _payload_input(name: str, correction: FakeFactorCorrection, nn_prefix: str = "") -> Quantity:
    """The quantity of ``quantities/output.py`` whose branch name is ``name``; the
    class and the maximum score of the NN model of a leg with NN fractions are the
    quantities of the NN classifier friend (``q.classifier_quantity``), whose
    quantities map supplies them and their shifts."""
    if nn_prefix and name in nn_columns(nn_prefix):
        return q.classifier_quantity(name)
    matches = {
        id(value): value
        for value in vars(q).values()
        if isinstance(value, Quantity) and value.name == name
    }
    if len(matches) != 1:
        raise ValueError(
            f"input '{name}' of correction '{correction.name}' in "
            f"'{correction.file}' matches {len(matches)} quantities in "
            "quantities/output.py, expected exactly one"
        )
    return next(iter(matches.values()))


def _call(leg: FakeFactorLeg, fake_factors, corrections) -> str:
    """C++ call of ``fakefactors::xyh::FakeFactor``: the processes of ``leg``
    with their ``fake_factors`` and ``corrections`` (none for the raw fake
    factor); the inputs come in the order fractions, fake factors, corrections.
    A leg with NN fractions passes the NN fraction file of its model.
    """

    def parameters(of, kind):
        return _cpp_list(f'"{{{_parameter(leg, c, kind)}}}"' for c in of)

    processes = _cpp_list(f'"{process}"' for process in leg.processes)
    corr_processes = _cpp_list(f'"{c.process}"' for c in corrections)
    corr_compound = _cpp_list(str(int(c.compound)) for c in corrections)
    fractions = leg.fractions
    fraction_file = (
        f'\n        "{{{fraction_file_parameter(leg.nn_prefix)}}}",' if leg.nn_prefix else ""
    )
    return f"""
    fakefactors::xyh::FakeFactor(
        {{df}},
        correctionManager,
        {{output}},
        {{input_vec}},
        {processes},
        "{{ff_file}}",
        {parameters(fake_factors, "name")},{fraction_file}
        "{{{_parameter(leg, fractions, "name")}}}",
        "{'{ff_corr_file}' if corrections else ''}",
        {parameters(corrections, "name")},
        {corr_processes},
        {corr_compound},
        {parameters(fake_factors, "variation")},
        "{{{_parameter(leg, fractions, "variation")}}}",
        {parameters(corrections, "variation")}
    )
    """


def _cpp_list(items) -> str:
    """A C++ braced list in a producer call (braces are format fields there)."""
    return "{vec_open}" + ", ".join(items) + "{vec_close}"
