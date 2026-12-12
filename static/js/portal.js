// Portal: hover ya chart, kunakili link, kuona password, Caps Lock na hali ya "inapakia". Hakuna library.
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
  var EYE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 12S6 5 12 5s9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7Z"/><circle cx="12" cy="12" r="3"/></svg>';
  var EYE_OFF = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3l18 18M10.6 5.1A9.7 9.7 0 0 1 12 5c6 0 9.5 7 9.5 7a17 17 0 0 1-3 3.9M6.6 6.6A16.6 16.6 0 0 0 2.5 12S6 19 12 19a9.4 9.4 0 0 0 5.4-1.6M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';

  // Kila sehemu ya password inapata kitufe cha kuona/kuficha na onyo la Caps Lock.
  function initPassword(input) {
    var wrap = input.parentElement;
    if (!wrap.classList.contains("icon-input")) {
      wrap = document.createElement("div");
      input.parentNode.insertBefore(wrap, input);
      wrap.appendChild(input);
    }
    wrap.classList.add("pw");
    var btn = document.createElement("button");
    btn.type = "button"; btn.className = "pw-toggle"; btn.innerHTML = EYE;
    btn.setAttribute("aria-label", "Show password"); btn.setAttribute("aria-pressed", "false");
    btn.addEventListener("click", function () {
      var show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.innerHTML = show ? EYE_OFF : EYE;
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
      btn.setAttribute("aria-pressed", String(show));
      input.focus();
    });
    wrap.appendChild(btn);
    var caps = wrap.parentElement.querySelector(".caps");
    if (caps) {
      var check = function (e) { if (e.getModifierState) caps.classList.toggle("on", e.getModifierState("CapsLock")); };
      input.addEventListener("keydown", check); input.addEventListener("keyup", check);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("input[type=password]").forEach(initPassword);
    // Kitufe kinaonyesha kinafanya kazi, na hakibonyezwi mara mbili.
    document.querySelectorAll("form[data-loading]").forEach(function (form) {
      form.addEventListener("submit", function () {
        var label = form.querySelector("button:not([type=button]) [data-label]");
        if (label) label.textContent = "Signing in…";
      });
    });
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
    var pack = document.querySelector("[data-qr-pack]");
    if (pack) initPack(pack);
  });

  // ---- "Inapakia": kila kubonyeza kunaonyesha kitu papo hapo, na hakubonyezwi mara mbili ----
  var bar = null, resetTimer = null;
  function topBar(on) {
    if (!bar) { bar = document.createElement("div"); bar.className = "nav-load"; bar.setAttribute("aria-hidden", "true"); document.body.appendChild(bar); }
    bar.classList.remove("is-on", "is-done");
    if (on) { void bar.offsetWidth; bar.classList.add("is-on"); }
  }
  function busy(el, on) {
    if (!el) return;
    el.classList.toggle("is-loading", on);
    if (on) el.setAttribute("aria-busy", "true"); else el.removeAttribute("aria-busy");
  }
  function resetAll() {
    clearTimeout(resetTimer);
    document.querySelectorAll(".is-loading").forEach(function (el) { busy(el, false); if (el.tagName === "BUTTON") el.disabled = false; });
    document.querySelectorAll("form[data-submitting]").forEach(function (f) { delete f.dataset.submitting; });
    if (bar) bar.classList.remove("is-on");
  }
  // Files (PDF, Excel, ZIP, QR) hazibadilishi ukurasa: onyesha inapakia kwa muda, kisha rudisha kitufe.
  var FILE = /\.(zip|xlsx|pdf|png|svg|webp)$|\/qr\/[^/]+\/?$/;
  function later(ms) { clearTimeout(resetTimer); resetTimer = setTimeout(resetAll, ms); }

  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (a.target === "_blank" || a.hasAttribute("data-no-loading") || a.getAttribute("href").charAt(0) === "#") return;
    if (a.getAttribute("aria-disabled") === "true" || a.classList.contains("is-loading")) { e.preventDefault(); return; }
    var url;
    try { url = new URL(a.href, location.href); } catch (err) { return; }
    if (url.origin !== location.origin || /^(mailto|tel|javascript):/.test(a.protocol)) return;
    if (url.pathname === location.pathname && url.search === location.search && url.hash) return;
    var target = a.closest(".btn, .nav-link, .quick a, .mobile-nav a, .tabs a") || a;
    busy(target, true);
    if (FILE.test(url.pathname) || a.hasAttribute("download")) { topBar(true); later(url.pathname.slice(-4) === ".zip" ? 15000 : 6000); }
    else { topBar(true); later(20000); }
  }, true);

  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (e.defaultPrevented) return;
    if (form.dataset.submitting) { e.preventDefault(); return; }
    form.dataset.submitting = "1";
    var btn = e.submitter || form.querySelector("button:not([type=button]), input[type=submit]");
    busy(btn, true);
    if (btn) setTimeout(function () { btn.disabled = true; }, 0);  // baada ya submit, ili jina/thamani ya kitufe itumwe
    topBar(true);
    later(20000);
  });
  // Ukirudi nyuma (back), ukurasa unatoka kwenye cache ya browser: ondoa hali ya "inapakia".
  window.addEventListener("pageshow", function (e) { if (e.persisted) resetAll(); });

  // ---- ZIP ya QR zote: tayarisha hoteli moja moja (kila ombi ni fupi), kisha pakua ----
  function initPack(root) {
    var rows = Array.prototype.slice.call(root.querySelectorAll("[data-pack-row]"));
    var todo = rows.filter(function (r) { return r.dataset.warm; });
    var status = root.querySelector("[data-pack-status]"), barEl = root.querySelector("[data-pack-bar]");
    var fill = barEl && barEl.querySelector("i"), dl = root.querySelector("[data-pack-download]");
    var token = root.querySelector("input[name=csrfmiddlewaretoken]").value;
    var done = rows.length - todo.length;
    function progress() {
      if (fill) fill.style.width = (rows.length ? Math.round(done * 100 / rows.length) : 100) + "%";
      if (barEl) barEl.setAttribute("aria-valuenow", done);
    }
    function finish() {
      status.textContent = "All " + rows.length + " hotels are ready. Your download is starting…";
      dl.removeAttribute("aria-disabled");
      busy(dl, true); topBar(true); later(15000);
      window.location.href = root.dataset.zip;
    }
    function step(i, tries) {
      if (i >= todo.length) { finish(); return; }
      var row = todo[i], state = row.querySelector("[data-state]");
      row.classList.add("is-busy"); state.textContent = "Preparing…";
      status.textContent = "Preparing " + (i + 1) + " of " + todo.length + "…";
      fetch(row.dataset.warm, { method: "POST", headers: { "X-CSRFToken": token }, credentials: "same-origin" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function () {
          row.classList.remove("is-busy"); row.classList.add("is-done"); state.textContent = "Ready";
          done++; progress(); step(i + 1, 0);
        })
        .catch(function () {
          if (tries < 2) { state.textContent = "Retrying…"; setTimeout(function () { step(i, tries + 1); }, 1500); return; }
          row.classList.remove("is-busy"); row.classList.add("is-error"); state.textContent = "Failed";
          status.textContent = "Some hotels could not be prepared. Check your connection and try again.";
          var again = document.createElement("button");
          again.type = "button"; again.className = "btn btn-ghost btn-sm pack-retry"; again.textContent = "Try again";
          again.addEventListener("click", function () { location.reload(); });
          status.appendChild(again);
        });
    }
    progress();
    if (todo.length) step(0, 0);
  }
})();
