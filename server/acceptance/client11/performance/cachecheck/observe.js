// Install before either document's own scripts. No routes, cache policy or timers are replaced.
(() => {
  if (window !== top || location.protocol !== 'http:') return;
  performance.setResourceTimingBufferSize(4096);
  const marks = {}, events = [];
  const active = () => document.hasFocus() && !document.hidden;
  const stamp = kind => events.push({kind, at:performance.now(), active:active()});
  for (const key of ['focus','blur','visibilitychange']) {
    window.addEventListener(key, e => {
      if (e.target === window || e.target === document) stamp(key);
    },true);
  }
  document.addEventListener('click', e => {
    if (!e.isTrusted) return;
    const b = e.target.closest('button');
    if (!b) return;
    if (b.textContent === '进入游戏') marks.select = e.timeStamp;
    if (b.id === 'center') marks.center = e.timeStamp;
  },true);
  function frame() {
    const m = document.querySelector('main'), c = document.getElementById('world');
    if (active() && m && !m.inert && m.dataset.sync === 'ready') {
      if (m.dataset.phase === 'offline' && !marks.lobby && document.querySelector('#character-login')?.getClientRects().length)
        marks.lobby = performance.now();
      if (m.dataset.phase === 'online' && c && c.dataset.map === '050' && !c.hidden &&
          c.getClientRects().length && c.dataset.pets === '3' &&
          document.querySelector('#walk-start:enabled') && document.querySelector('#center:enabled')) {
        marks.usable = performance.now();
        return;
      }
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  window.c11Cache = {marks, snapshot() {
    const nav = performance.getEntriesByType('navigation')[0];
    const resources = performance.getEntriesByType('resource')
      .filter(r => r.name.startsWith(location.origin + '/') && !new URL(r.name).pathname.startsWith('/api/'))
      .map(r => ({path:new URL(r.name).pathname, start:r.startTime, end:r.responseEnd, status:r.responseStatus,
        delivery:r.deliveryType || '', transferred:r.transferSize, decoded:r.decodedBodySize, encoded:r.encodedBodySize}));
    const c = document.getElementById('world');
    const pixels = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
    return {marks, events, active:active(), world:{...c.dataset}, colors:new Set(new Uint32Array(pixels.buffer)).size,
      nav:{type:nav.type, response:nav.responseEnd, dom:nav.domContentLoadedEventEnd, load:nav.loadEventEnd,
           transferred:nav.transferSize, decoded:nav.decodedBodySize},
      paint:performance.getEntriesByType('paint').map(r=>[r.name,r.startTime]), resources};
  }};
})();
