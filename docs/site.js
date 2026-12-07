// Copy buttons. Each button names the element holding its text in data-copy.
(function () {
  'use strict';
  var status = document.getElementById('copy-status');
  var timers = new WeakMap();

  function legacyCopy(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () {
        if (!legacyCopy(text)) throw new Error('copy failed');
      });
    }
    return legacyCopy(text) ? Promise.resolve() : Promise.reject(new Error('copy failed'));
  }

  function show(button, state, label) {
    button.dataset.state = state;
    button.textContent = label;
    if (status) status.textContent = label;
    clearTimeout(timers.get(button));
    timers.set(button, setTimeout(function () {
      delete button.dataset.state;
      button.textContent = 'Copy';
      if (status) status.textContent = '';
    }, 2200));
  }

  document.querySelectorAll('button[data-copy]').forEach(function (button) {
    button.addEventListener('click', function () {
      var source = document.getElementById(button.dataset.copy);
      if (!source) return;
      copyText(source.textContent.trim()).then(
        function () { show(button, 'done', 'Copied'); },
        function () { show(button, 'failed', 'Failed to copy'); }
      );
    });
  });
})();
