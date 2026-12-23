// Compiles the standard library in the directory given as argument into `lib/`.

import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { Compiler } from "./src/compiler.ts";

const root = process.argv[2]!;
const paths = readdirSync(root, { recursive: true, encoding: "utf8" });
const sources = paths.filter((p) => p.endsWith(".hylo"));
const compiler = new Compiler(await WebAssembly.compile(readFileSync("lib/hylo-wasm.wasm")), []);
const { response, files } = await compiler.send({
  module: "Hylo",
  files: Object.fromEntries(
    sources.map((p) => [`Hylo/${p}`, readFileSync(`${root}/${p}`, "utf8")]),
  ),
  emit: ["library"],
  optimization: 2,
  standardLibrary: false,
});
for (const d of response.diagnostics) console.error(d.rendered);
if (!files.has("Hylo.o")) throw new Error("the standard library has errors");
for (const n of ["Hylo.hylomodule", "Hylo.o"]) writeFileSync(`lib/${n}`, files.get(n)!.data);
