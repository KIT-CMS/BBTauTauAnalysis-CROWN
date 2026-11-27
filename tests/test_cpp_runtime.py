"""C++ fixtures of the analysis addons, compiled against ROOT and correctionlib.

Skipped without a toolchain (root-config, g++, correctionlib with headers, spdlog).
Both the LCG view and the CROWN container work: correctionlib and spdlog are looked
up next to root-config when the Python module ships no headers, and fmt is used
header-only because LCG's spdlog bundles fmt v11.
"""

import functools
import gzip
import json
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys

import pytest

from analysis_configurations.bbtautau import ff_payloads
from analysis_configurations.bbtautau.constants import ERAS_RUN2
from analysis_configurations.bbtautau.tests.helpers import build

ANALYSIS = Path(__file__).resolve().parents[1]
CROWN = ANALYSIS.parents[1]
CPP, ADDONS, FIXTURES = (
    ANALYSIS / "tests/cpp",
    ANALYSIS / "cpp_addons",
    ANALYSIS / "tests/fixtures",
)
CORRECTION_MANAGER = CROWN / "src/utility/CorrectionManager.cxx"
# the implementation of the core Logger (in the header before CROWN#414)
LOGGER = CROWN / "src/utility/Logger.cxx"
EGM_ROOT = Path("/cvmfs/cms-griddata.cern.ch/cat/metadata/EGM")
# The pinned official EGM payloads of the category layouts the reconstruction
# weight handles: Run 2 UL (split at 20 GeV, every era), Run 3 (splits at 20 and
# 75 GeV), and the 2023 payloads that take phi as a further input.
ELECTRON_RECO_PAYLOADS = {
    **{
        era: (f"Run2-{era}-UL-NanoAODv15/2025-12-05", "UL-Electron-ID-SF")
        for era in ("2016preVFP", "2016postVFP", "2017", "2018")
    },
    "2022Re-recoBCD": (
        "Run3-22CDSep23-Summer22-NanoAODv12/2025-12-15",
        "Electron-ID-SF",
    ),
    "2023PromptC": ("Run3-23CSep23-Summer23-NanoAODv12/2025-12-15", "Electron-ID-SF"),
}
RUN2_ERAS = tuple(ERAS_RUN2)
# The Tau Embedding group's lepton payloads of the embedding SFs per era
EMBEDDING_PAYLOADS = {
    era: [CROWN / f"data/embedding/{flavour}_{era}UL.json.gz" for flavour in ("muon", "electron")]
    for era in RUN2_ERAS
}


def toolchain():
    root_config, compiler = shutil.which("root-config"), shutil.which("g++")
    if not root_config or not compiler:
        pytest.skip("ROOT and a C++ compiler are required")
    view = Path(root_config).parent.parent
    try:
        import correctionlib

        corr = Path(correctionlib.__file__).parent
    except ImportError:
        corr = view
    if not (corr / "include/correction.h").is_file():
        corr = view  # LCG separates the Python module from the C++ installation
    if not (corr / "lib/libcorrectionlib.so").is_file():
        pytest.skip("correctionlib headers and library are required")
    candidates = [view / "include", *CROWN.glob("build*/include")]
    spdlog = next((d for d in candidates if (d / "spdlog").is_dir()), None)
    if spdlog is None:
        pytest.skip("spdlog headers are required")
    flags = subprocess.check_output(
        [root_config, "--cflags", "--libs"], text=True
    ).split()
    return compiler, flags, corr, spdlog


def onnxruntime_flags():
    """Include and link flags of the ONNX Runtime C++ API next to root-config (LCG view:
    include/onnxruntime and lib64; CROWN container: include/onnxruntime/core/session and lib)."""
    root_config = shutil.which("root-config")
    if not root_config:
        pytest.skip("ROOT and a C++ compiler are required")
    view = Path(root_config).parent.parent
    headers = [view / "include/onnxruntime", view / "include/onnxruntime/core/session"]
    header = next((d for d in headers if (d / "onnxruntime_cxx_api.h").is_file()), None)
    library = next((d for d in (view / "lib64", view / "lib") if (d / "libonnxruntime.so").is_file()), None)
    if header is None or library is None:
        pytest.skip("the ONNX Runtime C++ API is required")
    return [f"-I{header}", f"-L{library}", "-lonnxruntime", f"-Wl,-rpath,{library}"]


