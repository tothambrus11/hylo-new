#pragma once

#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/// Runs lld with the given command line, returning `true` on success and writing errors to the
/// standard error.
bool hylo_wasm_link(const char *command);

#ifdef __cplusplus
}
#endif
