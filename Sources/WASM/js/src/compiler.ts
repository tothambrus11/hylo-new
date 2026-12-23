import { File } from "@bjorn3/browser_wasi_shim";
import type { Compilation, RawRequest, RawResponse, Request } from "./types.ts";
import { instantiate, text } from "./wasi.ts";

/** The contents of a directory. */
type Files = Map<string, File>;

export class Compiler {
  #module: WebAssembly.Module;
  #library: Files;
  #instance?: ReturnType<typeof start>;

  /** Creates a compiler from its module and the files with which programs are linked, by name. */
  constructor(module: WebAssembly.Module, library: (readonly [string, ArrayBuffer])[]) {
    this.#module = module;
    this.#library = new Map(library.map(([name, contents]) => [name, new File(contents)]));
  }

  /**
   * Compiles a program. Problems in the program are reported as diagnostics; anything else, such as
   * a linker error or a crash of the compiler, is thrown.
   */
  async compile(request: Request): Promise<Compilation> {
    const { response, files } = await this.send({
      module: "Main",
      emit: ["executable"],
      optimization: 0,
      standardLibrary: true,
      ...request,
    });
    const executable = files.get("main.wasm")?.data as Uint8Array<ArrayBuffer> | undefined;
    return { ...response, executable };
  }

  /** Returns the module's response to `request` and the files it wrote. */
  async send(request: RawRequest): Promise<{ response: RawResponse; files: Files }> {
    // Another request may have crashed the instance while this one was waiting for it.
    let pending, instance;
    do {
      pending = this.#instance ??= start(this.#module, this.#library);
      instance = await pending;
    } while (pending !== this.#instance);

    const { exports, files, stderr } = instance;
    files.clear();
    stderr.length = 0;
    files.set("request.json", new File(new TextEncoder().encode(JSON.stringify(request))));
    let linked;
    try {
      linked = exports.compile();
    } catch (cause) {
      this.#instance = undefined;
      throw new Error(`the compiler crashed: ${(await text(stderr)) || cause}`, { cause });
    }
    if (!linked) throw new Error(await text(stderr));
    const response = JSON.parse(new TextDecoder().decode(files.get("response.json")!.data));
    return { response, files: new Map(files) };
  }
}

/** Returns a new instance of the compiler's module, whose "/tmp" directory contains `files`. */
async function start(module: WebAssembly.Module, library: Files) {
  const files: Files = new Map();
  const directories = { "/lib": library, "/tmp": files };
  const { wasi, instance, stderr } = await instantiate(module, { directories });
  wasi.initialize(instance);
  return { exports: instance.exports, files, stderr };
}
