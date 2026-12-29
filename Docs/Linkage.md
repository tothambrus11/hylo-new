# Linkage

This document describes how `hc` chooses the linkage of the symbols it emits in LLVM IR.
It focuses on symbols that may be defined by more than one module and explains the changes made to let linkers merge them.

## Background

`hc` compiles each Hylo module to a separate object file.
Most symbols have an obvious home: the module containing the declaration from which they were lowered.
Others don't, either because they relate to a structural type, which no module declares, or because the module declaring a type cannot know how other modules will use it.
Such symbols are defined by every module that needs them and it is up to the linker to keep a single copy.

Three LLVM features are involved:

- **`linkonce_odr`** lets the linker merge equivalent definitions. LLVM may discard the symbol from a module that doesn't use it.
- **`weak_odr`** is the same, except that LLVM never discards the symbol.
- **Comdats** are groups of sections that the linker keeps or discards as a unit. The compiler puts each mergeable symbol in its own comdat, named after the symbol.

Whether a comdat is required, useful, or illegal depends on the object file format:

| Format | Without a comdat | With a comdat |
|---|---|---|
| COFF (Windows) | Duplicate symbol error | Definitions are merged |
| ELF (Linux), WASM | The symbol is merged but unused copies may stay in the binary | Unused copies are removed |
| Mach-O (macOS) | Definitions are merged | LLVM crashes |

`ModuleGenerationContext.setMergeable(_:discardableIfUnused:)` takes care of these differences and should be used rather than setting a mergeable linkage directly.

## Rules

| Symbol | Linkage | Defined by |
|---|---|---|
| Public function, or conformance declared in sources | `external` | The module declaring it |
| Private function | `private` | The module declaring it |
| Conformance of a tuple | `weak_odr` | Each module synthesizing it |
| Type witness constructor | `linkonce_odr` | Each module using it |
| Type witness of a closed type | `linkonce_odr` | Each module using it |
| Synthesized or partially applied requirement implementation | `private` | Each module using it |
| Slide or plateau | `private` | The module defining the subscript or its caller |

A symbol can only be merged if its name determines its definition.
Otherwise, the linker may silently pick a definition that is wrong for some of its users.

## What changed

### Tuple conformances: `external` to `weak_odr`

Two modules requiring, for example, `{T, T} is Copyable` would each define the conformance as a strong symbol.
Linking them together failed with a "multiple definition" error.

These symbols are not discardable.
If a function that uses a conformance is inlined in another module, then that module refers to the conformance without defining it.
With `linkonce_odr`, LLVM could discard the definition after optimizing the original module, causing an "undefined reference" error.

### Type witness constructors: `external` or `private` to `linkonce_odr`

The constructor of a public struct used to be external and defined only by the module declaring that struct.
Since constructors are created on demand, it was missing if that module never used it, causing an "undefined reference" error.
Constructors are now defined by every module using them.

This rule applies regardless of the visibility of the type.
In the following example, a module using `Outer<T>` must also define the constructor of `Hidden<T>`, although it cannot name that type:

```hylo
struct Hidden<T> { var x: T }
public struct Outer<T> { var x: Hidden<T> }
```

Merging is safe because the name of a constructor identifies the type being witnessed, including the module declaring it.

Constructors of structural types were already defined by each user but could not be merged.
They were briefly `linkonce_odr`, until that was reverted to fix Windows, where comdats are necessary.

### Type witnesses: `private` to `linkonce_odr`

This change only removes duplicates.
Witnesses of common types, such as `Int`, were repeated in each module.

## What did not change

- **Synthesized implementations of trait requirements** are named after a requirement and its type arguments, but not after the conformance to which they belong.
  Two modules can declare different conformances for the same type and thus have different definitions with the same name.
  The name would have to include the conformance before these functions can be merged.
- **Slides and plateaus** must not be added to the comdat of the function to which they belong while they are private.
  If that function is inlined by LLVM, the caller refers to a private symbol that the linker may discard, causing a "defined in discarded section" error.
  They would have to become `linkonce_odr` symbols with their own comdat.
- **String constants** are private. The method that creates them, `demandGlobalString`, is currently not used.

## Limitations

- Merging assumes that all modules agree on the layout of a type.
  They must be compiled by the same version of `hc` and against the same version of their dependencies.
  Resilience will require a different strategy for the constructors of types whose layout is hidden.
- Type witness constructors are not implemented for generic enums.
  Using one from another module, such as `Optional<T>`, is now reported by `hc` as an unimplemented feature rather than by the linker as an undefined reference.
- Mergeable symbols have default visibility and are therefore exported from shared libraries.
  Swifty-LLVM does not expose LLVM's visibility settings yet.
- LLVM applies fewer interprocedural optimizations to mergeable functions than it does to private ones, because the linker may select another definition.

## Tests

- `Tests/CompilerTests/LinkageTests.swift` links and runs programs composed of two modules, with and without optimizations.
- `ModuleGenerationContextTests.testSetMergeable` checks the use of comdats on the host. If cross-compilation is enabled, it also covers ELF, COFF, and Mach-O.
