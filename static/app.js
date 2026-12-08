/* Ibunga - small, dependency-free scripts for the tools.
   Everything a visitor types is kept in localStorage on their own device only. */
(function () {
  "use strict";
  var TM = window.TM || {};
  var S = TM.s || {};
  var LANG = TM.lang || "en";
  var LOCALE = LANG === "ms" ? "ms-MY" : "en-MY";
  var DAY = 864e5;

  // ---------- helpers
  function $(sel, el) { return (el || document).querySelector(sel); }
  function $$(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }
  function get(key, dflt) {
    try { var v = localStorage.getItem(key); return v === null ? dflt : JSON.parse(v); } catch (e) { return dflt; }
  }
  function set(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* private mode */ } }
  function fill(str, map) {
    var s = String(str).replace(/\{(\w+)\}/g, function (_, k) { return map[k] !== undefined ? map[k] : ""; });
    return LANG === "en" ? s.replace(/\b1 (week|day|month)s\b/g, "1 $1") : s;  // "1 weeks" -> "1 week"
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; });
  }
  function parseDate(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || "");
    return m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])) : null;
  }
  function iso(d) { return d.toISOString().slice(0, 10); }
  function today() { var n = new Date(); return new Date(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate())); }
  function addDays(d, n) { return new Date(d.getTime() + n * DAY); }
  function diffDays(a, b) { return Math.round((b - a) / DAY); }
  function fmt(d) { return d.toLocaleDateString(LOCALE, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); }
  function rm(n) { return "RM" + Number(n).toLocaleString("en-MY", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function slug(s) { return String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, ""); }

  // ---------- moving day (8 Dec 2026): Teman Mama at jasminecruzbt.github.io/teman-mama became Ibunga at ibunga.my.
  // Phones keep saved data per web address, so each old page now sends the visitor here with her own saved data in the
  // # part of the link (the # part is never sent to any server). We copy in only keys this phone doesn't have here yet
  // (never overwrite), drop the # and reload, so every tool starts with her data. The old pages: moved/ in this repo.
  if (/^#(.*&)?tm-move=/.test(location.hash)) { moveIn(); return; }
  function moveIn() {
    var p = new URLSearchParams(location.hash.slice(1)), raw = p.get("tm-move") || "", anchor = p.get("a") || "", n = 0;
    function done() {
      // the note shows once; an old bookmark used again later brings nothing new and shows nothing
      try { if (n || localStorage.getItem("tm_moved_seen") === null) localStorage.setItem("tm_moved_note", JSON.stringify(n ? "d" : "n")); } catch (e) { /* private mode */ }
      try { history.replaceState(null, "", location.pathname + location.search + (anchor ? "#" + anchor : "")); } catch (e) { /* old browser */ }
      location.reload();
    }
    function save(json) {
      try {
        var d = JSON.parse(json);
        Object.keys(d).forEach(function (k) {
          if (!/^tm_[\w-]+$/.test(k) || typeof d[k] !== "string") return;
          if (localStorage.getItem(k) === null) { localStorage.setItem(k, d[k]); n++; }
        });
      } catch (e) { /* bad or cut-off data: skip it - the old address still keeps her copy */ }
      done();
    }
    try {
      var kind = raw.charAt(0), bin = atob(raw.slice(1).replace(/-/g, "+").replace(/_/g, "/")), bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      if (kind === "z" && window.DecompressionStream) {
        new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text().then(save, done);
      } else if (kind === "j") save(new TextDecoder().decode(bytes));
      else done();
    } catch (e) { done(); }
  }

  try { localStorage.setItem("tm_lang", JSON.stringify(LANG).replace(/"/g, "")); } catch (e) { /* ignore */ }


  // ---------- "Add to calendar": a .ics file (reminder 9am the day before) + one Google Calendar link per date.
  // Made in the browser - nothing is sent anywhere. Only dates from tomorrow on are added.
  var CAL = {};
  function ymd(d) { return iso(d).replace(/-/g, ""); }
  function icsEsc(s) { return String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n"); }
  function icsFold(line) { var out = [], s = line; while (s.length > 72) { out.push(s.slice(0, 72)); s = " " + s.slice(72); } out.push(s); return out.join("\r\n"); }
  function pageUrl() { return location.href.split("#")[0].split("?")[0]; }
  function calBar(key, events) {
    var tmr = addDays(today(), 1);
    events = events.filter(function (e) { return (e.e || e.s) >= tmr; }).map(function (e) { return { t: e.t, d: e.d, s: e.s < tmr ? tmr : e.s, e: e.e }; });
    CAL[key] = events;
    if (!events.length) return "";
    var links = events.map(function (e) {
      var u = "https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + encodeURIComponent(e.t) + "&dates=" + ymd(e.s) + "/" + ymd(addDays(e.e || e.s, 1)) +
        "&details=" + encodeURIComponent((e.d ? e.d + "\n\n" : "") + S.calFoot + " " + pageUrl());
      return '<li><a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(e.t) + ' <span class="muted">· ' + esc(fmt(e.s)) + "</span> ↗</a></li>";
    }).join("");
    return '<div class="cal-bar"><button type="button" class="btn ghost cal-ics" data-cal="' + key + '">📅 ' + esc(fill(S.calAdd, { n: events.length })) + "</button>" +
      '<p class="hint">' + esc(S.calHint) + "</p>" +
      '<details class="cal-g"><summary>' + esc(S.calGoogle) + "</summary><ul>" + links + "</ul></details></div>";
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest(".cal-ics"); if (!b) return;
    var key = b.getAttribute("data-cal"), evs = CAL[key] || []; if (!evs.length) return;
    var stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "Z");
    var L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Ibunga//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"];
    evs.forEach(function (e, i) {
      // UID keeps "@temanmama" after the rename on purpose: a calendar treats a new UID as a new event (duplicates).
      L.push("BEGIN:VEVENT", "UID:tm-" + key + "-" + ymd(e.s) + "-" + i + "@temanmama", "DTSTAMP:" + stamp,
        "DTSTART;VALUE=DATE:" + ymd(e.s), "DTEND;VALUE=DATE:" + ymd(addDays(e.e || e.s, 1)),
        icsFold("SUMMARY:" + icsEsc(e.t)), icsFold("DESCRIPTION:" + icsEsc((e.d ? e.d + "\n\n" : "") + S.calFoot + " " + pageUrl())),
        "BEGIN:VALARM", "ACTION:DISPLAY", icsFold("DESCRIPTION:" + icsEsc(e.t)), "TRIGGER:-PT15H", "END:VALARM", "END:VEVENT");
    });
    L.push("END:VCALENDAR");
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([L.join("\r\n") + "\r\n"], { type: "text/calendar;charset=utf-8" }));
    a.download = "ibunga-" + key + ".ics";
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  });

  // ---------- due date (home)
  function dueTool() {
    var box = $("#due-tool"); if (!box) return;
    var input = $("#due-input"), out = $("#due-result"), label = $("#due-label");
    var mode = "due";
    function setMode(m) {
      mode = m;
      label.textContent = label.getAttribute("data-" + mode);
      var lh = $("#due-lmp-hint"); if (lh) lh.hidden = mode !== "lmp";
      var dh = $("#due-hint"); if (dh) dh.hidden = mode !== "due";
      input.value = "";
      out.innerHTML = "";
    }
    // one link under the date box switches between "due date" and "last period" (home redesign, 4 Dec 2026)
    var modeBtn = $("#due-mode");
    if (modeBtn) modeBtn.addEventListener("click", function () {
      setMode(mode === "due" ? "lmp" : "due");
      modeBtn.setAttribute("aria-pressed", mode === "lmp" ? "true" : "false");
      modeBtn.textContent = mode === "lmp" ? S.hmModeLmp : S.hmModeDue;
    });
    function show(due, fromClick) {
      var bn = bornNow();
      if (!bn && TM.homeToday && TM.homeToday(due, fromClick)) { out.innerHTML = ""; return; }
      if (bn) {
        out.innerHTML = '<div class="result"><p><strong>' + esc(fill(S.homeBorn, { d: fmt(bn), n: diffDays(bn, today()) + 1 })) + '</strong></p><p class="hint">' +
          esc(S.homeBornHint) + '</p><a class="btn" href="pantang.html">' + esc(S.openPantang) + "</a></div>";
        return;
      }
      var left = diffDays(today(), due);
      var ga = 280 - left;
      if (ga < 0 || ga > 44 * 7) { out.innerHTML = '<p class="err">' + esc(S.badDate) + "</p>"; return; }
      if (left < 0) {
        out.innerHTML = '<div class="result"><p>' + esc(S.passed) + '</p><a class="btn" href="pantang.html">' + esc(S.openPantang) + "</a></div>";
        return;
      }
      var w = Math.floor(ga / 7), d = ga % 7;
      // Progress card: week, trimester, baby size (or, before week 4, how the early weeks are counted),
      // a progress bar to the due date and the days left, and a link to that week (or to early signs)
      var early = w < 4, pw = Math.min(Math.max(w, 4), 40), info = early ? ["🌱", ""] : ((TM.weeks || {})[pw] || ["👶", ""]);
      var subTxt = early ? S.early + (w < 3 ? " " + S.earlyLmp : "") : fill(S.sizeOf, { size: info[1] });
      var link = early ? ["early-signs.html", S.earlyBtn] : ["weeks/" + pw + ".html", fill(S.readWeek, { w: pw })];
      var tri = w <= 13 ? 1 : (w <= 27 ? 2 : 3), pct = Math.min(100, Math.max(1, Math.round(ga / 280 * 100)));
      out.innerHTML = '<div class="week-card">' +
        '<div class="wc-top"><span class="wc-emoji" aria-hidden="true">' + info[0] + "</span><div>" +
        '<p class="wc-week">' + esc(fill(d ? S.wcWeek : S.wcWeek0, { w: w, d: d })) + "</p>" +
        '<p class="wc-tri">' + esc(S["tri" + tri]) + "</p>" +
        '<p class="wc-sub">' + esc(subTxt) + "</p></div></div>" +
        '<p class="wc-bar">' + esc(fill(S.wcBar, { w: Math.min(w, 40) })) + "</p>" +
        '<div class="progress" role="progressbar" aria-label="' + esc(fill(S.wcBar, { w: Math.min(w, 40) })) + '" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '"><span style="width:' + pct + '%"></span></div>' +
        '<div class="wc-foot"><span>' + esc(fill(left ? S.daysToGo : S.dueToday, { n: left, date: fmt(due) })) + "</span>" +
        '<a class="btn small-btn" href="' + link[0] + '">' + esc(link[1]) + " →</a></div></div>";
    }
    $("#due-go").addEventListener("click", function () {
      var d = parseDate(input.value);
      if (!d) { out.innerHTML = '<p class="err">' + esc(S.pickDate) + "</p>"; return; }
      var due = mode === "lmp" ? addDays(d, 280) : d;
      set("tm_due", iso(due));
      forgetBirthDuring(due);
      show(due, true);
      var lft = diffDays(today(), due);
      if (TM.setStage && (bornNow() || (280 - lft >= 0 && 280 - lft <= 44 * 7))) TM.setStage(bornNow() || lft < 0 ? "new" : "preg");
    });
    var saved = parseDate(get("tm_due", ""));
    if (saved) { input.value = iso(saved); show(saved); }
  }

  // ---------- current week markers
  function weekMarkers() {
    var due = parseDate(get("tm_due", ""));
    if (!due || bornNow()) return;
    var ga = 280 - diffDays(today(), due), w = Math.floor(ga / 7), dd = ga % 7;
    if (TM.week && TM.week === w) { var p = $("#you-here"); if (p) { p.hidden = false; p.textContent = fill(dd ? S.hereWD : S.hereW, { w: w, d: dd }); } }
    var tri = $('.dtabs[data-group="tri"]');  // weeks index: open the trimester you're in
    if (tri && w >= 4 && w <= 40) tri.setAttribute("data-default", w <= 13 ? "t1" : w <= 27 ? "t2" : "t3");
    var li = $('.week-list li[data-week="' + w + '"]');
    if (li) { li.classList.add("current"); li.querySelector(".wk-n").insertAdjacentHTML("beforeend", ' <span class="pill">' + esc(S.youAreHere) + "</span>"); }
  }

  // ---------- pantang planner: tradition pills, summary tiles, timeline with icons
  function pantang() {
    var box = $("#pantang-tool"); if (!box) return;
    var trad = $("#p-trad"), daysWrap = $("#p-days-wrap"), days = $("#p-days"), date = $("#p-date"), out = $("#p-result");
    var pills = $$(".pill-opt", box);
    var st = get("tm_pantang", {});
    var shB = get("tm_baby_birth", ""), shD = get("tm_due", "");
    if (shB || shD) { st.kind = shB ? "birth" : "due"; st.date = shB || shD; }
    if (st.trad) trad.value = st.trad;
    if (st.days) days.value = st.days;
    if (st.kind) $$('input[name="p-kind"]').forEach(function (r) { r.checked = r.value === st.kind; });
    date.value = st.date || get("tm_due", "") || "";
    function sync() {
      daysWrap.hidden = trad.value !== "custom";
      pills.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-v") === trad.value ? "true" : "false"); });
    }
    pills.forEach(function (b) { b.addEventListener("click", function () { trad.value = b.getAttribute("data-v"); sync(); if (date.value) run(); }); });
    trad.addEventListener("change", sync); sync();
    function ask() {
      var k = ($('input[name="p-kind"]:checked') || {}).value || "due";
      $$("#p-ask [data-k]").forEach(function (el) { el.hidden = el.getAttribute("data-k") !== k; });
    }
    ask();
    $$('input[name="p-kind"]').forEach(function (r) { r.addEventListener("change", function () { ask(); if (date.value) run(); }); });

    function run() {
      var d = parseDate(date.value);
      if (!d) { out.innerHTML = '<p class="err">' + esc(S.pickDate) + "</p>"; return; }
      var kind = ($('input[name="p-kind"]:checked') || {}).value || "due";
      var n = trad.value === "custom" ? Math.max(7, Math.min(120, parseInt(days.value, 10) || 40)) : parseInt(trad.value, 10);
      set("tm_pantang", { trad: trad.value, days: days.value, kind: kind, date: date.value });
      saveShared(kind === "due" ? "due" : "birth", date.value);
      var t = today(), end = addDays(d, n - 1), dayNo = diffDays(d, t) + 1;
      // summary tiles
      var tiles = '<div class="stats p-stats">';
      if (dayNo >= 1 && dayNo <= n) {
        tiles += '<div class="stat t1"><p class="stat-label">' + esc(S.pTodayLbl) + '</p><p class="stat-big">' + esc(fill(S.pDayOf, { d: dayNo, n: n })) + "</p>" +
          '<div class="progress" role="progressbar" aria-label="' + esc(fill(S.pDayBar, { d: dayNo, n: n })) + '" aria-valuemin="0" aria-valuemax="' + n + '" aria-valuenow="' + dayNo + '"><span style="width:' + Math.round(dayNo / n * 100) + '%"></span></div>' +
          '<p class="stat-small">' + esc(fill(S.pLeft, { n: n - dayNo, date: fmt(d) })) + "</p></div>";
      } else {
        tiles += '<div class="stat t1"><p class="stat-label">' + esc(S.pStartsLbl) + '</p><p class="stat-big">' + esc(fmt(d)) + '</p><p class="stat-small">' +
          esc((dayNo < 1 ? fill(S.pInDays, { n: 1 - dayNo }) + " · " : "") + (kind === "birth" ? S.pOnBirth : S.pOnDue)) + "</p></div>";
      }
      tiles += '<div class="stat t2"><p class="stat-label">' + esc(S.pEndsLbl) + '</p><p class="stat-big">' + esc(fmt(end)) + '</p><p class="stat-small">' +
        esc(fill(dayNo > n ? S.pDone : S.pDaysN, { n: n })) + "</p></div>";
      tiles += '<div class="stat t3"><p class="stat-label">' + esc(S.pCheckLbl) + '</p><p class="stat-big">' + esc(fmt(addDays(d, 41))) + '</p><p class="stat-small">' + esc(S.pCheckSmall) + "</p></div></div>";
      var before = [[-168, "📋", S.pShortlist], [-140, "💳", S.pBook], [-42, "🛒", S.pBuy], [-28, "👜", S.pBag]];
      var after = [
        [0, "👶", (kind === "birth" ? S.pBirth : S.pDue) + " - " + S.pVacc], [3, "🤱", S.pMilk], [6, "👨", S.pPat],
        [41, "🩺", S.pCheck], [n - 1, "🌿", fill(S.pEnd, { n: n })], [59, "📝", S.pReg], [97, "💼", S.pMat]
      ].sort(function (x, y) { return x[0] - y[0]; });
      var nextMarked = false;
      function list(items, title) {
        var h = "<h3>" + esc(title) + '</h3><ol class="timeline tl2">';
        items.forEach(function (it) {
          var day = addDays(d, it[0]), cls = day < t ? "past" : "";
          if (!cls && !nextMarked) { cls = "next"; nextMarked = true; }
          h += '<li class="' + cls + '"><span class="tl-ico" aria-hidden="true">' + it[1] + '</span><div><span class="when">' + esc(fmt(day)) +
            (iso(day) === iso(t) ? ' <span class="badge">' + esc(S.pToday) + "</span>" : "") +
            (cls === "next" ? ' <span class="badge">' + esc(S.pNext) + "</span>" : "") + "</span>" + esc(it[2]) + "</div></li>";
        });
        return h + "</ol>";
      }
      var html = tiles + (kind === "due" ? list(before, S.pBefore) : "") + list(after, S.pAfter);
      if (kind === "due") html += '<p class="hint">' + esc(S.pNoteDue) + "</p>";
      out.innerHTML = html;
    }
    $("#p-go").addEventListener("click", run);
    refNote(date, "either", function (isBorn) {
      $$('input[name="p-kind"]').forEach(function (r) { r.checked = r.value === (isBorn ? "birth" : "due"); });
      ask(); run();
    });
    if (date.value) run();
  }

  // ---------- confinement quotes: compact cards (pick a centre -> summary line; details folded away)
  function quotes() {
    var box = $("#quote-tool"); if (!box) return;
    var cards = $$(".quote", box), out = $("#q-result"), addBtn = $("#q-add");
    var saved = get("tm_quotes", []), presets = {}, presetsReady = false, pendingAdd = null;
    function val(c, n) { return c.querySelector('[name="' + n + '"]'); }
    // "+ Add to comparison" on a centre card / typical price: fill the next empty quote and open the Compare tab
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-compare]"); if (!b) return;
      var id = b.getAttribute("data-compare");
      function go() {
        pendingAdd = null;
        if (!presets[id]) return;
        var c = cards.filter(function (q) { return !q.hidden && !val(q, "price").value && !val(q, "name").value; })[0] ||
                cards.filter(function (q) { return q.hidden; })[0] || cards[cards.length - 1];
        c.hidden = false;
        var sel = val(c, "preset"); sel.value = id; sel.dispatchEvent(new Event("change"));
        b.textContent = S.qAdded;
        var tab = $("#tb-cost-compare"); if (tab) tab.click();
        box.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      if (presetsReady) go(); else pendingAdd = go;
    });
    cards.forEach(function (c, i) {
      var q = saved[i] || {};
      ["name", "price", "days", "ratio"].forEach(function (k) { if (q[k] !== undefined && q[k] !== "") val(c, k).value = q[k]; });
      $$('input[name="inc"]', c).forEach(function (cb) { cb.checked = (q.inc || []).indexOf(cb.value) >= 0; });
      if (q.price || q.name) c.hidden = false;
    });
    function noteFor(p) {
      if (!p) return "";
      if (p.kind === "typical") return tipLines(esc((LANG === "ms" ? p.note_ms : p.note_en) + " " + S.preTypicalNote));
      var price = rm(p.price_from_rm).replace(".00", "") + (p.price_to_rm ? " - " + rm(p.price_to_rm).replace(".00", "") : "");
      var cav = p["caveat_" + LANG] || p.caveat_en || "";
      var expired = p.valid_until && iso(today()) > p.valid_until ? " " + S.promoEnded : "";
      return tipLines(esc(fill(p.days_unstated ? S.preCentreNoteNoDays : S.preCentreNote, { d: p.days, price: price, date: fmt(parseDate(p.checked)) }))) +
        (cav ? "<br><strong>" + tipLines(esc(cav + expired)) + "</strong>" : "") +
        '<br><a href="' + esc(p.source_url) + '" target="_blank" rel="noopener">' + esc(S.preSource) + " ↗</a>";
    }
    function summary(c) {
      var p = parseFloat(val(c, "price").value), d = parseInt(val(c, "days").value, 10), sum = $(".q-sum", c);
      if (p > 0 && d > 0) {
        sum.innerHTML = "<strong>" + rm(p).replace(".00", "") + "</strong> · " + d + " " + esc(S.qDays) + " · <strong>" + rm(p / d).replace(".00", "") + "</strong>" + esc(S.qPerDay);
        sum.hidden = false;
      } else sum.hidden = true;
    }
    function applyPreset(c, p) {
      val(c, "name").value = p.kind === "typical" ? (LANG === "ms" ? p.ms : p.en) : p.name;
      val(c, "price").value = p.kind === "typical" ? p.price : p.price_from_rm;
      val(c, "days").value = p.days || 28;
      var ratio = p.kind === "typical" ? p.ratio : p.babies_per_nurse;
      val(c, "ratio").value = ratio || "";
      var inc = (p.kind === "typical" ? p.inc : p.includes) || {};
      $$('input[name="inc"]', c).forEach(function (cb) { cb.checked = inc[cb.value] === true; });
    }
    function setTip(c, p) { $(".q-tip", c).innerHTML = p ? makeTip(noteFor(p)) : ""; }
    fetch(TM.root + "data/confinement.json?v=" + TM.ver).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d) return;
      var html = '<optgroup label="' + esc(S.preTypical) + '">' + d.typical.map(function (t) {
        presets[t.id] = Object.assign({ kind: "typical" }, t);
        return '<option value="' + esc(t.id) + '">' + esc(LANG === "ms" ? t.ms : t.en) + "</option>";
      }).join("") + "</optgroup>";
      var byState = {};
      (d.centres || []).forEach(function (c, i) {
        var id = "c" + i;
        presets[id] = Object.assign({ kind: "centre" }, c);
        (byState[c.state] = byState[c.state] || []).push('<option value="' + id + '">' +
          esc(c.name + " · " + S.qFrom + " " + rm(c.price_from_rm).replace(".00", "")) + "</option>");
      });
      Object.keys(byState).sort().forEach(function (st) {
        html += '<optgroup label="' + esc(fill(S.preCentres, { state: st })) + '">' + byState[st].join("") + "</optgroup>";
      });
      presetsReady = true;
      if (pendingAdd) setTimeout(pendingAdd, 0);
      cards.forEach(function (c, i) {
        var sel = val(c, "preset");
        sel.insertAdjacentHTML("beforeend", html);
        var q = saved[i] || {};
        if (q.preset && presets[q.preset]) { sel.value = q.preset; setTip(c, presets[q.preset]); }
        sel.addEventListener("change", function () {
          var p = presets[sel.value];
          if (p) applyPreset(c, p);
          setTip(c, p);
          render();
        });
      });
    }).catch(function () { /* drop-down is optional */ });
    function read() {
      return cards.map(function (c) {
        return {
          // until the drop-down has loaded its options, keep the saved choice instead of wiping it
          preset: presetsReady ? val(c, "preset").value : ((saved[cards.indexOf(c)] || {}).preset || ""),
          name: val(c, "name").value.trim(), price: val(c, "price").value,
          days: val(c, "days").value, ratio: val(c, "ratio").value,
          inc: $$('input[name="inc"]:checked', c).map(function (cb) { return cb.value; })
        };
      });
    }
    function render() {
      var qs = read();
      set("tm_quotes", qs);
      cards.forEach(summary);
      addBtn.hidden = cards.every(function (c) { return !c.hidden; });
      var rows = [];
      qs.forEach(function (q, i) {
        var p = parseFloat(q.price), d = parseInt(q.days, 10);
        if (p > 0 && d > 0) rows.push({ name: q.name || fill(S.qQuote, { n: i + 1 }), price: p, days: d, per: p / d, ratio: parseInt(q.ratio, 10) });
      });
      if (rows.length < 2) { out.innerHTML = rows.length ? '<p class="hint">' + esc(S.qOneMore) + "</p>" : ""; return; }
      rows.sort(function (a, b) { return a.per - b.per; });
      out.innerHTML = '<ol class="rank">' + rows.map(function (r, k) {
        return '<li class="' + (k === 0 ? "best" : "") + '"><span class="rank-name">' + esc(r.name) +
          (k === 0 ? ' <span class="badge">' + esc(S.qLowest) + "</span>" : "") +
          (r.ratio > 4 ? '<span class="flag">⚠ ' + esc(S.qWarn) + "</span>" : "") +
          '</span><span class="rank-per"><strong>' + rm(r.per).replace(".00", "") + "</strong>" + esc(S.qPerDay) + "</span></li>";
      }).join("") + "</ol>";
    }
    box.addEventListener("input", render);
    box.addEventListener("change", render);
    addBtn.addEventListener("click", function () {
      var next = cards.find(function (c) { return c.hidden; });
      if (next) { next.hidden = false; val(next, "preset").focus(); }
      render();
    });
    $("#q-clear").addEventListener("click", function () {
      cards.forEach(function (c, i) {
        ["name", "price", "ratio"].forEach(function (n) { val(c, n).value = ""; });
        val(c, "days").value = 28; val(c, "preset").value = ""; setTip(c, null);
        $$('input[type="checkbox"]', c).forEach(function (cb) { cb.checked = false; });
        $(".q-edit", c).open = false;
        c.hidden = i > 1;
      });
      render();
    });
    render();
  }

  // ---------- taska / tadika compare: ranked by first-year cost (12 x monthly fee + registration/deposit)
  function nurseryCompare() {
    var box = $("#nu-compare"); if (!box) return;
    var cards = $$(".quote", box), out = $("#nu-result"), addBtn = $("#nu-add"), F = ["preset", "name", "fee", "reg_fee", "open", "close", "ratio"];
    var saved = get("tm_nursery", []), P = {};
    (TM.nu || []).forEach(function (o) { P[o.id] = o; });
    function val(c, n) { return c.querySelector('[name="' + n + '"]'); }
    function applyPreset(c, o) {
      val(c, "name").value = o.name;
      val(c, "fee").value = o.fee === null ? "" : o.fee;
      val(c, "reg_fee").value = o.reg === null ? "" : o.reg;
      $$('input[name="inc"]', c).forEach(function (cb) { cb.checked = !!(o.inc || {})[cb.value]; });
    }
    cards.forEach(function (c) {
      val(c, "preset").addEventListener("change", function () { var o = P[this.value]; if (o) applyPreset(c, o); render(); });
    });
    // "+ Add to comparison" on a government taska/tadika card
    document.addEventListener("click", function (e) {
      var b = e.target.closest("[data-nu-add]"); if (!b) return;
      var o = P[b.getAttribute("data-nu-add")]; if (!o) return;
      var c = cards.filter(function (q) { return !q.hidden && !val(q, "name").value && !val(q, "fee").value; })[0] ||
              cards.filter(function (q) { return q.hidden; })[0] || cards[cards.length - 1];
      c.hidden = false; val(c, "preset").value = o.id; applyPreset(c, o); render();
      b.textContent = S.qAdded;
      box.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    cards.forEach(function (c, i) {
      var q = saved[i] || {};
      F.forEach(function (k) { if (q[k]) val(c, k).value = q[k]; });
      $$('input[name="inc"]', c).forEach(function (cb) { cb.checked = (q.inc || []).indexOf(cb.value) >= 0; });
      if (q.name || q.fee) c.hidden = false;
    });
    function render() {
      var qs = cards.map(function (c) {
        var q = { inc: $$('input[name="inc"]:checked', c).map(function (cb) { return cb.value; }) };
        F.forEach(function (k) { q[k] = val(c, k).value.trim(); });
        return q;
      });
      set("tm_nursery", qs);
      addBtn.hidden = cards.every(function (c) { return !c.hidden; });
      var rows = [];
      qs.forEach(function (q, i) {
        var fee = parseFloat(q.fee) || 0, reg = parseFloat(q.reg_fee) || 0, sum = $(".q-sum", cards[i]);
        var hours = q.open && q.close ? q.open + " - " + q.close : "";
        var hasFee = q.fee !== "" && !isNaN(parseFloat(q.fee));
        if (hasFee && (fee > 0 || q.name)) {
          var year = fee * 12 + reg;
          sum.innerHTML = (year === 0 ? "<strong>" + esc(S.nuFree) + "</strong>" :
            "<strong>" + rm(fee).replace(".00", "") + "</strong>" + esc(S.nuMonth) + " · " + esc(S.nuYear) + " <strong>" + rm(year).replace(".00", "") + "</strong>") +
            (hours ? " · " + esc(hours) : "");
          sum.hidden = false;
          rows.push({ name: q.name || fill(S.nuOption, { n: i + 1 }), year: year, fee: fee, hours: hours, reg: q.inc.indexOf("reg") >= 0, ratio: q.ratio });
        } else sum.hidden = true;
      });
      if (rows.length < 2) { out.innerHTML = rows.length ? '<p class="hint">' + esc(S.nuOneMore) + "</p>" : ""; return; }
      rows.sort(function (a, b) { return a.year - b.year; });
      out.innerHTML = '<ol class="rank">' + rows.map(function (r, k) {
        return '<li class="' + (k === 0 ? "best" : "") + '"><span class="rank-name">' + esc(r.name) +
          (k === 0 ? ' <span class="badge">' + esc(S.nuCheapest) + "</span>" : "") +
          (r.hours ? '<span class="flag muted-flag">' + esc(r.hours) + "</span>" : "") +
          (!r.reg ? '<span class="flag">⚠ ' + esc(S.nuNotReg) + "</span>" : "") +
          '</span><span class="rank-per"><strong>' + (r.year === 0 ? esc(S.nuFree) : rm(r.year).replace(".00", "")) + "</strong> " + (r.year === 0 ? "" : esc(S.nuYear)) + "</span></li>";
      }).join("") + "</ol>";
    }
    box.addEventListener("input", render);
    box.addEventListener("change", render);
    addBtn.addEventListener("click", function () {
      var next = cards.find(function (c) { return c.hidden; });
      if (next) { next.hidden = false; val(next, "name").focus(); }
      render();
    });
    $("#nu-clear").addEventListener("click", function () {
      cards.forEach(function (c, i) {
        F.forEach(function (k) { val(c, k).value = ""; });
        $$('input[type="checkbox"]', c).forEach(function (cb) { cb.checked = false; });
        c.hidden = i > 1;
      });
      render();
    });
    render();
  }


  // ---------- home: 4 big stage tiles (before / pregnant / new mum / mum & kids). Each opens or closes its own list of
  // guides; none is open by default (home redesign, 4 Dec 2026). The stage is still saved (tm_stage) for the myth card.
  function homeTabs() {
    var tabs = $$(".stage-tab"); if (!tabs.length) return;
    function show(sv) {
      tabs.forEach(function (t) { t.setAttribute("aria-expanded", t.getAttribute("data-stage") === sv ? "true" : "false"); });
      $$(".stage-panel").forEach(function (p) { p.hidden = p.getAttribute("data-stage") !== sv; });
    }
    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        var v = t.getAttribute("data-stage"), open = t.getAttribute("aria-expanded") === "true";
        if (!open) set("tm_stage", v);
        show(open ? "" : v);
      });
    });
    TM.setStage = function (v) { set("tm_stage", v); };
  }

  function homeStage() {
    var due = parseDate(get("tm_due", "")), stage = get("tm_stage", "");
    if (!stage) stage = due ? (diffDays(today(), due) < 0 ? "new" : "preg") : (get("tm_fert", {}).lmp ? "before" : "preg");
    if (stage === "preg" && bornNow()) stage = "new";
    return stage;
  }

  // ---------- home: Today card for a mum whose due date is saved - her week, baby's size, progress, the week's
  // one thing to do, her shortcuts and the next dated things (from the antenatal schedule). Returns false when
  // the date isn't a current pregnancy, so the due tool shows its usual message instead.
  function homeToday() {
    var wrap = $("#hm-today"); if (!wrap) return;
    var hero = $("#hm-hero");
    TM.homeToday = function (due, fromClick) {
      var left = diffDays(today(), due), ga = 280 - left;
      if (left < 0 || ga < 0 || ga > 44 * 7) return false;
      var w = Math.floor(ga / 7), d = ga % 7, early = w < 4, pw = Math.min(Math.max(w, 4), 40);
      var info = early ? ["🌱", "", "", "", ""] : ((TM.weeks || {})[pw] || ["👶", "", "", "", ""]);
      var tri = w <= 13 ? 1 : (w <= 27 ? 2 : 3), pct = Math.min(100, Math.max(1, Math.round(ga / 280 * 100)));
      var dateTxt = today().toLocaleDateString(LOCALE, { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
      var link = early ? ["early-signs.html", S.earlyBtn] : ["weeks/" + pw + ".html", fill(S.readWeek, { w: pw })];
      var html = '<div class="hm-today">' +
        '<span class="hm-fruit" aria-hidden="true">' + info[0] + "</span>" +
        '<p class="hm-t-date">' + esc(dateTxt + " · " + S["hmTri" + tri]) + "</p>" +
        '<h2 class="hm-t-wk">' + esc(fill(S.hmWeek, { w: w })) + (d ? " <span>" + esc(fill(S.hmPlusDays, { d: d })) + "</span>" : "") + "</h2>" +
        '<p class="hm-t-size">' + esc(early ? S.early : fill(S.sizeOf, { size: info[1] })) +
        (info[2] ? "<br><span>" + esc(info[2] + " · " + info[3]) + "</span>" : "") + "</p>" +
        '<div class="hm-t-bar" role="progressbar" aria-label="' + esc(fill(S.wcBar, { w: Math.min(w, 40) })) + '" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '"><span style="width:' + pct + '%"></span></div>' +
        '<p class="hm-t-small">' + esc(fill(S.wcBar, { w: Math.min(w, 40) })) + " · " + esc(fill(left ? S.daysToGo : S.dueToday, { n: left, date: fmt(due) })) + "</p>" +
        (info[4] ? '<div class="hm-t-do"><b>' + esc(S.hmDo) + "</b>" + esc(info[4]) + "</div>" : "") +
        '<div class="hm-t-acts"><a class="hm-t-btn" href="' + link[0] + '">' + esc(link[1]) + ' →</a><button type="button" class="hm-t-btn o" id="hm-change">' + esc(S.hmChange) + "</button></div>" +
        '<button type="button" class="hm-t-new" id="hm-new">👋 ' + esc(S.hmNew) + "</button></div>";
      // shortcuts: what she has saved on this phone
      var bag = get("tm_bag", {}), packed = Object.keys(bag).filter(function (k) { return bag[k]; }).length, kl = get("tm_klinik", null);
      var chips = '<a class="hm-chip" href="hospital-bag.html">👜 ' + esc(S.hmBag) + (TM.bagTotal ? " <small>" + Math.min(packed, TM.bagTotal) + "/" + TM.bagTotal + "</small>" : "") + "</a>" +
        '<a class="hm-chip" href="antenatal.html">🩺 ' + esc(S.hmChecks) + "</a>" +
        (w >= 28 ? '<a class="hm-chip" href="labour.html">👣 ' + esc(S.hmKicks) + "</a>" : "") +
        '<a class="hm-chip" href="klinik.html">📞 ' + esc(kl && kl.tel ? S.hmKlinik : S.hmKlinikAdd) + "</a>" +
        '<a class="hm-chip" href="pantang.html">🍲 ' + esc(S.hmPantang) + "</a>";
      html += '<div class="hm-chips">' + chips + "</div>";
      // coming up: the next check-up step not ticked off on the antenatal page, then one planning nudge for her week
      var lmp = addDays(due, -280), t = today(), done = (get("tm_ante", {}) || {}).done || {}, ups = [];
      (TM.ante || []).some(function (it) {
        var key = it[0], a = it[1], b = it[2]; if (key === "kicks" || done[key]) return false;
        var start = addDays(lmp, a * 7), end = addDays(lmp, b * 7 + (b > a ? -1 : 0)); if (t > end) return false;
        var when = key === "booking" ? fill(S.anteBefore, { d: fmt(addDays(lmp, 12 * 7)) }) : (a === b ? fmt(start) : fmt(start) + " – " + fmt(end));
        var lbl = key === "post" ? S.antePost : a === 0 ? fill(S.anteBeforeWk, { b: b }) : a === b ? fill(S.anteWeek, { a: a }) : fill(S.anteWeeks, { a: a, b: b });
        ups.push({ ico: it[3], t: it[4], s: lbl + " · " + when, href: "antenatal.html", now: t >= start });
        return true;
      });
      [[24, 36, "🍲", S.hmNPantang, S.hmNPantangS, "confinement-cost.html"], [30, 37, "👜", S.hmNBag, S.hmNBagS, "hospital-bag.html"],
       [32, 41, "🚗", S.hmNCar, S.hmNCarS, "safety.html#car"], [14, 24, "✨", S.hmNNames, S.hmNNamesS, "names.html"]].forEach(function (n) {
        if (w >= n[0] && w < n[1] && ups.length < 2) ups.push({ ico: n[2], t: n[3], s: n[4], href: n[5] });
      });
      if (ups.length) {
        html += '<div class="hm-sec hm-up"><div class="hm-sh"><h2 class="hm-h">' + esc(S.hmUp) + '</h2><a href="antenatal.html">' + esc(S.hmUpAll) + " →</a></div>" +
          ups.map(function (u) {
            return '<a class="hm-next" href="' + u.href + '"><span class="hm-next-ic" aria-hidden="true">' + u.ico + "</span><span><b>" + esc(u.t) +
              (u.now ? ' <em class="hm-now">' + esc(S.hmNow) + "</em>" : "") + "</b><small>" + esc(u.s) + "</small></span></a>";
          }).join("") + "</div>";
      }
      wrap.innerHTML = html; wrap.hidden = false;
      if (hero) hero.hidden = true;
      $("#hm-change").addEventListener("click", function () {
        if (hero) { hero.hidden = false; hero.scrollIntoView({ block: "start" }); }
        var inp = $("#due-input"); if (inp) inp.focus();
      });
      // someone new on this phone (or a new pregnancy): forget the saved due date and show the welcome screen again
      $("#hm-new").addEventListener("click", function () {
        if (!window.confirm(fill(S.hmNewAsk, { d: fmt(due) }))) return;
        try { localStorage.removeItem("tm_due"); localStorage.removeItem("tm_stage"); } catch (e) { /* private mode */ }
        window.scrollTo(0, 0); location.reload();
      });
      homeWeeks(w);
      if (fromClick) wrap.scrollIntoView({ block: "start" });
      return true;
    };
  }

  // ---------- home: week strip - highlight this week and scroll the strip (not the page) to it
  function homeWeeks(cur) {
    var strip = $("#hm-weeks"); if (!strip) return;
    if (cur === undefined) {
      var due = parseDate(get("tm_due", "")); if (!due || bornNow()) return;
      var ga = 280 - diffDays(today(), due); if (ga < 0 || ga > 44 * 7) return;
      cur = Math.floor(ga / 7);
    }
    cur = Math.min(Math.max(cur, 4), 40);
    $$(".hm-wk", strip).forEach(function (a) { a.classList.toggle("now", +a.getAttribute("data-week") === cur); });
    var el = $('.hm-wk[data-week="' + cur + '"]', strip);
    if (el) strip.scrollLeft = el.offsetLeft - strip.offsetLeft - (strip.clientWidth - el.offsetWidth) / 2;
  }

  // ---------- home: Myth or fact? - a belief from one of the myth cards (her stage first), tap Myth or Fact to see
  // what doctors say; "Another one" picks the next. Text and links come from the pages' own myth sections.
  function homeMyth() {
    var box = $("#hm-myth"), list = TM.myths || []; if (!box || !list.length) return;
    var stage = homeStage(), mine = list.filter(function (m) { return m[5] === stage; }), pool = mine.length ? mine : list;
    var i = Math.floor(Math.random() * pool.length), more = $("#hm-myth-more");
    // shows the belief and the answer straight away (owner, 4 Dec 2026: "just give the answer right away")
    function render() {
      var m = pool[i % pool.length];
      if (more) more.href = m[4];
      box.innerHTML = '<span class="hm-myth-big" aria-hidden="true">' + m[0] + "</span>" +
        '<p class="hm-myth-q">' + esc(m[2]) + "</p>" +
        '<p class="hm-myth-ans"><b>' + esc(m[1] === "care" ? S.hmCare : S.hmIsMyth) + "</b> " + esc(m[3]) + "</p>" +
        '<div class="hm-myth-row"><a class="hm-m" href="' + m[4] + '">' + esc(S.hmRead) + ' →</a><button type="button" class="hm-f" id="hm-myth-next">' + esc(S.hmAnother) + " ›</button></div>";
      $("#hm-myth-next").addEventListener("click", function () { i++; render(); $("#hm-myth-next").focus(); });
    }
    render();
    $("#hm-myth-sec").hidden = false;
  }

  // ---------- home: the 2 newest questions from "Tanya ibu-ibu" (the invitation card stays if there are none)
  function homeAsks() {
    var ul = $("#hm-qs"), F = TM.forum || {}; if (!ul || !F.url || !F.key || !window.fetch) return;
    fetch(F.url.replace(/\/$/, "") + "/rest/v1/questions?select=id,title,answers&order=created_at.desc&limit=2", { headers: { apikey: F.key, Authorization: "Bearer " + F.key } })
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (rows) {
        if (!rows || !rows.length) return;
        ul.innerHTML = rows.map(function (r) {
          return '<li><a href="forum.html#q-' + encodeURIComponent(r.id) + '">' + esc(r.title) + "<small>💬 " + (+r.answers || 0) + "</small></a></li>";
        }).join("");
        ul.hidden = false;
        var card = $("#hm-asks .home-forum"); if (card) card.hidden = true;
      }).catch(function () { /* offline: keep the invitation card */ });
  }

  // ---------- vaccination dates from the baby's birth date (ticks saved on this phone)
  function vaccines() {
    var box = $("#vax-tool"); if (!box) return;
    var input = $("#vax-birth"), out = $("#vax-result"), st = get("tm_vax", { birth: "", done: {} });
    input.value = sharedDate("birth") || st.birth || "";
    function addMonths(d, m) { var x = new Date(d.getTime()); x.setUTCMonth(x.getUTCMonth() + m); return x; }
    function ageText(b, t) {  // "3 bulan 1 hari"
      var m = (t.getUTCFullYear() - b.getUTCFullYear()) * 12 + t.getUTCMonth() - b.getUTCMonth();
      if (addMonths(b, m) > t) m--;
      var d = diffDays(addMonths(b, m), t), days = d + " " + (d === 1 ? S.uDay : S.uDays);
      if (m <= 0) return days;
      return m + " " + (m === 1 ? S.uMonth : S.uMonths) + (d ? " " + days : "");
    }
    function when(n) { return n === 0 ? S.vaxToday : n === 1 ? S.vaxTomorrow : fill(S.vaxInDays, { n: n }); }
    function render() {
      var b = parseDate(input.value);
      if (!b) { out.innerHTML = ""; return; }
      st.birth = input.value; set("tm_vax", st); saveShared("birth", input.value);
      var t = today(), next = null, html = '<ol class="vax-list">', cal = [];
      (TM.vax || []).forEach(function (v, i) {
        var due = addMonths(b, v[0]), done = !!st.done[i], cls = "", status = "";
        if (done) { cls = "done"; status = S.vaxDone; }
        else {
          cal.push({ t: fill(S.calVax, { x: v[1] }), s: due, d: v[2] || "" });
          if (due < t) { cls = "late"; status = S.vaxLate; }
          else if (!next) { cls = "next"; next = { name: v[1], due: due }; status = fill(S.vaxNextRow, { w: when(diffDays(t, due)) }); }
        }
        html += '<li class="' + cls + '"><label class="vax-check"><input type="checkbox" data-i="' + i + '"' + (done ? " checked" : "") + "></label>" +
          '<div class="vax-main"><span class="vax-age">' + esc(v[0] === 0 ? S.vaxBirth : fill(S.vaxMonths, { m: v[0] })) + "</span>" +
          "<strong>" + esc(v[1]) + "</strong>" + (v[2] ? '<span class="muted small">' + esc(v[2]) + "</span>" : "") +
          (status ? '<span class="vax-status">' + esc(status) + "</span>" : "") + "</div>" +
          '<span class="vax-date">' + esc(fmt(due)) + "</span></li>";
      });
      // at a glance: baby's age today, and the next vaccine
      var born = diffDays(b, t) >= 0;
      var tiles = '<div class="stats vax-stats"><div class="stat t1"><p class="stat-label">' + esc(S.vaxAgeLbl) + '</p><p class="stat-big">' +
        esc(born ? ageText(b, t) : S.vaxNotYet) + '</p><p class="stat-small">' + esc(fill(born ? S.vaxBorn : S.vaxBornDue, { date: fmt(b) })) + "</p></div>" +
        '<div class="stat t2"><p class="stat-label">' + esc(S.vaxNextLbl) + "</p>" +
        (next ? '<p class="stat-big">' + esc(fmt(next.due)) + '</p><p class="stat-small">' + esc(next.name) + " · " + esc(when(diffDays(t, next.due))) + "</p>"
              : '<p class="stat-small">' + esc(S.vaxNoneAhead) + "</p>") + "</div></div>";
      out.innerHTML = tiles + html + "</ol>" + calBar("vaksin", cal);
    }
    input.addEventListener("change", render);
    out.addEventListener("change", function (e) {
      var cb = e.target.closest("input[data-i]"); if (!cb) return;
      st.done[cb.getAttribute("data-i")] = cb.checked; set("tm_vax", st); render();
    });
    refNote(input, "birth", render);
    render();
  }

  // ---------- after-birth documents: JPN deadline (60 days Peninsular, 14 Sabah/Sarawak), MyKad at 12, EPF from 14
  function afterBirth() {
    var box = $("#docs-tool"); if (!box) return;
    var input = $("#docs-birth"), out = $("#docs-result"), pills = $$(".pill-opt[data-r]", box);
    var st = get("tm_docs_info", null);
    if (!st) {  // first visit: reuse a birth date the mum already typed on the vaccine or pantang page
      var vx = get("tm_vax", {}), pt = get("tm_pantang", {});
      st = { birth: vx.birth || (pt.kind === "birth" ? pt.date : "") || "", region: "pen" };
    }
    input.value = sharedDate("birth") || st.birth || "";
    function addYears(d, y) { var x = new Date(d.getTime()); x.setUTCFullYear(x.getUTCFullYear() + y); return x; }
    function setRegion(r) {
      st.region = r;
      pills.forEach(function (p) { p.setAttribute("aria-pressed", p.getAttribute("data-r") === r ? "true" : "false"); });
    }
    function render() {
      var b = parseDate(input.value), epfLine = $("#sv-epf-date");
      if (!b) { out.innerHTML = ""; if (epfLine) epfLine.hidden = true; return; }
      st.birth = input.value; set("tm_docs_info", st); saveShared("birth", input.value);
      var limit = st.region === "pen" ? 60 : 14, last = addDays(b, limit - 1), left = diffDays(today(), last), dayN = diffDays(b, today()) + 1;
      var regSmall = left > 0 ? fill(S.dLeft, { n: left }) : left === 0 ? S.dLastDay : (st.region === "pen" ? S.dLatePen : S.dLateSS);
      var epf = addYears(b, 14);
      out.innerHTML = '<div class="stats">' +
        '<div class="stat t1' + (left < 0 ? " late" : "") + '"><p class="stat-label">' + esc(S.dRegBy) + '</p><p class="stat-big">' + esc(fmt(last)) + "</p>" +
        (dayN >= 1 && dayN <= limit ? '<div class="progress" role="progressbar" aria-label="' + esc(fill(S.dDayBar, { d: dayN, n: limit })) + '" aria-valuemin="0" aria-valuemax="' + limit + '" aria-valuenow="' + dayN + '"><span style="width:' + Math.round(dayN / limit * 100) + '%"></span></div>' : "") +
        '<p class="stat-small">' + esc((dayN >= 1 && dayN <= limit ? fill(S.dDayOf, { d: dayN, n: limit }) + " · " : "") + regSmall) + "</p></div>" +
        '<div class="stat t2"><p class="stat-label">' + esc(S.dMyKad) + '</p><p class="stat-big">' + esc(fmt(addYears(b, 12))) + '</p><p class="stat-small">' + esc(S.dMyKadSmall) + "</p></div>" +
        '<div class="stat"><p class="stat-label">' + esc(S.dEpf) + '</p><p class="stat-big">' + esc(fmt(epf)) + '</p><p class="stat-small">' + esc(S.dEpfSmall) + "</p></div></div>";
      out.innerHTML += calBar("daftar-kelahiran", [{ t: S.calReg, s: last, d: S.dRegBy }]);
      if (epfLine) { epfLine.textContent = fill(S.dEpfFrom, { d: fmt(epf) }); epfLine.hidden = false; }
    }
    pills.forEach(function (p) { p.addEventListener("click", function () { setRegion(p.getAttribute("data-r")); set("tm_docs_info", st); render(); }); });
    input.addEventListener("change", render);
    setRegion(st.region || "pen");
    refNote(input, "birth", render);
    render();
  }

  // ---------- delivery cost: government hospital bill from MOH rates (TM.gov) + private hospital state filter
  function deliveryCost() {
    var box = $("#gov-tool");
    if (box && TM.gov) {
      var G = TM.gov, st = get("tm_gov", { cls: "c3", type: "normal", days: 2, ac: true }), days = $("#gv-days"), ac = $("#gv-ac"), out = $("#gv-result");
      var defDays = { normal: 2, assisted: 2, twins: 3, csec: 3 };
      function press(g, v) { $$('.pill-opt[data-g="' + g + '"]', box).forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-v") === v ? "true" : "false"); }); }
      function render() {
        var n = Math.max(1, Math.min(14, parseInt(days.value, 10) || 1)), base = st.cls.slice(0, 2);
        st.days = n; st.ac = ac.checked; set("tm_gov", st);
        var fee = G.d[st.type][base], ward = G.w[st.cls][ac.checked ? 1 : 0] * n, care = G.t[base] * n, room = base === "c1" ? G.room : 0;
        var total = fee + ward + care + room;
        var rows = [[S.gvFee, fee], [fill(S.gvWard, { n: n }), ward], [fill(S.gvCare, { n: n }), care]];
        if (room) rows.push([st.type === "csec" ? S.gvTheatre : S.gvRoom, room]);
        out.innerHTML = '<div class="gv-total"><p class="stat-label">' + esc(S.gvEstimate) + '</p><p class="stat-big">' + esc(rm(total).replace(".00", "")) + "</p></div>" +
          '<ul class="gv-break">' + rows.map(function (r) { return "<li><span>" + esc(r[0]) + "</span><strong>" + esc(r[1] ? rm(r[1]).replace(".00", "") : S.gvFree) + "</strong></li>"; }).join("") + "</ul>";
      }
      $$(".pill-opt[data-g]", box).forEach(function (b) {
        b.addEventListener("click", function () {
          var g = b.getAttribute("data-g"), v = b.getAttribute("data-v");
          st[g] = v; press(g, v);
          if (g === "type") days.value = defDays[v];
          render();
        });
      });
      days.addEventListener("input", render); ac.addEventListener("change", render);
      days.value = st.days || 2; ac.checked = st.ac !== false; press("cls", st.cls); press("type", st.type); render();
    }
  }

  // ---------- state chips: filter the cards (data-state) inside the list named by data-for
  function stateChips() {
    $$(".state-chips[data-for]").forEach(function (bar) {
      var list = document.getElementById(bar.getAttribute("data-for")), chips = $$(".chip-btn", bar);
      var askBox = bar.getAttribute("data-ask") ? document.getElementById(bar.getAttribute("data-ask")) : null;
      if (!list) return;
      chips.forEach(function (c) {
        c.addEventListener("click", function () {
          var s = c.getAttribute("data-state");
          chips.forEach(function (o) { o.setAttribute("aria-pressed", o === c ? "true" : "false"); });
          $$("[data-state]", list).forEach(function (h) { var hs = h.getAttribute("data-state"); h.hidden = !!s && hs !== s && hs !== "*"; });
          if (askBox) {
            var any = false;
            $$("li", askBox).forEach(function (li) { li.hidden = !!s && li.getAttribute("data-state") !== s; if (!li.hidden) any = true; });
            askBox.hidden = !any;
          }
        });
      });
    });
  }

  // ---------- "Sort by" drop-downs for card lists (confinement centres, taska/tadika): reorder by data-s-<key>
  function cardSort() {
    $$("select[data-sort-for]").forEach(function (sel) {
      var list = document.getElementById(sel.getAttribute("data-sort-for")); if (!list) return;
      var key = "tm_sort_" + list.id;
      function apply() {
        var v = sel.value.split(":"), k = "data-s-" + v[0], dir = v[1] === "desc" ? -1 : 1;
        var cards = $$(":scope > [" + k + "]", list);
        cards.sort(function (a, b) {
          var x = a.getAttribute(k), y = b.getAttribute(k), nx = parseFloat(x), ny = parseFloat(y);
          var c = !isNaN(nx) && !isNaN(ny) ? nx - ny : x.localeCompare(y);
          return c * dir || a.getAttribute("data-s-name").localeCompare(b.getAttribute("data-s-name"));
        });
        cards.forEach(function (c) { list.appendChild(c); });
      }
      var saved = get(key, "");
      if (saved && $('option[value="' + saved + '"]', sel)) sel.value = saved;
      sel.addEventListener("change", function () { set(key, sel.value); apply(); });
      apply();
    });
  }

  // ---------- big tabs on many pages: only the chosen panel shows, so there's little to scroll.
  // Remembers the choice per group; data-hash groups also read/write #key; data-count tabs show ticked/total.
  function tabGroups() {
    $$(".dtabs[data-group]").forEach(function (bar) {
      var g = bar.getAttribute("data-group"), btns = $$(".dtab", bar), panels = $$('.dpanel[data-group="' + g + '"]');
      var keys = btns.map(function (b) { return b.getAttribute("data-tab"); });
      function panel(k) { return panels.filter(function (p) { return p.getAttribute("data-tab") === k; })[0]; }
      function show(k, save) {
        btns.forEach(function (b) { var on = b.getAttribute("data-tab") === k; b.setAttribute("aria-selected", on ? "true" : "false"); b.tabIndex = on ? 0 : -1; });
        panels.forEach(function (p) { p.hidden = p.getAttribute("data-tab") !== k; });
        if (save) set("tm_tab_" + g, k);
      }
      function counts() {
        btns.forEach(function (b) {
          if (!b.hasAttribute("data-count")) return;
          var p = panel(b.getAttribute("data-tab")); if (!p) return;
          var cbs = $$('input[type="checkbox"][data-key]', p), n = cbs.filter(function (c) { return c.checked; }).length;
          var big = $(".dt-big", b); if (big) big.textContent = n + " / " + cbs.length;
          b.classList.toggle("all-done", cbs.length > 0 && n === cbs.length);
        });
      }
      btns.forEach(function (b, i) {
        b.addEventListener("click", function () {
          var k = b.getAttribute("data-tab"); show(k, true);
          if (bar.hasAttribute("data-hash")) { try { history.replaceState(null, "", "#" + k); } catch (e) { /* file:// */ } }
        });
        b.addEventListener("keydown", function (e) {
          var d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0; if (!d) return;
          var n = btns[(i + d + btns.length) % btns.length]; n.focus(); n.click(); e.preventDefault();
        });
      });
      document.addEventListener("change", counts);
      document.addEventListener("click", function (e) { if (e.target.closest("#bag-reset")) setTimeout(counts, 0); });
      counts();
      var h = location.hash.replace("#", ""), saved = get("tm_tab_" + g, ""), def = bar.getAttribute("data-default");
      show(bar.hasAttribute("data-hash") && keys.indexOf(h) >= 0 ? h : keys.indexOf(saved) >= 0 ? saved : keys.indexOf(def) >= 0 ? def : keys[0], false);
      // in-page links like <a href="#nanny"> switch to that tab
      if (bar.hasAttribute("data-hash")) window.addEventListener("hashchange", function () {
        var k = location.hash.replace("#", "");
        if (keys.indexOf(k) >= 0) { show(k, true); bar.scrollIntoView({ block: "start", behavior: "smooth" }); }
      });
    });
  }

  // ---------- light / dark switch (saved on this phone; the <head> script applies it before the page paints)
  function themeSwitch() {
    var btn = $("#theme-btn"); if (!btn) return;
    var root = document.documentElement, mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
    function current() { return root.getAttribute("data-theme") || (mq && mq.matches ? "dark" : "light"); }
    function label() {
      var dark = current() === "dark";
      btn.setAttribute("aria-label", dark ? S.toLight : S.toDark); btn.title = dark ? S.toLight : S.toDark;
      btn.setAttribute("data-mode", dark ? "dark" : "light");
    }
    btn.addEventListener("click", function () {
      var next = current() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next); set("tm_theme", next); label();
    });
    label();
  }

  // ---------- breast milk: "use by" from when it was expressed and where it is stored (KKM times)
  function milk() {
    var box = $("#milk-tool"); if (!box) return;
    var when = $("#milk-when"), where = $("#milk-where"), out = $("#milk-result");
    var n = new Date(); n.setMinutes(n.getMinutes() - n.getTimezoneOffset());
    when.value = n.toISOString().slice(0, 16);
    function render() {
      var t = when.value ? new Date(when.value) : null, opt = where.options[where.selectedIndex];
      if (!t || isNaN(t)) { out.innerHTML = ""; return; }
      var hrs = parseFloat(opt.getAttribute("data-h")), use = new Date(t.getTime() + hrs * 3600 * 1000);
      var txt = use.toLocaleString(LOCALE, { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
      out.innerHTML = '<div class="stat t1"><p class="stat-label">' + esc(S.milkUseBy) + '</p><p class="stat-big">' + esc(txt) + "</p>" +
        '<p class="stat-small">' + esc(fill(S.milkLabel, { a: t.toLocaleString(LOCALE, { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) })) + "</p></div>";
    }
    when.addEventListener("input", render); where.addEventListener("change", render); render();
  }

  // ---------- baby names: search, filter by boy/girl, favourites saved on this phone
  function names() {
    var box = $("#names-tool"); if (!box) return;
    var q = $("#nm-q"), list = $("#nm-list"), fav = get("tm_names_fav", {}), filter = "all", origin = "all";
    var oBtns = $$(".nm-origin .chip-btn", box);
    oBtns.forEach(function (b) { b.addEventListener("click", function () {
      origin = b.getAttribute("data-o"); oBtns.forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); }); render(); }); });
    var segs = $$(".nm-seg button", box), letter = "all", azBtns = $$("#nm-az button", box), count = $("#nm-count");
    azBtns.forEach(function (b) { b.addEventListener("click", function () {
      letter = b.getAttribute("data-l"); azBtns.forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); }); render(); }); });
    function render() {
      var qq = (q.value || "").toLowerCase().trim(), rows = (TM.names || []).filter(function (n) {
        if (filter === "fav" && !fav[n[0]]) return false;
        if (origin !== "all" && n[3] !== origin) return false;
        if (filter === "m" || filter === "f") { if (n[1] !== filter && n[1] !== "u") return false; }
        if (letter !== "all" && n[0].charAt(0).toUpperCase() !== letter) return false;
        return !qq || (n[0] + " " + n[2]).toLowerCase().indexOf(qq) >= 0;
      }).sort(function (a, b) { return a[0].localeCompare(b[0]); });
      count.textContent = fill(S.nmCount, { n: rows.length });
      var lastL = "";
      list.innerHTML = rows.length ? rows.map(function (n) {
        var L = n[0].charAt(0).toUpperCase(), head = "";
        if (letter === "all" && L !== lastL) { head = '<li class="nm-letter" aria-hidden="true">' + esc(L) + "</li>"; lastL = L; }
        return head + '<li class="nm-' + n[1] + '"><div><strong>' + esc(n[0]) + '</strong><span class="muted">' + (n[1] === "u" ? '<span class="nm-uni">' + esc(S.nmUni) + "</span> " : "") + esc(n[2]) + "</span></div>" +
          '<button type="button" class="nm-fav" data-n="' + esc(n[0]) + '" aria-pressed="' + (fav[n[0]] ? "true" : "false") + '" aria-label="' + esc(S.nmFav) + '">' + (fav[n[0]] ? "♥" : "♡") + "</button></li>";
      }).join("") : '<li class="muted">' + esc(S.nmNone) + "</li>";
    }
    segs.forEach(function (b) { b.addEventListener("click", function () {
      filter = b.getAttribute("data-f"); segs.forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); }); render(); }); });
    q.addEventListener("input", render);
    list.addEventListener("click", function (e) {
      var b = e.target.closest(".nm-fav"); if (!b) return;
      var k = b.getAttribute("data-n"); if (fav[k]) delete fav[k]; else fav[k] = 1; set("tm_names_fav", fav); render();
    });
    render();
  }

  // ---------- fertile days: ovulation about 14 days before the next period
  function fertility() {
    var box = $("#fert-tool"); if (!box) return;
    var lmp = $("#fert-lmp"), cyc = $("#fert-cycle"), out = $("#fert-result"), st = get("tm_fert", {});
    if (st.lmp) lmp.value = st.lmp; if (st.cycle) cyc.value = st.cycle;
    function render() {
      var d = parseDate(lmp.value), c = Math.max(21, Math.min(40, parseInt(cyc.value, 10) || 28));
      if (!d) { out.innerHTML = ""; return; }
      set("tm_fert", { lmp: lmp.value, cycle: c });
      var ov = addDays(d, c - 14), from = addDays(ov, -5), to = addDays(ov, 1), next = addDays(d, c), due = addDays(d, 280);
      var t = today(), dayN = diffDays(d, t) + 1, inWin = t >= from && t <= to, nextDone = false;
      if (dayN < 1) { out.innerHTML = '<p class="err">' + esc(S.fBad) + "</p>"; return; }
      function cls(end) { if (t > end) return " past"; if (nextDone) return ""; nextDone = true; return " next"; }
      out.innerHTML = '<div class="stats lv-stats">' +
        '<div class="stat t1"><p class="stat-label">' + esc(S.fTodayLbl) + '</p><p class="stat-big">' + esc(fill(S.fDayN, { n: dayN })) + '</p><p class="stat-small">' +
          esc(dayN > c ? fill(S.fLate, { d: fmt(next) }) : S.fDay1) + "</p></div>" +
        '<div class="stat' + cls(to) + '"><p class="stat-label">' + esc(S.fWindow) + '</p><p class="stat-big">' + esc(fmt(from).replace(/ \d{4}$/, "")) + " – " + esc(fmt(to)) + '</p><p class="stat-small">' +
          esc(cap(inWin ? S.fNow : relDay(t, from)) + " · " + S.fWindowSmall) + "</p></div>" +
        '<div class="stat' + cls(ov) + '"><p class="stat-label">' + esc(S.fOv) + '</p><p class="stat-big">' + esc(fmt(ov)) + '</p><p class="stat-small">' + esc(cap(relDay(t, ov))) + "</p></div>" +
        '<div class="stat' + cls(next) + '"><p class="stat-label">' + esc(S.fNext) + '</p><p class="stat-big">' + esc(fmt(next)) + '</p><p class="stat-small">' +
          esc(cap(relDay(t, next)) + " · " + fill(S.fDue, { d: fmt(due) })) + "</p></div></div>";
    }
    lmp.addEventListener("change", render); cyc.addEventListener("input", render); render();
  }

  // ---------- kick counter + contraction timer (kept on this phone)
  function labour() {
    var k = $("#kick-tool");
    if (k) {
      var kc = $("#kick-count"), kt = $("#kick-time"), kst = get("tm_kicks", { start: 0, n: 0 }), timer;
      function kr() {
        kc.textContent = kst.n;
        if (!kst.start) { kt.textContent = S.kickIdle; return; }
        var mins = Math.floor((Date.now() - kst.start) / 60000);
        kt.textContent = kst.n >= 10 ? fill(S.kickDone, { m: mins }) : fill(S.kickRunning, { m: mins });
      }
      $("#kick-btn").addEventListener("click", function () { if (!kst.start) kst.start = Date.now(); kst.n += 1; set("tm_kicks", kst); kr(); });
      $("#kick-reset").addEventListener("click", function () { kst = { start: 0, n: 0 }; set("tm_kicks", kst); kr(); });
      timer = setInterval(kr, 30000); kr();
    }
    var c = $("#con-tool");
    if (c) {
      var btn = $("#con-btn"), log = $("#con-log"), sum = $("#con-sum"), cst = get("tm_con", []), cur = null, tick;
      // circle button like the kick counter (3 Dec 2026): while timing, big running time + small 'Stop'
      function conLabel() {
        if (cur) btn.innerHTML = "<span>" + mmss(Date.now() - cur.s) + "</span><small>" + esc(S.conStop) + "</small>";
        else btn.textContent = S.conStart;
      }
      function mmss(ms) { var s2 = Math.round(ms / 1000); return Math.floor(s2 / 60) + ":" + ("0" + (s2 % 60)).slice(-2); }
      function cr() {
        conLabel();
        btn.classList.toggle("running", !!cur);
        var rows = cst.slice(-8).reverse();
        log.innerHTML = rows.map(function (r, i) {
          var prev = cst[cst.length - 1 - i - 1];
          return "<li><span>" + new Date(r.s).toLocaleTimeString(LOCALE, { hour: "numeric", minute: "2-digit" }) + "</span><span>" + esc(S.conLasts) + " <strong>" + mmss(r.e - r.s) +
            "</strong></span><span>" + (prev ? esc(S.conApart) + " <strong>" + mmss(r.s - prev.s) + "</strong>" : "") + "</span></li>";
        }).join("");
        var last = cst.slice(-4);
        if (last.length >= 3) {
          var gaps = [], lens = [];
          for (var i = 1; i < last.length; i++) gaps.push(last[i].s - last[i - 1].s);
          last.forEach(function (r) { lens.push(r.e - r.s); });
          var avg = function (a) { return a.reduce(function (x, y) { return x + y; }, 0) / a.length; };
          sum.textContent = fill(S.conAvg, { gap: mmss(avg(gaps)), len: mmss(avg(lens)) });
        } else sum.textContent = S.conHint;
      }
      btn.addEventListener("click", function () {
        if (!cur) { cur = { s: Date.now() }; tick = setInterval(conLabel, 1000); }
        else { clearInterval(tick); cur.e = Date.now(); cst.push(cur); cur = null; set("tm_con", cst.slice(-50)); }
        cr();
      });
      $("#con-reset").addEventListener("click", function () { cst = []; set("tm_con", cst); cr(); });
      cr();
    }
  }

  // ---------- "are you sure?" before any button that clears saved data (owner asked, 3 Dec 2026)
  // Buttons carry data-confirm (the question) and data-yes (the confirm label). This listener runs first (capture phase),
  // stops the click, asks, and replays the click on Yes - so each tool's own handler stays as it was.
  function sureAsk() {
    var dlg = null, msg, yes, pending = null;
    function make() {
      dlg = document.createElement("dialog"); dlg.className = "sure";
      dlg.innerHTML = '<p class="sure-q"></p><div class="sure-btns"><button type="button" class="btn ghost sure-no"></button><button type="button" class="btn sure-yes"></button></div>';
      document.body.appendChild(dlg);
      msg = $(".sure-q", dlg); yes = $(".sure-yes", dlg);
      $(".sure-no", dlg).textContent = S.sureNo;
      $(".sure-no", dlg).addEventListener("click", function () { pending = null; dlg.close(); });
      yes.addEventListener("click", function () { var el = pending; pending = null; dlg.close(); if (el) { el._sure = true; el.click(); } });
      dlg.addEventListener("click", function (e) { if (e.target === dlg) { pending = null; dlg.close(); } });  // tap outside = cancel
    }
    document.addEventListener("click", function (e) {
      var el = e.target.closest ? e.target.closest("[data-confirm]") : null; if (!el) return;
      if (el._sure) { el._sure = false; return; }   // the replayed click after Yes
      e.preventDefault(); e.stopImmediatePropagation();
      var q = el.getAttribute("data-confirm");
      if (!window.HTMLDialogElement) { if (window.confirm(q)) { el._sure = true; el.click(); } return; }
      if (!dlg) make();
      pending = el; msg.textContent = q; yes.textContent = el.getAttribute("data-yes") || S.sureYes;
      dlg.showModal();   // focus lands on Cancel, the safe choice
    }, true);
  }

  // ---------- lets phones add the site to the home screen as an app (3 Dec 2026). sw.js caches nothing.
  function appWorker() {
    if (!("serviceWorker" in navigator) || location.protocol !== "https:" && location.hostname !== "localhost") return;
    try { navigator.serviceWorker.register(TM.root + "sw.js").catch(function () {}); } catch (e) {}
  }

  // ---------- after moveIn(): a one-time note at the top of the page that Teman Mama is now Ibunga (and, if her saved data
  // came across, that it did). Mentions the old home-screen icon, which still points at the old address.
  function movedNote() {
    var k = get("tm_moved_note", ""); if (!k) return;
    try { localStorage.removeItem("tm_moved_note"); localStorage.setItem("tm_moved_seen", "1"); } catch (e) { /* private mode */ }
    var main = $("#main"); if (!main) return;
    var box = document.createElement("div"); box.className = "card moved-note"; box.setAttribute("role", "status");
    box.innerHTML = '<p class="moved-t"></p><p class="muted moved-s"></p><button type="button" class="link-btn moved-x"></button>';
    $(".moved-t", box).textContent = S.movedT;
    $(".moved-s", box).textContent = (k === "d" ? S.movedData + " " : "") + S.movedIcon;
    var x = $(".moved-x", box); x.textContent = S.movedOk;
    x.addEventListener("click", function () { box.remove(); });
    main.insertBefore(box, main.firstChild);
  }

  // ---------- "Install the app" (only built when config.INSTALL_BUTTON is on; owner, 8 Dec 2026). [data-install] = the
  // footer link and the home card, shown only on a phone that can install: Android Chrome / Samsung Internet fire
  // beforeinstallprompt and get the browser's own prompt; iPhone / iPad have no prompt, so the button shows the 3 steps.
  // Hidden when already installed, on computers, and in other browsers. "Not now" hides the home card for 60 days.
  function installApp() {
    var spots = $$("[data-install]"); if (!spots.length) return;
    if ((window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true) return;
    var ua = navigator.userAgent || "";
    var ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    var android = /Android/.test(ua);
    if (!ios && !android) return;
    var bip = null, dlg = null, can = false;
    var later = Date.now() - (+get("tm_inst_later", 0) || 0) < 60 * DAY;
    function show() { spots.forEach(function (el) { el.hidden = !can || (later && el.id === "hm-install"); }); }
    function steps() {
      if (!window.HTMLDialogElement) { window.alert(S.instT + "\n\n1. " + S.instIos1 + "\n2. " + S.instIos2 + "\n3. " + S.instIos3); return; }
      if (!dlg) {
        dlg = document.createElement("dialog"); dlg.className = "sure inst-dlg";
        dlg.innerHTML = '<p class="sure-q"></p><ol class="inst-steps"><li></li><li></li><li></li></ol><div class="sure-btns"><button type="button" class="btn"></button></div>';
        document.body.appendChild(dlg);
        $(".sure-q", dlg).textContent = S.instT;
        var li = $$(".inst-steps li", dlg);
        li[0].textContent = S.instIos1; li[1].textContent = S.instIos2; li[2].textContent = S.instIos3;
        var ok = $(".sure-btns .btn", dlg); ok.textContent = S.instOk;
        ok.addEventListener("click", function () { dlg.close(); });
        dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });  // tap outside = close
      }
      dlg.showModal();
    }
    document.addEventListener("click", function (e) {
      if (!e.target.closest) return;
      if (e.target.closest("[data-install-later]")) { set("tm_inst_later", Date.now()); later = true; show(); return; }
      if (!e.target.closest("[data-install-go]")) return;
      if (bip) {
        var p = bip; bip = null; can = false; show();   // a prompt works once; Chrome sends a new one later if she says no
        p.prompt();
      } else if (ios) steps();
    });
    window.addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); bip = e; can = true; show(); });
    window.addEventListener("appinstalled", function () { bip = null; can = false; show(); });
    if (ios) { can = true; show(); }
  }

  // ---------- hospital bag
  function bag() {
    var boxes = $$("input[data-key]"); if (!boxes.length) return;
    var storeEl = document.querySelector("[data-store]");
    var storeKey = storeEl ? storeEl.getAttribute("data-store") : "tm_bag";
    var txtProg = (storeEl && storeEl.getAttribute("data-progress")) || S.bagProgress;
    var txtDone = (storeEl && storeEl.getAttribute("data-done")) || S.bagDone;
    var st = get(storeKey, {}), prog = $("#bag-progress");
    function upd() {
      var n = boxes.filter(function (b) { return b.checked; }).length;
      prog.textContent = n === boxes.length ? txtDone : fill(txtProg, { n: n, t: boxes.length });
      var bar = $("#bag-bar"); if (bar) bar.style.width = Math.round(n / boxes.length * 100) + "%";
    }
    boxes.forEach(function (b) {
      b.checked = !!st[b.getAttribute("data-key")];
      b.addEventListener("change", function () { st[b.getAttribute("data-key")] = b.checked; set(storeKey, st); upd(); });
    });
    $("#bag-reset").addEventListener("click", function () { st = {}; set(storeKey, st); boxes.forEach(function (b) { b.checked = false; }); upd(); });
    upd();
  }

  // ---------- leave calculator
  function leave() {
    var box = $("#leave-tool"); if (!box) return;
    var birth = $("#lv-birth"), ms = $("#lv-mstart"), ps = $("#lv-pstart"), out = $("#lv-result");
    var st = get("tm_leave", {});
    birth.value = sharedDate("birth") || st.birth || "";
    ms.value = st.ms || ""; ps.value = st.ps || "";
    function run() {
      var b = parseDate(birth.value);
      if (!b) { out.innerHTML = '<p class="err">' + esc(S.lvNeed) + "</p>"; return; }
      set("tm_leave", { birth: birth.value, ms: ms.value, ps: ps.value });
      saveShared("birth", birth.value);
      var m = parseDate(ms.value) || b, p = parseDate(ps.value) || b;
      // three stat tiles: mum's leave, back to work, dad's leave
      function tile(label, big, small, cls) {
        return '<div class="stat ' + (cls || "") + '"><p class="stat-label">' + esc(label) + '</p><p class="stat-big">' + esc(big) + "</p>" +
          (small ? '<p class="stat-small">' + esc(small) + "</p>" : "") + "</div>";
      }
      // first tile: when leave starts, or how far into it you are today
      var t = today(), dayNo = diffDays(m, t) + 1, first;
      if (dayNo >= 1 && dayNo <= 98) {
        first = '<div class="stat t1"><p class="stat-label">' + esc(S.lvTodayLbl) + '</p><p class="stat-big">' + esc(fill(S.pDayOf, { d: dayNo, n: 98 })) + "</p>" +
          '<div class="progress" role="progressbar" aria-label="' + esc(fill(S.lvDayBar, { d: dayNo, n: 98 })) + '" aria-valuemin="0" aria-valuemax="98" aria-valuenow="' + dayNo + '"><span style="width:' + Math.round(dayNo / 98 * 100) + '%"></span></div>' +
          '<p class="stat-small">' + esc(fill(S.pLeft, { n: 98 - dayNo, date: fmt(m) })) + "</p></div>";
      } else {
        first = tile(S.lvStartLbl, fmt(m), dayNo < 1 ? (dayNo === 0 ? S.lvTomorrow : fill(S.lvAway, { n: 1 - dayNo })) : "", "t1");
      }
      var h = '<div class="stats lv-stats">' + first +
        tile(S.lvMatEnds, fmt(addDays(m, 97)), fill(dayNo > 98 ? S.lvDone : S.lvLast, { n: 98 }), "t2") +
        tile(S.lvBackLbl, fmt(addDays(m, 98)), S.lvBackNote, "t3") +
        tile(S.lvPatEnds, fmt(addDays(p, 6)), fill(S.lvPatSmall, { a: fmt(p), n: 7 }), "") + "</div>";
      if (diffDays(m, b) > 30) h += '<p class="err">' + esc(S.lvEarly) + "</p>";
      out.innerHTML = h;
    }
    $("#lv-go").addEventListener("click", run);
    refNote(birth, "birth", run);
    if (birth.value) run();
  }

  // ---------- area pickers (prices + nursery share the saved area)
  function areaPicker(stateSel, distSel, states, onChange) {
    var area = get("tm_area", {});
    stateSel.innerHTML = '<option value="">' + esc(S.allMy) + "</option>" +
      Object.keys(states).sort().map(function (s) { return '<option value="' + esc(s) + '">' + esc(s) + "</option>"; }).join("");
    function fillDist() {
      var s = stateSel.value;
      distSel.disabled = !s;
      distSel.innerHTML = '<option value="">' + esc(S.allDist) + "</option>" +
        (s ? states[s].map(function (d) { return '<option value="' + esc(d) + '">' + esc(d) + "</option>"; }).join("") : "");
    }
    if (area.state && states[area.state]) stateSel.value = area.state;
    fillDist();
    if (area.district && stateSel.value && states[stateSel.value].indexOf(area.district) >= 0) distSel.value = area.district;
    stateSel.addEventListener("change", function () { fillDist(); save(); });
    distSel.addEventListener("change", save);
    function save() { set("tm_area", { state: stateSel.value, district: distSel.value }); onChange(stateSel.value, distSel.value); }
    onChange(stateSel.value, distSel.value);
  }

  // ---------- prices
  function prices() {
    var tables = $("#pr-tables"); if (!tables) return;
    var shopCache = {};
    var pics = {};
    var picsReady = fetch(TM.root + "data/product-images.json?v=" + TM.ver).then(function (r) { return r.ok ? r.json() : {}; })
      .then(function (j) { pics = j || {}; }).catch(function () { /* pictures are optional */ });
    Promise.all([fetch(TM.root + "data/prices-summary.json?v=" + TM.ver).then(function (r) { if (!r.ok) throw 0; return r.json(); }), picsReady]).then(function (res) {
      var data = res[0];
      var sortSel = $("#pr-sort");
      function nameOf(it) { return LANG === "ms" && it.nm ? it.nm : it.n; }
      // Pack sizes come from Malay data ("1 biji", "1 botol", "+-450g", "920 ML"). English pages get English words,
      // and both languages get one style for weights and volumes (owner, 7 Dec 2026: "standardise the language").
      var UNIT_EN = { biji: ["piece", "pcs"], batang: ["piece", "pieces"], bekas: ["tub", "tubs"], botol: ["bottle", "bottles"],
        bungkus: ["pack", "packs"], kotak: ["box", "boxes"], liter: ["litre", "litres"], paket: ["pack", "packs"], pek: ["pouch", "pouches"],
        tiub: ["tube", "tubes"], beg: ["bag", "bags"], pad: ["pad", "pads"] };
      function unitOf(it) {
        var u = String((it && it.u) || "").replace(/\+-\s*/g, LANG === "ms" ? "lebih kurang " : "about ")
          .replace(/(\d)\s*(kg|g|ml)\b/gi, function (m, d, w) { return d + " " + w.toLowerCase(); }).replace(/(\d)\s*X\s*(\d)/g, "$1 x $2");
        if (LANG === "ms") return u;
        return u.replace(/(?:(\d+(?:\.\d+)?)\s+)?\b(biji|batang|bekas|botol|bungkus|kotak|liter|paket|pek|tiub|beg|pad)\b/gi, function (m, n, w) {
          var f = UNIT_EN[w.toLowerCase()]; return (n ? n + " " : "") + f[!n || +n === 1 ? 0 : 1];
        });
      }
      // baby first foods: "from 6 months - how to give it" (shown on the baby list only, 7 Dec 2026)
      function bfHow(it) { var t = it.bf && S.bfHow && S.bfHow[it.bf]; return t ? '<span class="bf-how">👶 ' + esc(t) + "</span>" : ""; }
      if (sortSel) {
        sortSel.value = get("tm_pr_sort", "unit");
        sortSel.addEventListener("change", function () { set("tm_pr_sort", sortSel.value); draw(cur.state, cur.district); });
      }
      $("#pr-updated").textContent = fill(S.updated, { a: fmt(parseDate(data.from)), b: fmt(parseDate(data.to)), n: data.shops.toLocaleString("en-MY") });
      var states = {};
      Object.keys(data.areas).forEach(function (k) {
        var p = k.split("|");
        if (p[0] === "S") states[p[1]] = states[p[1]] || [];
        if (p[0] === "D") (states[p[1]] = states[p[1]] || []).push(p[2]);
      });
      Object.keys(states).forEach(function (s) { states[s].sort(); });
      var cur = { state: "", district: "", key: "MY", name: S.allMy };

      // ---------- three lists (baby things / groceries & home / pantang cooking) + "Choose items" ticks
      // Ticks are kept per list in tm_pr_pick; a list nobody has ticked yet shows everything.
      var LISTS = {}, listKeys = [];
      (TM.prLists || [["baby", ["mum", "infant", "followon", "growing", "diaper", "food"]]]).forEach(function (l) { LISTS[l[0]] = l[1]; listKeys.push(l[0]); });
      function inList(c, k) {
        var it = data.items[c]; if (!it) return false;
        // baby list: its own groups + first foods from the groceries (flag bf, 7 Dec 2026)
        return k === "pantang" ? !!(it.p || it.g === "pantang") : ((LISTS[k] || []).indexOf(it.g) >= 0 || (k === "baby" && !!it.bf));
      }
      function listCodes(k) { return Object.keys(data.items).filter(function (c) { return inList(c, k); }); }
      listKeys = listKeys.filter(function (k) { return listCodes(k).length; });
      var picks = get("tm_pr_pick", {}); if (!picks || typeof picks !== "object") picks = {};
      // no list picked yet: before / during pregnancy start on groceries, after the birth on baby things
      function stageList() {
        var st = get("tm_stage", "");
        if (st === "before" || st === "preg") return "grocery";
        if (st === "new" || st === "kids" || get("tm_baby_birth", "")) return "baby";
        return get("tm_due", "") ? "grocery" : "baby";
      }
      var curList = get("tm_pr_list", "") || stageList(); if (listKeys.indexOf(curList) < 0) curList = listKeys[0] || "baby";
      function custom() { return Array.isArray(picks[curList]); }
      // untouched list: everything except the items marked "x" (brand/size variants start unticked);
      // the pantang list is short and chosen on purpose, so all of it starts ticked
      function picked(c) { return custom() ? picks[curList].indexOf(c) >= 0 : (curList === "pantang" || (curList === "baby" && !!(data.items[c] || {}).bf) || !(data.items[c] || {}).x); }

      function draw(state, district) {
        var key = district ? "D|" + state + "|" + district : (state ? "S|" + state : "MY");
        cur = { state: state, district: district, key: key, name: district ? district + ", " + state : (state || S.allMy) };
        var area = data.areas[key] || {};
        var html = "";  // the area is already visible in the drop-downs
        var sortBy = sortSel ? sortSel.value : "unit";
        (TM.grpOrder || ["mum", "infant", "followon", "growing", "diaper", "food"]).forEach(function (g) {
          var codes = Object.keys(data.items).filter(function (c) { return data.items[c].g === g && area[c]; });
          // items no shop priced this month (bread, pads): listed last, with a link to online prices
          var noPrice = Object.keys(data.items).filter(function (c) { return data.items[c].g === g && data.items[c].np && !area[c]; });
          if (!codes.length && !noPrice.length) return;
          codes.forEach(function (c) {
            var it = data.items[c], a = area[c];
            it._unit = it.gr ? a[0] / it.gr * 100 : (it.pc ? a[0] / it.pc : 0);
          });
          codes.sort(function (x, y) {
            var X = data.items[x], Y = data.items[y], ax = area[x], ay = area[y];
            if (sortBy === "az") return nameOf(X).localeCompare(nameOf(Y));
            if (sortBy === "shops") return ay[2] - ax[2];
            if (sortBy === "from") return ax[1] - ay[1];
            if (sortBy === "typical" || !X._unit || !Y._unit) return ax[0] - ay[0];
            return X._unit - Y._unit;
          });
          // groceries have no "per unit" price: leave that column out rather than fill it with dashes
          var hasUnit = codes.some(function (c) { return data.items[c]._unit; });
          html += '<section class="price-group" id="grp-' + g + '" data-g="' + g + '"><h2>' + esc(S.grp[g]) +
            ((g === "infant" || g === "followon") ? " " + makeTip(tipLines(esc(S.bfNote))) : g === "pharmacy" && S.pharmNote ? " " + makeTip(tipLines(esc(S.pharmNote))) : g === "babycare" && S.babyNote ? " " + makeTip(tipLines(esc(S.babyNote))) : g === "food" && S.foodNote ? " " + makeTip(tipLines(esc(S.foodNote))) : "") + '</h2><div class="table-wrap"><table><thead><tr><th>' + esc(S.cProduct) +
            '</th><th class="num">' + esc(S.cTypical) + '</th><th class="num hide-sm">' + esc(S.cFrom) + "</th>" + (hasUnit ? '<th class="num">' + esc(S.cUnit) + "</th>" : "") +
            '<th class="num hide-sm">' + esc(S.cShops) + "</th></tr></thead><tbody>";
          codes.forEach(function (c) {
            var it = data.items[c], a = area[c];
            var pack = it.pc ? it.u + " · " + (it.t === "pants" ? S.pants : S.tape) : unitOf(it);
            var unit = !hasUnit ? "" : '<td class="num c-unit" data-l="' + esc(S.cUnit) + '">' + (it._unit ? rm(it._unit) + '<small class="per">' + esc(it.gr ? S.per100 : S.perPiece) + "</small>" : '<span class="muted">–</span>') + "</td>";
            // Photos only - formula still gets no shop links, ads or commission.
            var pic = pics[c] ?
              '<img class="thumb" src="https://down-my.img.susercontent.com/file/' + encodeURIComponent(pics[c]) + '_tn" alt="" loading="lazy" width="48" height="48">' : "";
            html += '<tr data-code="' + c + '" data-name="' + esc((it.n + " " + (it.nm || "") + " " + S.grp[g]).toLowerCase()) + '"><td class="prod"><div class="prod-row">' + pic + "<div>" + '<span class="pname">' + esc(nameOf(it)) + "</span><small>" + esc(pack) + "</small>" + bfHow(it) +
              (a[2] < 5 || ((data.areas.MY || {})[c] || [0, 0, 0])[2] < 20
                ? '<span class="few-badge" title="' + esc(S.fewShops) + '">⚠ ' + esc(S.fewBadge) + '<span class="sr-only"> - ' + esc(S.fewShops) + "</span></span>" : "") + '<span class="row-btns"><button type="button" class="where-btn">' + esc(S.where) +
              '</button><button type="button" class="cmp-btn">' + esc(S.cmpBtn) + '</button></span></div></div></td><td class="num c-typ" data-l="' + esc(S.cTypical) + '">' + rm(a[0]) + '</td><td class="num hide-sm">' + rm(a[1]) + "</td>" + unit +
              '<td class="num hide-sm">' + a[2] + "</td></tr>";
          });
          noPrice.forEach(function (c) {
            var it = data.items[c], dash = '<td class="num"><span class="muted">–</span></td>';
            html += '<tr class="np-row" data-code="' + c + '" data-name="' + esc((it.n + " " + (it.nm || "") + " " + S.grp[g]).toLowerCase()) + '"><td class="prod"><div class="prod-row"><div>' +
              '<span class="pname">' + esc(nameOf(it)) + "</span><small>" + esc(unitOf(it)) + "</small>" + bfHow(it) + '<span class="np-note">' + esc(it.ns && S.nsNote ? S.nsNote : S.npNote) + '</span><span class="row-btns"><a class="online" href="https://www.google.com/search?tbm=shop&amp;q=' +
              encodeURIComponent(nameOf(it) + " " + unitOf(it)) + '" target="_blank" rel="noopener">' + esc(S.online) + " ↗</a></span></div></div></td>" + dash +
              '<td class="num hide-sm"><span class="muted">–</span></td>' + (hasUnit ? dash : "") + '<td class="num hide-sm"><span class="muted">–</span></td></tr>';
          });
          html += "</tbody></table></div></section>";
        });
        tables.innerHTML = html + '<p class="no-match" id="pr-none" hidden></p>';
        applyFilter();
        shopsForArea();
        if (scrollTo) {  // came from a menu link such as #grp-diaper
          var sec = $("#grp-" + scrollTo, tables); scrollTo = "";
          if (sec && !sec.hidden) sec.scrollIntoView({ block: "start" });
        }
      }

      // search box + list + ticks (also fed by the "Prices" drop-down: ?q=..., #grp-... and #list-...)
      // A search looks through every list and ignores the ticks; with no search, the chosen list and its ticks decide.
      var qIn = $("#pr-q"), scrollTo = "";
      // each word must start a word in the name ("ayam" finds "ayam bersih", not "bayam")
      function words(t) { return " " + String(t).toLowerCase().replace(/[^a-z0-9]+/g, " ") + " "; }
      function hasWords(name, q) { var n = words(name); return words(q).trim().split(" ").every(function (w) { return !w || n.indexOf(" " + w) >= 0; }); }
      // Item names first ("baw" = the onions, not every spice in "Bawang, halia & rempah"); the section title
      // counts only when no item name matches at all ("lampin" still finds the diapers, "sayur" the vegetables).
      var grpQ = null, grpOn = false;
      function itemMatch(c, q) {
        var it = data.items[c]; if (!it) return false;
        if (grpQ !== q) {
          grpQ = q;
          grpOn = !Object.keys(data.items).some(function (k) { var x = data.items[k]; return hasWords(x.n + " " + (x.nm || ""), q); });
        }
        return hasWords(it.n + " " + (it.nm || ""), q) || (grpOn && hasWords(S.grp[it.g] || "", q));
      }
      function matches(tr, q) { return itemMatch(tr.getAttribute("data-code"), q); }
      function visibleCode(c, q) {  // the same rule for the shop view
        if (!data.items[c]) return false;
        if (!q) return inList(c, curList) && picked(c);
        return itemMatch(c, q);
      }
      function applyFilter() {
        var q = (qIn.value || "").toLowerCase().trim(), shown = 0;
        $$(".price-group", tables).forEach(function (sec) {
          var n = 0;
          $$("tr[data-code]", sec).forEach(function (tr) {
            var c = tr.getAttribute("data-code");
            var ok = q ? matches(tr, q) : (inList(c, curList) && picked(c));
            tr.hidden = !ok;
            $$('tr[data-for="' + c + '"]', sec).forEach(function (r) { r.hidden = !ok; });
            if (ok) n++;
          });
          sec.hidden = !n;
          shown += n;
        });
        var none = $("#pr-none");
        if (none) {
          none.hidden = shown > 0;
          if (q) none.innerHTML = esc(fill(S.noMatch, { q: qIn.value })) + (/avent|pigeon|tommee|medela|spectra|botol|bottle|puting|teat|pam|pump|steril/i.test(qIn.value) ? " " + esc(S.noMatchFeed) : "") +
            ' <button type="button" class="where-btn" id="pr-clear">' + esc(S.clearSearch) + "</button>";
          else none.textContent = custom() && !picks[curList].length ? S.pickEmpty : S.noShops;
        }
        totals();
      }

      // the total for the ticked items, at typical prices in the chosen area
      var totalBox = $("#pr-total");
      function totals() {
        if (!totalBox) return;
        var q = (qIn.value || "").trim();
        var note = curList === "pantang" ? '<p class="hint">' + esc(S.pantangNote) + "</p>" : "";
        if (q) { totalBox.innerHTML = '<p class="hint">' + esc(S.searchAll) + "</p>"; return; }
        if (!custom()) { totalBox.innerHTML = '<p class="hint">' + esc(S.totalAsk) + "</p>" + note; return; }
        var area = data.areas[cur.key] || {}, sum = 0, n = 0, miss = 0;
        picks[curList].forEach(function (c) {
          if (!inList(c, curList)) return;
          if (area[c]) { sum += area[c][0]; n++; } else miss++;
        });
        if (!n && !miss) { totalBox.innerHTML = note; return; }
        totalBox.innerHTML = '<p class="total-line">🧾 <strong>' + esc(fill(n === 1 ? S.totalLine1 : S.totalLine, { n: n, rm: rm(sum) })) + "</strong></p>" +
          '<p class="hint">' + esc(fill(S.totalNote, { area: cur.name })) + (miss ? " " + esc(fill(S.totalMissing, { n: miss })) : "") + "</p>" + note;
      }

      // "Choose items": a tick box for every item in the list, grouped like the tables
      var pickDet = $("#pr-pick"), pickBox = $("#pr-picklist"), pickCount = $("#pr-pickcount");
      function buildPicker() {
        if (!pickBox) return;
        var codes = listCodes(curList), html = "";
        (TM.grpOrder || []).forEach(function (g) {
          var cs = codes.filter(function (c) { return data.items[c].g === g; })
            .sort(function (a, b) { return nameOf(data.items[a]).localeCompare(nameOf(data.items[b])); });
          if (!cs.length) return;
          html += '<fieldset class="pick-grp"><legend><label class="check"><input type="checkbox" data-pick-g="' + g + '"> <strong>' + esc(S.grp[g]) + "</strong></label></legend><ul>" +
            cs.map(function (c) {
              var it = data.items[c];
              return '<li><label class="check"><input type="checkbox" value="' + c + '"' + (picked(c) ? " checked" : "") + "> <span>" + esc(nameOf(it)) +
                ' <small class="muted">' + esc(it.pc ? it.u : unitOf(it)) + "</small></span></label></li>";
            }).join("") + "</ul></fieldset>";
        });
        pickBox.innerHTML = html;
        filterPicker();
      }
      // the one search box also narrows the tick list, so a mum can find "bawang" without scrolling 200 boxes
      var pickNone = $("#pr-picknone");
      function shownBoxes(root) { return $$("input[value]", root).filter(function (i) { return !i.closest("li").hidden; }); }
      function filterPicker() {
        if (!pickBox) return;
        var q = (qIn.value || "").trim(), any = false;
        $$("fieldset", pickBox).forEach(function (fs) {
          var n = 0;
          $$("li", fs).forEach(function (li) { var ok = !q || itemMatch($("input", li).value, q.toLowerCase()); li.hidden = !ok; if (ok) n++; });
          fs.hidden = !n; if (n) any = true;
        });
        if (pickNone) { pickNone.hidden = any || !q; pickNone.textContent = fill(S.pickNoMatch, { q: q }); }
        syncPicker();
      }
      function syncPicker() {
        if (!pickBox) return;
        var all = $$("input[value]", pickBox), on = all.filter(function (i) { return i.checked; }).length;
        $$("input[data-pick-g]", pickBox).forEach(function (gi) {
          var items = shownBoxes(gi.closest("fieldset")), k = items.filter(function (i) { return i.checked; }).length;
          gi.checked = k === items.length; gi.indeterminate = k > 0 && k < items.length;
        });
        if (pickCount) pickCount.innerHTML = '<span class="pick-long">' + esc(fill(S.pickCount, { n: on, t: all.length })) +
          '</span><span class="pick-short">' + on + "/" + all.length + "</span>";  // phones: "42/42"
      }
      function savePick() {
        picks[curList] = $$("input[value]", pickBox).filter(function (i) { return i.checked; }).map(function (i) { return i.value; });
        set("tm_pr_pick", picks);
        syncPicker(); applyFilter(); if (shopMode) renderShopMode();
      }
      if (pickBox) pickBox.addEventListener("change", function (e) {
        var gi = e.target.closest("input[data-pick-g]");
        if (gi) shownBoxes(gi.closest("fieldset")).forEach(function (i) { i.checked = gi.checked; });
        savePick();
      });
      if (pickDet) pickDet.addEventListener("click", function (e) {
        var b = e.target.closest("[data-pick]"); if (!b) return;
        var k = b.getAttribute("data-pick");
        if (k === "reset") { delete picks[curList]; set("tm_pr_pick", picks); buildPicker(); applyFilter(); if (shopMode) renderShopMode(); return; }
        if (k === "done") {
          pickDet.open = false;
          var sum = $("summary", pickDet); if (sum) { sum.focus(); sum.scrollIntoView({ block: "nearest" }); }
          return;
        }
        shownBoxes(pickBox).forEach(function (i) { i.checked = k === "all"; });
        savePick();
      });

      // the three list buttons
      var listBox = $("#pr-lists");
      function setList(k, keep) {
        if (listKeys.indexOf(k) < 0) return;
        curList = k; if (keep !== false) set("tm_pr_list", k);  // remembered only once the visitor chooses
        tables.classList.toggle("list-baby", k === "baby");
        if (listBox) $$("button[data-list]", listBox).forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-list") === k ? "true" : "false"); });
        buildPicker(); applyFilter(); if (shopMode) renderShopMode();
      }
      if (listBox) {
        $$("button[data-list]", listBox).forEach(function (b) { b.hidden = listKeys.indexOf(b.getAttribute("data-list")) < 0; });
        listBox.addEventListener("click", function (e) { var b = e.target.closest("button[data-list]"); if (b) setList(b.getAttribute("data-list")); });
      }
      // #list-grocery, #grp-diaper (older links: #grp-essentials, #grp-pantang)
      function fromHash() {
        var m = location.hash.match(/^#(list|grp)-(\w+)$/); if (!m) return "";
        if (m[1] === "list") return listKeys.indexOf(m[2]) >= 0 ? (curList = m[2], "") : "";
        if (m[2] === "pantang" && listKeys.indexOf("pantang") >= 0) { curList = "pantang"; return ""; }
        var k = listKeys.filter(function (l) { return (LISTS[l] || []).indexOf(m[2]) >= 0; })[0];
        if (k) curList = k;
        return m[2];
      }
      scrollTo = fromHash();
      setList(curList, /^#(list|grp)-/.test(location.hash));

      var params = new URLSearchParams(location.search);
      if (params.get("q")) qIn.value = params.get("q").slice(0, 60);
      var qX = $("#pr-qx");
      function onQuery() {
        if (shopMode && shopMode.q) exitShopMode();
        if (qX) qX.hidden = !qIn.value;
        applyFilter(); filterPicker();
        if (shopMode) renderShopMode();
        checkShopHint();
      }
      qIn.addEventListener("input", onQuery);
      if (qX) qX.addEventListener("click", function () { qIn.value = ""; onQuery(); qIn.focus(); });
      qIn.addEventListener("keydown", function (e) { if (e.key === "Escape" && qIn.value) { e.preventDefault(); qIn.value = ""; onQuery(); } });
      $("#pr-search").addEventListener("submit", function (e) {
        e.preventDefault(); qIn.blur();
        if (!(pickDet && pickDet.open)) tables.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      if (qX) qX.hidden = !qIn.value;
      window.addEventListener("pageshow", function (e) { if (e.persisted) { applyFilter(); if (shopMode) renderShopMode(); } });
      tables.addEventListener("click", function (e) {
        if (e.target.id === "pr-clear") { qIn.value = ""; onQuery(); }
      });
      window.addEventListener("hashchange", function () {
        var g = fromHash();
        setList(curList);
        var sec = g && $("#grp-" + g, tables);
        if (sec && !sec.hidden) sec.scrollIntoView({ block: "start" });
      });

      // ---------- shops: search by shop name + the "Kedai" filter (chains surveyed in the chosen state)
      var CHAINS = [["99", "99 Speedmart", /99\s*SPEED/i], ["aeon", "AEON", /\bAEON\b/i], ["bataras", "Bataras", /BATARAS/i],
        ["billion", "Billion", /\bBILLION\b/i], ["cck", "CCK", /\bCCK\b/i], ["econsave", "Econsave", /ECONSAVE/i], ["everwin", "Everwin", /EVERWIN/i],
        ["giant", "Giant", /\bGIANT\b/i], ["hero", "Hero", /\bHERO\b/i], ["jaya", "Jaya Grocer", /JAYA GROCER/i], ["lotus", "Lotus's", /\bLOTUS|\bTESCO\b/i],
        ["maslee", "Maslee", /MASLEE/i], ["mydin", "Mydin", /\bMYDIN\b/i], ["nsk", "NSK", /\bNSK\b/i], ["segi", "SEGI", /\bSEGI\b/i],
        ["servay", "Servay", /SERVAY/i], ["tf", "TF Value-Mart", /\bTF\b/i], ["store", "The Store", /THE STORE/i], ["tunas", "Tunas Manja", /TUNAS MANJA/i],
        ["village", "Village Grocer", /VILLAGE GROCER/i]];
      var shopSel = $("#pr-shop"), shopRes = $("#pr-shopres"), shopHint = $("#pr-shophint"), shopMode = null;
      function stateShops() {
        var st = cur.state; if (!st) return Promise.resolve(null);
        var p = shopCache[st] || fetch(TM.root + "data/shops/" + slug(st) + ".json?v=" + TM.ver).then(function (r) { if (!r.ok) throw 0; return r.json(); });
        shopCache[st] = p;
        return p.catch(function () { delete shopCache[st]; return null; });
      }
      function forArea(sd, fn) {  // every [premise, price, date] row in the chosen area, with its item code
        Object.keys(sd.d).forEach(function (d) {
          if (cur.district && d !== cur.district) return;
          Object.keys(sd.d[d]).forEach(function (c) { sd.d[d][c].forEach(function (x) { fn(x, c); }); });
        });
      }
      function nameHas(words) { return function (nm) { nm = String(nm).toLowerCase(); return words.every(function (w) { return nm.indexOf(w) >= 0; }); }; }
      function exitShopMode() { shopMode = null; if (shopRes) { shopRes.hidden = true; shopRes.innerHTML = ""; } tables.hidden = false; }
      function shopsForArea() {
        if (!shopSel) return;
        var keep = shopSel.value;
        if (!cur.state) { shopSel.innerHTML = '<option value="">' + esc(S.shopPickState) + "</option>"; shopSel.disabled = true; exitShopMode(); checkShopHint(); return; }
        stateShops().then(function (sd) {
          if (!sd) return;
          var seen = {}, count = {};
          forArea(sd, function (x) {
            if (seen[x[0]]) return; seen[x[0]] = 1;
            var nm = (sd.p[x[0]] || [""])[0];
            CHAINS.forEach(function (c) { if (c[2].test(nm)) count[c[0]] = (count[c[0]] || 0) + 1; });
          });
          shopSel.innerHTML = '<option value="">' + esc(S.shopAll) + "</option>" + CHAINS.filter(function (c) { return count[c[0]]; })
            .map(function (c) { return '<option value="' + c[0] + '">' + esc(c[1]) + " (" + count[c[0]] + ")</option>"; }).join("");
          shopSel.disabled = false;
          shopSel.value = count[keep] ? keep : "";
          if (shopMode && !shopMode.q && !shopSel.value) exitShopMode();
          if (shopMode) renderShopMode(); else if (shopSel.value) setChain(shopSel.value);
          checkShopHint();
        });
      }
      function setChain(k) {
        var c = CHAINS.filter(function (x) { return x[0] === k; })[0];
        if (!c) { exitShopMode(); return; }
        shopMode = { label: c[1], test: function (nm) { return c[2].test(nm); } };
        renderShopMode();
      }
      function setQueryShop(q) {
        shopMode = { label: "“" + q + "”", q: true, test: nameHas(q.toLowerCase().split(/\s+/).filter(Boolean)) };
        if (shopSel) shopSel.value = "";
        if (shopHint) shopHint.hidden = true;
        renderShopMode();
      }
      function renderShopMode() {
        if (!shopMode || !cur.state) { exitShopMode(); return; }
        var mode = shopMode;
        stateShops().then(function (sd) {
          if (!sd || shopMode !== mode) return;
          var best = {}, outlets = {};
          var q = mode.q ? "" : (qIn.value || "").toLowerCase().trim();
          forArea(sd, function (x, c) {
            var s = sd.p[x[0]], it = data.items[c]; if (!s || !it || !mode.test(s[0])) return;
            outlets[x[0]] = 1;
            if (!visibleCode(c, q)) return;
            if (!best[c] || x[1] < best[c][1]) best[c] = x;
          });
          var area = cur.district ? cur.district + ", " + cur.state : cur.state;
          var gName = q ? "" : ((S.lists || {})[curList] || "");
          var html = '<div class="shopres-head"><h2>' + esc(fill(S.shopTitle, { s: mode.label, a: area }) + (gName ? " · " + gName : "")) + '</h2><button type="button" class="link-btn" id="pr-shopclear">' + esc(S.shopClear) + "</button></div>";
          var groups = TM.grpOrder || ["mum", "infant", "followon", "growing", "diaper", "food"];
          var body = groups.map(function (gg) {
            var codes = Object.keys(best).filter(function (c) { return data.items[c].g === gg; }).sort(function (a, b) { return best[a][1] - best[b][1]; });
            if (!codes.length) return "";
            return "<h3>" + esc(S.grp[gg]) + '</h3><ul class="shop-list shopres-list">' + codes.map(function (c) {
              var it = data.items[c], x = best[c], s = sd.p[x[0]];
              return '<li><span class="sr-row"><span>' + esc(nameOf(it)) + ' <small class="muted">' + esc(it.pc ? it.u : unitOf(it)) + "</small></span><strong>" + rm(x[1]) + "</strong></span>" +
                '<span class="addr">' + esc(s[0]) + " · " + esc(fmt(parseDate(x[2]))) + "</span></li>";
            }).join("") + "</ul>";
          }).join("");
          html += body ? '<p class="shop-count">' + esc(fill(S.shopBranches, { n: Object.keys(outlets).length })) + "</p>" + body
                       : '<p class="muted">' + esc(gName ? fill(S.shopNoneG, { g: gName, s: mode.label, a: area }) : fill(S.shopNone, { s: mode.label, a: area })) + "</p>";
          shopRes.innerHTML = html; shopRes.hidden = false; tables.hidden = true;
        });
      }
      function checkShopHint() {
        if (!shopHint) return;
        var q = (qIn.value || "").trim();
        shopHint.hidden = true;
        if (q.length < 2 || shopMode) return;
        var productsShown = $$("tr[data-code]", tables).some(function (tr) { return !tr.hidden; });
        if (!cur.state) {
          if (!productsShown) { shopHint.textContent = S.shopNeedState; shopHint.hidden = false; }
          return;
        }
        stateShops().then(function (sd) {
          if (!sd || (qIn.value || "").trim() !== q || shopMode) return;
          var test = nameHas(q.toLowerCase().split(/\s+/)), seen = {}, n = 0;
          forArea(sd, function (x) { if (!seen[x[0]]) { seen[x[0]] = 1; if (test((sd.p[x[0]] || [""])[0])) n++; } });
          if (!n) return;
          if (!productsShown) { setQueryShop(q); return; }
          shopHint.innerHTML = '<button type="button" class="link-btn" id="pr-shopq">🏪 ' + esc(fill(S.shopHint, { q: q, n: n })) + "</button>";
          shopHint.hidden = false;
        });
      }
      if (shopSel) shopSel.addEventListener("change", function () { if (shopSel.value) setChain(shopSel.value); else exitShopMode(); });
      document.addEventListener("click", function (e) {
        if (e.target.id === "pr-shopclear") { if (shopMode && shopMode.q) qIn.value = ""; if (shopSel) shopSel.value = ""; exitShopMode(); applyFilter(); checkShopHint(); }
        if (e.target.closest && e.target.closest("#pr-shopq")) setQueryShop((qIn.value || "").trim());
      });

      // Each product row has two panels ("Cheapest shops", "Compare states"); only one is open at a time,
      // and closing one puts its button back to its own label.
      function closePanel(tr, rowCls, btnCls, label) {
        var r = tr.parentNode.querySelector("tr." + rowCls + '[data-for="' + tr.getAttribute("data-code") + '"]');
        if (r) r.remove();
        var b = tr.querySelector("." + btnCls);
        if (b) { b.textContent = label; b.setAttribute("aria-expanded", "false"); }
        return !!r;
      }
      tables.addEventListener("click", function (e) {
        var btn = e.target.closest(".where-btn"); if (!btn) return;
        var tr = btn.closest("tr[data-code]"); if (!tr) return;
        if (closePanel(tr, "shops", "where-btn", S.where)) return;
        closePanel(tr, "states-row", "cmp-btn", S.cmpBtn);
        btn.setAttribute("aria-expanded", "true");
        var row = document.createElement("tr");
        row.className = "shops"; row.setAttribute("data-for", tr.getAttribute("data-code"));
        row.innerHTML = '<td colspan="' + tr.children.length + '"></td>';
        tr.after(row);
        btn.textContent = S.hide;
        var cell = row.firstChild;
        var code = tr.getAttribute("data-code"), st = cur.state, di = cur.district;
        var it0 = data.items[code];
        // Online prices (Shopee, Lazada, pharmacies) are often cheaper than shop shelves - Google Shopping lists them.
        var online = '<a class="online" href="https://www.google.com/search?tbm=shop&amp;q=' + encodeURIComponent(nameOf(it0) + " " + (it0.pc ? it0.u : unitOf(it0))) +
          '" target="_blank" rel="noopener">' + esc(S.online) + " ↗</a>";
        if (!cur.state) { cell.innerHTML = esc(S.chooseState) + "<br>" + online; return; }
        var p = shopCache[st] || fetch(TM.root + "data/shops/" + slug(st) + ".json?v=" + TM.ver).then(function (r) { if (!r.ok) throw 0; return r.json(); });
        shopCache[st] = p;
        p.then(function (sd) {
          var list = [];
          Object.keys(sd.d).forEach(function (d) {
            if (di && d !== di) return;
            (sd.d[d][code] || []).forEach(function (x) { list.push(x); });
          });
          list.sort(function (a, b) { return a[1] - b[1] || (a[2] < b[2] ? 1 : -1); });
          if (!list.length) { cell.innerHTML = esc(S.noShops) + "<br>" + online; return; }
          var FIRST = 10;
          cell.innerHTML = '<p class="shop-count">' + esc(fill(S.shopCount, { n: list.length, a: di || st })) + "</p>" +
            '<ul class="shop-list">' + list.map(function (x, i) {
              var s = sd.p[x[0]] || ["?", "", ""];
              return "<li" + (i >= FIRST ? " hidden" : "") + "><strong>" + rm(x[1]) + "</strong> · " + esc(s[0]) + ' <span class="muted">(' + esc(s[1]) + ")</span>" +
                '<span class="addr">' + esc(s[2]) + " · " + esc(fmt(parseDate(x[2]))) + "</span></li>";
            }).join("") + "</ul>" +
            (list.length > FIRST ? '<button type="button" class="link-btn shop-more">' + esc(fill(S.shopMore, { n: list.length - FIRST })) + "</button>" : "") + online;
        }).catch(function () { delete shopCache[st]; cell.textContent = S.loadFail; });
      });

      tables.addEventListener("click", function (e) {
        var more = e.target.closest(".shop-more"); if (!more) return;
        $$("li[hidden]", more.parentNode).forEach(function (li) { li.hidden = false; });
        more.remove();
      });

      // "Compare states": the item's usual price in every state, cheapest first
      var SHORT = { "W.P. Kuala Lumpur": "KL", "W.P. Labuan": "Labuan", "W.P. Putrajaya": "Putrajaya", "Negeri Sembilan": "N. Sembilan", "Pulau Pinang": "P. Pinang" };
      function shortName(st) { return SHORT[st] || st; }
      tables.addEventListener("click", function (e) {
        var btn = e.target.closest(".cmp-btn"); if (!btn) return;
        var tr = btn.closest("tr[data-code]"); if (!tr) return;
        var code = tr.getAttribute("data-code");
        if (closePanel(tr, "states-row", "cmp-btn", S.cmpBtn)) return;
        closePanel(tr, "shops", "where-btn", S.where);
        btn.setAttribute("aria-expanded", "true");
        var list = Object.keys(states).filter(function (st) { return (data.areas["S|" + st] || {})[code]; })
          .map(function (st) { return [st, data.areas["S|" + st][code]]; })
          .sort(function (a, b) { return a[1][0] - b[1][0]; });
        var my = (data.areas.MY || {})[code], me = cur.state, rank = 0;
        list.forEach(function (x, i) { if (x[0] === me) rank = i + 1; });
        var note = "";
        if (me && rank) {
          note = fill(S.cmpRank, { s: shortName(me), r: rank, n: list.length });
          var mine = data.areas["S|" + me][code][0], low = list[0][1][0];
          if (rank > 1 && mine - low >= 0.05) note += " " + fill(S.cmpCheapest, { s: shortName(list[0][0]), d: rm(mine - low), me: shortName(me) });
        } else note = S.cmpPick;
        var row = document.createElement("tr");
        row.className = "states-row"; row.setAttribute("data-for", code);
        row.innerHTML = '<td colspan="' + tr.children.length + '"><p class="cmp-title">' + esc(S.cmpTitle) + (my ? ' <span class="muted">· ' + esc(fill(S.cmpMy, { p: rm(my[0]) })) + "</span>" : "") + "</p>" +
          '<p class="cmp-note">' + esc(note) + '</p><ol class="cmp-list">' + list.map(function (x) {
            return '<li class="' + (x[0] === me ? "me" : "") + '"><span class="cmp-st">' + esc(shortName(x[0])) + '</span><strong>' + rm(x[1][0]) + "</strong>" +
              '<small>' + esc(fill(S.cmpShops, { n: x[1][2] })) + (x[1][2] < 3 ? " ⚠" : "") + "</small></li>";
          }).join("") + "</ol></td>";
        tr.after(row);
        btn.textContent = S.hide;
      });

      // state buttons (same choice as the State drop-down)
      var chipBox = $("#pr-chips"), stSel = $("#pr-state");
      function syncChips() {
        if (!chipBox) return;
        $$(".chip-btn", chipBox).forEach(function (c) { c.setAttribute("aria-pressed", c.getAttribute("data-state") === stSel.value ? "true" : "false"); });
        var on = $('.chip-btn[aria-pressed="true"]', chipBox);
        if (on && on.scrollIntoView && chipBox.scrollWidth > chipBox.clientWidth) chipBox.scrollLeft = on.offsetLeft - 12;
      }
      if (chipBox) {
        chipBox.innerHTML = ['<button type="button" class="chip-btn" data-state="">' + esc(S.allMy) + "</button>"].concat(
          Object.keys(states).sort().map(function (st) { return '<button type="button" class="chip-btn" data-state="' + esc(st) + '">' + esc(shortName(st)) + "</button>"; })).join("");
        chipBox.addEventListener("click", function (e) {
          var c = e.target.closest(".chip-btn"); if (!c) return;
          stSel.value = c.getAttribute("data-state");
          stSel.dispatchEvent(new Event("change"));
        });
        stSel.addEventListener("change", syncChips);
      }
      areaPicker($("#pr-state"), $("#pr-district"), states, draw);
      syncChips();
      // one line instead of four boxes: "📍 Selangor, Petaling · Mydin · Cheapest per unit"  [Change]
      var areaDet = $("#pr-area"), areaTxt = $("#pr-areatxt");
      function areaLine() {
        if (!areaTxt) return;
        var st = $("#pr-state"), di = $("#pr-district"), sh = $("#pr-shop"), so = $("#pr-sort");
        var place = st && st.value ? esc(shortName(st.value) + (di && di.value ? ", " + di.value : ""))
          : '<span class="area-long">' + esc(S.allMy) + '</span><span class="area-short">Malaysia</span>';  // phones: "Malaysia"
        var shop = sh && sh.value && !sh.disabled ? " · " + esc(sh.options[sh.selectedIndex].text) : "";
        areaTxt.innerHTML = '<span class="area-main">📍 ' + place + shop + "</span>" + (so ? '<small class="area-sort">⇅ ' + esc(so.options[so.selectedIndex].text) + "</small>" : "");
      }
      if (areaDet) areaDet.addEventListener("change", function () { setTimeout(areaLine, 0); });
      // area and tick list share one row: opening one closes the other, so their drop-downs never overlap
      if (areaDet && pickDet) {
        areaDet.addEventListener("toggle", function () { if (areaDet.open) pickDet.open = false; });
        pickDet.addEventListener("toggle", function () { if (pickDet.open) areaDet.open = false; });
      }
      // the long search hint whenever it fits (computers, owner 7 Dec 2026); a narrow box (phones) just says "Search"
      var qIn = $("#pr-q");
      if (qIn && qIn.getAttribute("data-short")) {
        var qLong = qIn.placeholder, qCtx = document.createElement("canvas").getContext("2d");
        var qPh = function () {
          var cs = getComputedStyle(qIn), ps = getComputedStyle(qIn, "::placeholder");
          var room = qIn.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
          qCtx.font = cs.fontWeight + " " + (ps.fontSize || cs.fontSize) + " " + cs.fontFamily;
          qIn.placeholder = room > 0 && qCtx.measureText(qLong).width > room ? qIn.getAttribute("data-short") : qLong;
        };
        qPh();
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(qPh);
        if (window.ResizeObserver) new ResizeObserver(qPh).observe(qIn); else window.addEventListener("resize", qPh);
      }
      areaLine();
    }).catch(function () { tables.innerHTML = '<p class="err">' + esc(S.loadFail) + "</p>"; });
  }

  // ---------- taska / tadika finder
  function nursery() {
    var box = $("#nursery-tool"); if (!box) return;
    var links = $("#nu-area-links"), ta = $("#nu-taska"), td = $("#nu-tadika");
    function maps(q) { return "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(q); }
    fetch(TM.root + "data/districts.json?v=" + TM.ver).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (states) {
      areaPicker($("#nu-state"), $("#nu-district"), states, function (s, d) {
        links.hidden = !s;
        if (!s) return;
        var place = (d ? d + ", " : "") + s;
        ta.href = maps("taska " + place); ta.textContent = fill(S.nuTaska, { area: d || s }) + " ↗";
        td.href = maps("tadika " + place); td.textContent = fill(S.nuTadika, { area: d || s }) + " ↗";
      });
    }).catch(function () { /* near-me buttons still work */ });
  }

  // ---------- freshness: GitHub Pages lets browsers keep pages ~10 min; if this page is an old saved copy, reload once
  // An old saved copy of a page (browser cache, or "back") gets swapped for the new one.
  // Checked on every page and every time a page is shown again; at most one reload per page per new version.
  function freshness() {
    if (!TM.ver || !window.fetch) return;
    try {  // tidy the address bar after a refresh (drop the ?v= we added)
      var u0 = new URL(location.href);
      if (u0.searchParams.has("v")) { u0.searchParams.delete("v"); history.replaceState(null, "", u0.pathname + u0.search + u0.hash); }
    } catch (e) { /* old browser */ }
    function check() {
      fetch(TM.root + "version.json?t=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
        if (!j || !j.v || j.v === TM.ver) return;
        var key = "tm_reloaded_" + j.v + "_" + location.pathname;
        try { if (sessionStorage.getItem(key)) return; sessionStorage.setItem(key, "1"); } catch (e) { return; }
        try {  // a new address makes the browser fetch the page again instead of reusing its saved copy
          var u = new URL(location.href); u.searchParams.set("v", j.v); location.replace(u.toString());
        } catch (e) { location.reload(); }
      }).catch(function () { /* offline: keep the saved copy */ });
    }
    check();
    window.addEventListener("pageshow", function (e) { if (e.persisted) check(); });
  }

  // ---------- menu (a <details> drop-down on the left): close on outside click, Escape or after picking
  // On laptops and tablets held sideways (>= 900px wide) the menu is pinned open as a sidebar on the left; on phones it's the ☰ drop-down.
  function menu() {
    var m = $("details.menu"); if (!m) return;
    var wide = window.matchMedia("(min-width: 900px)");
    function pin() {
      document.documentElement.classList.toggle("pinned", wide.matches);
      if (wide.matches) m.open = true; else m.open = false;
    }
    pin();
    if (wide.addEventListener) wide.addEventListener("change", pin); else wide.addListener(pin);
    m.addEventListener("toggle", function () { if (wide.matches && !m.open) m.open = true; });
    document.addEventListener("click", function (e) { if (!wide.matches && m.open && !m.contains(e.target)) m.open = false; });
    document.addEventListener("keydown", function (e) { if (!wide.matches && e.key === "Escape" && m.open) { m.open = false; $("summary", m).focus(); } });
    $$(".menu-panel a", m).forEach(function (a) { a.addEventListener("click", function () { if (!wide.matches) m.open = false; }); });
    // one section open at a time (older browsers ignore <details name>)
    var grps = $$(".menu-grp", m);
    grps.forEach(function (d) { d.addEventListener("toggle", function () { if (d.open) grps.forEach(function (o) { if (o !== d) o.open = false; }); }); });
  }

  // ---------- ⓘ tips: hover on computers, tap on phones; one open at a time, kept on screen
  // each sentence of an escaped tip on its own line (same rule as build.py tip_lines)
  var TIP_ABBR = /^(e\.g|i\.e|dr|no|vs|st|sdn|bhd|p|pp|jln|mr|mrs|approx|etc|cth|dll|dsb|tel|bil|hj|prof|dato|datuk|.)$/i;
  function tipLines(h) {
    return h.replace(/(\S+?)([.!?])\s+(?=[A-Z0-9(‘“]|&#39;|&quot;)/g, function (m, w, p) { return TIP_ABBR.test(w) ? m : w + p + "<br>"; });
  }
  function makeTip(htmlText) {
    return '<span class="tip"><button type="button" class="tip-btn" aria-label="' + esc(S.moreInfo) + '" aria-expanded="false">i</button>' +
      '<span class="tip-bubble" role="tooltip">' + htmlText + "</span></span>";
  }
  function place(t) {
    var b = $(".tip-bubble", t); b.style.marginLeft = "0px";
    var r = b.getBoundingClientRect(), vw = document.documentElement.clientWidth;
    if (r.right > vw - 8) b.style.marginLeft = -(r.right - vw + 8) + "px";
    else if (r.left < 8) b.style.marginLeft = (8 - r.left) + "px";
  }
  function tips() {
    document.addEventListener("click", function (e) {
      var btn = e.target.closest(".tip-btn");
      $$(".tip.open").forEach(function (t) { if (!btn || !t.contains(btn)) { t.classList.remove("open"); $(".tip-btn", t).setAttribute("aria-expanded", "false"); } });
      if (btn) {
        e.preventDefault(); e.stopPropagation();
        var t = btn.parentNode, on = !t.classList.contains("open");
        t.classList.toggle("open", on); btn.setAttribute("aria-expanded", on ? "true" : "false");
        if (on) place(t);
      }
    });
    document.addEventListener("mouseover", function (e) { var t = e.target.closest(".tip"); if (t) place(t); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") $$(".tip.open").forEach(function (t) { t.classList.remove("open"); }); });
  }

  // ---------- helper bot: keyword matching over a small list of topics, no AI, nothing leaves the phone
  function bot() {
    var B = S.bot, askB = $("#bb-ask");
    if (!B) { if (askB) askB.hidden = true; return; }
    var page = function (p) { return TM.root + LANG + "/" + p; };
    var fab = document.createElement("button");
    fab.type = "button"; fab.className = "chat-fab"; fab.setAttribute("aria-expanded", "false");
    fab.innerHTML = '<span aria-hidden="true">💬</span> ' + esc(B.open);
    var panel = document.createElement("section");
    panel.className = "chat-panel"; panel.hidden = true; panel.setAttribute("role", "dialog"); panel.setAttribute("aria-label", B.title);
    panel.innerHTML = '<header class="chat-head"><strong>' + esc(B.title) + '</strong><button type="button" class="chat-x" aria-label="' + esc(B.close) + '">✕</button></header>' +
      '<div class="chat-log" aria-live="polite"></div>' +
      '<div class="chat-chips">' + B.chips.map(function (c) { return '<button type="button" data-q="' + esc(c[1]) + '">' + esc(c[0]) + "</button>"; }).join("") + "</div>" +
      '<form class="chat-form"><input type="text" maxlength="200" autocomplete="off" placeholder="' + esc(B.placeholder) + '" aria-label="' + esc(B.placeholder) +
      '"><button type="submit" class="btn small-btn">' + esc(B.send) + "</button></form>" +
      '<p class="chat-note">' + esc(B.note) + "</p>";
    document.body.appendChild(fab); document.body.appendChild(panel);
    var log = $(".chat-log", panel), input = $(".chat-form input", panel), started = false;

    function say(text, who, link) {
      var d = document.createElement("div");
      d.className = "msg " + who;
      d.innerHTML = esc(text) + (link ? '<a class="msg-link" href="' + esc(link[0]) + '">' + esc(link[1]) + " →</a>" : "");
      log.appendChild(d); log.scrollTop = log.scrollHeight;
    }
    function norm(t) { return " " + t.toLowerCase().replace(/[^a-z0-9+]+/g, " ").trim() + " "; }
    function hits(text, kw) {
      if (kw.charAt(0) === "=") return text.indexOf(" " + kw.slice(1) + " ") >= 0;
      return text.indexOf(" " + kw) >= 0;  // start of a word or phrase
    }
    function answer(q) {
      var t = norm(q), byId = {};
      B.intents.forEach(function (it) { byId[it.id] = it; });
      var danger = byId.danger.k.some(function (k) { return hits(t, k); });
      if (danger) return say(byId.danger.a, "bot");
      var m = /(?:week|minggu)\s*(?:ke\s*)?(\d{1,2})\b/.exec(t);
      if (m && +m[1] >= 4 && +m[1] <= 40 && TM.wk) {
        return say(fill(B.weekAns, { w: m[1], size: TM.wk[m[1]] }), "bot", [page("weeks/" + m[1] + ".html"), fill(B.weekLink, { w: m[1] })]);
      }
      var best = null, bestScore = 0;
      B.intents.forEach(function (it) {
        if (it.id === "danger") return;
        var s = 0;
        it.k.forEach(function (k) { if (hits(t, k)) s += k.replace("=", "").length; });
        if (s > bestScore) { best = it; bestScore = s; }
      });
      if (!best) return say(B.fallback, "bot", [page("feedback.html"), B.chips[B.chips.length - 1][0]]);
      if (best.id === "week") {
        var due = parseDate(get("tm_due", ""));
        if (due) {
          var ga = 280 - diffDays(today(), due), w = Math.floor(ga / 7);
          if (ga >= 0 && w <= 44) {
            var pw = Math.min(Math.max(w, 4), 40);
            return say(fill(B.myWeek, { w: w, d: ga % 7 }) + " " + fill(B.weekAns, { w: pw, size: TM.wk[pw] }), "bot",
              [page("weeks/" + pw + ".html"), fill(B.weekLink, { w: pw })]);
          }
        }
      }
      say(best.a, "bot", best.p ? [page(best.p), best.lt] : null);
    }
    function ask(q) { q = q.trim(); if (!q) return; say(q, "me"); answer(q); }
    function open(on) {
      panel.hidden = !on; fab.setAttribute("aria-expanded", on ? "true" : "false");
      if (on && !started) { started = true; say(B.greet, "bot"); }
      if (askB) askB.setAttribute("aria-expanded", on ? "true" : "false");
      if (on) input.focus(); else (fab.offsetParent || !askB ? fab : askB).focus();
    }
    fab.addEventListener("click", function () { open(panel.hidden); });
    // phones: "Ask" in the bottom bar opens the same helper (the floating button is hidden there)
    if (askB) askB.addEventListener("click", function () { open(panel.hidden); });
    $(".chat-x", panel).addEventListener("click", function () { open(false); });
    panel.addEventListener("keydown", function (e) { if (e.key === "Escape") open(false); });
    $(".chat-chips", panel).addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) ask(b.getAttribute("data-q")); });
    $(".chat-form", panel).addEventListener("submit", function (e) { e.preventDefault(); ask(input.value); input.value = ""; });
  }

  // ---------- shared: baby's birth date typed on any page (vaccines, documents, aqiqah, growth, solids)
  function babyBirth() {
    var b = get("tm_baby_birth", "");
    if (b) return b;
    var vx = get("tm_vax", {}), dc = get("tm_docs_info", {}), pt = get("tm_pantang", {});
    return vx.birth || dc.birth || (pt.kind === "birth" ? pt.date : "") || "";
  }
  // One due date (tm_due) and one birth date (tm_baby_birth) shared by every page: typing either on any
  // page updates it everywhere. Birth-date pages fall back to the due date as an estimate.
  function sharedDate(kind) { var due = get("tm_due", ""); return kind === "due" ? due : (babyBirth() || due); }
  function bornNow() {
    var b = parseDate(get("tm_baby_birth", "")), due = parseDate(get("tm_due", ""));
    if (!b || b > today()) return null;
    return !due || b >= addDays(due, -280) ? b : null;
  }
  // The mum says she is still pregnant (a due date still ahead): forget any saved birth date that falls inside
  // this pregnancy - it can't be right (usually a date typed while trying the baby pages).
  function forgetBirthDuring(due) {
    var t = today(), lmp = addDays(due, -280);
    if (due < t) return;
    function bad(v) { var b = parseDate(v || ""); return !!b && b >= lmp && b <= t; }
    if (bad(get("tm_baby_birth", ""))) { try { localStorage.removeItem("tm_baby_birth"); } catch (e) { /* private mode */ } }
    ["tm_vax", "tm_docs_info", "tm_leave", "tm_growth"].forEach(function (k) {
      var o = get(k, null); if (o && bad(o.birth)) { o.birth = ""; set(k, o); }
    });
    var pt = get("tm_pantang", null);
    if (pt && pt.kind === "birth" && bad(pt.date)) { pt.kind = "due"; pt.date = iso(due); set("tm_pantang", pt); }
  }
  function saveShared(kind, val) {
    var d = parseDate(val); if (!d) return;
    if (kind === "due" || d > today()) set("tm_due", val); else { set("tm_baby_birth", val); if (bornNow()) set("tm_stage", "new"); }
    document.dispatchEvent(new Event("tm-shared"));
  }
  // "📌 Your due date (from the home page): 18 Feb 2027" under a date box, with "Use this date" when the box differs
  function refNote(input, kind, apply) {
    var p = document.createElement("p"); p.className = "ref-note"; p.hidden = true;
    (input.closest(".due-row") || input.closest(".q-fields") || input.parentElement).insertAdjacentElement("afterend", p);
    var v = "", born = false;
    function draw() {
      var due = get("tm_due", ""), b = kind === "due" ? "" : get("tm_baby_birth", "");
      v = b || due; born = !!b;
      var d = parseDate(v); if (!d) { p.hidden = true; return; }
      var est = !born && kind !== "due" && input.value === v && d > today();
      var txt = esc(fill(born ? S.refBirth : S.refDue, { d: "@@D@@" })).replace("@@D@@", '<strong class="ref-date">' + esc(fmt(d)) + "</strong>");
      p.innerHTML = '<span aria-hidden="true">📌</span> <span>' + txt + (est ? ' <span class="ref-est">' + esc(S.refEstimate) + "</span>" : "") + "</span>" +
        (input.value !== v ? ' <button type="button" class="link-btn ref-use">' + esc(S.refUse) + "</button>" : "");
      p.hidden = false;
    }
    p.addEventListener("click", function (e) { if (!e.target.closest(".ref-use")) return; input.value = v; apply(born); draw(); });
    ["input", "change"].forEach(function (ev) { input.addEventListener(ev, draw); });
    document.addEventListener("tm-shared", draw);
    draw();
  }
  function addMonthsU(d, m) { var x = new Date(d.getTime()); x.setUTCMonth(x.getUTCMonth() + m); return x; }
  function ageMD(b, t) {  // "3 bulan 1 hari" / "3 months 1 day"
    var m = (t.getUTCFullYear() - b.getUTCFullYear()) * 12 + t.getUTCMonth() - b.getUTCMonth();
    if (addMonthsU(b, m) > t) m--;
    var d = diffDays(addMonthsU(b, m), t), days = d + " " + (d === 1 ? S.uDay : S.uDays);
    if (m <= 0) return days;
    return m + " " + (m === 1 ? S.uMonth : S.uMonths) + (d ? " " + days : "");
  }
  function relDay(t, day) { var n = diffDays(t, day); return n > 0 ? fill(S.aqLeft, { n: n }) : n === 0 ? S.aqToday : S.aqPassed; }
  function cap(x) { x = String(x); return x.charAt(0).toUpperCase() + x.slice(1); }

  // ---------- antenatal check-ups: dated list from the due date (LMP = due - 280 days), ticks saved
  function antenatal() {
    var box = $("#ante-tool"); if (!box) return;
    var input = $("#ante-due"), out = $("#ante-result"), st = get("tm_ante", { due: "", done: {} });
    input.value = get("tm_due", "") || st.due || "";
    function render() {
      var due = parseDate(input.value);
      if (!due) { out.innerHTML = ""; return; }
      var lmp = addDays(due, -280), t = today(), ga = diffDays(lmp, t);
      if (ga < -30 || ga > 50 * 7) { out.innerHTML = '<p class="err">' + esc(S.badDate) + "</p>"; return; }
      st.due = input.value; set("tm_ante", st); set("tm_due", input.value);
      var nextDone = false, nextIt = null, cal = [], html = '<ol class="vax-list ante-list">';
      function soon(n) { return n === 1 ? S.anteTmr : fill(S.anteSoon, { n: n }); }
      (TM.ante || []).forEach(function (it) {
        var k = it[0], a = it[1], b = it[2], start = addDays(lmp, a * 7), end = addDays(lmp, b * 7 + (b > a ? -1 : 0));
        var done = !!st.done[k], when, cls = done ? "done" : "";
        if (k === "booking") when = fill(S.anteBefore, { d: fmt(addDays(lmp, 12 * 7)) });
        else if (a === b) when = fmt(start);
        else when = fmt(start) + " – " + fmt(end);
        if (!done && k !== "kicks") cal.push(k === "booking" ? { t: fill(S.calAnte, { x: it[4] }), s: addDays(lmp, 10 * 7), e: addDays(lmp, 12 * 7 - 1), d: when }
                                                            : { t: fill(S.calAnte, { x: it[4] }), s: start, e: end > start ? end : null, d: when });
        var label = k === "post" ? S.antePost : a === 0 ? fill(S.anteBeforeWk, { b: b }) : a === b ? fill(S.anteWeek, { a: a }) : fill(S.anteWeeks, { a: a, b: b });
        if (!done) {
          if (t >= start && t <= end && k !== "kicks") cls = "now";
          else if (t > end) cls = "late";
          if (!nextDone && t <= end && k !== "kicks") { cls += " next"; nextDone = true; nextIt = { name: it[4], when: when, start: start, end: end, now: t >= start }; }
        }
        var status = "";
        if (done) status = S.anteDone;
        else if (k !== "kicks") {
          if (/\bnow\b/.test(cls)) status = fill(S.anteNowRow, { d: fmt(end) });
          else if (/\bnext\b/.test(cls)) status = fill(S.anteNextRow, { w: soon(diffDays(t, start)) });
          else if (/\blate\b/.test(cls) && k !== "post" && k !== "due") status = S.anteLate;
        }
        html += '<li class="' + cls + '"><label class="vax-check"><input type="checkbox" data-k="' + esc(k) + '"' + (done ? " checked" : "") + ' aria-label="' + esc(it[4]) + '"></label>' +
          '<div class="vax-main"><span class="vax-age">' + esc(label) + "</span><strong>" + esc(it[3] + " " + it[4]) + "</strong>" +
          (it[5] ? '<span class="ante-tip">' + esc(it[5]) + "</span>" : "") +
          (it[6] ? ' <a class="ante-link" href="' + esc(it[6]) + '">' + esc(S.anteOpen) + " →</a>" : "") +
          (status ? '<span class="vax-status">' + esc(status) + "</span>" : "") +
          '</div><span class="vax-date">' + esc(when) + "</span></li>";
      });
      // at a glance: how far along today, and what's next
      var tiles = '<div class="stats vax-stats">';
      if (ga >= 0 && ga <= 42 * 7) {
        var w = Math.floor(ga / 7), dd = ga % 7;
        tiles += '<div class="stat t1"><p class="stat-label">' + esc(S.anteNowLbl) + '</p><p class="stat-big">' + esc(fill(dd ? S.anteGA : S.anteGA0, { w: w, d: dd })) +
          '</p><p class="stat-small">' + esc(S["tri" + (w <= 13 ? 1 : w <= 27 ? 2 : 3)]) + "</p></div>";
      }
      var big = nextIt ? (nextIt.now ? S.anteNowBig : soon(diffDays(t, nextIt.start))) : "";
      tiles += '<div class="stat t2"><p class="stat-label">' + esc(S.anteNextLbl) + "</p>" +
        (nextIt ? '<p class="stat-big">' + esc(big.charAt(0).toUpperCase() + big.slice(1)) + '</p><p class="stat-small">' + esc(nextIt.name) + " · " + esc(nextIt.when) + "</p>"
                : '<p class="stat-small">' + esc(S.anteNoneAhead) + "</p>") + "</div></div>";
      out.innerHTML = tiles + html + "</ol>" + calBar("antenatal", cal);
    }
    input.addEventListener("change", render);
    out.addEventListener("change", function (e) {
      var cb = e.target.closest("input[data-k]"); if (!cb) return;
      st.done[cb.getAttribute("data-k")] = cb.checked; set("tm_ante", st); render();
    });
    refNote(input, "due", render);
    render();
  }

  // ---------- first-year budget: all numbers editable, saved as typed
  function rm0(n) { return "RM" + Math.round(n).toLocaleString("en-MY"); }
  function budget() {
    var box = $("#bud-tool"); if (!box) return;
    var out = $("#bud-result"), st = get("tm_budget", {});
    var fields = $$("select[name], input[name]", box);
    fields.forEach(function (f) { if (st[f.name] !== undefined && st[f.name] !== null) f.value = st[f.name]; });
    function num(name) { var f = $('[name="' + name + '"]', box), v = parseFloat(f && f.value); return isFinite(v) && v > 0 ? v : 0; }
    function pick(name) {
      var sel = $('select[name="' + name + '"]', box), custom = sel.value === "custom";
      $('.bud-custom[data-for="' + name + '"]', box).hidden = !custom;
      return custom ? num(name + "_rm") : parseFloat(sel.value) || 0;
    }
    function render() {
      var rows = [
        [S.budDeliv, pick("deliv")],
        [S.budConf, pick("conf")],
        [fill(S.budDiaper, { n: num("dpd") }), num("dpd") * num("dprice") * 365],
        [S.budMilk, num("milk") * 12],
        [S.budItems, num("items")],
        [fill(S.budCare, { m: Math.min(12, num("care_m")) }), num("care") * Math.min(12, num("care_m"))]
      ];
      var total = rows.reduce(function (s, r) { return s + r[1]; }, 0);
      var html = '<ul class="bud-lines">' + rows.map(function (r) {
        return "<li><span>" + esc(r[0]) + "</span><strong>" + esc(rm0(r[1])) + "</strong></li>";
      }).join("") + "<li><span>" + esc(S.budVax) + "</span><strong>" + esc(S.budFree) + "</strong></li></ul>" +
        '<div class="bud-total"><span>' + esc(S.budTotal) + '</span><strong>' + esc(rm0(total)) + "</strong>" +
        '<small>' + esc(fill(S.budMonth, { rm: rm0(total / 12) })) + "</small></div>";
      out.innerHTML = html;
      fields.forEach(function (f) { st[f.name] = f.value; });
      set("tm_budget", st);
    }
    box.addEventListener("input", render);
    box.addEventListener("change", render);
    render();
  }

  // ---------- EPDS: scored on this page only, nothing saved
  function epds() {
    var form = $("#epds"); if (!form) return;
    var out = $("#epds-result");
    function render() {
      var n = 0, score = 0, q10 = 0;
      for (var i = 1; i <= 10; i++) {
        var c = $('input[name="q' + i + '"]:checked', form);
        if (c) { n++; score += +c.value; if (i === 10) q10 = +c.value; }
      }
      var html = "";
      if (q10 > 0) html += '<div class="box danger epds-urgent"><p><strong>' + esc(S.epdsUrgent) + "</strong></p></div>";
      if (n < 10) { out.innerHTML = html + '<p class="hint">' + esc(fill(S.epdsDone, { n: n })) + "</p>"; return; }
      var high = score >= 12;
      html += '<div class="result epds-res ' + (high ? "high" : "low") + '"><p class="epds-score">' + esc(fill(S.epdsScore, { s: score })) + "</p>" +
        "<p>" + esc(high ? S.epdsHigh : S.epdsLow) + '</p><p class="small muted">' + esc(S.epdsPrivate) + "</p></div>";
      out.innerHTML = html;
    }
    form.addEventListener("change", render);
    render();
  }

  // ---------- aqiqah: 7th / 14th / 21st day (birth day = day 1)
  function aqiqah() {
    var box = $("#aq-tool"); if (!box) return;
    var input = $("#aq-birth"), out = $("#aq-result");
    input.value = sharedDate("birth");
    function render() {
      var b = parseDate(input.value);
      if (!b) { out.innerHTML = ""; return; }
      saveShared("birth", input.value);
      // first tile: which day of the baby's life today is (day of birth = day 1); then day 7, 14 and 21
      var t = today(), dayN = diffDays(b, t) + 1, cal = [], nextDone = false;
      function cap(x) { return x.charAt(0).toUpperCase() + x.slice(1); }
      var html = '<div class="stats lv-stats"><div class="stat t1"><p class="stat-label">' + esc(S.aqTodayLbl) + '</p><p class="stat-big">' +
        esc(dayN >= 1 ? fill(S.aqDayN, { n: dayN }) : S.aqNotYet) + '</p><p class="stat-small">' +
        esc(fill(dayN >= 1 ? S.aqBornOn : S.aqDueOn, { date: fmt(b) })) + "</p></div>";
      [[7, S.aq7], [14, S.aq14], [21, S.aq21]].forEach(function (d, i) {
        var day = addDays(b, d[0] - 1), left = diffDays(t, day);
        cal.push({ t: fill(S.calAq, { x: d[1] }), s: day });
        var small = cap((left > 0 ? fill(S.aqLeft, { n: left }) : left === 0 ? S.aqToday : S.aqPassed) + " · " +
          (i === 0 ? S.aqFirst : fill(S.aqIfMiss, { n: i === 1 ? 7 : 14 })));
        var cls = left < 0 ? " past" : (!nextDone ? " next" : "");
        if (left >= 0) nextDone = true;
        html += '<div class="stat' + cls + '"><p class="stat-label">' + esc(d[1]) + '</p><p class="stat-big">' +
          esc(fmt(day)) + '</p><p class="stat-small">' + esc(small) + "</p></div>";
      });
      out.innerHTML = html + "</div>" + calBar("aqiqah", cal);
    }
    input.addEventListener("change", render);
    refNote(input, "birth", render);
    render();
  }

  // ---------- first foods: 6-month and 1-year dates
  function solids() {
    var box = $("#sol-tool"); if (!box) return;
    var input = $("#sol-birth"), out = $("#sol-result");
    input.value = sharedDate("birth");
    function render() {
      var b = parseDate(input.value);
      if (!b) { out.innerHTML = ""; return; }
      saveShared("birth", input.value);
      var t = today(), six = addMonthsU(b, 6), one = addMonthsU(b, 12), l6 = diffDays(t, six), l12 = diffDays(t, one), born = diffDays(b, t) >= 0;
      out.innerHTML = '<div class="stats"><div class="stat t1"><p class="stat-label">' + esc(S.vaxAgeLbl) + '</p><p class="stat-big">' + esc(born ? ageMD(b, t) : S.vaxNotYet) +
        '</p><p class="stat-small">' + esc(fill(born ? S.vaxBorn : S.vaxBornDue, { date: fmt(b) })) + "</p></div>" +
        '<div class="stat' + (l6 > 0 ? " next" : "") + '"><p class="stat-label">' + esc(S.solSix) + '</p><p class="stat-big">' + esc(fmt(six)) +
        '</p><p class="stat-small">' + esc(l6 > 0 ? cap(fill(S.aqLeft, { n: l6 })) : cap(S.solStarted)) + '</p></div><div class="stat' + (l12 < 0 ? " past" : (l6 <= 0 ? " next" : "")) + '"><p class="stat-label">' + esc(S.solOne) +
        '</p><p class="stat-big">' + esc(fmt(one)) + '</p><p class="stat-small">' + esc(l12 >= 0 ? cap(relDay(t, one)) + " · " + S.solOneSmall : cap(S.aqPassed)) + "</p></div></div>" +
        calBar("makanan-pejal", [{ t: fill(S.calSol, { x: S.solSix }), s: six }, { t: fill(S.calSol, { x: S.solOne }), s: one, d: S.solOneSmall }]);
    }
    input.addEventListener("change", render);
    refNote(input, "birth", render);
    render();
  }

  // ---------- baby growth: WHO LMS z-score -> "heavier than about N in 100 babies"
  function growth() {
    var box = $("#gr-tool"); if (!box || !TM.who) return;
    var st = get("tm_growth", { sex: "b", birth: "", list: [] });
    st.birth = get("tm_baby_birth", "") || st.birth || babyBirth();
    var birth = $("#gr-birth"), date = $("#gr-date"), w = $("#gr-w"), l = $("#gr-l"), out = $("#gr-result");
    var sexBtns = $$(".pill-opt[data-sex]", box);
    birth.value = st.birth || ""; date.value = iso(today());
    function setSex(s) { st.sex = s; sexBtns.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-sex") === s ? "true" : "false"); }); }
    function lms(tab, months) {
      var i = Math.max(0, Math.min(23, Math.floor(months))), f = Math.max(0, Math.min(1, months - i)), a = tab[i], b = tab[i + 1];
      return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
    }
    function zOf(v, p) { return Math.abs(p[0]) < 1e-9 ? Math.log(v / p[1]) / p[2] : (Math.pow(v / p[1], p[0]) - 1) / (p[0] * p[2]); }
    function cdf(z) {  // normal CDF (Abramowitz-Stegun 7.1.26)
      var t = 1 / (1 + 0.3275911 * Math.abs(z) / Math.SQRT2), y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-z * z / 2);
      return z >= 0 ? (1 + y) / 2 : (1 - y) / 2;
    }
    function judge(v, kind, months, sex) {
      if (!v) return null;
      var p = lms(TM.who[kind][sex], months), z = zOf(v, p), pc = Math.round(cdf(z) * 100);
      pc = Math.max(1, Math.min(99, pc));
      var verdict = z < -2 ? S.grLow : z > 2 ? S.grHigh : S.grOk;
      return { z: z, pc: pc, cls: z < -2 || z > 2 ? "out" : "ok", txt: fill(kind === "w" ? S.grPctW : S.grPctL, { p: pc }), verdict: verdict, med: p[1] };
    }
    function ageOf(b, d) { return diffDays(b, d) / 30.4375; }
    function line(r) { return r ? '<p class="gr-line ' + r.cls + '">' + esc(r.txt) + " <strong>" + esc(r.verdict) + "</strong></p>" : ""; }
    function history() {
      var b = parseDate(st.birth); if (!b || !st.list.length) return "";
      var rows = st.list.slice().sort(function (a, c) { return a.d < c.d ? 1 : -1; }).map(function (m) {
        var d = parseDate(m.d), mo = ageOf(b, d); if (mo < 0 || mo > 24) return "";
        var rw = judge(m.w, "w", mo, st.sex), rl = judge(m.l, "l", mo, st.sex);
        return "<tr><td>" + esc(fmt(d)) + "<br><small>" + esc(fill(S.grAge, { m: Math.floor(mo) })) + "</small></td><td>" + (m.w ? esc(m.w + " kg") + (rw ? '<br><small class="' + rw.cls + '">' + rw.pc + "/100</small>" : "") : "–") +
          "</td><td>" + (m.l ? esc(m.l + " cm") + (rl ? '<br><small class="' + rl.cls + '">' + rl.pc + "/100</small>" : "") : "–") +
          '</td><td><button type="button" class="link-btn muted" data-del="' + esc(m.d) + '" data-confirm="' + esc(S.grDelQ) + '" data-yes="' + esc(S.grDel) + '" aria-label="' + esc(S.grDel) + '">✕</button></td></tr>';
      }).join("");
      return '<h3 class="gr-h">' + esc(S.grHist) + '</h3><div class="table-wrap"><table class="gr-table"><thead><tr><th>' + esc(S.grWhen) + "</th><th>" + esc(S.grW) + "</th><th>" + esc(S.grL) +
        "</th><th></th></tr></thead><tbody>" + rows + "</tbody></table></div>";
    }
    function show(msg) {
      var b = parseDate(birth.value), d = parseDate(date.value), html = "";
      if (msg) html += '<p class="err">' + esc(msg) + "</p>";
      var last = st.list.filter(function (m) { return m.d === date.value; })[0];
      if (b && d && last) {
        var mo = ageOf(b, d);
        if (mo >= 0 && mo <= 24) {
          var rw = judge(last.w, "w", mo, st.sex), rl = judge(last.l, "l", mo, st.sex), p = lms(TM.who.w[st.sex], mo), q = lms(TM.who.l[st.sex], mo);
          html += '<div class="result gr-res"><p class="gr-age">' + esc(fill(S.grAgeAt, { a: ageMD(b, d), date: fmt(d) })) + "</p>" + line(rw) + line(rl) +
            '<p class="small muted">' + esc(fill(S.grMed, { w: p[1].toFixed(1), l: q[1].toFixed(1) })) + "</p></div>";
        }
      }
      out.innerHTML = html + history();
    }
    sexBtns.forEach(function (b) { b.addEventListener("click", function () { setSex(b.getAttribute("data-sex")); set("tm_growth", st); show(); }); });
    birth.addEventListener("change", function () { st.birth = birth.value; set("tm_growth", st); if (birth.value) set("tm_baby_birth", birth.value); show(); });
    $("#gr-add").addEventListener("click", function () {
      var b = parseDate(birth.value), d = parseDate(date.value), wv = parseFloat(w.value), lv = parseFloat(l.value);
      if (!b || !d || (!(wv > 0) && !(lv > 0))) return show(S.grNeed);
      if (d < b || d > today()) return show(S.badDate);
      if (ageOf(b, d) > 24) return show(S.grOld);
      if ((wv > 0 && (wv < 1 || wv > 25)) || (lv > 0 && (lv < 40 || lv > 100))) return show(S.badDate);
      st.birth = birth.value; set("tm_baby_birth", birth.value);
      st.list = st.list.filter(function (m) { return m.d !== date.value; });
      st.list.push({ d: date.value, w: wv > 0 ? wv : null, l: lv > 0 ? lv : null });
      set("tm_growth", st); w.value = ""; l.value = ""; show();
    });
    out.addEventListener("click", function (e) {
      var del = e.target.closest("[data-del]"); if (!del) return;
      st.list = st.list.filter(function (m) { return m.d !== del.getAttribute("data-del"); }); set("tm_growth", st); show();
    });
    setSex(st.sex || "b");
    show();
  }

  // ---------- baby's daily log: feeds, nappies, sleep (saved on this phone only, last 60 days)
  function babyLog() {
    var box = $("#log-tool"); if (!box) return;
    var list = get("tm_babylog", []), out = $("#log-list"), sum = $("#log-sum"), dayLbl = $("#log-day"), since = $("#log-since");
    var dayOff = 0, ICON = { fl: "🤱", fr: "🤱", fb: "🍼", wet: "💧", dirty: "💩", sleep: "😴", wake: "🌤️" };
    function save() {
      var cut = Date.now() - 60 * DAY;
      list = list.filter(function (e) { return e.t >= cut; });
      set("tm_babylog", list);
    }
    function dayStart(off) { var d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + off); return d.getTime(); }
    function hm(t) { return new Date(t).toLocaleTimeString(LOCALE, { hour: "numeric", minute: "2-digit" }); }
    function label(k) { return S["log_" + k] || k; }
    function sleeping() { var s = list.filter(function (e) { return e.k === "sleep" || e.k === "wake"; }).sort(function (a, b) { return a.t - b.t; }); return s.length && s[s.length - 1].k === "sleep" ? s[s.length - 1] : null; }
    function render() {
      var a = dayStart(dayOff), b = a + DAY, day = list.filter(function (e) { return e.t >= a && e.t < b; }).sort(function (x, y) { return y.t - x.t; });
      dayLbl.textContent = dayOff === 0 ? S.logToday : dayOff === -1 ? S.logYesterday : new Date(a).toLocaleDateString(LOCALE, { weekday: "short", day: "numeric", month: "short" });
      $("#log-next").disabled = dayOff >= 0;
      var feeds = day.filter(function (e) { return e.k.charAt(0) === "f"; }).length, wet = day.filter(function (e) { return e.k === "wet"; }).length,
          dirty = day.filter(function (e) { return e.k === "dirty"; }).length;
      // sleep minutes inside this day (pair each 'sleep' with the next 'wake')
      var all = list.slice().sort(function (x, y) { return x.t - y.t; }), mins = 0, start = null;
      all.forEach(function (e) {
        if (e.k === "sleep") start = e.t;
        else if (e.k === "wake" && start !== null) { mins += Math.max(0, Math.min(e.t, b) - Math.max(start, a)) / 60000; start = null; }
      });
      if (start !== null && dayOff === 0) mins += Math.max(0, Math.min(Date.now(), b) - Math.max(start, a)) / 60000;
      sum.innerHTML = '<div class="stat t1"><p class="stat-label">' + esc(S.logFeeds) + '</p><p class="stat-big">' + feeds + "</p></div>" +
        '<div class="stat t2"><p class="stat-label">' + esc(S.logWet) + '</p><p class="stat-big">' + wet + "</p></div>" +
        '<div class="stat"><p class="stat-label">' + esc(S.logDirty) + '</p><p class="stat-big">' + dirty + "</p></div>" +
        '<div class="stat"><p class="stat-label">' + esc(S.logSleep) + '</p><p class="stat-big">' + ((mins >= 60 ? Math.floor(mins / 60) + S.logH + " " : "") + Math.round(mins % 60) + "m") + "</p></div>";
      out.innerHTML = day.length ? day.map(function (e) {
        return '<li><span class="log-time">' + esc(hm(e.t)) + '</span><span class="log-what">' + ICON[e.k] + " " + esc(label(e.k)) + '</span><button type="button" class="link-btn muted" data-del="' + e.t + '" data-confirm="' + esc(S.logDelQ) + '" data-yes="' + esc(S.logDel) + '" aria-label="' + esc(S.logDel) + '">✕</button></li>';
      }).join("") : '<li class="muted">' + esc(S.logEmpty) + "</li>";
      var lastFeed = list.filter(function (e) { return e.k.charAt(0) === "f"; }).sort(function (x, y) { return y.t - x.t; })[0];
      var sl = sleeping();
      function ago(ms) { var m = Math.floor(ms / 60000); return m < 1 ? null : (m >= 60 ? Math.floor(m / 60) + S.logH + " " : "") + (m % 60) + "m"; }
      var fa = lastFeed ? ago(Date.now() - lastFeed.t) : null;
      since.textContent = (lastFeed ? (fa ? fill(S.logSince, { t: fa }) : S.logJustNow) : "") +
        (sl ? (lastFeed ? " · " : "") + fill(S.logAsleep, { t: hm(sl.t) }) : "");
      $$('.log-btn[data-k="sleep"]', box).forEach(function (bt) { bt.hidden = !!sl; });
      $$('.log-btn[data-k="wake"]', box).forEach(function (bt) { bt.hidden = !sl; });
    }
    box.addEventListener("click", function (e) {
      var bt = e.target.closest(".log-btn");
      if (bt) { list.push({ t: Date.now(), k: bt.getAttribute("data-k") }); save(); dayOff = 0; render(); bt.classList.add("done-flash"); setTimeout(function () { bt.classList.remove("done-flash"); }, 500); return; }
      var del = e.target.closest("[data-del]");
      if (del) { var t = +del.getAttribute("data-del"); list = list.filter(function (x) { return x.t !== t; }); save(); render(); return; }
      if (e.target.closest("#log-prev")) { dayOff--; render(); }
      if (e.target.closest("#log-next") && dayOff < 0) { dayOff++; render(); }
    });
    render();
    setInterval(function () { if (dayOff === 0) render(); }, 60000);
  }

  // ---------- pregnancy weight gain: BMI before pregnancy -> recommended total gain (TM.wg rows: [bmiUpTo, totalLo, totalHi, wkLo, wkHi, labelKey])
  function weightGain() {
    var box = $("#wg-tool"); if (!box || !TM.wg) return;
    var h = $("#wg-h"), w0 = $("#wg-w0"), wk = $("#wg-wk"), w1 = $("#wg-w1"), out = $("#wg-result");
    var st = get("tm_wg", {});
    if (st.h) h.value = st.h; if (st.w0) w0.value = st.w0; if (st.w1) w1.value = st.w1;
    var due = parseDate(get("tm_due", ""));
    if (due) { var ga = Math.floor((280 - diffDays(today(), due)) / 7); if (ga >= 4 && ga <= 42) wk.value = ga; }
    if (st.wk && !wk.value) wk.value = st.wk;
    function render() {
      var hv = parseFloat(h.value) / 100, a = parseFloat(w0.value), week = parseInt(wk.value, 10), b = parseFloat(w1.value);
      st = { h: h.value, w0: w0.value, wk: wk.value, w1: w1.value }; set("tm_wg", st);
      if (!(hv > 1.2 && hv < 2.2) || !(a > 30 && a < 200)) { out.innerHTML = ""; return; }
      var bmi = a / (hv * hv), row = TM.wg.filter(function (r) { return bmi < r[0]; })[0] || TM.wg[TM.wg.length - 1];
      var html = '<div class="stats"><div class="stat t1"><p class="stat-label">' + esc(S.wgBmi) + '</p><p class="stat-big">' + bmi.toFixed(1) + '</p><p class="stat-small">' + esc(S["wgCat_" + row[5]]) + "</p></div>" +
        '<div class="stat t2"><p class="stat-label">' + esc(S.wgTotal) + '</p><p class="stat-big">' + row[1] + "–" + row[2] + ' kg</p><p class="stat-small">' + esc(S.wgWholePreg) + "</p></div>" +
        '<div class="stat"><p class="stat-label">' + esc(S.wgWeekly) + '</p><p class="stat-big">' + row[3] + "–" + row[4] + ' kg</p><p class="stat-small">' + esc(S.wgPerWeek) + "</p></div></div>";
      if (week >= 4 && week <= 42 && b > 30 && b < 220) {
        var gained = b - a, lo = 0.5 + Math.max(0, week - 12) * row[3], hi = 2 + Math.max(0, week - 12) * row[4];
        if (week <= 12) { lo = 0; hi = 2; }
        var verdict = gained < lo - 0.5 ? S.wgBelow : gained > hi + 0.5 ? S.wgAbove : S.wgOk;
        html += '<p class="wg-now"><strong>' + esc(fill(S.wgSoFar, { g: (gained >= 0 ? "+" : "") + gained.toFixed(1), w: week })) + "</strong> " +
          esc(fill(S.wgExpect, { lo: lo.toFixed(1), hi: hi.toFixed(1) })) + " " + esc(verdict) + "</p>";
      }
      out.innerHTML = html;
    }
    box.addEventListener("input", render);
    render();
  }


  // ---------- early signs: when to test, klinik by 12 weeks, due date
  function earlySigns() {
    var box = $("#es-tool"); if (!box) return;
    var lmp = $("#es-lmp"), cyc = $("#es-cyc"), out = $("#es-result");
    var st = get("tm_es", {});
    if (st.lmp) lmp.value = st.lmp; if (st.cyc) cyc.value = st.cyc;
    function render() {
      var d = parseDate(lmp.value), c = parseInt(cyc.value, 10);
      if (!(c >= 21 && c <= 45)) c = 28;
      set("tm_es", { lmp: lmp.value, cyc: cyc.value });
      if (!d) { out.innerHTML = ""; return; }
      var ago = diffDays(d, today());
      if (ago < 0 || ago > 300) { out.innerHTML = '<p class="err">' + esc(S.esBad) + "</p>"; return; }
      var test = addDays(d, c), book = addDays(d, 84 + (c - 28)), due = addDays(d, 280 + (c - 28));
      var ga = ago - (c - 28), canTest = diffDays(test, today()) >= 0;
      var t = today(), bookLeft = diffDays(t, book);
      var html = '<div class="stats lv-stats">' +
        '<div class="stat t1"><p class="stat-label">' + esc(S.fTodayLbl) + '</p><p class="stat-big">' + esc(fill(S.esDaysSince, { n: ago + 1 })) + '</p><p class="stat-small">' +
          esc(ga >= 14 ? fill(S.esIfPreg, { w: Math.floor(ga / 7), d: ga % 7 }) : S.fDay1) + "</p></div>" +
        '<div class="stat next"><p class="stat-label">' + esc(S.esTest) + '</p><p class="stat-big">' + esc(canTest ? S.esTestNow : fmt(test)) + '</p><p class="stat-small">' +
          esc(canTest ? cap(fill(S.esFrom, { d: fmt(test) })) : cap(relDay(t, test))) + "</p></div>" +
        '<div class="stat' + (bookLeft < 0 ? " late" : "") + '"><p class="stat-label">' + esc(S.esBook) + '</p><p class="stat-big">' + esc(fmt(book)) + '</p><p class="stat-small">' +
          esc(bookLeft < 0 ? S.esBookLate : cap(relDay(t, book)) + " · " + S.esBookSmall) + "</p></div>" +
        '<div class="stat"><p class="stat-label">' + esc(S.esDue) + '</p><p class="stat-big">' + esc(fmt(due)) + '</p><p class="stat-small">' + esc(cap(relDay(t, due))) + "</p></div></div>";
      if (canTest) html += '<p class="tool-links"><button type="button" class="btn ghost" id="es-save" data-due="' + iso(due) + '">' + esc(S.esSave) + '</button></p><p class="hint" id="es-saved" aria-live="polite"></p>';
      out.innerHTML = html;
    }
    box.addEventListener("input", render);
    box.addEventListener("click", function (e) {
      var b = e.target.closest("#es-save"); if (!b) return;
      set("tm_due", b.getAttribute("data-due")); $("#es-saved").textContent = S.esSaved;
    });
    render();
  }

  // ---------- STR 2026 estimate (LHDN rates)
  function strCalc() {
    var box = $("#str-tool"); if (!box || !TM.str) return;
    var inc = $("#str-inc"), kids = $("#str-kids"), out = $("#str-result");
    var st = get("tm_str", {});
    if (st.inc) inc.value = st.inc; if (st.kids) kids.value = st.kids;
    function render() {
      set("tm_str", { inc: inc.value, kids: kids.value });
      var row = TM.str[inc.value];
      if (!row) { out.innerHTML = '<p class="hint">' + esc(S.strNo) + "</p>"; return; }
      var amt = row[+kids.value] || 0;
      out.innerHTML = '<div class="stats str-stats"><div class="stat t1"><p class="stat-label">' + esc(S.strYear) + '</p><p class="stat-big">RM' + amt.toLocaleString("en-MY") +
        '</p><p class="stat-small">' + esc(S.strYearSmall) + '</p></div><div class="stat t2"><p class="stat-label">' + esc(S.strSara) +
        '</p><p class="stat-big">RM1,200</p><p class="stat-small">' + esc(S.strSaraSmall) + "</p></div></div>";
    }
    box.addEventListener("change", render);
    render();
  }

  // ---------- "Tanya ibu-ibu" forum (Supabase REST; all writes go through checked database functions)
  function forum() {
    var box = $("#forum"); if (!box) return;
    var F = TM.forum || {};
    if (!F.url || !F.key) { $("#fm-soon").hidden = false; return; }
    box.hidden = false;
    var API = F.url.replace(/\/$/, "") + "/rest/v1/", H = { apikey: F.key, Authorization: "Bearer " + F.key };
    var dev = get("tm_dev", ""); if (!dev) { dev = Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(12)), function (b) { return ("0" + b.toString(16)).slice(-2); }).join(""); set("tm_dev", dev); }
    var myVotes = get("tm_forum_votes", {}), nick = $("#fm-nick"), list = $("#fm-list"), detail = $("#fm-detail"), listWrap = $("#fm-listwrap");
    nick.value = get("tm_forum_nick", "");
    var topic = "", sortBy = "new", q = "";
    var TOPICS = S.fmTopics || {};
    function api(path, opt) {
      opt = opt || {};
      return fetch(API + path, { method: opt.method || "GET", headers: Object.assign({ "Content-Type": "application/json" }, H, opt.headers || {}), body: opt.body ? JSON.stringify(opt.body) : undefined })
        .then(function (r) { return r.text().then(function (t) { var j = t ? JSON.parse(t) : null; if (!r.ok) throw new Error((j && j.message) || "error"); return j; }); });
    }
    function errText(e) { var m = String(e && e.message || ""); return S["fmErr_" + m] || S.fmErr; }
    function ago(iso) {
      var s = (Date.now() - new Date(iso).getTime()) / 1000, rtf = window.Intl && Intl.RelativeTimeFormat ? new Intl.RelativeTimeFormat(LOCALE, { numeric: "auto" }) : null;
      var u = s < 3600 ? ["minute", -Math.max(1, Math.round(s / 60))] : s < 86400 ? ["hour", -Math.round(s / 3600)] : ["day", -Math.round(s / 86400)];
      return rtf ? rtf.format(u[1], u[0]) : fmt(new Date(iso));
    }
    function votesHtml(kind, p) {
      var mv = myVotes[kind + p.id] || 0;
      return '<div class="fm-votes" data-kind="' + kind + '" data-id="' + p.id + '">' +
        '<button type="button" class="fm-up" aria-pressed="' + (mv === 1) + '" aria-label="' + esc(S.fmUp) + '">👍 <span>' + p.up + "</span></button>" +
        '<button type="button" class="fm-down" aria-pressed="' + (mv === -1) + '" aria-label="' + esc(S.fmDown) + '">👎 <span>' + p.down + "</span></button>" +
        '<button type="button" class="fm-report link-btn muted">' + esc(S.fmReport) + "</button></div>";
    }
    function loadList() {
      var path = "questions?select=id,created_at,topic,title,nickname,up,down,score,answers&limit=40" +
        (topic ? "&topic=eq." + topic : "") + (sortBy === "open" ? "&answers=eq.0" : "") +
        (q ? "&title=ilike." + encodeURIComponent("*" + q.replace(/[*,()]/g, " ") + "*") : "") +
        (sortBy === "top" ? "&order=score.desc,created_at.desc" : "&order=created_at.desc");
      list.innerHTML = '<li class="muted">' + esc(S.fmLoading) + "</li>";
      api(path).then(function (rows) {
        list.innerHTML = rows.length ? rows.map(function (r) {
          return '<li><a class="fm-item" href="#q-' + r.id + '"><span class="fm-topic">' + esc(TOPICS[r.topic] || r.topic) + '</span><strong>' + esc(r.title) + "</strong>" +
            '<span class="fm-meta">' + esc(r.nickname) + " · " + esc(ago(r.created_at)) + " · 💬 " + r.answers + " · 👍 " + r.up + "</span></a></li>";
        }).join("") : '<li class="muted">' + esc(S.fmNone) + "</li>";
      }).catch(function () { list.innerHTML = '<li class="err">' + esc(S.fmLoadFail) + "</li>"; });
    }
    function loadDetail(id) {
      listWrap.hidden = true; detail.hidden = false;
      detail.innerHTML = '<p class="muted">' + esc(S.fmLoading) + "</p>";
      Promise.all([api("questions?id=eq." + id + "&select=id,created_at,topic,title,body,nickname,up,down,answers"),
                   api("answers?question_id=eq." + id + "&select=id,created_at,body,nickname,up,down,score&order=score.desc,created_at.asc")]).then(function (res) {
        var qq = res[0][0], ans = res[1];
        if (!qq) { detail.innerHTML = '<p class="err">' + esc(S.fmGone) + '</p><a class="btn ghost" href="#">← ' + esc(S.fmBack) + "</a>"; return; }
        detail.innerHTML = '<a class="link-btn" href="#">← ' + esc(S.fmBack) + "</a>" +
          '<article class="card fm-q"><span class="fm-topic">' + esc(TOPICS[qq.topic] || qq.topic) + "</span><h2>" + esc(qq.title) + "</h2>" +
          (qq.body ? "<p>" + esc(qq.body) + "</p>" : "") + '<p class="fm-meta">' + esc(qq.nickname) + " · " + esc(ago(qq.created_at)) + "</p>" + votesHtml("q", qq) + "</article>" +
          "<h3>" + esc(fill(S.fmAnswers, { n: ans.length })) + "</h3>" +
          (ans.length ? '<ul class="fm-answers">' + ans.map(function (a) {
            return '<li class="card"><p>' + esc(a.body) + '</p><p class="fm-meta">' + esc(a.nickname) + " · " + esc(ago(a.created_at)) + "</p>" + votesHtml("a", a) + "</li>";
          }).join("") + "</ul>" : '<p class="muted">' + esc(S.fmNoAnswers) + "</p>") +
          '<form class="card fm-form" id="fm-answer"><label class="field">' + esc(S.fmYourAnswer) + '<textarea name="body" rows="4" maxlength="2000" required></textarea></label>' +
          '<p class="hint">' + esc(S.fmRulesShort) + '</p><button type="submit" class="btn">' + esc(S.fmPostAnswer) + '</button><p class="fm-msg" aria-live="polite"></p></form>';
        detail.dataset.id = id;
      }).catch(function () { detail.innerHTML = '<p class="err">' + esc(S.fmLoadFail) + "</p>"; });
    }
    function route() {
      var m = location.hash.match(/^#q-(\d+)$/);
      if (m) loadDetail(m[1]); else { detail.hidden = true; listWrap.hidden = false; loadList(); }
    }
    // voting + reporting (both views)
    box.addEventListener("click", function (e) {
      var v = e.target.closest(".fm-votes"); if (!v) return;
      var kind = v.getAttribute("data-kind"), id = +v.getAttribute("data-id"), key = kind + id;
      if (e.target.closest(".fm-report")) {
        if (!window.confirm(S.fmReportAsk)) return;
        api("rpc/report_post", { method: "POST", body: { p_kind: kind, p_id: id, p_device: dev } }).then(function () { e.target.closest(".fm-report").textContent = S.fmReported; })
          .catch(function (er) { alert(errText(er)); });
        return;
      }
      var want = e.target.closest(".fm-up") ? 1 : e.target.closest(".fm-down") ? -1 : 0; if (!want) return;
      var now = myVotes[key] || 0, val = now === want ? 0 : want;
      api("rpc/cast_vote", { method: "POST", body: { p_kind: kind, p_id: id, p_device: dev, p_value: val } }).then(function () {
        var up = v.querySelector(".fm-up span"), dn = v.querySelector(".fm-down span");
        if (now === 1) up.textContent = +up.textContent - 1; if (now === -1) dn.textContent = +dn.textContent - 1;
        if (val === 1) up.textContent = +up.textContent + 1; if (val === -1) dn.textContent = +dn.textContent + 1;
        if (val) myVotes[key] = val; else delete myVotes[key];
        set("tm_forum_votes", myVotes);
        v.querySelector(".fm-up").setAttribute("aria-pressed", val === 1); v.querySelector(".fm-down").setAttribute("aria-pressed", val === -1);
      }).catch(function (er) { alert(errText(er)); });
    });
    // post an answer
    box.addEventListener("submit", function (e) {
      if (e.target.id !== "fm-answer") return;
      e.preventDefault();
      var f = e.target, msg = f.querySelector(".fm-msg"), btn = f.querySelector("button");
      set("tm_forum_nick", nick.value);
      btn.disabled = true; msg.textContent = "";
      api("rpc/post_answer", { method: "POST", body: { p_question: +detail.dataset.id, p_body: f.body.value, p_nickname: nick.value || S.fmAnon, p_device: dev } })
        .then(function () { loadDetail(detail.dataset.id); })
        .catch(function (er) { msg.textContent = errText(er); msg.className = "fm-msg err"; btn.disabled = false; });
    });
    // ask a question
    var askForm = $("#fm-ask");
    $("#fm-ask-open").addEventListener("click", function () { askForm.hidden = !askForm.hidden; if (!askForm.hidden) askForm.querySelector("[name=title]").focus(); });
    askForm.addEventListener("submit", function (e) {
      e.preventDefault();
      var msg = $("#fm-ask-msg"), btn = askForm.querySelector("button[type=submit]");
      set("tm_forum_nick", nick.value);
      btn.disabled = true; msg.textContent = "";
      api("rpc/ask_question", { method: "POST", body: { p_topic: askForm.topic.value, p_title: askForm.title.value, p_body: askForm.body.value,
        p_nickname: nick.value || S.fmAnon, p_lang: LANG, p_device: dev } })
        .then(function (id) { askForm.reset(); askForm.hidden = true; btn.disabled = false; location.hash = "#q-" + id; })
        .catch(function (er) { msg.textContent = errText(er); msg.className = "err"; btn.disabled = false; });
    });
    $$(".fm-chips .chip-btn", box).forEach(function (c) {
      c.addEventListener("click", function () { topic = c.getAttribute("data-topic"); $$(".fm-chips .chip-btn", box).forEach(function (o) { o.setAttribute("aria-pressed", o === c ? "true" : "false"); }); loadList(); });
    });
    $("#fm-sort").addEventListener("change", function () { sortBy = this.value; loadList(); });
    var qt; $("#fm-q").addEventListener("input", function () { var v = this.value; clearTimeout(qt); qt = setTimeout(function () { q = v.trim(); loadList(); }, 350); });
    window.addEventListener("hashchange", route);
    route();
  }

  // ---------- date fields: mark empty ones so the page can say "fill this in" (tools fill some from saved data)
  function emptyMarks() {
    function mark(el) { el.classList.toggle("is-empty", !el.value); }
    function all() { $$('input[type="date"]').forEach(mark); }
    ["input", "change"].forEach(function (ev) {
      document.addEventListener(ev, function (e) { if (e.target && e.target.matches && e.target.matches('input[type="date"]')) mark(e.target); });
    });
    document.addEventListener("click", function () { setTimeout(all, 0); });
    all(); setTimeout(all, 0); setTimeout(all, 800);
  }

  // ---------- today's date under every date box, so a mum can count from it while the calendar shows another month
  function todayNotes() {
    var d = new Date().toLocaleDateString(LOCALE, { weekday: "long", day: "numeric", month: "short", year: "numeric" });
    $$('input[type="date"]').forEach(function (inp) {
      var box = inp.closest(".card, .due-box, form, section") || document.body;  // once per box, under its first date
      if ($(".today-note", box)) return;
      var p = document.createElement("small");
      p.className = "today-note"; p.textContent = fill(S.todayIs, { d: d });
      var row = inp.closest(".due-row") || inp.closest(".q-fields");  // side-by-side fields: note goes under the whole row
      if (row) row.insertAdjacentElement("afterend", p);
      else if (inp.parentElement.matches("label.field")) inp.parentElement.appendChild(p);
      else inp.insertAdjacentElement("afterend", p);
    });
  }

  // ---------- header search: every page of the site, loaded on first open (data/search-<lang>.json)
  function siteSearch() {
    var btn = $("#srch-btn"); if (!btn) return;
    var panel = null, idx = null, input, list;
    function norm(v) { return String(v || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
    function reEsc(v) { return v.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
    function hl(text, words) {
      var h = esc(text);
      words.forEach(function (w) { if (w.length > 1) h = h.replace(new RegExp("(" + reEsc(esc(w)) + ")", "gi"), "<mark>$1</mark>"); });
      return h;
    }
    function snip(p, words) {
      var low = p.b.toLowerCase(), at = -1;
      words.some(function (w) { at = low.indexOf(w); return at >= 0; });
      if (at < 0) return hl(p.d.slice(0, 140), words);
      var a = Math.max(0, at - 60), b = Math.min(p.b.length, at + 100);
      return (a ? "… " : "") + hl(p.b.slice(a, b), words) + (b < p.b.length ? " …" : "");
    }
    function prep(p) { return { u: p.u, t: p.t, pt: p.pt || "", d: p.d, b: p.b, nt: norm(p.t), nh: norm(p.h), nd: norm(p.d), nb: norm(p.b) }; }
    // a result opens the page at the words: ?find= is read by findHit() there (tab + fold-out + scroll + highlight)
    function href(u, raw) {
      var i = u.indexOf("#"), path = i >= 0 ? u.slice(0, i) : u, hash = i >= 0 ? u.slice(i) : "";
      return TM.root + LANG + "/" + path + "?find=" + encodeURIComponent(raw) + hash;
    }
    function more(q) {
      return '<p class="srch-more"><a href="' + TM.root + LANG + "/prices.html?q=" + encodeURIComponent(q) + '">🏷️ ' + esc(fill(S.srchPrices, { q: q })) + " →</a></p>";
    }
    function run() {
      var raw = input.value.trim(), q = norm(raw);
      if (q.length < 2) { list.innerHTML = '<p class="muted small">' + esc(S.srchHint) + "</p>"; return; }
      if (!idx) { list.innerHTML = '<p class="muted small">…</p>'; return; }
      var words = q.split(/\s+/).filter(Boolean);
      var res = idx.map(function (p) {
        var sc = 0, all = true;
        words.forEach(function (w) {
          var x = (p.nt.indexOf(w) >= 0 ? 10 : 0) + (p.nh.indexOf(w) >= 0 ? 4 : 0) + (p.nd.indexOf(w) >= 0 ? 3 : 0) + (p.nb.indexOf(w) >= 0 ? 1 : 0);
          if (!x) all = false; sc += x;
        });
        return { p: p, sc: all ? sc : 0 };
      }).filter(function (r) { return r.sc > 0; }).sort(function (a, b) { return b.sc - a.sc; });
      var per = {};  // at most 3 results from one page (the page + 2 of its tabs)
      res = res.filter(function (r) { var k = r.p.u.split("#")[0]; per[k] = (per[k] || 0) + 1; return per[k] <= 3; }).slice(0, 12);
      list.innerHTML = (res.length ? "<ul>" + res.map(function (r) {
        return '<li><a href="' + esc(href(r.p.u, raw)) + '"><strong>' + hl(r.p.t, words) + (r.p.pt ? ' <em class="srch-pt">· ' + esc(r.p.pt) + "</em>" : "") +
          "</strong><span>" + snip(r.p, words) + "</span></a></li>";
      }).join("") + "</ul>" : '<p class="muted">' + esc(fill(S.srchNone, { q: raw })) + "</p>") + more(raw);
    }
    function build() {
      panel = document.createElement("div");
      panel.className = "srch"; panel.hidden = true; panel.setAttribute("role", "dialog"); panel.setAttribute("aria-modal", "true"); panel.setAttribute("aria-label", S.srchTitle);
      panel.innerHTML = '<div class="srch-box"><div class="srch-row"><input type="search" autocomplete="off" enterkeyhint="search" placeholder="' + esc(S.srchPh) +
        '" aria-label="' + esc(S.srchTitle) + '"><button type="button" class="srch-x" aria-label="' + esc(S.srchClose) + '">✕</button></div><div class="srch-list" aria-live="polite"></div></div>';
      document.body.appendChild(panel);
      input = $("input", panel); list = $(".srch-list", panel);
      input.addEventListener("input", run);
      input.addEventListener("keydown", function (e) { if (e.key === "Enter") { var a = $(".srch-list a", panel); if (a) location.href = a.href; } });
      $(".srch-x", panel).addEventListener("click", close);
      panel.addEventListener("click", function (e) { if (e.target === panel) close(); });
    }
    function open() {
      if (!panel) build();
      panel.hidden = false; document.body.classList.add("srch-open"); input.focus(); input.select(); run();
      if (!idx) fetch(TM.root + "data/search-" + LANG + ".json?v=" + TM.ver).then(function (r) { return r.json(); })
        .then(function (d) { idx = d.map(prep); run(); })
        .catch(function () { list.innerHTML = '<p class="muted">' + esc(S.srchErr) + "</p>"; });
    }
    function close() { if (!panel) return; panel.hidden = true; document.body.classList.remove("srch-open"); btn.focus(); }
    btn.addEventListener("click", open);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && panel && !panel.hidden) close();
      var t = e.target, typing = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
      if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); open(); }
    });
  }

  // ---------- "My klinik's number" (.myk cards, 3 Dec 2026): name + number saved on this phone (tm_klinik) and shown as a
  // one-tap call button. "Scan the klinik card" reads a photo ON THE PHONE with Tesseract.js (loaded from jsDelivr only
  // when used) and offers the phone numbers / klinik names it finds. The photo is never uploaded or kept.
  var tessP = null;
  function loadTess() {
    if (window.Tesseract) return Promise.resolve(window.Tesseract);
    if (!tessP) tessP = new Promise(function (ok, bad) {
      var sc = document.createElement("script");
      sc.src = "https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js";
      sc.onload = function () { window.Tesseract ? ok(window.Tesseract) : bad(new Error("no Tesseract")); };
      sc.onerror = function () { tessP = null; sc.remove(); bad(new Error("load")); };
      document.head.appendChild(sc);
    });
    return tessP;
  }
  function shrinkPhoto(file) {  // phone photos are huge: max 1600 px reads faster and steadier
    return new Promise(function (ok) {
      var img = new Image(), url = URL.createObjectURL(file);
      img.onload = function () {
        var k = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight)), cv = document.createElement("canvas");
        cv.width = Math.round(img.naturalWidth * k); cv.height = Math.round(img.naturalHeight * k);
        cv.getContext("2d").drawImage(img, 0, 0, cv.width, cv.height); URL.revokeObjectURL(url); ok(cv);
      };
      img.onerror = function () { URL.revokeObjectURL(url); ok(file); };
      img.src = url;
    });
  }
  function telDigits(t) {  // "+60 3-1234 5678" -> "0312345678"
    var d = String(t || "").replace(/[^\d+]/g, "").replace(/^\+/, "");
    return /^60/.test(d) ? "0" + d.slice(2) : d;
  }
  function telPretty(d) {
    if (/^01/.test(d)) return d.slice(0, 3) + "-" + d.slice(3, 6) + " " + d.slice(6);
    if (/^08/.test(d)) return d.slice(0, 3) + "-" + d.slice(3);
    return d.slice(0, 2) + "-" + d.slice(2, d.length - 4) + " " + d.slice(-4);
  }
  // Malaysian phone numbers and klinik names in the text the reader found (fax numbers go last)
  function cardInfo(text) {
    var tels = [], names = [];
    String(text || "").split(/\n+/).forEach(function (line) {
      var fax = /fa[kx]s?\b/i.test(line), tel = /\btel|phone|no\.? ?tel|talian/i.test(line);
      (line.match(/(?:\+?6\s*0|0)[\s\-.()]*[\dOoIl|](?:[\s\-.()]*[\dOoIl|]){6,10}/g) || []).forEach(function (m) {
        var d = telDigits(m.replace(/[Oo]/g, "0").replace(/[Il|]/g, "1"));
        if (/^0\d{8,10}$/.test(d) && !tels.some(function (t) { return t.d === d; })) tels.push({ d: d, rank: fax ? 2 : tel ? 0 : 1 });
      });
      var n = line.replace(/[^A-Za-z0-9 &().,'\/-]/g, " ").replace(/\s+/g, " ").trim();
      if (/\b(klinik|clinic|hospital|poliklinik|pusat kesihatan|kk)\b/i.test(n) && n.length >= 6 && n.length <= 70 && names.indexOf(n) < 0) {
        if (n === n.toUpperCase()) n = n.toLowerCase().replace(/\b\w/g, function (c) { return c.toUpperCase(); }).replace(/\bKk\b/g, "KK");
        names.push(n);
      }
    });
    tels.sort(function (a, b) { return a.rank - b.rank; });
    return { tels: tels.map(function (t) { return telPretty(t.d); }).slice(0, 4), names: names.slice(0, 3) };
  }
  function myKlinik() {
    var cards = $$(".myk"); if (!cards.length) return;
    function show() {
      var k = get("tm_klinik", null), on = !!(k && k.tel);
      cards.forEach(function (c) {
        $(".myk-show", c).hidden = !on; $(".myk-form", c).hidden = on; $(".myk-del", c).hidden = !on;
        if (!on) return;
        $(".myk-call", c).href = "tel:" + telDigits(k.tel);
        $(".myk-name", c).textContent = k.name || c.getAttribute("data-dflt");
        $(".myk-num", c).textContent = k.tel;
        $("input[name=name]", c).value = k.name || ""; $("input[name=tel]", c).value = k.tel;
      });
    }
    cards.forEach(function (c) {
      var form = $(".myk-form", c), st = $(".myk-status", c), picks = $(".myk-picks", c), file = $(".myk-scan input", c);
      var nameIn = $("input[name=name]", c), telIn = $("input[name=tel]", c);
      function msg(k) { st.textContent = k ? c.getAttribute("data-" + k) : ""; }
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var d = telDigits(telIn.value);
        if (!/^0\d{8,10}$/.test(d)) { msg("bad"); telIn.focus(); return; }
        set("tm_klinik", { name: nameIn.value.trim().slice(0, 80), tel: telIn.value.trim() });
        picks.innerHTML = ""; msg(""); show();
        cards.forEach(function (o) { $(".myk-line", o).setAttribute("data-just", "1"); });
      });
      $(".myk-edit", c).addEventListener("click", function () { $(".myk-show", c).hidden = true; form.hidden = false; msg(""); telIn.focus(); });
      $(".myk-del", c).addEventListener("click", function () {
        try { localStorage.removeItem("tm_klinik"); } catch (e) { /* private mode */ }
        nameIn.value = ""; telIn.value = ""; picks.innerHTML = ""; show(); msg("removed");
      });
      picks.addEventListener("click", function (e) {
        var b = e.target.closest("button[data-v]"); if (!b) return;
        (b.getAttribute("data-f") === "tel" ? telIn : nameIn).value = b.getAttribute("data-v");
        $$('button[data-f="' + b.getAttribute("data-f") + '"]', picks).forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
      });
      file.addEventListener("change", function () {
        var f = file.files && file.files[0]; file.value = ""; if (!f) return;
        picks.innerHTML = ""; msg("reading"); c.classList.add("myk-busy");
        loadTess().then(function (T) { return shrinkPhoto(f).then(function (img) { return T.recognize(img, "eng"); }); })
          .then(function (r) {
            var info = cardInfo(r && r.data && r.data.text);
            if (info.names.length && !nameIn.value.trim()) nameIn.value = info.names[0];
            if (!info.tels.length) { msg("none"); return; }
            telIn.value = info.tels[0];
            msg(info.tels.length > 1 || info.names.length > 1 ? "more" : "check");
            var btn = function (f2, v, on) { return '<button type="button" class="myk-pick" data-f="' + f2 + '" data-v="' + esc(v) + '" aria-pressed="' + on + '">' + (f2 === "tel" ? "📞 " : "🏥 ") + esc(v) + "</button>"; };
            picks.innerHTML = (info.tels.length > 1 ? info.tels.map(function (t, i) { return btn("tel", t, i === 0); }).join("") : "") +
              (info.names.length > 1 ? info.names.map(function (n) { return btn("name", n, n === nameIn.value); }).join("") : "");
            telIn.focus();
          })
          .catch(function () { msg("fail"); })
          .then(function () { c.classList.remove("myk-busy"); });
      });
    });
    show();
  }

  // ---------- arriving from the site search (?find=words): open the tab and fold-outs holding the words,
  // scroll there and flash it. The ?find= is then removed from the address bar.
  function findHit() {
    var q; try { q = new URL(location.href).searchParams.get("find"); } catch (e) { return; }
    if (!q) return;
    try { var u = new URL(location.href); u.searchParams.delete("find"); history.replaceState(null, "", u.pathname + u.search + u.hash); } catch (e) { /* old browser */ }
    function norm(v) { return String(v || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
    var words = norm(q).split(/\s+/).filter(function (w) { return w.length > 1; }), main = $("#main");
    if (!words.length || !main) return;
    var h = location.hash.slice(1), scope = (h && /^[\w-]+$/.test(h) && $('.dpanel[data-tab="' + h + '"]', main)) || main;
    function best(root) {
      var top = null, topN = 0;
      $$("h2, h3, summary, li, p, td, th, figcaption, dt, dd, .stat", root).forEach(function (el) {
        if (el.closest(".tool-links, .src-line, .ph-credit, .ph-note, .dtabs, [hidden]:not(.dpanel)")) return;
        var t = norm(el.textContent), n = 0;
        words.forEach(function (w) { if (t.indexOf(w) >= 0) n++; });
        if (n > topN || (n && n === topN && top.contains(el))) { top = el; topN = n; }  // most words; then the smallest element
      });
      return top;
    }
    var el = best(scope) || (scope !== main ? best(main) : null); if (!el) return;
    var pnl = el.closest(".dpanel");
    if (pnl && pnl.hidden) {
      var bar = $('.dtabs[data-group="' + pnl.getAttribute("data-group") + '"]'), b = bar && $('.dtab[data-tab="' + pnl.getAttribute("data-tab") + '"]', bar);
      if (b) b.click();
    }
    for (var d = el.closest("details"); d; d = d.parentElement ? d.parentElement.closest("details") : null) d.open = true;
    setTimeout(function () {
      el.scrollIntoView({ block: "center" });
      el.classList.add("find-hit"); setTimeout(function () { el.classList.remove("find-hit"); }, 3000);
    }, 80);
  }

  // ---------- Child safety > "Which car seat fits my car?": pick a car + newborn / bigger child -> show that car's MIROS table.
  // The tables are built by build.py (carseat_fit); the choice is remembered on this phone.
  function carFit() {
    $$("[data-fit]").forEach(function (box) {
      var sel = $(".fit-car", box), btns = $$(".fit-mode .chip-btn", box), st = get("tm_fit", {});
      if (!sel) return;
      if (st.car && $('option[value="' + st.car + '"]', sel)) sel.value = st.car;
      var mode = st.mode === "fwd" ? "fwd" : "rwd";
      function show() {
        btns.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-mode") === mode ? "true" : "false"); });
        $$(".fit-panel", box).forEach(function (p) {
          var pm = p.getAttribute("data-mode");
          p.hidden = !(p.getAttribute("data-car") === sel.value && (pm === mode || pm === "any"));
        });
        var any = !!$('.fit-panel[data-car="' + sel.value + '"][data-mode="any"]', box);  // untested car / Bezza: no tables
        $$(".fit-mode, .fit-foot", box).forEach(function (el) { el.hidden = any; });
        set("tm_fit", { car: sel.value, mode: mode });
      }
      sel.addEventListener("change", show);
      btns.forEach(function (b) { b.addEventListener("click", function () { mode = b.getAttribute("data-mode"); show(); }); });
      show();
    });
  }

  // ---------- "Car seats sold in Malaysia": All seats / From birth filter
  function carSeatList() {
    $$("[data-cs]").forEach(function (box) {
      var btns = $$(".cs-filter .chip-btn", box);
      btns.forEach(function (b) {
        b.addEventListener("click", function () {
          var f = b.getAttribute("data-f");
          btns.forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
          $$("tbody tr", box).forEach(function (tr) { tr.hidden = f === "birth" && tr.getAttribute("data-birth") !== "1"; });
        });
      });
    });
  }

  // ---------- phone bottom bar (Home · My week · Tools · Ask · Search): "My week" goes straight to her week when a due
  // date is saved; "Search" opens the header search. "Ask" is wired in bot(). (owner picked U3, 4 Dec 2026)
  function bottomBar() {
    var bar = $(".bbar"); if (!bar) return;
    var wkA = $("#bb-week"), due = parseDate(get("tm_due", ""));
    if (wkA && due && !bornNow()) {
      var ga = 280 - diffDays(today(), due);
      if (ga >= 0 && ga <= 44 * 7) wkA.href = TM.root + LANG + "/weeks/" + Math.min(Math.max(Math.floor(ga / 7), 4), 40) + ".html";
    }
    var sB = $("#bb-search"), hdr = $("#srch-btn");
    if (sB && hdr) sB.addEventListener("click", function () { hdr.click(); }); else if (sB) sB.hidden = true;
  }

  // ---------- home: a link to index.html#stage-<k> (the coloured breadcrumb on every page) opens that stage's guides
  function stageFromHash() {
    var m = /^#stage-(\w+)$/.exec(location.hash), t = m && $('.stage-tab[data-stage="' + m[1] + '"]');
    if (t && t.getAttribute("aria-expanded") !== "true") { t.click(); t.scrollIntoView({ block: "start" }); }
  }

  // ---------- a #link to a fold-out (<details id=...>) opens it
  function openTarget() {
    function go() {
      var id = location.hash.slice(1); if (!id || !/^[\w-]+$/.test(id)) return;
      var d = document.getElementById(id);
      if (d && d.tagName === "DETAILS") { d.open = true; d.scrollIntoView({ block: "start" }); }
    }
    window.addEventListener("hashchange", go); go();
  }

  // ---------- "See real photos" folds: the photo address sits in data-src and is only set when the fold is opened,
  // so nothing loads from Wikimedia until then (Chrome otherwise fetches lazy images inside a closed <details>).
  function photoFolds() {
    function load(d) {
      if (!d.open) return;
      d.querySelectorAll("img[data-src]").forEach(function (i) { i.src = i.getAttribute("data-src"); i.removeAttribute("data-src"); });
    }
    document.querySelectorAll(".photo-fold").forEach(function (d) { d.addEventListener("toggle", function () { load(d); }); load(d); });
  }

  movedNote(); freshness(); tips(); menu(); homeToday(); dueTool(); homeTabs(); homeWeeks(); homeMyth(); homeAsks(); weekMarkers(); pantang(); quotes(); nurseryCompare(); bag(); leave(); prices(); nursery();
  themeSwitch(); vaccines(); afterBirth(); deliveryCost(); stateChips(); cardSort(); tabGroups(); milk(); names(); fertility(); labour(); bot();
  antenatal(); budget(); epds(); aqiqah(); solids(); growth(); babyLog(); weightGain();
  earlySigns(); strCalc(); forum(); openTarget(); emptyMarks(); todayNotes(); siteSearch(); photoFolds(); findHit(); myKlinik(); sureAsk(); carFit(); carSeatList(); bottomBar(); stageFromHash(); appWorker(); installApp();
})();