def compile_fixture(directory, name, sources, defines=(), correctionlib=False, libraries=()):
    compiler, flags, corr, spdlog = toolchain()
    sources = list(sources)
    if LOGGER.is_file() and LOGGER not in sources:
        sources.append(LOGGER)
    includes = [ADDONS / "include", CROWN / "include", spdlog, corr / "include"]
    command = [
        compiler,
        "-std=c++17",
        "-DFMT_HEADER_ONLY",
        *defines,
        *map(str, sources),
    ]
    command += [f"-I{d}" for d in includes] + flags
    if correctionlib:
        command += [
            str(corr / "lib/libcorrectionlib.so"),
            f"-Wl,-rpath,{corr / 'lib'}",
            "-lz",
            "-lpthread",
        ]
    command += list(libraries)
    binary = Path(directory) / name
    result = subprocess.run(
        [*command, "-o", str(binary)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return binary


@pytest.fixture(scope="module")
def electron_reco_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("electron_reco"),
        "electron_reco",
        [
            CPP / "test_control_electron_reco.cxx",
            CROWN / "src/electrons.cxx",
            CORRECTION_MANAGER,
        ],
        correctionlib=True,
    )


@pytest.mark.parametrize("era", sorted(ELECTRON_RECO_PAYLOADS))
def test_electron_reco_official_payload_pt_categories(electron_reco_binary, era):
    folder, cset = ELECTRON_RECO_PAYLOADS[era]
    payload = EGM_ROOT / folder / "electron.json.gz"
    if not payload.is_file():
        pytest.skip("Pinned official EGM payload requires CVMFS")
    subprocess.run([str(electron_reco_binary), str(payload), cset, era], check=True)


@pytest.fixture(scope="module")
def embedding_iso_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("embedding_iso_binned"),
        "embedding_iso_binned",
        [
            CPP / "test_embedding_iso_binned.cxx",
            ADDONS / "src/embedding_iso.cxx",
            CORRECTION_MANAGER,
        ],
        correctionlib=True,
    )


@pytest.mark.parametrize("era", RUN2_ERAS)
def test_embedding_iso_binned_sf_follows_the_iso_bin_and_eta_convention(
    embedding_iso_binary, era
):
    """The iso-binned embedding SF takes the correction of the lepton's iso bin and
    evaluates muons with |eta| and electrons with signed eta, like the core
    functions, in the payloads of every Run-2 era."""
    payloads = EMBEDDING_PAYLOADS[era]
    if not all(payload.is_file() for payload in payloads):
        pytest.skip("The CROWN data/embedding payloads are required")
    subprocess.run([str(embedding_iso_binary), *map(str, payloads)], check=True)


@pytest.fixture(scope="module")
def pog_muon_trigger_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("pog_muon_trigger_sf"),
        "pog_muon_trigger_sf",
        [
            CPP / "test_pog_muon_trigger_sf.cxx",
            ADDONS / "src/pog_muon_trigger_sf.cxx",
            CORRECTION_MANAGER,
        ],
        correctionlib=True,
    )


@pytest.mark.parametrize("era", RUN2_ERAS)
def test_pog_muon_trigger_sf_clamped_to_the_payload_range(pog_muon_trigger_binary, era):
    """The POG single-muon trigger SF of MC (v7 decision 2026-10-18) is the
    payload value at the muon inside the range of the era's muon_Z correction,
    and the value at the clamped (pT, |eta|) below its lowest pT edge (2016:
    the IsoMu22 family from 24 GeV, payload from 26 GeV) and from |eta| 2.4 on,
    where the payload (flow "error") throws; times the extrapolation factor."""
    params = build("sm_config", "ttbar", era=era).config_parameters["mt"]["nominal"]
    payload = Path(params["muon_sf_file"])
    if not payload.is_file():
        pytest.skip("The MUO payloads on /cvmfs are required")
    (entry,) = params["singlemuon_trigger_sf_mc"]
    correction = entry["mc_trigger_sf"]
    min_pt, max_abs_eta = entry["mc_trigger_sf_min_pt"], entry["mc_trigger_sf_max_abs_eta"]
    subprocess.run(
        [str(pog_muon_trigger_binary), str(payload), correction, str(min_pt), str(max_abs_eta)],
        check=True,
    )


def test_strict_upart_btag_weight_consumer(tmp_path):
    """Synthetic SF/efficiency payloads (gitignored, regenerated here) drive the
    strict multi-WP consumer through its throw and weight cases."""
    subprocess.run(
        [sys.executable, str(FIXTURES / "make_btag_sf_strict_fixtures.py")],
        check=True,
        capture_output=True,
    )
    binary = compile_fixture(
        tmp_path,
        "btag_sf_strict",
        [
            CPP / "test_btag_sf_strict.cxx",
            ADDONS / "src/btag_sf_strict.cxx",
            CORRECTION_MANAGER,
        ],
        defines=[
            f'-DBTAG_FIXTURE_SF="{FIXTURES / "btag_sf_strict_sf.json"}"',
            f'-DBTAG_FIXTURE_EFF="{FIXTURES / "btag_sf_strict_eff.json"}"',
        ],
        correctionlib=True,
    )
    subprocess.run([str(binary)], check=True)


def test_hem_veto_flag(tmp_path):
    """C20: the 2018 HEM flag at the region edges (eta, phi, pT), with the
    TightLeptonVeto ID, from run 319077 on in data and embedding, and for the
    luminosity fraction of these runs in MC (deterministic per event)."""
    binary = compile_fixture(
        tmp_path,
        "hem_veto",
        [CPP / "test_hem_veto.cxx", ADDONS / "src/hem_veto.cxx"],
    )
    subprocess.run([str(binary)], check=True)


