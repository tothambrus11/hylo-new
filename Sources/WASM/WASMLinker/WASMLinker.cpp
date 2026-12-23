#include "WASMLinker.h"

#include "lld/Common/Driver.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/StringSaver.h"

LLD_HAS_DRIVER(wasm)

bool hylo_wasm_link(const char *command) {
  llvm::BumpPtrAllocator allocator;
  llvm::StringSaver saver(allocator);
  llvm::SmallVector<const char *> arguments;
  llvm::cl::TokenizeGNUCommandLine(command, saver, arguments);
  auto r = lld::lldMain(
    arguments, llvm::outs(), llvm::errs(), {{lld::Wasm, &lld::wasm::link}});
  return r.retCode == 0;
}
