{{flutter_js}}
{{flutter_build_config}}

_flutter.loader.load({
  config: {
    // Same-origin CanvasKit is also covered by the offline service worker.
    canvasKitBaseUrl: new URL('canvaskit/', document.baseURI).href,
  },
});
