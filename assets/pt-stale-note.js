/* A page that shows a past date must say so, plainly.
 *
 * The judgement is the SAUDI date computed from UTC (Asia/Riyadh is UTC+3 all
 * year, no DST) - never the visitor's clock. A visitor in another timezone must
 * still be told the truth, and a visitor whose device clock is wrong must not be
 * handed a random date. The page's own <time datetime="YYYY-MM-DD"> is the fact
 * being judged; the visitor's clock is not used at all.
 *
 * Why: Fajr in Riyadh is around 05:12. Someone opening a stale page at 04:50 and
 * reading yesterday's Fajr would get up at the wrong time - a wrong prayer time
 * is worse than a page that admits it is late.
 */
(function () {
  var el = document.querySelector('time[datetime]');
  if (!el) return;
  var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(el.getAttribute('datetime') || '');
  if (!m) return;
  var pageDate = m[1] + '-' + m[2] + '-' + m[3];
  var riyadh = new Date(Date.now() + 3 * 3600 * 1000); // UTC+3, all year
  var today = riyadh.toISOString().slice(0, 10);
  if (pageDate >= today) return;
  var note = document.createElement('div');
  note.setAttribute('role', 'status');
  note.style.cssText =
    'direction:rtl;text-align:center;font-family:inherit;font-size:15px;line-height:1.8;' +
    'padding:10px 14px;background:#fff4d6;color:#5a4300;border-bottom:1px solid #e8cf8a';
  note.innerHTML =
    'تنبيه: المواقيت المعروضة في هذه الصفحة بتاريخ <bdi dir="ltr">' + pageDate + '</bdi>، ' +
    'واليوم في السعودية <bdi dir="ltr">' + today + '</bdi>. تعذّر تحديثها حتى الآن، ' +
    'وسنصحّحها في أقرب وقت.';
  document.body.insertBefore(note, document.body.firstChild);
})();
