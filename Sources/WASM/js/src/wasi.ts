import { ConsoleStdout, File, OpenFile, PreopenDirectory, WASI } from "@bjorn3/browser_wasi_shim";

/** What to provide to a module; `directories` maps paths to files by name. */
interface Environment {
  args?: string[];
  stdin?: string;
  directories?: Record<string, Map<string, File>>;
}

/** The functions that a module exports, depending on whether it is a command or a reactor. */
interface Exports {
  memory: WebAssembly.Memory;
  _start(): void;
  _initialize(): void;
  compile(): number;
}

/** Instantiates `module` and returns the instance with what it writes to its output streams. */
export async function instantiate(
  module: WebAssembly.Module,
  { args = [], stdin = "", directories = {} }: Environment,
) {
  const stdout: Uint8Array<ArrayBuffer>[] = [];
  const stderr: Uint8Array<ArrayBuffer>[] = [];
  const wasi = new WASI(
    ["main", ...args],
    [],
    [
      new OpenFile(new File(new TextEncoder().encode(stdin))),
      new ConsoleStdout((chunk) => stdout.push(chunk.slice())),
      new ConsoleStdout((chunk) => stderr.push(chunk.slice())),
      ...Object.entries(directories).map(([path, files]) => new PreopenDirectory(path, files)),
    ],
    { debug: false }, // It is on by default.
  );
  const instance = (await WebAssembly.instantiate(module, {
    wasi_snapshot_preview1: wasi.wasiImport,
  })) as WebAssembly.Instance & { exports: Exports };
  return { wasi, instance, stdout, stderr };
}

/** Returns the text encoded by `chunks`. */
export const text = (chunks: BlobPart[]) => new Blob(chunks).text();
