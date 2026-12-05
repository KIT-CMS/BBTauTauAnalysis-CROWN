# SM fake factors QCD + W+jets + ttbar, 2026-11-27 (v7c with NN fractions)

`2016/`, `2017/` and `2018/` hold the fake-factor payloads per payload era of the SM HH &rightarrow; bb&tau;&tau;
analysis that `sm_fake_factors_w.py` reads (`PAYLOADS`, friend `ff_v8_w` of the shift production): the inclusive v7c payloads of
`fake-factors-2026-11-24-w` byte for byte (`fake_factors_<ch>.json.gz`, `FF_corrections_<ch>.json.gz`; their source, method and
checksums are in that README), and next to them the fractions per NN category and NN score of the two NN models of
the friend `nn_v8` (`sm_nn_classifier.MODELS`), measured separately per model (v8 spec V37, NV4b way B, the legacy KIT
practice): `fractions_<prefix><ch>.json.gz` for `nn_m3abnv1_` (M3) and `nn_m0k4abnv1_` (AB_NV1). With
`NN_FRACTION_MODELS` the friend writes, next to the inclusive fake factors, `<prefix>fake_factor(_raw)` (et, mt) and
`<prefix>fake_factor_{1,2}(_raw)` (tt) with the fractions of the model; fake factors and corrections are the inclusive
ones. 2016preVFP and 2016postVFP both read `2016/` (`sm_fake_factors.PAYLOAD_ERAS`).

| | |
|---|---|
| Source | `python scripts/ff_nn_fractions.py -c configs/smrun2_binned_v7b_nn_ff_fractions.yaml --variant ff=<this checkout>/payloads/fake_factors/sm/fake-factors-2026-11-24/{year} --variant ff_w=<this checkout>/payloads/fake_factors/sm/fake-factors-2026-11-24-w/{year} -o /ceph/sdaigler/shapesmith/smrun2_binned_v7b/output/nn_ff_fractions/measurement`; files `ff_w/<year>/` of that output, copied byte for byte; report `report.md`, `report.json` there |
| Histograms | `shapesmith hist -c configs/smrun2_binned_v7b_nn_ff_fractions.yaml -s era=<era> --control --skip-systematics` per era and channel (regions `ff_fraction_ar`, `ff_fraction_ar_1`, `ff_fraction_ar_2`; variables `FFfrac_*`), output `/ceph/sdaigler/shapesmith/smrun2_binned_v7b/output/nn_ff_fractions/<era>/control_shapes.root` |
| Code | BBTauTauAnalysis-ShapeSmith `722f030` (`feat/v8-shifts`; `bbtautau_shapesmith.ff_nn_fractions`, switch `ff_fraction_regions`), ShapeSmith core `592cfc7` |
| Written | 2026-11-27 17:53 UTC |
| Sample database | KingMaker_sample_database `49d2b7b` |
| Input n-tuples | as the inclusive v7c payload: data `smrun2_binned_v7`, MC and embedding `smrun2_binned_v7b`; skims `skims/tau_control_nn_ff_fractions/<era>`, copies of the input-validation skims `tau_control_nn` with the columns of the pseudo NN friend of both models (`scripts/pseudo_nn_friend.py`, the exported models of `sm_nn_classifier.MODELS` evaluated on the inputs of the CROWN friend) |
| Region | the fraction region (application region) of every fake-factor leg of the inclusive measurement (`ff_measurement.leg_regions`, unweighted fake-factor weight; tt per leg as `tt_fraction_region: application`), inside the NN gate |
| Processes | as the inclusive measurement (`ff_measurement.legs`): QCD = data minus the subtracted MC and embedding, negative bins set to 0; `ttbar_J` from MC, `Wjets` from MC in et and mt (tt has no W+jets fake factor); the shifts `frac_<p>_up/down` move the yield of p by &plusmn;1 &sigma; (clipped at 0) |
| Binning | per payload era, channel, leg, model and NN class 0&ndash;4 (`<prefix>predicted_class`): the maximum score (`<prefix>predicted_max_value`) in up to 4 bins with equal data yield and at least 200 data events each (one bin for a class with fewer than 200), edges from the fine NN binning, `flow: clamp`; class &minus;1 (outside the NN gate) holds the inclusive node of the payload verbatim (n_jets &times; mt_1 in et and mt, n_jets &times; m_vis in tt) |
| Syst keys, processes | those of the inclusive fractions (`process_fractions{s}nominal`, `frac_QCD_up/down`, `frac_ttbar_J_up/down`, `frac_Wjets_up/down` in et and mt); the CROWN build checks inputs, keys, processes and the class &minus;1 node against the inclusive payload |

## Checks

- The inclusive fractions recomputed from the same histograms in the bins of the payload reproduce the inclusive
  payload in every era, channel and leg of both variants to at most 0.0006 (`report.md`): the fraction run selects the
  events of the inclusive measurement.