def test_checked_met_covariance(tmp_path):
    """The Run-2 v15 MET covariance: the PuppiMET matrix if finite, positive
    definite and within sumEt^2, else the PF MET matrix, else a diagonal one;
    metcov_source records the choice."""
    binary = compile_fixture(
        tmp_path,
        "met_covariance",
        [CPP / "test_met_covariance.cxx", ADDONS / "src/met_covariance.cxx"],
    )
    subprocess.run([str(binary)], check=True)


@pytest.fixture(scope="module")
def electron_supercluster_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("electron_supercluster"),
        "electron_supercluster",
        [
            CPP / "test_electron_supercluster_eta.cxx",
            CROWN / "src/electrons.cxx",
            CORRECTION_MANAGER,
        ],
        correctionlib=True,
    )


@pytest.mark.parametrize("era", ["2016preVFP", "2016postVFP", "2017", "2018"])
def test_electron_sfs_at_the_supercluster_eta(electron_supercluster_binary, era):
    """C22: an electron with eta just below 1.444 (1.566) and supercluster eta just
    above takes the ID and reco SF of the bin above, in the official EGM payload of
    every era."""
    folder, cset = ELECTRON_RECO_PAYLOADS[era]
    payload = EGM_ROOT / folder / "electron.json.gz"
    if not payload.is_file():
        pytest.skip("Pinned official EGM payload requires CVMFS")
    subprocess.run(
        [str(electron_supercluster_binary), str(payload), cset, era, "wp90iso"], check=True
    )


def test_sm_hh_kinfit_compiles_and_converges(tmp_path):
    binary = compile_fixture(
        tmp_path,
        "sm_hh_kinfit",
        [
            CPP / "test_sm_hh_kinfit.cxx",
            ADDONS / "src/hhkinfit.cxx",
            ADDONS / "src/HHKinFit/YHKinFitMaster.cxx",
            ADDONS / "src/HHKinFit/PSFit.cxx",
        ],
    )
    subprocess.run([str(binary)], check=True)


def test_fastmtt_producer_passes_leptonic_decay_types(tmp_path):
    """The core quantities::FastMtt behind the FastMTT friends hands a light
    lepton to FastMTT as a leptonic tau decay, in mt, et and em."""
    binary = compile_fixture(
        tmp_path,
        "fastmtt_decay_types",
        [
            CPP / "test_fastmtt_decay_types.cxx",
            CROWN / "src/quantities.cxx",
            *sorted((CROWN / "src/SVFit").glob("*.cxx")),
        ],
    )
    subprocess.run([str(binary)], check=True)


@pytest.fixture(scope="module")
def jer_smearing_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("jer_smearing"),
        "jer_smearing",
        [CPP / "test_jer_smearing.cxx", ADDONS / "src/jets.cxx", CORRECTION_MANAGER],
        correctionlib=True,
    )


def jec_settings(era):
    """The JME payload, JER and JES tags the SM configuration of ``era`` evaluates."""
    from analysis_configurations.bbtautau.tests.helpers import build

    nominal = build("sm_config", "ttbar", era=era).config_parameters["global"]["nominal"]
    return nominal["ak4jet_jec_file"], nominal["ak4jet_jer_tag"], nominal["ak4jet_jes_tag_mc"]


# reapply_jes: 1 is the production setting, 0 takes the input pt as JES-corrected
@pytest.mark.parametrize("era", RUN2_ERAS)
@pytest.mark.parametrize("reapply_jes", ["1", "0"])
def test_jer_hybrid_smearing_matches_gen_jets_and_draws_per_jet(
    jer_smearing_binary, reapply_jes, era
):
    """The JEC chain scales gen-matched jets with the closest passing gen jet,
    draws one independent standard-normal number per unmatched jet, which
    neither the matching of other jets nor the JER variation changes, and the
    HEM variation scales every tight-ID jet in the HEM region; a JER variation
    restricted to one of the six regions of the configuration (v8 spec C33)
    varies the jets of its region like the inclusive variation and leaves every
    other jet at its nominal pt; a JES source shifts a jet with its signed
    payload value, several sources add in quadrature, and a jet beyond the
    eta range of the JES payload (flow value -999) is not shifted; with the
    pinned JME payload and tags of every Run-2 era."""
    from analysis_configurations.bbtautau.variations.jec import JER_REGIONS

    payload, jer_tag, jes_tag = jec_settings(era)
    if not Path(payload).is_file():
        pytest.skip("Pinned official JME payload requires CVMFS")
    subprocess.run(
        [str(jer_smearing_binary), payload, reapply_jes, jer_tag, jes_tag, era, *JER_REGIONS.values()],
        check=True,
    )


@pytest.fixture(scope="module")
def energy_scale_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("energy_scale"),
        "energy_scale",
        [CPP / "test_energy_scale.cxx", ADDONS / "src/energy_scale.cxx"],
    )


def cpp_numbers(text):
    """The numbers of a C++ list body written by helpers.cpp_list."""
    return [number.strip() for number in text.split(",")]


