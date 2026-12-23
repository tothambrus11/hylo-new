import { Compiler } from "./compiler.ts";
import type { Execution } from "./types.ts";
import { instantiate, text } from "./wasi.ts";

export type { Compiler };
export type { Artifact, Compilation, Diagnostic, Execution, Request } from "./types.ts";

// Bundlers look for this exact form of `new URL` to find the files to copy.
const compilerURL = new URL("../lib/hylo-wasm.wasm", import.meta.url);
const libraryURLs = {
  "Hylo.hylomodule": new URL("../lib/Hylo.hylomodule", import.meta.url),
  "Hylo.o": new URL("../lib/Hylo.o", import.meta.url),
  "crt1-command.o": new URL("../lib/crt1-command.o", import.meta.url),
  "shims.o": new URL("../lib/shims.o", import.meta.url),
  "libc.a": new URL("../lib/libc.a", import.meta.url),
  "libclang_rt.builtins-wasm32.a": new URL("../lib/libclang_rt.builtins-wasm32.a", import.meta.url),
};

/**
 * Loads the compiler. Nothing is downloaded before this is called. If given, `onProgress` is called
 * with the number of bytes of the compiler received so far, after decompression.
 */
export async function load(onProgress?: (bytes: number) => void): Promise<Compiler> {
  let bytes = 0;
  const counter = new TransformStream<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>({
    transform(chunk, controller) {
      onProgress?.((bytes += chunk.length));
      controller.enqueue(chunk);
    },
  });
  const [module, ...library] = await Promise.all([
    read(compilerURL).then(({ body, headers }) =>
      WebAssembly.compileStreaming(new Response(body!.pipeThrough(counter), { headers })),
    ),
    ...Object.entries(libraryURLs).map(
      async ([name, url]) => [name, await (await read(url)).arrayBuffer()] as const,
    ),
  ]);
  return new Compiler(module, library);
}

/** Runs a WASI command, such as `Compilation.executable`. */
export async function run(
  executable: Uint8Array<ArrayBuffer>,
  options: { args?: string[]; stdin?: string } = {},
): Promise<Execution> {
  const module = await WebAssembly.compile(executable);
  const { wasi, instance, stdout, stderr } = await instantiate(module, options);
  let exitCode: number | null = null;
  let trap: string | undefined;
  try {
    exitCode = wasi.start(instance);
  } catch (e) {
    // Engines throw a `RangeError` when a program runs out of stack.
    if (!(e instanceof WebAssembly.RuntimeError || e instanceof RangeError)) throw e;
    trap = e.message;
  }
  return { exitCode, trap, stdout: await text(stdout), stderr: await text(stderr) };
}

/** Returns a response with the contents of `url`, which Node can't fetch if it is a file. */
async function read(url: URL): Promise<Response> {
  if (url.protocol === "file:") {
    const { readFile } = process.getBuiltinModule("node:fs/promises");
    return new Response(await readFile(url), { headers: { "content-type": "application/wasm" } });
  }
  const response = await fetch(url);
  if (!response.ok) throw new Error(`cannot fetch ${url}: ${response.status}`);
  return response;
}
