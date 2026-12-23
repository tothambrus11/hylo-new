export type Artifact = "raw-ir" | "ir" | "llvm" | "assembly";

export interface Request {
  /** The contents of the program's source files, keyed by path, such as `main.hylo`. */
  files: Record<string, string>;
  /** What to produce. The default is `["executable"]`; diagnostics are always produced. */
  emit?: (Artifact | "executable")[];
  /** LLVM's optimization level. The default is 0. */
  optimization?: 0 | 1 | 2 | 3;
  /** Whether the program can use the standard library. The default is `true`. */
  standardLibrary?: boolean;
  /** The phase after which to stop, if only its diagnostics are of interest. */
  stopAfter?: "parsing" | "scoping" | "typing";
}

/** What the module reads from "/tmp/request.json"; see `Request` in `Compile.swift`. */
export interface RawRequest extends Omit<Required<Request>, "emit" | "stopAfter"> {
  module: string;
  emit: (Artifact | "executable" | "library")[];
  stopAfter?: Request["stopAfter"];
}

/** What the module writes to "/tmp/response.json". */
export interface RawResponse {
  /** Sorted by file and position. */
  diagnostics: Diagnostic[];
  artifacts: Partial<Record<Artifact, string>>;
}

export interface Compilation extends RawResponse {
  /** Undefined if the program has errors or if no executable was requested. */
  executable?: Uint8Array<ArrayBuffer>;
}

/** An issue in a program, with 1-based lines and UTF-16 columns. */
export interface Diagnostic {
  level: "error" | "warning" | "note";
  message: string;
  /** A key of `Request.files`, or a path starting with `Hylo/` for the standard library. */
  file: string;
  line: number;
  column: number;
  endLine: number;
  endColumn: number;
  /** The diagnostic and its notes as `hc` prints them. */
  rendered: string;
  notes: Diagnostic[];
}

export interface Execution {
  /** `null` if the program trapped. */
  exitCode: number | null;
  /** Why the program trapped, if it did. */
  trap?: string;
  stdout: string;
  stderr: string;
}
