/* Chat s Evidem (Antigravity CLI) v lokálním webu Evido. Tlačítko se ukáže jen tehdy, když web běží přes
   `web.py serve` na tomto počítači a Antigravity CLI (`agy`) je k dispozici (GET /api/chat/stav). Na nasazeném webu
   adresa neexistuje, takže se nic nezobrazí. Odpověď chodí po kouscích (POST /api/chat, text/event-stream). */
(function () {
  if (!/^(127\.0\.0\.1|localhost)$/.test(location.hostname)) return;
  var KLIC = "evido-chat";
  var st = { relace: "", zpravy: [], otevreno: false };
  try { Object.assign(st, JSON.parse(sessionStorage.getItem(KLIC) || "{}")); } catch (e) {}
  function uloz() { try { sessionStorage.setItem(KLIC, JSON.stringify(st)); } catch (e) {} }

  fetch("/api/chat/stav", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (s) { if (s && s.ok) postav(); }).catch(function () {});

  var CSS = ".ch-fab{position:fixed;right:24px;bottom:24px;z-index:60;display:inline-flex;align-items:center;gap:8px;min-height:48px;padding:0 20px;border:0;border-radius:24px;background:var(--accent);color:#fff;font:inherit;font-weight:600;box-shadow:0 8px 16px rgba(0,0,0,.14),0 0 2px rgba(0,0,0,.12);cursor:pointer}"
    + ".ch-fab:hover{filter:brightness(1.08)}.ch-fab:focus-visible,.ch-p button:focus-visible,.ch-p textarea:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    + ".ch-fab svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round}"
    + ".ch-p{position:fixed;right:24px;bottom:24px;z-index:61;display:flex;flex-direction:column;width:min(420px,calc(100vw - 32px));height:min(600px,calc(100vh - 48px));background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:12px;box-shadow:0 14px 28px rgba(0,0,0,.18),0 0 8px rgba(0,0,0,.12);overflow:hidden}"
    + ".ch-p[hidden],.ch-fab[hidden]{display:none}"
    + ".ch-h{display:flex;align-items:center;gap:8px;padding:12px 8px 12px 16px;border-bottom:1px solid var(--line)}.ch-h b{flex:1;font-size:1rem}"
    + ".ch-h button{display:grid;place-items:center;width:36px;height:36px;border:0;border-radius:8px;background:none;color:var(--ink-2);font:inherit;cursor:pointer}.ch-h button:hover{background:var(--surface-2)}"
    + ".ch-h button svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round}"
    + ".ch-m{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px}"
    + ".ch-b{max-width:88%;padding:8px 12px;border-radius:12px;line-height:1.45;overflow-wrap:anywhere}.ch-b p{margin:0 0 6px}.ch-b p:last-child{margin:0}.ch-b ul{margin:4px 0;padding-left:20px}.ch-b blockquote{margin:4px 0 8px;padding:2px 0 2px 10px;border-left:3px solid var(--accent)}"
    + ".ch-u{align-self:flex-end;background:var(--accent);color:#fff;white-space:pre-wrap}.ch-a{align-self:flex-start;background:var(--surface-2)}.ch-a a{color:var(--accent)}"
    + ".ch-s{align-self:flex-start;font-size:.875rem;color:var(--ink-2)}.ch-s:before{content:'';display:inline-block;width:8px;height:8px;margin-right:8px;border-radius:50%;background:var(--accent);animation:ch-pulz 1s ease-in-out infinite alternate}"
    + "@keyframes ch-pulz{from{opacity:.3}to{opacity:1}}@media (prefers-reduced-motion:reduce){.ch-s:before{animation:none}}"
    + ".ch-e{align-self:stretch;padding:8px 12px;border-radius:8px;background:var(--warn-soft,#fff4ce);font-size:.875rem}"
    + ".ch-r{align-self:stretch;display:flex;align-items:center;gap:8px;padding:8px 12px;border-radius:8px;background:var(--accent-soft);font-size:.875rem}.ch-r span{flex:1}"
    + ".ch-r button{min-height:32px;padding:0 12px;border:1px solid var(--accent);border-radius:6px;background:var(--surface);color:var(--ink);font:inherit;cursor:pointer}"
    + ".ch-hint{margin:auto 0 0;color:var(--ink-2);font-size:.875rem;line-height:1.45}"
    + ".ch-f{display:flex;gap:8px;align-items:flex-end;padding:12px;border-top:1px solid var(--line)}"
    + ".ch-f textarea{flex:1;min-height:40px;max-height:140px;resize:none;padding:9px 12px;border:1px solid var(--line);border-bottom-color:var(--ink-2);border-radius:6px;background:var(--surface);color:var(--ink);font:inherit;line-height:1.4}"
    + ".ch-f button{min-height:40px;padding:0 16px;border:0;border-radius:6px;background:var(--accent);color:#fff;font:inherit;font-weight:600;cursor:pointer}.ch-f button:disabled{opacity:.5;cursor:default}"
    + "@media (max-width:900px){.ch-fab{bottom:88px;right:16px}.ch-p{right:8px;left:8px;bottom:8px;width:auto;height:calc(100dvh - 16px)}}"
    + "@media print{.ch-fab,.ch-p{display:none!important}}";

  function esc(t) { return t.replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function inline(t) {   // t už je escapovaný
    return t.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(^|[\s(„])\*([^*\s][^*]*?)\*(?=$|[\s.,;:!?)“])/g, "$1<i>$2</i>")
      .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  }
  function md(t) {   // jen tučné, kurzíva, odkazy, odrážky, citace, nadpisy (tučně) a odstavce – jinak prostý text
    var out = [], seznam = false;
    esc(t).split(/\n/).forEach(function (r) {
      var q = r.match(/^\s*&gt;\s?(.*)$/);
      if (q) { if (seznam) { out.push("</ul>"); seznam = false; } if (q[1].trim()) out.push("<blockquote>" + inline(q[1]) + "</blockquote>"); return; }
      var h = r.match(/^\s*#{1,6}\s+(.*)$/);
      if (h) { if (seznam) { out.push("</ul>"); seznam = false; } out.push("<p><b>" + inline(h[1]) + "</b></p>"); return; }
      var m = r.match(/^\s*(?:[-*•]|\d+\.)\s+(.*)$/);
      if (m) { if (!seznam) { out.push("<ul>"); seznam = true; } out.push("<li>" + inline(m[1]) + "</li>"); return; }
      if (seznam) { out.push("</ul>"); seznam = false; }
      if (r.trim()) out.push("<p>" + inline(r) + "</p>");
    });
    if (seznam) out.push("</ul>");
    return out.join("");
  }
  var IK_CHAT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 4v-4A2.5 2.5 0 0 1 4 13.5z"/></svg>';
  var IK_X = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  var IK_NOVY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';

  function postav() {
    var s = document.createElement("style"); s.textContent = CSS; document.head.appendChild(s);
    var fab = document.createElement("button");
    fab.type = "button"; fab.className = "ch-fab"; fab.innerHTML = IK_CHAT + "<span>Zeptat se Evida</span>";
    var p = document.createElement("section");
    p.className = "ch-p"; p.hidden = true; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "Chat s Evidem");
    p.innerHTML = '<div class="ch-h"><b>Evido · AI</b><button type="button" class="ch-novy" title="Nový rozhovor" aria-label="Nový rozhovor">' + IK_NOVY
      + '</button><button type="button" class="ch-zav" title="Zavřít" aria-label="Zavřít">' + IK_X + '</button></div>'
      + '<div class="ch-m" aria-live="polite"></div>'
      + '<form class="ch-f"><textarea rows="1" placeholder="Napište zprávu…" aria-label="Zpráva pro Evido" enterkeyhint="send"></textarea><button type="submit">Poslat</button></form>';
    document.body.appendChild(fab); document.body.appendChild(p);
    var m = p.querySelector(".ch-m"), f = p.querySelector("form"), ta = f.querySelector("textarea"), btn = f.querySelector("button");
    var bezi = false;

    function bublina(kdo, text) {
      var d = document.createElement("div");
      d.className = "ch-b " + (kdo === "u" ? "ch-u" : "ch-a");
      if (kdo === "u") d.textContent = text; else d.innerHTML = md(text);
      m.appendChild(d); m.scrollTop = m.scrollHeight; return d;
    }
    function vykresli() {
      m.innerHTML = "";
      if (!st.zpravy.length) {
        var h = document.createElement("p"); h.className = "ch-hint";
        h.textContent = "Zeptejte se na cokoli ze svých dat nebo zdraví – třeba „Co znamená můj poslední cholesterol?“ nebo „Zapiš, že beru vitamin D 1000 IU denně.“ AI asistent Evido odpovídá z vašich dat na tomto počítači. Nenahrazuje lékaře.";
        m.appendChild(h);
      }
      st.zpravy.forEach(function (z) { bublina(z.k, z.t); });
    }
    function otevri(ano) {
      st.otevreno = ano; uloz(); p.hidden = !ano; fab.hidden = ano;
      if (ano) { vykresli(); ta.focus(); } else fab.focus();
    }
    fab.onclick = function () { otevri(true); };
    p.querySelector(".ch-zav").onclick = function () { otevri(false); };
    p.querySelector(".ch-novy").onclick = function () { if (bezi) return; st.relace = ""; st.zpravy = []; uloz(); vykresli(); ta.focus(); };
    p.addEventListener("keydown", function (e) { if (e.key === "Escape") otevri(false); });
    ta.addEventListener("input", function () { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight, 140) + "px"; });
    ta.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } });

    f.onsubmit = function (e) {
      e.preventDefault();
      var text = ta.value.trim();
      if (!text || bezi) return;
      if (!st.zpravy.length) m.innerHTML = "";
      bezi = true; btn.disabled = true; ta.value = ""; ta.style.height = "";
      st.zpravy.push({ k: "u", t: text }); uloz(); bublina("u", text);
      var stav = document.createElement("div"); stav.className = "ch-s"; stav.textContent = "Evido přemýšlí…"; m.appendChild(stav);
      var odp = "", bubl = null, zmena = false;
      function hotovo() {
        bezi = false; btn.disabled = false; stav.remove();
        if (odp) { st.zpravy.push({ k: "a", t: odp }); uloz(); }
        if (zmena) {
          var r = document.createElement("div"); r.className = "ch-r";
          r.innerHTML = "<span>Vaše data se změnila. Obnovte stránku, ať vidíte novou verzi.</span><button type='button'>Obnovit</button>";
          r.querySelector("button").onclick = function () { location.reload(); };
          m.appendChild(r);
        }
        m.scrollTop = m.scrollHeight; ta.focus();
      }
      function chyba(t) { var d = document.createElement("div"); d.className = "ch-e"; d.textContent = t; m.insertBefore(d, stav); }
      function udalost(u) {
        if (u.typ === "text") {
          if (!bubl) { bubl = bublina("a", ""); m.appendChild(stav); }
          odp += u.text; bubl.innerHTML = md(odp); stav.textContent = "Evido píše…";
        } else if (u.typ === "novy_blok") {
          if (odp && !/\n\n$/.test(odp)) odp += "\n\n";
        } else if (u.typ === "stav") {
          stav.textContent = u.text;
        } else if (u.typ === "chyba") {
          chyba(u.text);
        } else if (u.typ === "konec") {
          if (u.relace) { st.relace = u.relace; uloz(); }
          zmena = !!u.zmena;
        }
        m.scrollTop = m.scrollHeight;
      }
      fetch("/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json", "X-Evido": "1" },
        body: JSON.stringify({ zprava: text, relace: st.relace || "" })
      }).then(function (r) {
        if (!r.ok || !r.body) throw new Error("Server odpověděl chybou " + r.status + ".");
        var rd = r.body.getReader(), dek = new TextDecoder(), buf = "";
        function cti() {
          return rd.read().then(function (x) {
            if (x.done) return;
            buf += dek.decode(x.value, { stream: true });
            var casti = buf.split("\n\n"); buf = casti.pop();
            casti.forEach(function (c) { if (c.indexOf("data: ") === 0) { try { udalost(JSON.parse(c.slice(6))); } catch (e) {} } });
            return cti();
          });
        }
        return cti();
      }).catch(function (err) { chyba("Spojení s Evidem selhalo. " + (err && err.message || "")); }).then(hotovo);
    };
    if (st.otevreno) otevri(true);
  }
})();
