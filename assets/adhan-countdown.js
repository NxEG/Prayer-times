/* Countdown to the next prayer, read from the page's own table.
 *
 * The table rows carry data-prayer and data-t (an ISO timestamp with the +03:00 offset), so
 * nothing here parses an Arabic time string and nothing here needs the network. Without
 * JavaScript the table is exactly as it was: this only adds a line above it.
 *
 * After a prayer time passes, the line says so for ten minutes and then moves to the next
 * prayer. After the last prayer of the day there is no next row to count to, so the line
 * removes itself rather than inventing tomorrow.
 */
(function () {
  'use strict';

  var GRACE_MS = 10 * 60 * 1000;

  function rows() {
    var out = [];
    var list = document.querySelectorAll('tr[data-prayer][data-t]');
    for (var i = 0; i < list.length; i++) {
      var el = list[i];
      var when = Date.parse(el.getAttribute('data-t'));
      if (isNaN(when)) continue;
      var name = el.getAttribute('data-name') || el.getAttribute('data-prayer');
      var timeEl = el.querySelector('time');
      var clock = timeEl ? timeEl.textContent.trim() : '';
      out.push({ name: name, when: when, clock: clock });
    }
    out.sort(function (a, b) { return a.when - b.when; });
    return out;
  }

  function two(n) { return n < 10 ? '0' + n : String(n); }

  function state(prayers, now) {
    for (var i = 0; i < prayers.length; i++) {
      if (now >= prayers[i].when && now < prayers[i].when + GRACE_MS) {
        return { kind: 'now', prayer: prayers[i] };
      }
    }
    for (var j = 0; j < prayers.length; j++) {
      if (prayers[j].when > now) {
        return { kind: 'next', prayer: prayers[j], left: prayers[j].when - now };
      }
    }
    return { kind: 'done' };
  }

  function visible(s) {
    if (s.kind === 'now') return 'حان الآن وقت ' + s.prayer.name + ' — ' + s.prayer.clock;
    var total = Math.floor(s.left / 1000);
    var h = Math.floor(total / 3600);
    var m = Math.floor((total % 3600) / 60);
    var sec = total % 60;
    var parts = [];
    if (h) parts.push(h + ' ساعة');
    parts.push(m + ' دقيقة');
    parts.push(sec + ' ثانية');
    return 'باقي ' + parts.join(' و') + ' لصلاة ' + s.prayer.name + ' — ' + s.prayer.clock;
  }

  // the screen reader gets one update a minute, not one a second
  function spoken(s) {
    if (s.kind === 'now') return 'حان الآن وقت ' + s.prayer.name;
    var total = Math.floor(s.left / 60000);
    var h = Math.floor(total / 60);
    var m = total % 60;
    var parts = [];
    if (h) parts.push(h + ' ساعة');
    parts.push(m + ' دقيقة');
    return 'باقي ' + parts.join(' و') + ' لصلاة ' + s.prayer.name;
  }

  // node tests import the pure part; the browser never sees this branch
  if (typeof document === 'undefined') {
    module.exports = { state: state, visible: visible, spoken: spoken, GRACE_MS: GRACE_MS };
    return;
  }

  function start() {
    var prayers = rows();
    if (prayers.length < 2) return;
    var table = document.querySelector('tr[data-prayer][data-t]').closest('table');
    if (!table) return;

    // the page already carries an empty <p id="next-prayer" aria-live="polite"> for this line
    var box = document.getElementById('next-prayer');
    if (!box) {
      box = document.createElement('p');
      box.className = 'adhan-countdown';
      table.parentNode.insertBefore(box, table);
    }
    // one live region only: the container's own aria-live would announce every second
    box.removeAttribute('aria-live');
    box.textContent = '';
    var shown = document.createElement('span');
    shown.setAttribute('aria-hidden', 'true');
    var live = document.createElement('span');
    live.className = 'sr-only';
    live.setAttribute('aria-live', 'polite');
    box.appendChild(shown);
    box.appendChild(live);

    var timer = null;
    var lastSpoken = '';

    function tick() {
      var now = Date.now();
      var s = state(prayers, now);
      if (s.kind === 'done') {
        box.parentNode && box.parentNode.removeChild(box);
        stop();
        return;
      }
      shown.textContent = visible(s);
      var line = spoken(s);
      if (line !== lastSpoken) {
        live.textContent = line;
        lastSpoken = line;
      }
    }

    function stop() {
      if (timer) { clearInterval(timer); timer = null; }
    }

    function resume() {
      if (!timer) { tick(); timer = setInterval(tick, 1000); }
    }

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) stop(); else resume();
    });

    tick();
    if (!document.hidden) timer = setInterval(tick, 1000);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
