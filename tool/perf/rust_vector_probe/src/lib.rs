#![allow(dead_code)]

// Reuse the exact engine implementation exercised by the EP6a CLI. Keeping the
// implementation in one module prevents the FFI surface from drifting away
// from the validated command-line probe.
#[path = "main.rs"]
mod engine;
