// Portal: hover ya chart (crosshair + tooltip) na kitufe cha kunakili link. Hakuna library.
(function () {
  function initChart(root) {
    var points = JSON.parse(root.dataset.chart || "[]");
    var svg = root.querySelector("svg"), tip = root.querySelector(".chart-tip"), line = root.querySelector(".crosshair");
    if (!points.length || !svg) return;
    var scroller = root.parentElement;
    if (scroller && scroller.scrollWidth > scroller.clientWidth) scroller.scrollLeft = scroller.scrollWidth;  // onyesha siku za karibuni
    function hide() { tip.style.display = "none"; line.setAttribute("visibility", "hidden"); }
    function show(evt) {
      var box = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal;
      var x = (evt.clientX - box.left) * vb.width / box.width, best = points[0];
      points.forEach(function (p) { if (Math.abs(p.x - x) < Math.abs(best.x - x)) best = p; });
      line.setAttribute("x1", best.x); line.setAttribute("x2", best.x); line.setAttribute("visibility", "visible");
      tip.innerHTML = "<div class='mb-1 font-semibold text-ink'>" + best.day + "</div>" +
        "<div><i style='display:inline-block;width:8px;height:8px;border-radius:9px;background:#10AFD6;margin-right:6px'></i>Unique visitors <b class='float-right ml-4 text-ink'>" + best.visitors + "</b></div>" +
        "<div><i style='display:inline-block;width:8px;height:8px;border-radius:9px;background:#D4842A;margin-right:6px'></i>Book clicks <b class='float-right ml-4 text-ink'>" + best.clicks + "</b></div>" +
        "<div class='mt-1 opacity-70'>Total scans <b class='float-right ml-4'>" + best.scans + "</b></div>";
      tip.style.display = "block";
      var px = best.x * box.width / vb.width, left = px + 14;
      if (left + tip.offsetWidth > box.width) left = px - tip.offsetWidth - 14;
      tip.style.left = Math.max(0, left) + "px";
    }
    svg.addEventListener("pointermove", show);
    svg.addEventListener("pointerdown", show);
    svg.addEventListener("pointerleave", hide);
  }
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-chart]").forEach(initChart);
    document.querySelectorAll("[data-copy]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        navigator.clipboard.writeText(btn.dataset.copy).then(function () {
          var old = btn.textContent; btn.textContent = "Copied"; setTimeout(function () { btn.textContent = old; }, 1500);
        });
      });
    });
    // Preview ya theme papo hapo
    var preview = document.querySelector("[data-theme-preview]");
    if (preview) {
      document.querySelectorAll("input[type=color]").forEach(function (input) {
        var apply = function () { preview.style.setProperty("--" + input.name.replace("_", "-"), input.value); };
        input.addEventListener("input", apply); apply();
      });
    }
  });
})();
