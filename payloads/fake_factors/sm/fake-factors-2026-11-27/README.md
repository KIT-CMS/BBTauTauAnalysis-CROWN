# SM fake factors QCD + ttbar, 2026-11-27 (v7c with NN fractions)

`2016/`, `2017/` and `2018/` hold the fake-factor payloads per payload era of the SM HH &rightarrow; bb&tau;&tau;
analysis that `sm_fake_factors.py` reads (`PAYLOADS`, friend `ff_v8` of the shift production): the inclusive v7c payloads of
`fake-factors-2026-11-24` byte for byte (`fake_factors_<ch>.json.gz`, `FF_corrections_<ch>.json.gz`; their source, method and
checksums are in that README), and next to them the fractions per NN category and NN score of the two NN models of
the friend `nn_v8` (`sm_nn_classifier.MODELS`), measured separately per model (v8 spec V37, NV4b way B, the legacy KIT
practice): `fractions_<prefix><ch>.json.gz` for `nn_m3abnv1_` (M3) and `nn_m0k4abnv1_` (AB_NV1). With
`NN_FRACTION_MODELS` the friend writes, next to the inclusive fake factors, `<prefix>fake_factor(_raw)` (et, mt) and
`<prefix>fake_factor_{1,2}(_raw)` (tt) with the fractions of the model; fake factors and corrections are the inclusive
ones. 2016preVFP and 2016postVFP both read `2016/` (`sm_fake_factors.PAYLOAD_ERAS`).

| | |
|---|---|
| Source | `python scripts/ff_nn_fractions.py -c configs/smrun2_binned_v7b_nn_ff_fractions.yaml --variant ff=<this checkout>/payloads/fake_factors/sm/fake-factors-2026-11-24/{year} --variant ff_w=<this checkout>/payloads/fake_factors/sm/fake-factors-2026-11-24-w/{year} -o /ceph/sdaigler/shapesmith/smrun2_binned_v7b/output/nn_ff_fractions/measurement`; files `ff/<year>/` of that output, copied byte for byte; report `report.md`, `report.json` there |
| Histograms | `shapesmith hist -c configs/smrun2_binned_v7b_nn_ff_fractions.yaml -s era=<era> --control --skip-systematics` per era and channel (regions `ff_fraction_ar`, `ff_fraction_ar_1`, `ff_fraction_ar_2`; variables `FFfrac_*`), output `/ceph/sdaigler/shapesmith/smrun2_binned_v7b/output/nn_ff_fractions/<era>/control_shapes.root` |
| Code | BBTauTauAnalysis-ShapeSmith `722f030` (`feat/v8-shifts`; `bbtautau_shapesmith.ff_nn_fractions`, switch `ff_fraction_regions`), ShapeSmith core `592cfc7` |
| Written | 2026-11-27 17:53 UTC |
| Sample database | KingMaker_sample_database `49d2b7b` |
| Input n-tuples | as the inclusive v7c payload: data `smrun2_binned_v7`, MC and embedding `smrun2_binned_v7b`; skims `skims/tau_control_nn_ff_fractions/<era>`, copies of the input-validation skims `tau_control_nn` with the columns of the pseudo NN friend of both models (`scripts/pseudo_nn_friend.py`, the exported models of `sm_nn_classifier.MODELS` evaluated on the inputs of the CROWN friend) |
| Region | the fraction region (application region) of every fake-factor leg of the inclusive measurement (`ff_measurement.leg_regions`, unweighted fake-factor weight; tt per leg as `tt_fraction_region: application`), inside the NN gate |
| Processes | as the inclusive measurement (`ff_measurement.legs`): QCD = data minus the subtracted MC and embedding, negative bins set to 0; `ttbar_J` from MC; the shifts `frac_<p>_up/down` move the yield of p by &plusmn;1 &sigma; (clipped at 0) |
| Binning | per payload era, channel, leg, model and NN class 0&ndash;4 (`<prefix>predicted_class`): the maximum score (`<prefix>predicted_max_value`) in up to 4 bins with equal data yield and at least 200 data events each (one bin for a class with fewer than 200), edges from the fine NN binning, `flow: clamp`; class &minus;1 (outside the NN gate) holds the inclusive node of the payload verbatim (n_jets &times; mt_1 in et and mt, n_jets &times; m_vis in tt) |
| Syst keys, processes | those of the inclusive fractions (`process_fractions{s}nominal`, `frac_QCD_up/down`, `frac_ttbar_J_up/down`); the CROWN build checks inputs, keys, processes and the class &minus;1 node against the inclusive payload |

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