def scale_pt_arguments(config, scope, prefix):
    """The arguments of tests/cpp/test_energy_scale.cxx for the scope-level energy scale of
    ``config``: the |eta| edges, and the factors of the nominal and of every shift."""
    nominal = config.config_parameters[scope]["nominal"]
    edges = cpp_numbers(nominal[f"{prefix}_es_abs_eta_edges"])
    variations = [nominal[f"{prefix}_es_scale_factors"]] + [
        change[f"{prefix}_es_scale_factors"]
        for change in config.shifts[scope].values()
        if f"{prefix}_es_scale_factors" in change
    ]
    arguments = [str(len(edges)), *edges, str(len(variations))]
    for factors in variations:
        factors = cpp_numbers(factors)
        assert len(factors) == len(edges)
        arguments += factors
    return arguments, len(variations) - 1


@pytest.mark.parametrize("scope,pairs", [("mt", 2), ("em", 3)])
def test_muon_energy_scale_scales_the_muons_of_a_region(energy_scale_binary, scope, pairs):
    """The scope-level muon pT scale (v8 spec C37) with the edges and factors of the
    configuration: the nominal factors return the input pT bit for bit, and every shift
    scales the muons of its |eta| region only."""
    config = build("sm_config", "ttbar", era="2018", scopes=(scope,), shifts=("CMS_scale_m",))
    arguments, shifts = scale_pt_arguments(config, scope, "muon")
    assert shifts == 2 * pairs
    subprocess.run([str(energy_scale_binary), *arguments], check=True)


@pytest.mark.parametrize("era", RUN2_ERAS)
def test_embedding_electron_energy_scale_scales_the_electrons_of_a_region(energy_scale_binary, era):
    """The scope-level electron pT scale of the et embedding (v8 spec C32) with the edges and
    factors of the configuration: nominal bit for bit, barrel and endcap shifted alone."""
    config = build("sm_config", "embedding", era=era, scopes=("et",), shifts=("CMS_scale_e_",))
    arguments, shifts = scale_pt_arguments(config, "et", "electron")
    assert shifts == 4
    subprocess.run([str(energy_scale_binary), *arguments], check=True)


@pytest.fixture(scope="module")
def tau_trigger_sf_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("tau_trigger_sf"),
        "tau_trigger_sf",
        [CPP / "test_tau_trigger_sf.cxx", ADDONS / "src/tau_trigger_sf.cxx", CORRECTION_MANAGER],
        correctionlib=True,
    )


@pytest.mark.parametrize("era", RUN2_ERAS)
def test_tau_trigger_sf_per_decay_mode(tau_trigger_sf_binary, era):
    """The di-tau trigger SF of the SM analysis (v8 spec C39) on the pinned TAU payload of
    the era: "nom", "up" and "down" are the correction at the tau as the core function
    evaluates it, and "<up|down>_dm<DM>" varies the taus of one decay mode only."""
    nominal = build("sm_config", "ttbar", era=era, scopes=("tt",)).config_parameters["tt"]["nominal"]
    payload = Path(nominal["tau_trigger_sf_file"])
    if not payload.is_file():
        pytest.skip("Pinned official TAU payload requires CVMFS")
    triggers = {entry["tt_trigger_leg1_sf_name"] for entry in nominal["double_tautau_trigger_leg1_sf"]}
    triggers |= {entry["tt_trigger_leg2_sf_name"] for entry in nominal["double_tautau_trigger_leg2_sf"]}
    (trigger,) = triggers
    subprocess.run(
        [str(tau_trigger_sf_binary), str(payload), nominal["tau_trigger_cset_name"], trigger, "Medium"],
        check=True,
    )


@pytest.fixture(scope="module")
def tau_id_high_pt_binary(tmp_path_factory):
    return compile_fixture(
        tmp_path_factory.mktemp("tau_id_high_pt"),
        "tau_id_high_pt",
        [CPP / "test_tau_id_high_pt.cxx", ADDONS / "src/tau_id_high_pt.cxx", CORRECTION_MANAGER],
        correctionlib=True,
    )


@pytest.mark.parametrize("scope", ["et", "mt", "tt"])
@pytest.mark.parametrize("era", RUN2_ERAS)
def test_tau_id_vs_jet_pt_binned_columns(tau_id_high_pt_binary, era, scope):
    """The columns of the pT-binned vsJet SF (v8 spec C40) on the pinned TAU payload of the
    era with the working points of the scope: the nominal is the correction with flag "pt",
    up and down are nom +- the quadrature sum of the four components (the payload's own
    total without the extrapolation component), and the columns are defined and finite
    below 140 GeV, for non-taus and for legs without a tau."""
    nominal = build("sm_config", "ttbar", era=era, scopes=(scope,)).config_parameters[scope]["nominal"]
    payload = Path(nominal["tau_vsjet_es_sf_file"])
    if not payload.is_file():
        pytest.skip("Pinned official TAU payload requires CVMFS")
    entries = nominal["vsjet_tau_id_sf_high_pt"]
    assert {entry["discriminator"] for entry in entries} == {"DeepTau2018v2p5VSjet"}
    for wp in sorted({entry["vsjet_wp"] for entry in entries}):
        subprocess.run(
            [
                str(tau_id_high_pt_binary), str(payload), "DeepTau2018v2p5VSjet", wp,
                nominal["tau_ides_sf_vsele_wp"],
            ],
            check=True,
        )


