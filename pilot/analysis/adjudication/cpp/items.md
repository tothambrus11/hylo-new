# Adjudication items, cpp

49 items (one per task with any disagreement), ordered by repository, file and line. Full content in `items.jsonl`; record decisions in `decisions.jsonl` (one line per item: `{"item_id", "choose": "L1"|"L2"|"custom", "status", "labels", "notes"}`) and run `python3 -I pilot/analysis/apply_adjudication.py cpp`.

| # | item | sample | location | groups in dispute | first disputed fields |
|---|---|---|---|---|---|
| 1 | `cpp-T57fcf112b767` | A | `acm-vit/reverse-coding-2022-solutions` `Round-1/Spiral-Number-Pattern.cpp:67` | required, site fields | sources.required.size: none / finite; required.all_axes: agree / differ; early_exit: count / none |
| 2 | `cpp-T16782b4a9bae` | B | `acm-vit/reverse-coding-2022-solutions` `Round-2/Medium/Edit-Distance.cpp:1-50` | fields | sources.required.passes: single / restartable; required.all_axes: agree / differ; needed_class: single / multipass |
| 3 | `cpp-Td1bb32263d9a` | A | `adafruit/adafruit_dps310` `Adafruit_DPS310.cpp:510` | sources | sources.structure.class: unknown / string |
| 4 | `cpp-T06c9cfa8ae64` | A | `alex1701c/timerrunnner` `src/core/utilities.cpp:11` | sources | sources.structure.class: unknown / contiguous_growable |
| 5 | `cpp-Tfbcb0bb2c872` | A | `alex1701c/timerrunnner` `src/timerrunner.cpp:73` | sources | sources.structure.class: unknown / contiguous_growable |
| 6 | `cpp-T6547a6dcf53b` | A | `alex1701c/timerrunnner` `src/timerrunner.cpp:90` | sources | sources.structure.class: unknown / contiguous_growable |
| 7 | `cpp-Taa7649f9835d` | A | `alex1701c/timerrunnner` `src/timerrunner.cpp:150` | sources | sources.structure.class: unknown / string |
| 8 | `cpp-T3521ae248f8d` | B | `boostorg/filesystem` `test/path_test.cpp:701-750` | detection, fields | site only in L2:  / ; site only in L2:  / ; site only in L2:  /  |
| 9 | `cpp-T98338bdab2ab` | B | `canonical/snapcraft` `tests/spread/_common/build-and-run-hello/flutter-hello/linux/my_application.cc:51-100` | detection | site only in L2:  /  |
| 10 | `cpp-T4dd1860a98aa` | A | `canonical/snapcraft` `tests/spread/core24-suites/plugins/colcon-talker-listener/colcon-talker-listener/src/publisher_member_function.cpp:42` | site fields | consumption.mode: lazy_escape / position |
| 11 | `cpp-Tdb6d404f38a4` | A | `canonical/snapcraft` `tests/spread/plugins/craft-parts/colcon-talker-listener/colcon-talker-listener/src/subscriber_member_function.cpp:36` | detection | site?: nosite / site |
| 12 | `cpp-T7bebf0fa4844` | B | `daniele77/cli` `examples/complete.cpp:151-200` | fields | consumption.mode: side_effect / in_place |
| 13 | `cpp-T24516721196b` | A | `daniele77/cli` `test/test_split.cpp:60` | detection | site?: nosite / site |
| 14 | `cpp-T55c6849c2fdc` | B | `danielknobe/blobbyvolley2` `src/FileSystem.cpp:51-100` | fields | consumption.mode: lazy_escape / position; consumption.mode: lazy_escape / position; stages.ops: slice / collect |
| 15 | `cpp-T9828d57c4069` | A | `drtimothyaldendavis/suitesparse` `ParU/Tcov/paru_quick_test.cpp:507` | context, required, site fields | sources.required.size: finite / none; required.all_axes: agree / differ; early_exit: none / count |
| 16 | `cpp-T67e9bbb59f05` | B | `endless-sky/endless-sky` `source/CollisionSet.cpp:101-150` | anchor, detection, fields | site only in L1:  / ; site only in L1:  / ; site only in L1:  /  |
| 17 | `cpp-T2375206cef77` | A | `google/filament` `filament/src/details/Material.cpp:516` | sources | sources.structure.class: user_defined / contiguous_growable |
| 18 | `cpp-T5ee7c0e27366` | A | `google/filament` `libs/filamentapp/src/MeshAssimp.cpp:879` | sources | sources.role: sink / inout |
| 19 | `cpp-Tc70e39c5d46e` | A | `google/snappy` `snappy.cc:999` | required, site fields | sources.required.direction: forward / reverse_step; sources.required.access: sequential / contiguous; sources.required.size: finite / exact |
| 20 | `cpp-T31f2ca6dfd74` | A | `hdfgroup/hdf5` `HDF5Examples/CXX/H5D/compound.cpp:131` | required, site fields | sources.required.size: finite / none; required.all_axes: agree / differ; early_exit: none / count |
| 21 | `cpp-T71a7f4978c1d` | A | `hdfgroup/hdf5` `c++/test/trefer.cpp:160` | site fields | consumption.mode: lazy_escape / position |
| 22 | `cpp-Tf679f9b75660` | A | `howardjp/phonics` `src/metaphone.cpp:155` | detection | site?: nosite / site |
| 23 | `cpp-T8a180d640031` | B | `howardjp/phonics` `src/metaphone.cpp:201-250` | detection | site only in L1:  / ; site only in L1:  / ; site only in L1:  /  |
| 24 | `cpp-T0992ec2e4b18` | A | `kibae/defer.io` `defer.io/Data/JSON.Modifiers.cpp:430` | site fields | consumption.mode: lazy_escape / position |
| 25 | `cpp-T606c69901a23` | B | `kibae/defer.io` `defer.io/Worker/Job.cpp:51-100` | fields | sources.count: 1 / 2; sources.role: (no source) / input; sources.structure.class: (no source) / string |
| 26 | `cpp-Ta88cccc1aefb` | A | `l603/spaceclones` `src/scene.cpp:165` | kind/stages, required, site fields | kind_family: access / library; kind: access / call; stages.ops: erase / retain |
| 27 | `cpp-T44124a6c839b` | A | `libjpeg-turbo/libjpeg-turbo` `fuzz/compress12.cc:80` | required, site fields, sources | sources.count: 2 / 1; sources.role: input / (no source); sources.structure.class: fixed_array / (no source) |
| 28 | `cpp-Taebd9813f71e` | A | `maruncz/pentax-wifi-tether` `datequeue.cpp:23` | sources | sources.structure.class: unknown / contiguous_growable |
| 29 | `cpp-Td84cbd999d3c` | A | `mbu-team/openmbu` `engine/source/console/consoleObject.cpp:103` | sources | sources.structure.class: user_defined / linked_list |
| 30 | `cpp-T4998000bbe3c` | A | `mongodb/mongo-snippets` `perf/disk.cpp:37` | site fields | consumption.mode: lazy_escape / position |
| 31 | `cpp-Tc2a76b2136f0` | A | `ornladios/adios` `src/zfp/zfp-0.5.5/tests/testzfp.cpp:71` | anchor, required, site fields, sources | anchor: same / different; sources.count: 1 / 3; sources.role: (no source) / input |
| 32 | `cpp-Td037a2729063` | B | `ornladios/adios` `wrappers/numpy/adios.cpp:23101-23150` | detection, fields | site only in L1:  / ; site only in L1:  / ; site only in L2:  /  |
| 33 | `cpp-T84b135d4e656` | A | `pacificbiosciences/angel` `src/c_ORFscores.cpp:9950` | required, sources | sources.structure.class: unknown / fixed_array; sources.required.order: sequenced / none; required.all_axes: agree / differ |
| 34 | `cpp-Tad72dbd528f5` | A | `ripper37/glul` `src/GLUL/GL++/Models/OBJ.cpp:245` | site fields | consumption.mode: scalar / in_place |
| 35 | `cpp-T9d5fbb901533` | B | `ripper37/glul` `src/GLUL/GUI/Panel.cpp:51-100` | anchor | same line, different anchor: {'path': 'src/GLUL/GUI/Panel.cpp', 'line': 91, 'col': 40, 'token': 'data', 'ordinal': 0} / {'path': 'src/GLUL/GUI/Panel.cpp', 'line': 91, 'col': 24, 'token': 'data', 'ordi |
| 36 | `cpp-T3e9eb0c220e4` | B | `robotis-git/turtlebot3_simulations` `turtlebot3_fake_node/src/turtlebot3_fake_node.cpp:101-150` | detection | site only in L2:  / ; site only in L2:  / ; site only in L2:  /  |
| 37 | `cpp-Tdae6fbdfb5f0` | A | `sfttech/openage` `libopenage/pathfinding/demo/demo_1.cpp:702` | context | context.code_role: src / example |
| 38 | `cpp-Tcb925acf4162` | A | `skystrife/cpptoml` `include/cpptoml.h:2246` | required | sources.required.passes: restartable / multi; sources.required.position: none / equality; required.all_axes: agree / differ |
| 39 | `cpp-Ted5b622ef1cc` | B | `skystrife/cpptoml` `include/cpptoml.h:3201-3250` | fields | consumption.mode: lazy_escape / position; consumption.mode: lazy_escape / position |
| 40 | `cpp-T4b9678e606de` | A | `solvespace/solvespace` `src/platform/entrycli.cpp:89` | site fields | consumption.mode: scalar / position |
| 41 | `cpp-T91bc4f289ad7` | B | `solvespace/solvespace` `src/util.cpp:51-100` | fields | sources.structure.class: unknown / fixed_array; sources.structure.class: unknown / fixed_array; sources.structure.class: unknown / fixed_array |
| 42 | `cpp-Te9d623ee0e89` | A | `stbrumme/hash-library` `crc32.cpp:375` | required, site fields | sources.required.size: finite / none; required.all_axes: agree / differ; early_exit: none / count |
| 43 | `cpp-T535496de61c9` | A | `stbrumme/hash-library` `tests/github-issue2.cpp:57` | site fields | consumption.mode: lazy_escape / position |
| 44 | `cpp-T03d1c7d96679` | B | `venkamikaze/bitriot` `src/GameSettings.h:51-100` | fields | stages.ops: erase / unknown; stages.ops: erase / unknown |
| 45 | `cpp-Tc7ec83765873` | A | `venkamikaze/bitriot` `src/RmlUI/glue/RenderInterfaceSDL2.cpp:127` | sources | sources.structure.class: unknown / string |
| 46 | `cpp-Tb7c3e409a6c7` | A | `vooon/ntpd_driver` `src/NtpdShmDriver.cpp:121` | site fields | consumption.mode: lazy_escape / position |
| 47 | `cpp-T3e74686e7715` | B | `vooon/ntpd_driver` `src/NtpdShmDriver.cpp:151-200` | detection | site only in L2:  / ; site only in L2:  /  |
| 48 | `cpp-T22dd3d9d5ca2` | A | `libeigen/eigen` `test/geo_homogeneous.cpp:159` | anchor, required, site fields | anchor: same / different; sources.required.direction: reverse_only / forward; sources.required.size: none / finite |
| 49 | `cpp-T01ad3e501812` | A | `education/kalgebra` `src/kalgebra.cpp:423` | sources | sources.structure.class: unknown / contiguous_growable |
