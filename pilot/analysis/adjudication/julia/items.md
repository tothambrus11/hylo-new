# Adjudication items, julia

61 items (one per task with any disagreement), ordered by repository, file and line. Full content in `items.jsonl`; record decisions in `decisions.jsonl` (one line per item: `{"item_id", "choose": "L1"|"L2"|"custom", "status", "labels", "notes"}`) and run `python3 -I pilot/analysis/apply_adjudication.py julia`.

| # | item | sample | location | groups in dispute | first disputed fields |
|---|---|---|---|---|---|
| 1 | `julia-Td04eb21b210b` | A | `0x0f0f0f/metatheory.jl` `src/Syntax.jl:107` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 2 | `julia-Td55f89daefc5` | A | `0x0f0f0f/metatheory.jl` `src/Syntax.jl:332` | detection | site?: site / nosite |
| 3 | `julia-Ted3fa2e5eae7` | A | `0x0f0f0f/metatheory.jl` `test/thesis_example.jl:39` | sources | sources.structure.class: unknown / contiguous_growable |
| 4 | `julia-Tde1ec5c5e5c2` | A | `baggepinnen/ltvmodels.jl` `examples/two_link.jl:52` | kind/stages | kind: pipeline / call; stages.ops: slice/copy / copy |
| 5 | `julia-Tfec3dcd599f3` | B | `baggepinnen/ltvmodels.jl` `src/kalmanmodel.jl:51-100` | fields | kind_family: access / library; kind: access / pipeline; stages.ops: back/index_write / slice/copy |
| 6 | `julia-Ta0d74f3e88eb` | A | `baggepinnen/ltvmodels.jl` `src/utilities.jl:55` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 7 | `julia-Tfaffee688630` | A | `baggepinnen/ltvmodels.jl` `test/runtests.jl:247` | required, site fields | sources.required.passes: restartable / single; sources.required.order: sequenced / none; required.all_axes: agree / differ |
| 8 | `julia-Te55978d768ce` | A | `benlauwens/resumablefunctions.jl` `src/macro.jl:203` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 9 | `julia-T9f7c0a9000b6` | B | `benlauwens/resumablefunctions.jl` `src/utils.jl:151-200` | fields | sources.structure.class: unknown / contiguous_growable |
| 10 | `julia-T8504e3196ab5` | B | `biaslab/rxinfer.jl` `test/inference/universal_laplace_tests.jl:201-250` | fields | kind: call / pipeline; stages.ops: find / filter/find |
| 11 | `julia-T8377d61d194d` | B | `deepdip-project/attentionlayer.jl` `test/test-couplednode_real.jl:51-100` | fields | sources.required.order: none / sequenced; required.all_axes: agree / differ; sources.required.passes: restartable / single |
| 12 | `julia-T99cdcd1abf8b` | B | `deepdip-project/attentionlayer.jl` `test/test-in_size.jl:1-50` | fields | sources.structure.class: integer_range / contiguous_growable; sources.required.passes: single / restartable; required.all_axes: agree / differ |
| 13 | `julia-T148ba7ac4e31` | B | `drchainsaw/onnxnaivenasflux.jl` `src/deserialize/graphbuilder.jl:51-100` | anchor, detection, fields | site only in L2:  / ; same line, different anchor: {'path': 'src/deserialize/graphbuilder.jl', 'line': 53, 'col': 31, 'token': 'Dict', 'ordinal': 0} / {'path': 'src/deserialize/graphbuilder.jl', 'line |
| 14 | `julia-Tb8fb5a3523f8` | A | `drchainsaw/onnxnaivenasflux.jl` `src/shapes.jl:118` | sources | sources.structure.class: unknown / fixed_array |
| 15 | `julia-Tec7431adb4b9` | B | `drchainsaw/onnxnaivenasflux.jl` `test/serialize/serialize.jl:401-450` | fields | sources.structure.class: unknown / multidim_array |
| 16 | `julia-T9dde10eef05c` | A | `ecojulia/simplesdmlayers.jl` `test/operations/subsetting.jl:32` | sources | sources.structure.class: unknown / integer_range |
| 17 | `julia-Tee9667bdaac1` | B | `felipenoris/xlsx.jl` `src/xlsx-colors.jl:301-350` | fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 18 | `julia-Td0169151db69` | B | `felipenoris/xlsx.jl` `test/test_files/features/ignored-errors.jl:51-100` | detection | site only in L1:  /  |
| 19 | `julia-T4a0d7216416e` | A | `gregdmeyer/iqpwn` `benchmark/benchmark.jl:58` | required | sources.required.size: exact / none; required.all_axes: agree / differ |
| 20 | `julia-Ta53e9191704b` | B | `gregdmeyer/iqpwn` `solver/solver.jl:51-100` | anchor, fields | same line, different anchor: {'path': 'solver/solver.jl', 'line': 52, 'col': 32, 'token': '[', 'ordinal': 0} / {'path': 'solver/solver.jl', 'line': 52, 'col': 22, 'token': 'size', 'ordinal': 0}; same  |
| 21 | `julia-T3c0ef90ea49b` | A | `julia-vscode/debugadapter.jl` `src/DAPRPC/interface_def.jl:68` | required, site fields | sources.required.passes: single / restartable; required.all_axes: agree / differ; needed_class: single / multipass |
| 22 | `julia-T3767b6156769` | A | `julia-vscode/debugadapter.jl` `src/DebugEngines.jl:176` | required | sources.required.passes: single / restartable; required.all_axes: agree / differ |
| 23 | `julia-T756e49c82150` | B | `juliaaplavin/unioncollections.jl` `src/UnionCollections.jl:1-50` | fields | sources.structure.class: unknown / contiguous_growable; sources.structure.class: unknown / contiguous_growable |
| 24 | `julia-T4e400666bf92` | B | `juliaci/coveragetools.jl` `src/CoverageTools.jl:401-450` | detection, fields | site only in L1:  / ; sources.structure.class: unknown / contiguous_growable; sources.structure.class: unknown / contiguous_growable |
| 25 | `julia-T1254e735bba3` | B | `juliaci/coveragetools.jl` `test/runtests.jl:201-250` | detection | site only in L2:  /  |
| 26 | `julia-Te04566118f25` | B | `juliadata/csv.jl` `src/api.jl:1701-1750` | detection, fields | site only in L1:  / ; site only in L1:  / ; site only in L1:  /  |
| 27 | `julia-T89572976fa6d` | A | `juliadata/csv.jl` `src/core.jl:4810` | detection | site?: site / nosite |
| 28 | `julia-Td8aa50433a8c` | B | `juliagpu/gputoolbox.jl` `src/ccalls.jl:1-50` | fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 29 | `julia-T357342ea01ff` | B | `juliaio/argtools.jl` `test/runtests.jl:101-150` | fields | sources.required.size: finite / none; required.all_axes: agree / differ; sources.required.size: finite / none |
| 30 | `julia-T529d55ca0024` | A | `juliaio/argtools.jl` `test/runtests.jl:132` | detection | site?: site / nosite |
| 31 | `julia-T2ea6848e793b` | A | `juliamath/accuratearithmetic.jl` `test/perfplots.jl:7` | required | sources.required.passes: single / restartable; required.all_axes: agree / differ |
| 32 | `julia-T1ccc9bb7ed3c` | A | `juliamath/hypergeometricfunctions.jl` `src/conformal.jl:563` | required | sources.required.passes: restartable / multi; required.all_axes: agree / differ |
| 33 | `julia-T9c54fe5a60af` | A | `juliamath/hypergeometricfunctions.jl` `src/drummond.jl:379` | required | sources.required.passes: restartable / single; required.all_axes: agree / differ |
| 34 | `julia-T78d031ea9ffd` | A | `juliamath/hypergeometricfunctions.jl` `src/weniger.jl:547` | site fields | consumption.mode: scalar / in_place |
| 35 | `julia-Ta5b13716cb0f` | B | `juliamath/hypergeometricfunctions.jl` `test/runtests.jl:1-50` | fields | stages.ops: zip/map / product/map; sources.structure.class: unknown / integer_range; sources.required.passes: single / restartable |
| 36 | `julia-T78065238ea1c` | A | `juliapackaging/requires.jl` `test/runtests.jl:181` | required | sources.required.size: finite / none; required.all_axes: agree / differ |
| 37 | `julia-T1ddcd8e435d0` | B | `juliaplots/algebraofgraphics.jl` `src/scales.jl:401-450` | fields | sources.structure.class: contiguous_growable / unknown |
| 38 | `julia-Te2a002ef9fb5` | A | `juliaplots/makie.jl` `ReferenceTests/src/tests/primitives.jl:572` | sources | sources.structure.class: contiguous_growable / unknown |
| 39 | `julia-T5f430ee3ae85` | A | `juliaplots/makie.jl` `ReferenceUpdater/src/bonito-app.jl:515` | sources | sources.structure.class: string / unknown |
| 40 | `julia-T30821c1eccf2` | B | `juliaplots/makierecipes.jl` `src/pipeline_integration.jl:51-100` | detection, fields | site only in L1:  / ; sources.structure.class: fixed_array / unknown; sources.structure.class: fixed_array / unknown |
| 41 | `julia-Tdf6080f998e6` | B | `juliastring/stricu.jl` `src/ubrk.jl:351-400` | fields | kind_family: access / library; kind: access / call |
| 42 | `julia-T437355e79677` | A | `juliastring/stricu.jl` `src/ucnv.jl:56` | kind/stages | kind_family: access / library; kind: access / call |
| 43 | `julia-T53989da3534a` | B | `juliastring/stricu.jl` `src/ustring.jl:51-100` | detection | site only in L2:  /  |
| 44 | `julia-Taf524eaf89ee` | B | `kabume/topo_1d_phc` `first_project_ABA_back_bone/E_file.jl:51-100` | anchor, fields | same line, different anchor: {'path': 'first_project_ABA_back_bone/E_file.jl', 'line': 60, 'col': 15, 'token': '[', 'ordinal': 0} / {'path': 'first_project_ABA_back_bone/E_file.jl', 'line': 60, 'col': |
| 45 | `julia-T464e38cac8ca` | A | `kabume/topo_1d_phc` `first_project_ABA_back_bone/julia_code/interface_efile.jl:32` | sources | sources.structure.class: unknown / integer_range |
| 46 | `julia-T24bded41d2a8` | A | `kabume/topo_1d_phc` `first_project_ABA_back_bone/julia_code/topo_2d_AB.jl:72` | sources | sources.structure.class: unknown / integer_range |
| 47 | `julia-Ta8935fa81e81` | B | `kabume/topo_1d_phc` `first_project_ABA_back_bone/julia_code/topo_2d_ABA.jl:201-250` | anchor, fields | same line, different anchor: {'path': 'first_project_ABA_back_bone/julia_code/topo_2d_ABA.jl', 'line': 247, 'col': 15, 'token': '[', 'ordinal': 0} / {'path': 'first_project_ABA_back_bone/julia_code/to |
| 48 | `julia-Te90e68b5b0c6` | A | `kabume/topo_1d_phc` `first_project_ABA_back_bone/julia_code/topo_2d_ABA_benchmaek.jl:52` | sources | sources.structure.class: unknown / integer_range |
| 49 | `julia-T60ebcb743f9c` | B | `nluetts/noisysignalintegration.jl` `src/integration.jl:1-50` | detection | site only in L1:  /  |
| 50 | `julia-T0514d75df858` | B | `petrkryslucsd/symrcm.jl` `src/SymRCM.jl:201-250` | anchor, fields | same line, different anchor: {'path': 'src/SymRCM.jl', 'line': 201, 'col': 18, 'token': '[', 'ordinal': 0} / {'path': 'src/SymRCM.jl', 'line': 201, 'col': 24, 'token': '[', 'ordinal': 0}; sources.requ |
| 51 | `julia-Teaed53399fe8` | A | `petrkryslucsd/symrcm.jl` `test/runtests.jl:102` | sources | sources.structure.class: unknown / multidim_array |
| 52 | `julia-Tbaf22b9d4f4e` | A | `petrkryslucsd/symrcm.jl` `test/runtests.jl:160` | kind/stages, sources | kind_family: access / library; kind: access / pipeline; stages.ops: index_read / product/map |
| 53 | `julia-T31d70c7268f1` | A | `ptfem/numericalmethodsforengineers.jl` `src/nmlib/spabac.jl:37` | required | sources.required.passes: restartable / single; required.all_axes: agree / differ |
| 54 | `julia-Tce5d08298e5f` | A | `ptfem/numericalmethodsforengineers.jl` `src/nmlib/spabac.jl:51` | required | sources.required.size: finite / none; required.all_axes: agree / differ |
| 55 | `julia-Te7abef326488` | B | `ptfem/numericalmethodsforengineers.jl` `test/ch02_SymmetricBandedMatrix.jl:51-100` | detection, fields | site only in L1:  / ; sources.structure.class: unknown / multidim_array; sources.count: 2 / 1 |
| 56 | `julia-Tf9485a75c0b7` | A | `qaintum/qaintmodels.jl` `src/models.jl:249` | kind/stages, required, site fields | kind_family: access / library; kind: access / call; sources.required.passes: single / restartable |
| 57 | `julia-T4ad10eb99568` | A | `railtoolkit/trainruns.jl` `src/behavior.jl:1196` | required | sources.required.size: finite / none; required.all_axes: agree / differ |
| 58 | `julia-T0ddfcc25d5ac` | B | `railtoolkit/trainruns.jl` `src/calc.jl:1-50` | anchor | same line, different anchor: {'path': 'src/calc.jl', 'line': 39, 'col': 51, 'token': '[', 'ordinal': 0} / {'path': 'src/calc.jl', 'line': 39, 'col': 73, 'token': '[', 'ordinal': 0} |
| 59 | `julia-T5ba9284733c0` | B | `vishwas1984/laplaceinterpolation.jl` `src/MaternKernelApproximation.jl:101-150` | detection, fields | site only in L2:  / ; site only in L2:  / ; site only in L2:  /  |
| 60 | `julia-Teb9053d635e1` | A | `vishwas1984/laplaceinterpolation.jl` `src/MaternKernelApproximation.jl:130` | required, site fields | sources.required.passes: single / restartable; required.all_axes: agree / differ; needed_class: single / multipass |
| 61 | `julia-T4d9a9d9127f8` | B | `vishwas1984/laplaceinterpolation.jl` `test/Two_dimensions.jl:1-50` | fields | stages.ops: index_read / front; stages.ops: index_read / front; sources.structure.class: unknown / integer_range |
