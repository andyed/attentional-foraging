// PostHog consolidation 2026-11-20: research demos report into the Scrutinizer
// project (259660), tagged by app_id. The old key is kept for its consent record.
function labsAnalytics(legacyKey, appId, options, win) {
  const LABS_CUTOVER_READY = true;
  const destination = win.__LABS_ANALYTICS_DESTINATION__ || { key: 'phc_cUZalkUiHgfuv7k5hPzhuLhYQkjUWOQBl82pdDgHAmZ' };
  const cutover = LABS_CUTOVER_READY && destination.key !== legacyKey && typeof destination.key === 'string' && /^phc_[a-zA-Z0-9]+$/.test(destination.key);
  const key = cutover ? destination.key : legacyKey;
  const hostname = win.location.hostname;
  const local = /^(localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)$|\.localhost$|\.local$|^192\.168\.|^10\.|^172\.(1[6-9]|2[0-9]|3[01])\./.test(hostname);
  const environment = local ? 'development' : hostname === 'potluck-mbp.pages.dev' ? 'production' : /(?:^|\.)(?:pages\.dev|netlify\.app)$/.test(hostname) ? 'preview' : 'production';
  const nativePlatform = win.Capacitor?.getPlatform?.();
  const context = { app_id: appId, environment, platform: ['ios', 'android'].includes(nativePlatform) ? nativePlatform : 'web' };
  const namespace = value => String(value).startsWith(appId + ':') ? String(value) : appId + ':' + String(value);
  const priorLoaded = options.loaded;
  const priorBeforeSend = options.before_send;
  return {
    key,
    identity: value => cutover ? namespace(value) : value,
    flag: value => cutover ? namespace(value) : value,
    options: {
      ...options,
      ...(cutover ? {
        api_host: 'https://us.i.posthog.com',
        // These sites never recorded; keep that true in the new project.
        disable_session_recording: true,
        capture_performance: false,
        // Scrutinizer's project enables exception autocapture; the old ones didn't.
        capture_exceptions: false,
        // Separate identities on shared origins such as andyed.github.io.
        persistence_name: 'labs_' + appId,
        get_device_id: namespace,
        // Preserve the OLD consent record; changing a token must not grant consent.
        // Verify this option is supported by each installed SDK before activation.
        consent_persistence_name: '__ph_opt_in_out_' + legacyKey,
      } : {}),
      loaded: ph => {
        ph.register(context);
        if (priorLoaded) priorLoaded(ph);
      },
      before_send: event => {
        let result = event;
        for (const hook of (Array.isArray(priorBeforeSend) ? priorBeforeSend : priorBeforeSend ? [priorBeforeSend] : [])) {
          if (!result) return null;
          result = hook(result);
        }
        if (result) result.properties = { ...result.properties, ...context };
        return result;
      },
    },
  };
}
function labsInit(ph, legacyKey, appId, options, win = window) {
  const configured = labsAnalytics(legacyKey, appId, options, win);
  return ph.init(configured.key, configured.options);
}