def test_parton_shower_weight_indices_and_checked_weight_length(tmp_path):
    """The parton shower weight (v8 spec C23): the core function reads PSWeight[0, 1, 2, 3]
    for the ISR and FSR scale times 2 and times 0.5, the order of the Run-2 v15 files, and
    xyh::theory_weights::CheckedSize in front of it stops on every other length, in the
    nominal as under a variation (and on PDF weight vectors that are not 101 or 103 long)."""
    root_config = shutil.which("root-config")
    if not root_config:
        pytest.skip("ROOT and a C++ compiler are required")
    binary = compile_fixture(
        tmp_path,
        "theory_weights",
        [
            CPP / "test_theory_weights.cxx",
            ADDONS / "src/theory_weights.cxx",
            CROWN / "src/reweighting.cxx",
            CORRECTION_MANAGER,
        ],
        correctionlib=True,
        libraries=["-lRooFit", "-lRooFitCore", "-lROOTDataFrame", "-lROOTVecOps"],
    )
    subprocess.run([str(binary)], check=True)


def test_jets_from_the_higgs_boson_decay(tmp_path):
    """xyh::genmatching::JetsFromBosonDecay (jet_from_hbb_<slot>, v8 spec C25): every last
    copy of a hard-process b quark below the boson flags its nearest jet of the collection
    within Delta R < 0.4; quarks from gluon splitting, real emissions and the quarks of
    another boson do not."""
    binary = compile_fixture(
        tmp_path,
        "hbb_jets",
        [CPP / "test_hbb_jets.cxx", ADDONS / "src/hbb_jets.cxx"],
    )
    subprocess.run([str(binary)], check=True)


def test_matched_trigger_object_quantity(tmp_path):
    """trigger::MatchedObjectQuantity (trgobj_*_2 of the tau-ID measurement): the
    nearest trigger object in Delta R with the ID and all filter bits wins, -1
    without one, on the v15 types (UShort_t IDs, ULong64_t filter bits)."""
    binary = compile_fixture(
        tmp_path,
        "trigger_matched_object",
        [CPP / "test_trigger_matched_object.cxx"],
    )
    subprocess.run([str(binary)], check=True)


# --- fake factor summed over the processes of the payload (v7 spec C15) ---------

FF_PAYLOADS = ANALYSIS / "payloads/fake_factors"
# legs whose fake factor the frozen two-process reference must reproduce bit for
# bit: (label, payload directory, scopes)
FF_REFERENCE_LEGS = [
    ("sm2018", FF_PAYLOADS / "sm/fake-factors-2026-10-09/2018", ("et", "mt", "tt")),
    ("nmssm2023postBPix", FF_PAYLOADS / "fake-factors-2026-06-10/2023postBPix", ("mt",)),
    ("nmssm2025", FF_PAYLOADS / "fake-factors-2026-09-26/2025", ("mt",)),
]
# the v7b (2026-10-19) and v7c (2026-11-24, the payloads of the shift production)
# payloads of every SM payload era: QCD + ttbar against the frozen reference,
# QCD + W + ttbar as the three-process sum in et and mt, whose tt legs (no W+jets in
# tt) are two-process again: (label, payload directory, scopes, reference)
V7B_PAYLOAD_ERAS = ("2016", "2017", "2018")
V7B_LEGS = [
    (f"sm{era}{label}", FF_PAYLOADS / f"sm/fake-factors-{date}/{era}", ("et", "mt", "tt"), True)
    for label, date in (("v7b", "2026-10-19"), ("v7c", "2026-11-24"))
    for era in V7B_PAYLOAD_ERAS
] + [
    (f"sm{era}{label}w", FF_PAYLOADS / f"sm/fake-factors-{date}-w/{era}", scopes, reference)
    for label, date in (("v7b", "2026-10-19"), ("v7c", "2026-11-24"))
    for era in V7B_PAYLOAD_ERAS
    for scopes, reference in ((("et", "mt"), False), (("tt",), True))
]


def _binning_centres(node, name, values):
    """Collect the bin centres of every binning on input ``name`` below ``node``."""
    if isinstance(node, dict):
        if node.get("nodetype") == "binning" and node.get("input") == name:
            edges = node["edges"]
            if isinstance(edges, dict):  # uniform binning
                width = (edges["high"] - edges["low"]) / edges["n"]
                edges = [edges["low"] + i * width for i in range(edges["n"] + 1)]
            values.update(0.5 * (lo + hi) for lo, hi in zip(edges, edges[1:]))
        for value in node.values():
            _binning_centres(value, name, values)
    elif isinstance(node, list):
        for value in node:
            _binning_centres(value, name, values)