| File | md5 | sha256 |
|---|---|---|
| `2016/FF_corrections_et.json.gz` | `19224577e61162a44bcaf6ec712c4ac1` | `da2876fb81abe9d2f1b8ad332db54ff2fc614cea4e9e514c818425beca15e221` |
| `2016/FF_corrections_mt.json.gz` | `8e2418bd8af05e363619b15855962dae` | `0ce6a246b111a003b327efff4e53a504d7fcd72887424c03501225a958d686eb` |
| `2016/FF_corrections_tt.json.gz` | `9137a109db23f6c74f40a15db27f429b` | `e0dd76882569a7859e9b981cb9e6b8465ff695d47b4a65949425aaa93e74a4ce` |
| `2016/fake_factors_et.json.gz` | `591380061575aba164d042482413f3d0` | `124c962af44a3284a8b29628ab79a8d8ff11cb44a7a7e42bb983529d64e5d908` |
| `2016/fake_factors_mt.json.gz` | `5c64b2ad4dd3c74965c0d082de5a119f` | `5fb701d2fde7a43f72e00c43fae5aee1417d36f698b2de2647566075c12ff1ff` |
| `2016/fake_factors_tt.json.gz` | `adf1f0f7e44fe01c706d92b3151b1110` | `192cb7b1ead91b7444a84e3f4d2e628a58fdb3d8adff21c1da18c21845798842` |
| `2016/fractions_nn_m0k4abnv1_et.json.gz` | `86aa342e729e45245d4129f5ecf44de7` | `4c75e784114caf11a2b2d243f57e7979c34efa1a4cd50c1e1767630b0648d022` |
| `2016/fractions_nn_m0k4abnv1_mt.json.gz` | `3f2d05457f882979031b746ee83db2e2` | `fc5e8f6efd4ab4f80c0f7a402d4b2e30ca57cae9114d7be3bfc12b2cb0b73145` |
| `2016/fractions_nn_m0k4abnv1_tt.json.gz` | `f01a5caa17139e5a9a0019f6326b24b1` | `656422c66030c78063d04808f701393e9d562cacc7f6c0cab05a395329fab399` |
| `2016/fractions_nn_m3abnv1_et.json.gz` | `2119d414d0d8526b0a944485f94984f3` | `6d8eaa8cc79c88a7fb1c60af04afbed71ad783673749b92c66ed58fad0536a24` |
| `2016/fractions_nn_m3abnv1_mt.json.gz` | `69177def80ee38c15861a0bfb4ca8c3b` | `eddfe0f4c445fb83a5b17febe777696fc7bb1e6fcdb00dcabfc9bfecd45eb50f` |
| `2016/fractions_nn_m3abnv1_tt.json.gz` | `bc4c4f6ab9dd8a29b8cb6265f5734126` | `cacdfc7a59347844a449d35def52dcda4b2f5d55aa7e655ea64b6f23e62d32c2` |
| `2017/FF_corrections_et.json.gz` | `6a14df3f3976c8afac25a88bdc3fdf88` | `06d9e8a3ab1fbd3f9d98fa5fe732faf6ef43a5ad5780c894571f9688ce6d265c` |
| `2017/FF_corrections_mt.json.gz` | `cb628669ebbcfb27606f98f1ffbc55b2` | `934c07ce6f3e54f64ccf0153a98e9fb01e47f1bce881ab6d0c35669bccf25730` |
| `2017/FF_corrections_tt.json.gz` | `cb2fb547f678aa5b4af445c688ddd445` | `e9b36620540ede8bced72ee6b5310fcc4ad46e4dfdd8269087770b5f22f2678e` |
| `2017/fake_factors_et.json.gz` | `7eca2b80e7340faa55127025cb7f9395` | `6f9568e11b79c6aa35ac561c1f8df73b09581bdddbecd184a375881cb47c5e7c` |
| `2017/fake_factors_mt.json.gz` | `c7bf3b82d13024e4832055cc8e27ce85` | `104f2d3b99c87dedf57aa38cd3f38846b8f769cd1d330d33e660ef2208a71ecc` |
| `2017/fake_factors_tt.json.gz` | `8f1f370561d50f557b0aeebeefea6add` | `69b4e94fb8ade82893b63231690f8bbc17754466a4605e7871474d393dab895c` |
| `2017/fractions_nn_m0k4abnv1_et.json.gz` | `76251dd38e204fad5c7d1cc3a9522c6b` | `b027ffe12d537dd4127157fb91d3c1c70245616996ff9491da92577f991e1c5b` |
| `2017/fractions_nn_m0k4abnv1_mt.json.gz` | `08d6056f9de4c6a2739d0070666f0eea` | `5b25620fd31aa795ffca4eeb4542a2c47765987d7d02b873c4fb53a2a3768d69` |
| `2017/fractions_nn_m0k4abnv1_tt.json.gz` | `1d9ca8942d94f6ef299d444d4d8baf53` | `18ed1f5d89f68c7fb93be4e3a7c77c891d0e9a4c4c5f67b51a30391d6d4375f6` |
| `2017/fractions_nn_m3abnv1_et.json.gz` | `716bc9870dd883608081648f1ea45f38` | `90e216f4749457872dc799d8d1c6c31421558588594852e8abc4aa81820a6ae7` |
| `2017/fractions_nn_m3abnv1_mt.json.gz` | `311793b3827c1b4bc423725c4b556825` | `028f463d3ad87cde69f2b8747c36f8c4912802dd44f7f1acf738f8b5ab7264b4` |
| `2017/fractions_nn_m3abnv1_tt.json.gz` | `4ff97e099b18baa8818e8f10566a8ebc` | `7daf8ac607928c911ee1e2958fa2d71d6c57da06b7e27782606efcb7292bcde7` |
| `2018/FF_corrections_et.json.gz` | `0a9f72807f82d423e8e1b5f3bc553828` | `3c43a579042386dc18340e7513cc48fe894da62311e4d27add4ae9cf039b9999` |
| `2018/FF_corrections_mt.json.gz` | `75d00e4c81c69aa3d6af27bb2b17adc2` | `96d2aa6ce00ecec05238beed4b40d7da1c394b1d92fe736c9feac452e900d2dd` |
| `2018/FF_corrections_tt.json.gz` | `110028bcfd16cb6497a8d95ecdfc3c5a` | `f4d88bd5ba538e87dfc661ce799004d60da2e153ace9b500545d990a8c5f9160` |
| `2018/fake_factors_et.json.gz` | `79da29e66ab4a816fec361b65cba075e` | `21cb09ba02dd0b48d89da35e138459d83d049d9c3d017074aea01ff6617e63ac` |
| `2018/fake_factors_mt.json.gz` | `d22c6e504bea0cb3b347094c90a75102` | `a2ea7e98d780e14668bc736c1a9fd00fc14a6dc9be7b7fdab2ca39d532076f58` |
| `2018/fake_factors_tt.json.gz` | `2c5cddc6c566321a55b62cfa00fd0cca` | `092a015ca5890254c214b7993dfa034a08c38159cba3a650d83cd91627379fe4` |
| `2018/fractions_nn_m0k4abnv1_et.json.gz` | `321c8e19431f5dc1378604dda419db10` | `a7155171ae6074249248e8235497e499ff63a308d7a9f9c4d25793fb130df14f` |
| `2018/fractions_nn_m0k4abnv1_mt.json.gz` | `53c5b1760c9502ca6b77afa53cfc7f65` | `8c6f61b222f6dcc7877bad7691b37dabee33d47f39bf6e327d913edf8327fc27` |
| `2018/fractions_nn_m0k4abnv1_tt.json.gz` | `ab22c4525bbaa06fd2994ae0ae1d4fc1` | `80512176b037d0868e6b2e0e8255688bcc4a2d741b541b91083fbebc1e2a7cad` |
| `2018/fractions_nn_m3abnv1_et.json.gz` | `a03150ac278ab4afb6b2847b953d0b1b` | `1bc23b2bd4426ab46c0db838a000112c3dfd6b5d43f4d9420fb78fc840327903` |
| `2018/fractions_nn_m3abnv1_mt.json.gz` | `80f468f1acc24c0452c10806d692e47a` | `4a03c4bd5cf0aad35c3cf0aefd866678e97ed69a105ca2db035f8f8a3beaaf65` |
| `2018/fractions_nn_m3abnv1_tt.json.gz` | `06369fe68c2d2917f1468cee5b1b0722` | `08da3cbf885922b3cfbc61d1ea070190090bb88e5ed6385cf459c4b7fdd9c3e4` |
