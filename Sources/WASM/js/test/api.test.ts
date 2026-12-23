import { statSync } from "node:fs";
import { expect, test } from "vitest";
import { load, run } from "../src/index.ts";

const progress: number[] = [];
const compiler = await load((bytes) => progress.push(bytes));
const main = (source: string) => ({ files: { "main.hylo": source } });

test("reports the progress of loading", () => {
  const { size } = statSync(new URL("../lib/hylo-wasm.wasm", import.meta.url));
  expect(progress.at(-1)).toBe(size);
});

test("compiles and runs a program at every optimization level", async () => {
  const request = main("public fun main() -> Int32 { if 40 + 2 == 42 { 7 } else { 1 } }");
  for (const optimization of [0, 1, 2, 3] as const) {
    const { diagnostics, executable } = await compiler.compile({ ...request, optimization });
    expect(diagnostics).toEqual([]);
    expect((await run(executable!)).exitCode).toBe(7);
  }
});

test("produces the requested artifacts only", async () => {
  const request = main("public fun main() {}");
  const { artifacts, executable } = await compiler.compile({
    ...request,
    emit: ["raw-ir", "ir", "llvm", "assembly"],
  });
  expect(executable).toBeUndefined();
  expect(Object.keys(artifacts).sort()).toEqual(["assembly", "ir", "llvm", "raw-ir"]);
  expect(artifacts.llvm).toContain("define i32 @__main_void");
  expect((await compiler.compile({ ...request, emit: [] })).artifacts).toEqual({});
});

test("compiles several files as one module and locates diagnostics in them", async () => {
  const files = {
    "main.hylo": "public fun main() -> Int32 { seven() }",
    "a b/é.hylo": "fun seven() -> Int32 { 7 }",
  };
  const { executable } = await compiler.compile({ files });
  expect((await run(executable!)).exitCode).toBe(7);

  files["a b/é.hylo"] = "\nfun seven() -> Int32 { nope }";
  const { diagnostics } = await compiler.compile({ files });
  expect(diagnostics).toMatchObject([
    { level: "error", file: "a b/é.hylo", line: 2, column: 24, endLine: 2, endColumn: 28 },
  ]);
  expect(diagnostics[0]!.rendered).toContain("a b/é.hylo:2.24-28: error: ");
});

test("throws linker errors", async () => {
  const request = main(`
    @extern_c_indirect("missing")
    fun missing() -> Int32
    public fun main() -> Int32 { missing() }
  `);
  await expect(compiler.compile(request)).rejects.toThrow("undefined symbol: missing");
});

test("reports running out of stack as a trap", async () => {
  const { executable } = await compiler.compile(
    main(`
      fun deeper() -> Int32 { deeper() + (1 as Int32) }
      public fun main() -> Int32 { deeper() }
    `),
  );
  const { exitCode, trap } = await run(executable!);
  expect(exitCode).toBeNull();
  expect(trap).toBeDefined();
});

test("recovers from a crash", async () => {
  const requests = [
    compiler.compile({ ...main("public fun main() {}"), optimization: 4 as 3 }),
    compiler.compile(main("public fun main() {}")),
  ];
  await expect(requests[0]).rejects.toThrow("the compiler crashed");
  expect((await requests[1]!).executable).toBeDefined();
});
