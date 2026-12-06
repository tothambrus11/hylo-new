# Adjudication items, swift

28 items (one per task with any disagreement), ordered by repository, file and line. Full content in `items.jsonl`; record decisions in `decisions.jsonl` (one line per item: `{"item_id", "choose": "L1"|"L2"|"custom", "status", "labels", "notes"}`) and run `python3 -I pilot/analysis/apply_adjudication.py swift`.

| # | item | sample | location | groups in dispute | first disputed fields |
|---|---|---|---|---|---|
| 1 | `swift-T98b57e68b1ff` | A | `aguilarpgc/timelapse` `Example/ExampleTimeLapse/ExampleTimeLapse/Datasource.swift:63` | context | context.code_role: src / example |
| 2 | `swift-Td4375a334729` | A | `aguilarpgc/timelapse` `Example/ExampleTimeLapse/ExampleTimeLapse/ViewController.swift:46` | context | context.code_role: src / example |
| 3 | `swift-T7481db67c550` | A | `allaboutapps/fetch` `Examples/ReactiveExample/ReactiveExample/Auth/AuthHandler.swift:50` | context | context.code_role: src / example |
| 4 | `swift-T3726659293e7` | A | `allaboutapps/fetch` `Tests/FetchTests/URLRequestTests.swift:29` | anchor | anchor: same / different |
| 5 | `swift-T398bd6eb7dcc` | A | `brightdigit/sublimation` `Demo/SublimationDemoApp/ContentView.swift:64` | context | context.code_role: src / example |
| 6 | `swift-T7e11a939d689` | A | `chadkeck/natural-language-clock` `Common/Common.swift:171` | anchor | anchor: same / different |
| 7 | `swift-T7bc96c0d1ac8` | A | `dreymonde/time` `Tests/TimeTests/Spectre/Reporters.swift:221` | kind/stages, site fields | stages.ops: concat/flatten / concat/fold; consumption.mode: materialize / scalar |
| 8 | `swift-T7d2194e46fa2` | A | `drmohundro/swxmlhash` `Source/LazyXMLParser.swift:124` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 9 | `swift-T8f62bb29e895` | B | `drmohundro/swxmlhash` `Source/XMLIndexer.swift:201-250` | fields | sources.role: input / inout; sources.required.mutation: [] / [assign]; required.all_axes: agree / differ |
| 10 | `swift-Te4b3efba614f` | A | `frazer-rbsn/log.swift` `Sources/Log.swift:230` | required | sources.required.order: sequenced / none; required.all_axes: agree / differ |
| 11 | `swift-T1dd75ffe70d2` | A | `httpswift/swifter` `Xcode/Tests/ServerThreadingTests.swift:53` | detection | site?: site / nosite |
| 12 | `swift-T075fcbe13bd6` | A | `iina/iina` `iina/Utility.swift:545` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 13 | `swift-Tf1210de09ee0` | A | `ipavlidakis/code-measure-kit` `Sources/CodeMeasureKit/CodeMeasureKit.swift:146` | sources | sources.structure.class: lazy_adaptor / hash_map |
| 14 | `swift-Tcdd108eb2803` | A | `ipavlidakis/code-measure-kit` `Sources/CodeMeasureKit/CodeMeasureKit.swift:328` | anchor | anchor: same / different |
| 15 | `swift-Tc48941132d15` | B | `jimismith/swiftelasticsearch` `Sources/SwiftElasticsearch/Generated/msearch.swift:51-100` | fields | stages.ops: flatten / fold; consumption.mode: materialize / scalar; stages.ops: flatten / fold |
| 16 | `swift-T060964e21bdf` | B | `kasei/kineo` `Sources/Kineo/SPARQL/IDQueryPlan.swift:1051-1100` | detection, fields | site only in L1:  / ; site only in L1:  / ; sources.count: 1 / 2 |
| 17 | `swift-T78394ca978c3` | A | `keithpitsui/paversparsec` `Sources/PaversParsec/Parsec/Token/MakeTokenParser.swift:362` | sources | sources.structure.class: unknown / contiguous_growable |
| 18 | `swift-T2fb05528b98a` | A | `keithpitsui/paversparsec` `Sources/PaversParsec/Parsec/Token/Tokens.swift:55` | required | sources.required.size: none / finite; required.all_axes: agree / differ |
| 19 | `swift-T844e651b2628` | A | `marcosgriselli/easytransitions` `Example/EasyTransitions/Utilities/ReusableCells.swift:27` | required | sources.required.order: sequenced / none; required.all_axes: agree / differ |
| 20 | `swift-T0e0fe171dbc5` | A | `mongodb/swift-bson` `Tests/SwiftBSONTests/BSONDocument+SequenceTests.swift:205` | required, site fields | sources.required.passes: restartable / single; required.all_axes: agree / differ; needed_class: multipass / single |
| 21 | `swift-T8f430309c5c0` | A | `nerdishbynature/requestkit` `Sources/RequestKit/Router.swift:489` | detection | site?: site / nosite |
| 22 | `swift-Ta36bace5a63b` | B | `oblador/hush` `macOS/AppDelegate.swift:1-50` | fields | sources.role: input / inout; sources.required.mutation: [] / [assign]; sources.required.order: sequenced / none |
| 23 | `swift-T0e500335beda` | A | `oblador/hush` `macOS/AppDelegate.swift:9` | required, site fields, sources | sources.role: input / inout; sources.required.mutation: [] / [assign]; sources.required.order: sequenced / none |
| 24 | `swift-Tef453275c167` | A | `superhighfives/pika` `Pika/Extensions/NSColor+Hex.swift:23` | kind/stages | stages.ops: map/fold / map/flatten |
| 25 | `swift-Tff123fb197aa` | A | `vapor/http` `Sources/HTTPKit/Headers/HTTPHeaderValue.swift:117` | required, site fields, sources | sources.role: input / inout; sources.required.passes: multi / single; sources.required.position: equality / none |
| 26 | `swift-T4c27253dae4b` | B | `writronic/macursor` `CursorEngineHelper/HelperTrustProbe.swift:51-100` | detection, fields | site only in L1:  / ; sources.structure.class: string / contiguous_growable; sources.structure.class: string / contiguous_growable |
| 27 | `swift-Tbbd780eac281` | B | `writronic/macursor` `MaCursor/SwiftUI/Models/CursorModel.swift:1-50` | fields | stages.ops: search_subseq / contains; sources.count: 2 / 1; sources.role: input / (no source) |
| 28 | `swift-T2b0e33162d92` | A | `zi0p4tch0/collectionviewlayouttolayouttransitions` `CollectionViewLayoutToLayoutTransitions/Utilities.swift:29` | required | sources.required.order: sequenced / none; required.all_axes: agree / differ |