- The data of the classes 0&ndash;4 add up to the data of the inclusive fraction region in every era, channel and
  leg (the region lies inside the NN gate).
- In tt, the small classes (HH and Other of both models, tautau of AB_NV1; 105&ndash;452 data events per leg and era)
  get one score bin, the 2018 Other class of AB_NV1 on the subleading leg two; every other class has 2&ndash;4.
- The QCD fraction depends strongly on the NN class, e.g. 2018: in et and mt up to 0.6 in the tautau class
  (inclusive 0.08&ndash;0.11), in tt 0.15&ndash;0.56 in the Top class (inclusive 0.8).
- Three score bins of the HH class in et (M3 2016 and 2018, AB_NV1 2017) have a W+jets fraction slightly
  below 0 (down to &minus;0.04) where the W+jets MC yield is negative, and the ttbar fraction of one of them is
  1.015; the inclusive method clips only QCD at 0 and gives the same there (its own bins have no negative yield).

| File | md5 | sha256 |
|---|---|---|
| `2016/FF_corrections_et.json.gz` | `16faecc3f4bf59fbb7c4caa896637119` | `10759e430c6c59c66646923b45477fbe22d9c305c75453f7f1ba1dc6f2b6a89a` |
| `2016/FF_corrections_mt.json.gz` | `c13e9268032074a3e64a4c3b64cbb324` | `0ee40ac39d1e3e5e78cf3670a82d2c9ec8761564e4a645fd399920134d8f817d` |
| `2016/FF_corrections_tt.json.gz` | `f6185be143b0a78a92aa203ec38c32f3` | `99bdc138cd81c27528d54fcb5f13609f14abbf72ae2331487bce527fe27cb04a` |
| `2016/fake_factors_et.json.gz` | `6b5388c29b40c90217dbf022cc0b61f5` | `78dd345fac55ec27f38a5dfad639fc22b8bd348cde4dac040d01e0d75216fd9f` |
| `2016/fake_factors_mt.json.gz` | `933d16f149e928b86b4cbf29650a0b20` | `dc7535fd56bf2ef6e0c44bdc6b24e2b0fd7aa91613f3595bd0beb963a3dfca96` |
| `2016/fake_factors_tt.json.gz` | `7f5e8a96ee0b80780528df10052cf33a` | `0ef05a671b53dce14b27abecc6e8fb3f062c8fd2d84fc7f63b6c6e6a0068625c` |
| `2016/fractions_nn_m0k4abnv1_et.json.gz` | `5c655b7d5df93c31dcf2a309dcf6ad67` | `a98db2e8738664228cf9aa7cca5ac3f297c59bfba4c9152c0355fc674cb9a73c` |
| `2016/fractions_nn_m0k4abnv1_mt.json.gz` | `653f0a90c05af0e6db7950694ddc17d2` | `82936d85986c7235ae99fc363228abcd17af5e61aa3a147eb2ce1f97ddf9ab13` |
| `2016/fractions_nn_m0k4abnv1_tt.json.gz` | `321fff27c56bdfeed50233fa9bc6fe94` | `cb9a51390b1e06c07dcb9416111377e5198f83b7dba9c2437edd01e467980552` |
| `2016/fractions_nn_m3abnv1_et.json.gz` | `210a7c9efde49a13118c023e47084187` | `fbfe8560758a8e7c735fc512848f2a6e94a29a3ea567fabdaeb22c4d08b539db` |
| `2016/fractions_nn_m3abnv1_mt.json.gz` | `da258d481e067575d488b2fc294c1bbf` | `e6386cced4661de43fa1da0f66869c8b5e54148b7aad61f47677534062d76add` |
| `2016/fractions_nn_m3abnv1_tt.json.gz` | `b30865056f5e045ee39d1f5a28ebcbe3` | `0f544978b6cccceaaf09ce2d5325cc0e1a89c26050beb8adc84d22c15cc201bd` |
| `2017/FF_corrections_et.json.gz` | `b9d00c81f5941abd4bfe44edf62b8e9a` | `044ebd41e07d9448adc4edbab3f0fcd5c5c49675b23cf79e6c9b0274cb18edc6` |
| `2017/FF_corrections_mt.json.gz` | `5c30fcce80bbf8140df71930c8d82741` | `6c97cb4b379d7d535e3879349eb507d3a1d560eb8a0b6076e0c1c05504392271` |
| `2017/FF_corrections_tt.json.gz` | `1737f1902547de02c0b27b6cb2652a6c` | `838dea232dc5732a3956621de24d074ae459ca0781567c53f2f491b19df187f4` |
| `2017/fake_factors_et.json.gz` | `73b52164b637f8e3fd5f71d1ea43466e` | `a02318647671558782c9ded055cddbef8ad73530549d559c2aabc683a9340cb0` |
| `2017/fake_factors_mt.json.gz` | `7a8390184acaa96a5782f8bb72aa2f71` | `feec681e28d327eb7d46dd89b0ffccaf90fd4a002a4c96dda02e8893ec6580b1` |
| `2017/fake_factors_tt.json.gz` | `516d757d60b346d6c9c494526531b761` | `c1281a6d7f95d54c7cd602cd257d337821446bca691dfb7a4ba4c581dc14dcf5` |
| `2017/fractions_nn_m0k4abnv1_et.json.gz` | `2c869649e790ab3188c86544cf80876d` | `f3781ad9d74966fa4813db2f135fb360efe713566bd4ef8b9b790475b47982ae` |
| `2017/fractions_nn_m0k4abnv1_mt.json.gz` | `1110e6eb77f86d9c9dab257b1ece5ad9` | `0b6b2873b50b93979376af646f9d7ad554288a66be18190c650633febcdd4c29` |
| `2017/fractions_nn_m0k4abnv1_tt.json.gz` | `dd335325bdc143a2e20107ec9ed0dc10` | `ac814d7402c8a2c4f8caccc760b5351d121945ebe8acd46155a20a26e0390596` |
| `2017/fractions_nn_m3abnv1_et.json.gz` | `4a8f2bea0baa40bb40f9fa0b9f580838` | `8827a9c1e697d732f6a42cb3efbe3c89c565e55f8100325156ce7c4d8b91eabd` |
| `2017/fractions_nn_m3abnv1_mt.json.gz` | `999b1b1bb96555dec9b1c9e6825bfa6f` | `d1b7b34ba6b8f0a1da9d91d6f17ecb7347a8c7014a5cd4d201271ef4edda07be` |
| `2017/fractions_nn_m3abnv1_tt.json.gz` | `2ddc68ec4754b155263332be01d27946` | `9c57910af645c4bd8b5d6ed320ced081ae1d645510a0d1b5d135a81b41000d0e` |
| `2018/FF_corrections_et.json.gz` | `f1df51ed3c185260a6edcbc44638c702` | `dda83c180b48425bcf76b0ec5fd6597454818e500c90ff3646d696dfaf218168` |
| `2018/FF_corrections_mt.json.gz` | `7462d614b3586d2dcbefedd3f46b30c6` | `647743f7114f57c56b77bb46aa962fc370e678ab58f845bc0b5d47ab31b32abc` |
| `2018/FF_corrections_tt.json.gz` | `77a4ff71a502eaa3a5822a36d05055a3` | `18c88ec158aa9d42dd5f3c4c5dba66dc9b867c085fcd63a98f4375104bda3461` |
| `2018/fake_factors_et.json.gz` | `0ed550099c756cf219775689abea28b8` | `ba9692d5f62b88c3cb9a6c5988ba24ca6609a195dbba10c29de0fc3ab926e6a4` |
| `2018/fake_factors_mt.json.gz` | `1cc40649033f6f60534a1634bf11d541` | `0e0b31b6dfecba60b54793115d77b7d81b6117a6ed5703dc761e7b12742fb0c8` |
| `2018/fake_factors_tt.json.gz` | `00262c3f5e3db684818c13dad0af1671` | `36485a8b481de968fd4bacc9238c79cb410dd334340fb57096336e0452c9b0b1` |
| `2018/fractions_nn_m0k4abnv1_et.json.gz` | `3f9d8e0eb1a74983a57f1e2415cfa654` | `df70fb832713aacbed2095276c26dc70370985041786c67072c19d9b387dd220` |
| `2018/fractions_nn_m0k4abnv1_mt.json.gz` | `ed51d646f329d6af71e6295a23455205` | `6ed398c4328ec57548252d874c79c2347312e3381e6d173ce2bc1ab6e464247f` |
| `2018/fractions_nn_m0k4abnv1_tt.json.gz` | `e08837bea865ed26f4183d7e80c0da08` | `82d3208ee3da29468a1070ccbaf890ca2e4d0a337c88b12ec3246d931aaf92a5` |
| `2018/fractions_nn_m3abnv1_et.json.gz` | `78c4a93b75a5bca5955f6dd5d6e045a8` | `91c85c3c04a419ae84a4d9dbf7df7c8de34dbe3d8d036bf1c4d69dd6a685aa33` |
| `2018/fractions_nn_m3abnv1_mt.json.gz` | `976c1cbd1c08b9a949374e40b6a3638a` | `f8132ace52d0e30c19fade8994a78fbcf52411a762a70f09cf551a34647f05a9` |
| `2018/fractions_nn_m3abnv1_tt.json.gz` | `5830013060ead11f86c5e9d4cf01876c` | `1a4e67ed01578fbbd9f351c4eb0d1f11d4f14b62eecb9cb6649b8f9bd6a0589d` |
