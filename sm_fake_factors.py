"""SM HH fake-factor friend-tree entry point, QCD + ttbar (friend ff_v8, before ff_v7b;
the Run-2 eras with a measured payload). The QCD + W + ttbar variant is
sm_fake_factors_w (v7 spec E18, C15, P5)."""
from code_generation.friend_trees import FriendTreeConfiguration  # noqa: F401  (dispatcher check)

from .constants import ERAS_RUN2
from .friend_common import build_fake_factor_friend

# The payload era of each era: 2016preVFP and 2016postVFP share one payload,
# measured on both halves together.
PAYLOAD_ERAS = {"2016preVFP": "2016", "2016postVFP": "2016", "2017": "2017", "2018": "2018"}


def payload_dirs(payloads):
    """Payload directory per era, for the eras whose payload era is in ``payloads``."""
    return {era: payloads[PAYLOAD_ERAS[era]] for era in ERAS_RUN2 if PAYLOAD_ERAS[era] in payloads}


# The processes the payloads of this entry point sum (read from their fractions)
PROCESSES = ("QCD", "ttbar")
# The measured payload of each payload era, relative to the analysis directory:
# the v7c measurement (v8 spec 5.2, V14, V33: the v7b measurement on
# smrun2_binned_v7 data and smrun2_binned_v7b MC and embedding, read without
# repeated events and with the QCD isolation non-closure of mt smoothed;
# payloads/fake_factors/sm/fake-factors-2026-11-24/README.md), byte for byte,
# with the fractions per NN category and score of both NN models next to it
# (v8 spec V37; payloads/fake_factors/sm/fake-factors-2026-11-27/README.md).
# The inclusive v7c directory fake-factors-2026-11-24, the v7b payload
# fake-factors-2026-10-19 and the v6 2018 payload fake-factors-2026-10-09 stay
# for reference.
PAYLOADS = {
    era: f"payloads/fake_factors/sm/fake-factors-2026-11-27/{era}"
    for era in ("2016", "2017", "2018")
}
# Payload directory per era
SM_PAYLOAD_DIRS = payload_dirs(PAYLOADS)
AVAILABLE_ERAS = list(SM_PAYLOAD_DIRS)
# The NN models whose fractions the friend applies next to the inclusive ones (way B, "KIT practice";
# v8 spec V37): the column prefixes of sm_nn_classifier.MODELS, M3 and AB_NV1, whose measured fractions
# per NN category and score, fractions_<prefix><ch>.json.gz, are in the PAYLOADS directories. The
# friend also writes <prefix>fake_factor(_raw) (et, mt) and <prefix>fake_factor_{1,2}(_raw) (tt) from the
# columns of the NN classifier friend (KingMaker friend mapping requires: [sm_nn_classifier]), and a
# missing model fraction file fails the build.
NN_FRACTION_MODELS = ("nn_m3abnv1_", "nn_m0k4abnv1_")


def build_config(era, *args, **kwargs):
    return build_fake_factor_friend(
        SM_PAYLOAD_DIRS[era], era, *args, processes=PROCESSES,
        nn_models=NN_FRACTION_MODELS, **kwargs
    )
