// Runs the cases of `Tests/CompilerTests`, as `CompilerTests.swift` does natively. Packages that
// contain C sources are skipped, since there is no C compiler here, and expected IR isn't compared.

import { existsSync, readFileSync, readdirSync } from "node:fs";
import { extname } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "vitest";
import { load, run } from "../src/index.ts";

const root = fileURLToPath(new URL("../../../../Tests/CompilerTests/", import.meta.url));
const text = (path: string) => readFileSync(root + path, "utf8");

/** Returns the case at `path`: a file whose first line may have options, or a package. */
function read(path: string) {
  let paths = [path];
  let options: string[] = [];
  if (path.endsWith(".package")) {
    const names = readdirSync(root + path, { recursive: true, encoding: "utf8" });
    paths = names.map((n) => `${path}/${n}`);
    options = JSON.parse(text(`${path}/package.json`)).options;
  } else {
    const firstLine = text(path).split("\n", 1)[0]!;
    if (firstLine.startsWith("//!")) options = firstLine.slice(3).trim().split(" ");
  }
  const sources = paths.filter((p) => p.endsWith(".hylo"));
  return {
    hasC: paths.some((p) => p.endsWith(".c")),
    files: Object.fromEntries(sources.map((p) => [p, text(p)])),
    options: new Map(options.map((o) => o.split(":")).map(([name, value]) => [name, value])),
  };
}

/** Defines a test for each case in `kind`. */
export async function conformance(kind: "positive" | "negative") {
  const compiler = await load();
  const names = readdirSync(root + kind).filter((n) => [".hylo", ".package"].includes(extname(n)));
  for (const name of names) {
    const { hasC, files, options } = read(`${kind}/${name}`);
    const stage = options.get("stage") ?? "execution";
    test.skipIf(hasC)(name, async () => {
      const { diagnostics, executable } = await compiler.compile({
        files,
        emit: stage === "execution" ? ["executable"] : stage === "llvm" ? ["llvm"] : [],
        optimization: options.get("optimizations") === "all" ? 3 : 0,
        standardLibrary: !options.has("no-std"),
        stopAfter: stage === "parsing" || stage === "typing" ? stage : undefined,
      });
      const errors = diagnostics.filter((d) => d.level === "error").map((d) => d.rendered);
      if (kind === "negative") {
        expect(errors).not.toEqual([]);
        for (const file of Object.keys(files)) {
          const expectation = `${file.slice(0, -".hylo".length)}.diagnostics.expected`;
          if (!existsSync(root + expectation)) continue;
          const rendered = diagnostics.filter((d) => d.file === file).map((d) => d.rendered);
          expect(rendered.join("")).toBe(text(expectation));
        }
        return;
      }
      expect(errors).toEqual([]);
      if (stage !== "execution") return;
      const { exitCode, trap, stderr } = await run(executable!);
      if (options.has("trap")) expect(trap).toBeDefined();
      else expect(exitCode, trap ?? stderr).toBe(Number(options.get("exit-status") ?? 0));
    });
  }
}
