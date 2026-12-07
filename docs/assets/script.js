/*
 * voice-mode-skill site: copy buttons + habit tabs.
 * No dependencies, no network requests, no storage, no analytics.
 * Without JavaScript the page still works: prompts stay selectable and all
 * habit examples render stacked.
 */
(function () {
  'use strict';

  var reduceMotion = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var platform = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || navigator.userAgent || '';
  var copyKeys = /mac|iphone|ipad|ipod/i.test(platform) ? '⌘C' : 'Ctrl+C';

  /* ------------------------------------------------------------------ */
  /* Copy to clipboard                                                   */
  /* ------------------------------------------------------------------ */

  function legacyCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.setAttribute('aria-hidden', 'true');
    ta.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;padding:0;border:0;opacity:0;pointer-events:none;';
    document.body.appendChild(ta);
    var ok = false;
    try {
      ta.select();
      ta.setSelectionRange(0, text.length);
      ok = document.execCommand('copy');
    } catch (err) {
      ok = false;
    }
    document.body.removeChild(ta);
    return !!ok;
  }

  function copyText(text) {
    if (window.isSecureContext && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      return navigator.clipboard.writeText(text).then(
        function () { return true; },
        function () { return legacyCopy(text); }
      );
    }
    return Promise.resolve(legacyCopy(text));
  }

  function selectContents(node) {
    try {
      var range = document.createRange();
      range.selectNodeContents(node);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (err) {
      /* selection unavailable; the message still explains what to do */
    }
  }

  function announce(status, state, message) {
    if (!status) return;
    status.removeAttribute('data-state');
    status.textContent = '';
    // Re-set on the next frame so screen readers announce repeated messages.
    window.requestAnimationFrame(function () {
      status.setAttribute('data-state', state);
      status.textContent = message;
    });
  }

  function setupCopy(btn) {
    var target = document.getElementById(btn.getAttribute('data-copy'));
    var label = btn.querySelector('.copy-label');
    var wrap = btn.closest ? btn.closest('.prompt-wrap') : null;
    var status = wrap ? wrap.querySelector('.copy-status') : null;
    if (!target || !label) return;

    var timer = null;
    var busy = false;

    function reset() {
      btn.removeAttribute('data-state');
      label.textContent = 'Copy';
      if (status) {
        status.removeAttribute('data-state');
        status.textContent = '';
      }
    }

    btn.addEventListener('click', function () {
      if (busy) return;
      busy = true;
      window.clearTimeout(timer);
      var hadFocus = document.activeElement === btn;
      var text = (target.textContent || '').replace(/\s+/g, ' ').trim();

      copyText(text).then(function (ok) {
        busy = false;
        // The legacy path moves focus to a temporary textarea; give it back.
        if (hadFocus && document.activeElement !== btn) btn.focus({ preventScroll: true });

        if (ok) {
          btn.setAttribute('data-state', 'ok');
          label.textContent = 'Copied';
          announce(status, 'ok', 'Copied to your clipboard.');
          timer = window.setTimeout(reset, 2600);
        } else {
          btn.setAttribute('data-state', 'error');
          label.textContent = 'Copy failed';
          selectContents(target);
          announce(status, 'error', 'Couldn\'t copy automatically. The text is selected, so press ' + copyKeys + ' to copy it.');
          timer = window.setTimeout(reset, 8000);
        }
      });
    });

    btn.hidden = false;
  }

  Array.prototype.forEach.call(document.querySelectorAll('button[data-copy]'), setupCopy);

  /* ------------------------------------------------------------------ */
  /* Habit tabs (WAI-ARIA tabs pattern, automatic activation)            */
  /* ------------------------------------------------------------------ */

  function setupTabs(root) {
    var tablist = root.querySelector('[role="tablist"]');
    if (!tablist) return;

    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    var panels = tabs.map(function (tab) {
      return document.getElementById(tab.getAttribute('aria-controls'));
    });
    if (!tabs.length || panels.some(function (p) { return !p; })) return;

    panels.forEach(function (panel, i) {
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tabs[i].id);
      panel.setAttribute('tabindex', '0');
    });

    function select(index, opts) {
      opts = opts || {};
      tabs.forEach(function (tab, i) {
        var on = i === index;
        tab.setAttribute('aria-selected', on ? 'true' : 'false');
        tab.tabIndex = on ? 0 : -1;
        panels[i].hidden = !on;
      });
      var current = tabs[index];
      if (opts.focus) current.focus({ preventScroll: true });
      if (opts.reveal && typeof current.scrollIntoView === 'function') {
        // Keeps the active chip visible in the horizontally scrolling mobile list.
        current.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: reduceMotion ? 'auto' : 'smooth' });
      }
    }

    function indexFromHash() {
      var id = decodeURIComponent((window.location.hash || '').slice(1));
      if (!id) return -1;
      for (var i = 0; i < panels.length; i++) {
        if (panels[i].id === id || tabs[i].id === id) return i;
      }
      return -1;
    }

    tabs.forEach(function (tab, i) {
      tab.addEventListener('click', function () {
        select(i, { reveal: true });
      });
    });

    tablist.addEventListener('keydown', function (event) {
      var i = tabs.indexOf(document.activeElement);
      if (i < 0) return;
      var next;
      switch (event.key) {
        case 'ArrowRight':
        case 'ArrowDown':
          next = (i + 1) % tabs.length;
          break;
        case 'ArrowLeft':
        case 'ArrowUp':
          next = (i - 1 + tabs.length) % tabs.length;
          break;
        case 'Home':
          next = 0;
          break;
        case 'End':
          next = tabs.length - 1;
          break;
        default:
          return;
      }
      event.preventDefault();
      select(next, { focus: true, reveal: true });
    });

    window.addEventListener('hashchange', function () {
      var k = indexFromHash();
      if (k >= 0) select(k);
    });

    tablist.hidden = false;
    root.classList.add('is-tabbed');
    var initial = indexFromHash();
    select(initial >= 0 ? initial : 0);
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-tabs]'), setupTabs);
})();