def fake_factor_plan(label, payload_dir, scopes, reference):
    """Plan lines of tests/cpp/test_fake_factor_sum.cxx for the legs of
    ``scopes``: files, processes, corrections, the bin centres of every input as
    candidates, and the syst keys the friend shifts."""
    from analysis_configurations.bbtautau import ff_payloads

    lines = []
    for scope in scopes:
        payloads = {}
        for leg in ff_payloads.read_legs(str(payload_dir), scope):
            slots = [leg.fractions, *leg.fake_factors, *leg.process_corrections]
            lines += [
                f"leg {label}_{scope}_{leg.name} {int(reference)}",
                f"ff_file {leg.fractions.file}",
                f"corr_file {leg.process_corrections[0].file}",
                f"fraction {leg.fractions.name}",
            ]
            lines += [f"process {c.process} {c.name}" for c in leg.fake_factors]
            lines += [
                f"correction {c.process} {c.name} {int(c.compound)}"
                for c in leg.process_corrections
            ]
            for slot, correction in enumerate(slots):
                if correction.file not in payloads:
                    with gzip.open(correction.file, "rt") as handle:
                        payloads[correction.file] = json.load(handle)
                payload = payloads[correction.file]
                plain = {c["name"]: c for c in payload["corrections"]}
                if correction.compound:
                    (compound,) = [
                        c for c in payload["compound_corrections"]
                        if c["name"] == correction.name
                    ]
                    nodes, inputs = [plain[m] for m in compound["stack"]], compound["inputs"]
                else:
                    nodes, inputs = [plain[correction.name]], plain[correction.name]["inputs"]
                for name in [i["name"] for i in inputs if i["name"] not in ("process", "syst")]:
                    values = set()
                    _binning_centres([n["data"] for n in nodes], name, values)
                    assert values, (correction.name, name)
                    lines.append(
                        f"values {slot} {len(values)} " + " ".join(repr(v) for v in sorted(values))
                    )
                lines += [f"variation {slot} {key}" for key in correction.shift_keys]
    return lines


def test_fake_factor_sum_over_the_payload_processes(tmp_path):
    """C15: fakefactors::xyh::FakeFactor sums f_p * FF_p * corrections_p over the
    processes of the payload. On the measured two-process payloads (SM 2018 et,
    mt, tt; NMSSM 2023postBPix, 2025 mt; the v7b and v7c QCD + ttbar payloads of 2016, 2017
    and 2018 and the tt legs of their W variants) it reproduces the friend before C15 bit
    for bit, raw and corrected, nominal and with every syst key the friend
    shifts; on a QCD + W + ttbar payload (derived from SM 2018 et and mt, and the
    measured v7b and v7c ones of every era) it gives the three-process sum, with a W term. Every leg gives that sum in the
    float arithmetic of the friend (in payload order) bit for bit, which fixes
    the values of the three-process legs as well.

    The friend is built in the CROWN container with ROOT's -march=nocona, which
    has no fused multiply-add, so every product is rounded before it is summed.
    The fixture is built with -ffp-contract=off to keep that arithmetic: GCC fuses
    a * b + c in C++ wherever the target has an FMA (LCG_110's GCC 16 defaults to
    x86-64-v3), and the fused reference differs from the friend in the last bit."""
    sys.path.insert(0, str(FIXTURES))
    try:
        import make_wjets_fake_factor_payload as wjets
    finally:
        sys.path.remove(str(FIXTURES))
    reference = FF_REFERENCE_LEGS[0][1]
    wjets_dir = wjets.make(reference, tmp_path / "wjets")
    lines = []
    for label, directory, scopes in FF_REFERENCE_LEGS:
        lines += fake_factor_plan(label, directory, scopes, reference=True)
    lines += fake_factor_plan("sm2018wjets", wjets_dir, ("et", "mt"), reference=False)
    for label, directory, scopes, reference_leg in V7B_LEGS:
        lines += fake_factor_plan(label, directory, scopes, reference=reference_leg)
    plan = tmp_path / "plan.txt"
    plan.write_text("\n".join(lines) + "\n")
    binary = compile_fixture(
        tmp_path,
        "fake_factor_sum",
        [CPP / "test_fake_factor_sum.cxx", ADDONS / "src/fakefactors.cxx", CORRECTION_MANAGER],
        defines=["-O2", "-ffp-contract=off"],
        correctionlib=True,
    )
    result = subprocess.run([str(binary), str(plan)], capture_output=True, text=True)
    summary = [line for line in result.stdout.splitlines() if line.startswith(("PASS", "FAIL"))]
    assert result.returncode == 0, "\n".join(summary) + result.stderr[-3000:]
    # + per v7b and v7c payload era: et, mt, tt leading and subleading, in both variants
    legs = 8 + 2 * (3 * 4 + 3 * 4)
    assert len(summary) == legs and all(line.startswith("PASS") for line in summary), summary


# --- fake factors with the fractions of an NN model (way B) ----------------------

