/* Print the month table, and only the month table.
 *
 * The button adds a class to <html>, prints, then takes it off again: the print
 * stylesheet hides every sibling of #month while the class is on. Without the
 * class the page prints whole, exactly as it did before this file existed.
 *
 * setTimeout rather than the afterprint event: Safari does not fire afterprint
 * reliably, and a class left behind would hide the page from the next print.
 */
(function () {
  var btns = document.querySelectorAll('.print-btn[data-print="month"]');
  for (var i = 0; i < btns.length; i++) {
    btns[i].addEventListener('click', function () {
      var root = document.documentElement;
      root.classList.add('pt-print-month');
      window.print();
      setTimeout(function () { root.classList.remove('pt-print-month'); }, 1500);
    });
  }
})();
