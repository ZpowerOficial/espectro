import 'dart:js_interop';

@JS('window.__espectroStartupMark')
external JSFunction? get _markFn;

void markStartup(String phase) {
  try {
    _markFn?.callAsFunction(null, phase.toJS);
  } on Object {
    // Instrumentation is optional and cannot prevent initialization.
  }
}