# the legs with synthetic NN fractions (tests/fixtures/make_ff_nn_fraction_fixtures.py) on the v7c
# payloads of the shift production: QCD + ttbar in mt and both tt legs, QCD + W + ttbar in et
NN_FRACTION_LEGS = [
    ("v7c2018", FF_PAYLOADS / "sm/fake-factors-2026-11-24/2018", ("mt", "tt")),
    ("v7c2018w", FF_PAYLOADS / "sm/fake-factors-2026-11-24-w/2018", ("et",)),
]
NN_FRACTION_PREFIX = "nn_m3abnv1_"


def _float32(value):
    """``value`` rounded to float, as the friend reads its columns."""
    return struct.unpack("f", struct.pack("f", value))[0]


def _input_candidates(correction):
    """Input column -> the bin centres of every binning on it in ``correction`` (its stack, if compound)."""
    with gzip.open(correction.file, "rt") as handle:
        payload = json.load(handle)
    plain = {c["name"]: c for c in payload["corrections"]}
    if correction.compound:
        (compound,) = [c for c in payload["compound_corrections"] if c["name"] == correction.name]
        nodes, inputs = [plain[m] for m in compound["stack"]], compound["inputs"]
    else:
        nodes, inputs = [plain[correction.name]], plain[correction.name]["inputs"]
    candidates = {}
    for raw in [i["name"] for i in inputs if i["name"] not in ("process", "syst")]:
        values = set()
        _binning_centres([n["data"] for n in nodes], raw, values)
        candidates[ff_payloads.INPUT_ALIASES.get(raw, raw)] = values
    return candidates


def nn_fraction_plan(label, payload_dir, scope, prefix, rng, rows=36):
    """Plan lines of tests/cpp/test_fake_factor_nn_fractions.cxx for the legs of ``scope`` and the NN
    fractions of ``prefix``, and per leg its label, the inclusive and NN leg, the configurations and
    the rows: every class -1 .. 4 (the score -1 outside the gate, else in its range), every other input
    one of its bin centres."""
    legs = ff_payloads.read_legs(str(payload_dir), scope)
    nn_legs = ff_payloads.read_nn_legs(str(payload_dir), scope, prefix, legs)
    class_column, score_column = ff_payloads.nn_columns(prefix)
    lines, described = [], []
    for leg, nn_leg in zip(legs, nn_legs):
        slots = [leg.fractions, *leg.fake_factors, *leg.process_corrections]
        candidates = {}
        for correction in slots:
            for column, values in _input_candidates(correction).items():
                candidates.setdefault(column, set()).update(values)
        columns = sorted(candidates) + [score_column]
        name = f"{label}_{scope}_{leg.name}"
        lines += [
            f"leg {name}",
            f"ff_file {leg.fractions.file}",
            f"corr_file {leg.process_corrections[0].file}",
            f"fraction_file {nn_leg.fractions.file}",
            f"fraction {leg.fractions.name}",
            f"class_column {class_column}",
            "columns " + " ".join(columns),
        ]
        lines += [f"process {c.process} {c.name}" for c in leg.fake_factors]
        lines += [f"correction {c.process} {c.name} {int(c.compound)}" for c in leg.process_corrections]
        lines += [f"slot {index} " + " ".join(c.inputs) for index, c in enumerate(slots)]
        lines.append("nn_fractions " + " ".join(nn_leg.fractions.inputs))
        # every fraction key (the same in both sets), and the first key of every other correction
        variations = [(0, key) for key in leg.fractions.shift_keys]
        variations += [(slot, c.shift_keys[0]) for slot, c in enumerate(slots) if slot and c.shift_keys]
        lines += [f"variation {slot} {key}" for slot, key in variations]
        configurations = [["nominal"] * len(slots)]
        for slot, key in variations:
            configurations.append(["nominal"] * len(slots))
            configurations[-1][slot] = key
        table = []
        for row in range(rows):
            cls = row % 6 - 1
            values = {column: _float32(rng.choice(sorted(candidates[column]))) for column in candidates}
            values[score_column] = -1.0 if cls < 0 else _float32(rng.uniform(0.2, 1.0))
            values[class_column] = float(cls)
            table.append(values)
            lines.append(f"row {cls} " + " ".join(repr(values[column]) for column in columns))
        described.append((name, leg, nn_leg, configurations, table))
    return lines, described


def expected_fake_factor(cset, leg, fractions, values, syst, corrected):
    """sum_p f_p * max(FF_p * prod C, 0) in double with correctionlib (``cset``: file -> CorrectionSet),
    the fractions of ``fractions``."""

    def evaluate(correction, key, head=()):
        table = cset(correction.file).compound if correction.compound else cset(correction.file)
        return table[correction.name].evaluate(*head, *[values[i] for i in correction.inputs], key)

    n_p = len(leg.processes)
    products = [evaluate(c, syst[1 + p]) for p, c in enumerate(leg.fake_factors)]
    for index, c in enumerate(leg.process_corrections if corrected else ()):
        products[leg.processes.index(c.process)] *= evaluate(c, syst[1 + n_p + index])
    return sum(
        evaluate(fractions, syst[0], (process,)) * max(products[p], 0.0)
        for p, process in enumerate(leg.processes)
    )


