/* Enhancements only: the page works without this script (the league switch
   and every tab are CSS). Adds: the league and tab you were on, kept across
   reloads and linkable (#espn-trades); "updated 12 min ago"; long reasoning
   folded to a few lines with "Show more"; and a search box and position
   filters over the open tab. */
(function () {
  "use strict";
  var KEY = "streamer:view";
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  function load() { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; } }
  function save(v) { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) { /* private mode */ } }
  function check(id) { var el = document.getElementById(id); if (el) { el.checked = true; return true; } return false; }
  function league() { var r = $("input.profile-radio:checked"); return r ? r.id.replace("profile-", "") : (($(".profile-panel") || {}).dataset || {}).league; }
  function tabOf(lg) { var r = $('input.sec-radio[name="sec-' + lg + '"]:checked'); return r ? r.id.replace("sec-" + lg + "-", "") : ""; }
  function panel(lg) { return document.getElementById("panel-" + lg); }
  function pane(lg) { var t = tabOf(lg); return t ? document.getElementById(lg + "-" + t) : null; }

  // -- where you were ------------------------------------------------------
  function restore() {
    var h = decodeURIComponent((location.hash || "").slice(1)), v = load();
    if (h) {
      var parts = h.split("-"), lg = parts.shift(), tab = parts.join("-");
      if (check("profile-" + lg) || panel(lg)) { if (tab) check("sec-" + lg + "-" + tab); return; }
    }
    if (v.league) check("profile-" + v.league);
    Object.keys(v.tabs || {}).forEach(function (lg) { check("sec-" + lg + "-" + v.tabs[lg]); });
  }
  function remember() {
    var lg = league(), v = load();
    v.league = lg; v.tabs = v.tabs || {};
    $$(".profile-panel").forEach(function (p) { var l = p.dataset.league, t = tabOf(l); if (t) v.tabs[l] = t; });
    save(v);
    var tab = tabOf(lg);
    if (history.replaceState && lg) history.replaceState(null, "", "#" + lg + (tab ? "-" + tab : ""));
  }

  // -- updated N minutes ago -------------------------------------------------
  function ago() {
    $$("time.ago").forEach(function (t) {
      var when = new Date(t.getAttribute("datetime")), min = Math.round((Date.now() - when) / 60000);
      if (!isFinite(min) || min < 0) return;
      var text = min < 1 ? "just now" : min < 60 ? min + " min ago" : min < 1440 ? Math.round(min / 60) + " h ago"
        : Math.round(min / 1440) + " days ago";
      t.textContent = text;
      t.title = when.toLocaleString();
      // Refreshed every two hours through the day: six without one is stale.
      t.classList.toggle("stale", min > 360);
      if (min > 360) t.textContent = text + " · may be out of date";
    });
  }

  // A page can outlive its roster, even on a phone restored from the back cache.
  function injuryClocks() {
    $$(".inj-clock").forEach(function (el) {
      var minutes = Math.ceil((Number(el.dataset.lock) * 1000 - Date.now()) / 60000);
      $("b", el).textContent = minutes <= 0 ? " · Locked — check your league" :
        minutes <= 60 ? " · " + minutes + " min left" : "";
      el.classList.toggle("urgent", minutes <= 60);
      if (minutes <= 0 && !el.classList.contains("early-lock")) {
        var item = el.closest(".inj-item");
        $("strong", item).textContent = "Window closed";
        item.classList.add("closed");
      }
    });
  }

  function checkSync() {
    injuryClocks();
    $$(".league-sync[data-expires]").forEach(function (bar) {
      var root = bar.closest(".profile-panel"), note = $(".sync-note", bar);
      if (Date.now() < Date.parse(bar.dataset.expires)) {
        if (Date.now() >= Date.parse(bar.dataset.next) && !note.textContent) {
          note.textContent = "A game has started since this sync. Refresh and check lineup locks in your league.";
          bar.classList.add("notice");
        }
        return;
      }
      delete bar.dataset.expires;
      root.classList.add("advice-expired");
      bar.classList.add("notice");
      bar.setAttribute("role", "alert");
      note.textContent = "Team advice paused. Reload for a newer roster or check your league directly.";
      $$(".view-bar, .view-kpis, .view-banner, .team-streams, .owner-only", root).forEach(function (el) { el.remove(); });
      $$(".card.taken", root).forEach(function (el) { el.classList.remove("taken"); });
      $$(".sec-pane", root).forEach(function (pane) {
        if (pane.dataset.tab === "players" || VIEW_TABS.indexOf(pane.dataset.tab) !== -1) {
          pane.innerHTML = '<p class="sub">This roster has expired. <a href="">Reload the page</a> or see Streamers for general D/ST and K rankings.</p>';
        }
      });
      delete original[root.dataset.league];
    });
  }

  // -- long reasoning, folded --------------------------------------------------
  function fold() {
    $$("div.why").forEach(function (el) {
      if (el.textContent.length < 240 || el.dataset.folded) return;
      el.dataset.folded = "1";
      el.classList.add("clamp");
      var b = document.createElement("button");
      b.type = "button"; b.className = "why-toggle"; b.textContent = "Show more";
      b.setAttribute("aria-expanded", "false");
      b.addEventListener("click", function () {
        var open = el.classList.toggle("clamp") === false;
        b.textContent = open ? "Show less" : "Show more";
        b.setAttribute("aria-expanded", String(open));
      });
      el.insertAdjacentElement("afterend", b);
    });
  }

  // -- search and position filters --------------------------------------------
  var POS = ["QB", "RB", "WR", "TE", "K", "DST"];
  var FILTERABLE = { roster: 1, waivers: 1, lineup: 1, streams: 0 };
  function groups(root) {
    // A table row and the note row under it go together; so does a card.
    var out = [];
    $$("tbody tr", root).forEach(function (tr) {
      var note = tr.classList.contains("note") || (tr.firstElementChild && tr.firstElementChild.classList.contains("why"));
      if (note && out.length && out[out.length - 1][0].parentNode === tr.parentNode) out[out.length - 1].push(tr);
      else out.push([tr]);
    });
    $$(".card, .news li", root).forEach(function (c) { out.push([c]); });
    return out;
  }
  function apply(lg) {
    var p = panel(lg), pn = pane(lg), bar = p && $(".tools", p);
    if (!pn || !bar) return;
    var q = ($(".find", bar).value || "").trim().toLowerCase();
    var pos = bar.dataset.pos || "";
    var tab = tabOf(lg);
    $(".chips", bar).classList.toggle("hide", !FILTERABLE[tab]);
    if (!FILTERABLE[tab]) pos = "";
    var shown = 0, total = 0;
    groups(pn).forEach(function (g) {
      var text = g.map(function (e) { return e.textContent; }).join(" ").toLowerCase();
      var chip = $(".pc", g[0]);
      var ok = (!q || text.indexOf(q) >= 0) && (!pos || (chip && chip.textContent.replace("/", "").toUpperCase() === pos));
      g.forEach(function (e) { e.classList.toggle("hide", !ok); });
      total += 1; shown += ok ? 1 : 0;
    });
    var msg = $(".nomatch", pn);
    if ((q || pos) && total && !shown) {
      if (!msg) { msg = document.createElement("p"); msg.className = "nomatch"; pn.insertBefore(msg, pn.firstChild); }
      msg.textContent = "Nothing on this tab matches" + (q ? " “" + q + "”" : "") + (pos ? " at " + pos : "") + ".";
    } else if (msg) msg.remove();
  }
  function tools() {
    $$(".profile-panel").forEach(function (p) {
      var lg = p.dataset.league, nav = $(".sec-labels", p);
      if (!nav || $(".tools", p)) return;
      var bar = document.createElement("div");
      bar.className = "tools";
      bar.innerHTML = '<input class="find" type="search" placeholder="Search players, teams, notes" aria-label="Search this tab" autocomplete="off">'
        + '<div class="chips" role="group" aria-label="Position">'
        + ["All"].concat(POS).map(function (x) {
          return '<button type="button" data-pos="' + (x === "All" ? "" : x) + '" aria-pressed="' + (x === "All") + '">' + (x === "DST" ? "D/ST" : x) + "</button>";
        }).join("") + "</div>";
      var after = $(".more-sheet", p) || nav;
      after.insertAdjacentElement("afterend", bar);
      $(".find", bar).addEventListener("input", function () { apply(lg); });
      $$(".chips button", bar).forEach(function (b) {
        b.addEventListener("click", function () {
          bar.dataset.pos = b.dataset.pos;
          $$(".chips button", bar).forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
          apply(lg);
        });
      });
      apply(lg);
    });
  }

  document.addEventListener("change", function (ev) {
    var t = ev.target;
    if (!t.classList) return;
    if (t.classList.contains("sec-radio") || t.classList.contains("profile-radio")) {
      $$(".more-toggle").forEach(function (m) { m.checked = false; });
      remember();
      var lg = league();
      if (lg) apply(lg);
      if (t.classList.contains("sec-radio")) {
        var nav = $(".sec-labels", panel(lg));
        var top = nav && getComputedStyle(nav).position === "sticky" ? nav.offsetTop : 0;
        if (window.scrollY > top) window.scrollTo(0, top);
      }
    }
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "/" && !/input|select|textarea/i.test((document.activeElement || {}).tagName || "")) {
      var f = $(".find", panel(league()));
      if (f) { ev.preventDefault(); f.focus(); }
    }
    if (ev.key === "Escape") $$(".more-toggle").forEach(function (m) { m.checked = false; });
  });

  window.addEventListener("hashchange", function () {
    checkSync();
    restore();
    $$(".profile-panel").forEach(function (p) { apply(p.dataset.league); });
  });

  // -- viewing as another team -------------------------------------------------
  // The team tabs are swapped for that team's, loaded from views/<league>/<id>.json;
  // the league-wide tabs (the D/ST and K rankings, Model) stay. Your own view is kept
  // in memory and put back when you pick your team again.
  var VIEW_TABS = ["hub", "lineup", "roster", "waivers", "trades", "season"];
  var original = {};
  function run(root) {
    $$("script", root).forEach(function (old) {
      if (old.type && old.type !== "text/javascript") return;
      var s = document.createElement("script");
      s.textContent = old.textContent;
      old.parentNode.replaceChild(s, old);
    });
  }
  function targets(lg) {
    var p = panel(lg), out = {};
    VIEW_TABS.forEach(function (t) { var el = document.getElementById(lg + "-" + t); if (el) out[t] = el; });
    out.kpis = $(".view-kpis", p);
    out.team_streams = $(".team-streams", p);
    return out;
  }
  function swap(lg, tabs, banner) {
    var p = panel(lg), tg = targets(lg);
    if (p.classList.contains("advice-expired")) return;
    p.classList.toggle("other-team", !!tabs);
    if (!original[lg]) {
      original[lg] = {};
      Object.keys(tg).forEach(function (k) { if (tg[k]) original[lg][k] = tg[k].innerHTML; });
    }
    Object.keys(tg).forEach(function (k) {
      if (!tg[k]) return;
      var html = tabs ? tabs[k] : original[lg][k];
      tg[k].innerHTML = html || (tabs ? '<p class="sub">Nothing here for this team this week.</p>' : "");
      if (tabs || html) run(tg[k]);
    });
    var b = $(".view-banner", p);
    if (b) b.remove();
    if (banner) {
      b = document.createElement("div"); b.className = "view-banner"; b.innerHTML = banner;
      $(".view-bar", p).insertAdjacentElement("afterend", b);
    }
    fold();
    injuryClocks();
    apply(lg);
  }
  $$("select.team-pick").forEach(function (sel) {
    var lg = sel.dataset.league;
    sel.value = "";
    sel.addEventListener("change", function () {
      var id = sel.value, opt = sel.options[sel.selectedIndex];
      if (!id) { swap(lg, null, ""); return; }
      sel.disabled = true;
      swap(lg, {}, "");
      var wait = $(".view-banner", panel(lg));
      if (!wait) { wait = document.createElement("div"); wait.className = "view-banner"; $(".view-bar", panel(lg)).insertAdjacentElement("afterend", wait); }
      wait.textContent = "Loading " + opt.textContent + "…";
      fetch("views/" + lg + "/" + encodeURIComponent(id) + ".json?v=" + encodeURIComponent(sel.dataset.stamp || ""))
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (v) {
          checkSync();
          if (!sel.isConnected) return;
          if (!v.tabs || v.sync !== sel.dataset.stamp || v.team !== id) throw new Error("view mismatch");
          var name = String(v.name).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
          swap(lg, v.tabs, "Seen as <strong>" + name + "</strong>: every “you” on these tabs means them. " +
            (v.full ? "Full simulations, as for your team." :
              "Lighter numbers (fewer simulations): odds are good to a point or two.") +
            (v.note ? " " + String(v.note).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }) : "") +
            ' <button type="button" class="view-back">Back to your team</button>');
          var back = $(".view-back", panel(lg));
          if (back) back.addEventListener("click", function () { sel.value = ""; swap(lg, null, ""); });
        })
        .catch(function () {
          sel.value = "";
          swap(lg, null, "Could not verify that team’s current roster. Showing your team. Reload to retry.");
        })
        .then(function () { sel.disabled = false; });
    });
  });

  // -- sortable tables: click a heading (table.sortable). Cells carry their raw
  // value in data-v where the text is not it (a rank, a record, a percentage);
  // numbers sort high first, text A-Z, a second click reverses. Delegated, so it
  // survives a "viewing as" swap.
  function cellValue(td) {
    var v = td.getAttribute("data-v"), t = v !== null ? v : td.textContent.trim(), n = parseFloat(t);
    return v !== null || /^[-+]?[0-9.]/.test(t) ? (isFinite(n) ? n : null) : t.toLowerCase();
  }
  document.addEventListener("click", function (e) {
    var th = e.target.closest && e.target.closest("table.sortable thead th");
    if (!th) return;
    var table = th.closest("table"), col = th.cellIndex, body = table.tBodies[0];
    var rows = $$("tr", body).map(function (tr, i) { return { tr: tr, i: i, v: cellValue(tr.cells[col]) }; });
    var text = rows.some(function (r) { return typeof r.v === "string"; });
    // First click: numbers high first, text A-Z; the same heading again reverses.
    var cur = th.getAttribute("aria-sort");
    var desc = cur === "descending" || cur === "ascending" ? cur === "ascending" : !text;
    rows.sort(function (a, b) {
      if ((a.v === null) !== (b.v === null)) return a.v === null ? 1 : -1;      // blanks always last
      var c = text ? String(a.v).localeCompare(String(b.v)) * (desc ? -1 : 1) : (desc ? b.v - a.v : a.v - b.v);
      return c || a.i - b.i;                                              // ties, and NaN: as listed
    });
    $$("thead th", table).forEach(function (x) { x.setAttribute("aria-sort", "none"); });
    th.setAttribute("aria-sort", desc ? "descending" : "ascending");
    rows.forEach(function (r) { body.appendChild(r.tr); });
  });

  checkSync();
  window.addEventListener("pageshow", checkSync);
  document.addEventListener("visibilitychange", checkSync);
  setInterval(checkSync, 30000);
  restore();
  tools();
  fold();
  ago();
  setInterval(ago, 60000);
  $$(".profile-panel").forEach(function (p) { apply(p.dataset.league); });
})();
