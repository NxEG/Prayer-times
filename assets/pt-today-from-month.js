/* Show TODAY, not the day the build happened to run.
 *
 * The month table is already in the HTML, so the page does not need a rebuild to
 * know what today's times are: this picks the row for today's Saudi date (computed
 * from UTC, UTC+3, never the visitor's clock) and rewrites the "today" block from
 * it. The build's own values stay as the default: if the row is missing, the date
 * cannot be parsed, or anything throws, the page is left exactly as it was.
 *
 * Narrow on purpose (main, 26 Dec): no new UI, no extra pages, no .ics, no
 * imsakiya. The stale-date notice stays as the third net for the case where even
 * the month table is behind.
 */
(function () {
  var MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
                'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var DAYS = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];

  function prayerDate() {
    var nodes = document.querySelectorAll('time[datetime]');
    for (var i = 0; i < nodes.length; i++) {
      var p = nodes[i].parentNode;
      while (p && p.tagName !== 'P') p = p.parentNode;
      if (p && String(p.className).indexOf('date-line') >= 0 &&
          p.textContent.indexOf('الموافق') >= 0) return nodes[i];
    }
    return null;
  }

  function pad(n) { return (n < 10 ? '0' : '') + n; }

  function riyadhToday() {
    var d = new Date(Date.now() + 3 * 3600 * 1000); // Asia/Riyadh = UTC+3, no DST
    return d.toISOString().slice(0, 10);
  }

  function parseClock(s) {
    var m = /(\d{1,2}):(\d{2})\s*([صم])/.exec(String(s || ''));
    if (!m) return null;
    var h = parseInt(m[1], 10) % 12;
    if (m[3] === 'م') h += 12;
    return { h: h, mi: parseInt(m[2], 10) };
  }

  // Same shape the build writes (update_times.py): Latin digits, the site's own
  // diacritised month names, "هـ" at the end. Two spellings of one date on one page
  // read as two different dates.
  var HIJRI_AR = ['مُحَرَّم', 'صَفَر', 'رَبيع الأوّل', 'رَبيع الثاني', 'جُمادى الأولى', 'جُمادى الآخرة',
                  'رَجَب', 'شَعْبان', 'رَمَضان', 'شَوّال', 'ذوالقعدة', 'ذوالحجة'];

  function hijri(dateStr) {
    try {
      var d = new Date(dateStr + 'T12:00:00Z');
      var parts = new Intl.DateTimeFormat('en-u-ca-islamic-umalqura',
        { day: 'numeric', month: 'numeric', year: 'numeric', timeZone: 'UTC' }).formatToParts(d);
      var day = '', month = 0, year = '';
      for (var i = 0; i < parts.length; i++) {
        if (parts[i].type === 'day') day = parts[i].value;
        if (parts[i].type === 'month') month = parseInt(parts[i].value, 10);
        if (parts[i].type === 'year') year = parts[i].value.replace(/[^0-9]/g, '');
      }
      if (!day || !month || !year) return '';
      return day + ' ' + HIJRI_AR[month - 1] + ' ' + year + ' هـ';
    } catch (e) { return ''; }
  }

  function arDate(dateStr) {
    var y = parseInt(dateStr.slice(0, 4), 10), mo = parseInt(dateStr.slice(5, 7), 10);
    var d = parseInt(dateStr.slice(8, 10), 10);
    return d + ' ' + MONTHS[mo - 1] + ' ' + y;
  }

  function select(target) {
    var pageTime = prayerDate();
    if (!pageTime) return false;
    var pageDate = (pageTime.getAttribute('datetime') || '').slice(0, 10);
    if (!target || target.length !== 10 || target <= pageDate) return false; // never backwards

    var month = document.getElementById('month');
    if (!month) return false;
    var head = month.querySelector('h2');
    var headText = head ? head.textContent : '';
    var yearMatch = /(\d{4})/.exec(headText);
    if (!yearMatch) return false;
    var monthNo = 0;
    for (var i = 0; i < MONTHS.length; i++) {
      if (headText.indexOf(MONTHS[i]) >= 0) { monthNo = i + 1; break; }
    }
    if (!monthNo) return false;
    // the row is picked by day number, so the table's own month and year must be the
    // target's. Without this a page built in a previous month hands back the 1st of
    // that month as if it were today - wrong times, no warning, on every first day of
    // a month until the page is rebuilt.
    if (pad(monthNo) !== target.slice(5, 7) || yearMatch[1] !== target.slice(0, 4)) return false;

    var row = null;
    var rows = month.querySelectorAll('tbody tr');
    for (var r = 0; r < rows.length; r++) {
      var th = rows[r].querySelector('th');
      var dm = th && /(\d{1,2})/.exec(th.textContent);
      if (!dm) continue;
      if (pad(parseInt(dm[1], 10)) === target.slice(8, 10)) { row = rows[r]; break; }
    }
    if (!row) return false;
    var cells = row.querySelectorAll('td');
    if (cells.length < 6) return false;

    var todayTable = document.querySelector('#today table');
    if (!todayTable) return false;
    var trs = todayTable.querySelectorAll('tbody tr');
    if (trs.length < 6) return false;

    var times = [];
    for (var c = 0; c < 6; c++) {
      var p = parseClock(cells[c].textContent);
      if (!p) return false;
      times.push({ text: cells[c].textContent.trim(), h: p.h, mi: p.mi });
    }

    var targets = [];
    for (var t = 0; t < 6; t++) {
      var cell = trs[t].querySelector('td time');
      if (!cell) return false;
      targets.push(cell);
    }

    for (var k = 0; k < 6; k++) {
      var hh = times[k].h, mi = times[k].mi;
      targets[k].setAttribute('datetime', pad(hh) + ':' + pad(mi));
      targets[k].textContent = times[k].text;
      if (trs[k].hasAttribute('data-t')) {
        trs[k].setAttribute('data-t', target + 'T' + pad(hh) + ':' + pad(mi) + ':00+03:00');
      }
    }

    var readable = arDate(target);
    var city = '';
    var h1 = document.querySelector('h1');
    if (h1) {
      var cm = /في\s+(.+?)\s+اليوم/.exec(h1.textContent);
      if (cm) city = cm[1];
    }

    var line = pageTime.parentNode;
    var dayName = DAYS[new Date(target + 'T12:00:00Z').getUTCDay()];
    var hj = hijri(target);
    while (line.firstChild) line.removeChild(line.firstChild);
    line.appendChild(document.createTextNode(dayName + ' '));
    pageTime.setAttribute('datetime', target);
    pageTime.textContent = readable;
    line.appendChild(pageTime);
    if (hj) line.appendChild(document.createTextNode(' الموافق ' + hj));

    var cap = todayTable.querySelector('caption');
    if (cap && city) {
      cap.textContent = 'مواقيت الصلاة في ' + city + ' بتاريخ ' + readable + ' حسب تقويم أم القرى';
    }

    var lead = document.querySelector('p.lead');
    if (lead && city) {
      var fajr = times[0], shuruq = times[1], maghrib = times[4];
      var span = (maghrib.h * 60 + maghrib.mi) - (shuruq.h * 60 + shuruq.mi);
      if (span > 0) {
        var rest = '';
        var at = lead.textContent.indexOf('أوقات ');
        if (at >= 0) rest = lead.textContent.slice(at);
        lead.textContent = 'في ' + city + ' يؤذَّن لصلاة الفجر اليوم ' + readable +
          ' الساعة ' + fajr.text + '، وتشرق الشمس الساعة ' + shuruq.text +
          '، ويؤذَّن للمغرب الساعة ' + maghrib.text +
          '، فيكون طول النهار من الشروق إلى الغروب ' + Math.floor(span / 60) +
          ' ساعة و' + (span % 60) + ' دقيقة. ' + rest;
      }
    }
    return true;
  }

  function run() {
    try { select(riyadhToday()); } catch (e) { /* leave the page exactly as built */ }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else {
    run();
  }
  // The test hook is closed to visitors: it is reachable only with ?debug on the URL,
  // so nobody can screenshot this site showing another day's times. Reviewers keep
  // their way in; the default page exposes nothing.
  if (new URLSearchParams(location.search).has('debug')) {
    window.__ptTodaySelect = function (d) {
      try { return select(d); } catch (e) { return false; }
    };
  }
})();