def test_fake_factor_with_the_fractions_of_an_nn_model(tmp_path):
    """Way B: fakefactors::xyh::FakeFactor with the NN fractions of a model (fractions_<p><ch>.json.gz,
    their own file) on input vectors of fakefactors::BuildFloatVector that read the class of the model
    as the int column of the NN classifier friend. Outside the gate (class -1) the fake factor equals
    the inclusive one bit for bit, raw and corrected, nominal and with every fraction key and one key of
    every other correction; in the classes 0 .. 4 it is sum_p f_p(class, score) * max(FF_p * prod C, 0)
    with the NN fractions, evaluated independently with correctionlib in Python (in double, within
    1e-5), and differs from the inclusive one. Legs: mt and both tt legs of the v7c QCD + ttbar
    payload, et of the QCD + W + ttbar one, with synthetic NN fractions."""
    correctionlib = pytest.importorskip("correctionlib")
    sys.path.insert(0, str(FIXTURES))
    try:
        import make_ff_nn_fraction_fixtures as fixtures
    finally:
        sys.path.remove(str(FIXTURES))
    rng = random.Random(20261127)
    lines, legs = [], []
    for label, source, scopes in NN_FRACTION_LEGS:
        directory = fixtures.make(source, tmp_path / label, prefixes=(NN_FRACTION_PREFIX,), scopes=scopes)
        for scope in scopes:
            leg_lines, described = nn_fraction_plan(label, directory, scope, NN_FRACTION_PREFIX, rng)
            lines += leg_lines
            legs += described
    plan = tmp_path / "plan.txt"
    plan.write_text("\n".join(lines) + "\n")
    binary = compile_fixture(
        tmp_path,
        "fake_factor_nn_fractions",
        [CPP / "test_fake_factor_nn_fractions.cxx", ADDONS / "src/fakefactors.cxx", CORRECTION_MANAGER],
        defines=["-O2"],
        correctionlib=True,
    )
    result = subprocess.run([str(binary), str(plan)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-3000:]
    printed, types = {}, {}
    for line in result.stdout.splitlines():
        if line.startswith("value "):
            _, name, k, row, *values = line.split()
            printed[name, int(k), int(row)] = [float(v) for v in values]
        elif line.startswith("class_type "):
            _, name, kind = line.split()
            types[name] = kind
    assert len(legs) == 4  # mt, tt leading and subleading, et with W
    cset = functools.lru_cache(maxsize=None)(correctionlib.CorrectionSet.from_file)
    for name, leg, nn_leg, configurations, table in legs:
        assert types[name] == "int", name
        differ = 0
        for k, syst in enumerate(configurations):
            for row, values in enumerate(table):
                raw, corrected, nn_raw, nn_corrected = printed[name, k, row]
                if values[ff_payloads.nn_columns(NN_FRACTION_PREFIX)[0]] < 0:
                    assert (nn_raw, nn_corrected) == (raw, corrected), (name, k, row)
                    continue
                for got, is_corrected in ((nn_raw, False), (nn_corrected, True)):
                    want = expected_fake_factor(cset, leg, nn_leg.fractions, values, syst, is_corrected)
                    assert abs(got - want) <= 1e-5 * max(1.0, abs(want)), (name, k, row, got, want)
                differ += nn_corrected != corrected
        assert differ > len(configurations) * len(table) // 2, (name, differ)


# --- NN classifier friend (nn spec 3.3, 3.4) ------------------------------------


def test_sm_classifier_scores_every_event_with_the_model_of_its_residue(tmp_path):
    """sm_nn_classifier on the toy models of tests/fixtures/nn_classifier (two and four
    folds, probabilities, logits, a binary head): the model of residue r scores exactly
    the events with event % n == r, on unsigned 64-bit event numbers at 2^24, 2^31, 2^32
    and 2^63, and reproduces onnxruntime's scores of that model; outside the gate every
    output is -1; dynamic dimensions, other shapes, inputs of another length and NaN
    inputs throw; the gate flag reads its columns by index (shifted columns); the
    constants of a manifest (k2_constants) are float columns that enter the input vector
    of fakefactors::BuildFloatVector at their position."""
    binary = compile_fixture(
        tmp_path,
        "sm_classifier",
        [
            CPP / "test_sm_classifier.cxx",
            ADDONS / "src/sm_classifier.cxx",
            ADDONS / "src/fakefactors.cxx",
            CROWN / "src/utility/OnnxSessionManager.cxx",
            CORRECTION_MANAGER,
        ],
        defines=["-O2"],
        correctionlib=True,
        libraries=onnxruntime_flags(),
    )
    result = subprocess.run(
        [str(binary), str(FIXTURES / "nn_classifier")], capture_output=True, text=True
    )
    summary = [line for line in result.stdout.splitlines() if line.startswith(("PASS", "FAIL"))]
    assert result.returncode == 0, "\n".join(summary) + result.stderr[-3000:]
    assert len(summary) == 3 * 5 + 7 + 3 + 3 and all(line.startswith("PASS") for line in summary), summary
