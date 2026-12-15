// Only the local preview uses the loopback API. Deployment writes its own config.
window.CAMPUS_FIT_CONFIG = Object.freeze({
  apiBaseUrl: ["localhost", "127.0.0.1"].includes(location.hostname) && location.port === "4173"
    ? "http://127.0.0.1:8010" : ""
});
