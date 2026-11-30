import 'startup_trace_stub.dart'
    if (dart.library.js_interop) 'startup_trace_web.dart' as platform;

/// Local browser performance marks only; never sends analytics or user data.
void markStartup(String phase) => platform.markStartup(phase);
