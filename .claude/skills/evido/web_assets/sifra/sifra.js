/* Evido – šifrovaná kopie webu pro mobil (nasadit.py, zasifruj.mjs). Na serveru jsou jen zašifrované stránky,
   index hledání, originály zpráv a kalendář (AES-256-GCM). Klíč vzniká z hesla uživatele v telefonu (PBKDF2-SHA256)
   a uloží se do IndexedDB jako nevyexportovatelný CryptoKey – heslo se zadává jednou na zařízení, nikam se neposílá
   ani neukládá. Odhlášení a „Zrušit zámek“ klíč zapomenou. Sůl a počet kol doplní zasifruj.mjs. */
(function () {
  var SUL = "__SUL__", KOL = __KOL__, DB = "evido-sifra", klic = null;
  // texty zámku v jazyce webu (<html lang> doplní zasifruj.mjs); Cloudflare už pustil dovnitř, heslo odemyká data
  var TX = {
    cs: ["Evido je zašifrované", "Přihlášení přes Cloudflare máte za sebou – to hlídá, kdo se sem dostane. Teď ještě vaše heslo k datům, které jste si zvolili při nastavení mobilu. Bez něj jsou data nečitelná, i pro Cloudflare. Stačí jednou na tomto zařízení.",
      "Heslo k datům", "Odemknout", "Heslo zná jen vy – server vidí jen zašifrovaná data. Zapomenuté heslo: na počítači řekněte Claudovi „nové heslo pro mobil“.",
      "Ověřuji…", "Špatné heslo. Zkuste to znovu.", "Tento prohlížeč neumí rozšifrovat Evido (chybí Web Crypto). Otevřete stránku v aktuálním Chromu nebo Safari.", "Heslo se mezitím změnilo – zadejte nové."],
    sk: ["Evido je zašifrované", "Prihlásenie cez Cloudflare máte za sebou – to stráži, kto sa sem dostane. Teraz ešte vaše heslo k dátam, ktoré ste si zvolili pri nastavení mobilu. Bez neho sú dáta nečitateľné, aj pre Cloudflare. Stačí raz na tomto zariadení.",
      "Heslo k dátam", "Odomknúť", "Heslo poznáte len vy – server vidí len zašifrované dáta. Zabudnuté heslo: na počítači povedzte Claudovi „nové heslo pre mobil“.",
      "Overujem…", "Nesprávne heslo. Skúste to znova.", "Tento prehliadač nevie rozšifrovať Evido (chýba Web Crypto). Otvorte stránku v aktuálnom Chrome alebo Safari.", "Heslo sa medzitým zmenilo – zadajte nové."],
    de: ["Evido ist verschlüsselt", "Die Cloudflare-Anmeldung haben Sie hinter sich – sie regelt, wer hereinkommt. Jetzt noch Ihr Passwort für die Daten, das Sie beim Einrichten des Handys gewählt haben. Ohne es sind die Daten unlesbar, auch für Cloudflare. Nur einmal auf diesem Gerät nötig.",
      "Passwort für die Daten", "Entsperren", "Das Passwort kennen nur Sie – der Server sieht nur verschlüsselte Daten. Passwort vergessen: Sagen Sie Claude am Computer „neues Passwort für das Handy“.",
      "Wird geprüft…", "Falsches Passwort. Bitte erneut versuchen.", "Dieser Browser kann Evido nicht entschlüsseln (Web Crypto fehlt). Öffnen Sie die Seite in einem aktuellen Chrome oder Safari.", "Das Passwort wurde inzwischen geändert – geben Sie das neue ein."],
    en: ["Evido is encrypted", "You have already signed in with Cloudflare – that controls who gets in. Now enter your data password, the one you chose when setting up the phone. Without it the data is unreadable, even to Cloudflare. Needed only once on this device.",
      "Data password", "Unlock", "Only you know the password – the server sees only encrypted data. Forgot it? On your computer, tell Claude “new password for the phone”.",
      "Checking…", "Wrong password. Try again.", "This browser cannot decrypt Evido (Web Crypto is missing). Open the page in a current Chrome or Safari.", "The password has changed – enter the new one."]
  };
  var T = TX[(document.documentElement.lang || "cs").slice(0, 2)] || TX.cs;
  function esc(t) { return t.replace(/&/g, "&amp;").replace(/</g, "&lt;"); }
  var TYP = { pdf: "application/pdf", jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", webp: "image/webp", ics: "text/calendar" };

  function b64(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  function db(rezim, fn) {
    return new Promise(function (ok, ko) {
      var r = indexedDB.open(DB, 1);
      r.onupgradeneeded = function () { r.result.createObjectStore("k"); };
      r.onerror = function () { ko(r.error); };
      r.onsuccess = function () {
        var t = r.result.transaction("k", rezim), q = fn(t.objectStore("k"));
        t.oncomplete = function () { ok(q && q.result); r.result.close(); };
        t.onerror = t.onabort = function () { ko(t.error); r.result.close(); };
      };
    });
  }
  function nactiKlic() { return db("readonly", function (s) { return s.get(SUL); }).catch(function () { return null; }); }
  function ulozKlic(k) { return db("readwrite", function (s) { s.clear(); s.put(k, SUL); }).catch(function () {}); }
  function zapomen() { klic = null; return db("readwrite", function (s) { s.clear(); }).catch(function () {}); }
  function odvod(heslo) {
    return crypto.subtle.importKey("raw", new TextEncoder().encode(heslo), "PBKDF2", false, ["deriveKey"]).then(function (m) {
      return crypto.subtle.deriveKey({ name: "PBKDF2", salt: b64(SUL), iterations: KOL, hash: "SHA-256" }, m,
        { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
    });
  }
  function rozsifruj(k, u8) { return crypto.subtle.decrypt({ name: "AES-GCM", iv: u8.subarray(0, 12) }, k, u8.subarray(12)); }
  function text(k, b) { return rozsifruj(k, b64(b)).then(function (x) { return new TextDecoder().decode(x); }); }
  function zasifrovano(t) { var m = /<script type="application\/x-evido-sifra" id="evs">([^<]*)<\/script>/.exec(t); return m ? m[1] : null; }
  // document.open() smaže posluchače okna (i ten na odhlášení a soubory níž) → po vykreslení připojit znovu
  function zobraz(t) { document.open(); document.write(t); document.close(); addEventListener("click", klik, true); }

  window.evSifra = {
    zapnuto: true,
    otevri: function (t) {   // stránka stažená při přechodu bez načtení (JS_NAV ve web.py)
      var b = zasifrovano(t);
      return !b ? Promise.resolve(t) : klic ? text(klic, b) : Promise.reject(new Error("klic"));
    },
    bajty: function (u) {
      return fetch(u, { credentials: "same-origin" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); })
        .then(function (a) { return rozsifruj(klic, new Uint8Array(a)); });
    },
    skript: function (u) {   // index hledání: rozšifrovat a spustit jako vložený skript (const IDX)
      return this.bajty(u).then(function (a) {
        var s = document.createElement("script"); s.textContent = new TextDecoder().decode(a); document.head.appendChild(s);
      });
    },
    zapomen: zapomen
  };

  // originály zpráv a kalendář: stáhnout zašifrované, rozšifrovat v telefonu, otevřít / uložit; odhlášení zapomene klíč
  function klik(e) {
    var a = e.target && e.target.closest && e.target.closest("a[href]");
    if (!a) return;
    var u; try { u = new URL(a.getAttribute("href"), location.href); } catch (x) { return; }
    if (u.origin !== location.origin) return;
    if (u.pathname === "/cdn-cgi/access/logout") {
      e.preventDefault(); zapomen().then(function () { location.href = u.href; }); return;
    }
    if (!klic || !/\/(soubory|kalendar)\//.test(u.pathname)) return;
    e.preventDefault(); e.stopPropagation();
    var jm = decodeURIComponent(u.pathname.split("/").pop()), ext = (jm.split(".").pop() || "").toLowerCase();
    var ulozit = a.hasAttribute("download"), okno = !ulozit && a.target === "_blank" ? window.open("", "_blank") : null;
    evSifra.bajty(u.pathname).then(function (buf) {
      var url = URL.createObjectURL(new Blob([buf], { type: TYP[ext] || "application/octet-stream" }));
      if (ulozit) { var x = document.createElement("a"); x.href = url; x.download = jm; document.body.appendChild(x); x.click(); x.remove(); }
      else if (okno) okno.location.href = url; else location.href = url;
      setTimeout(function () { URL.revokeObjectURL(url); }, 120000);
    }, function (err) { if (okno) okno.close(); console.error("Evido: soubor se nepodařilo rozšifrovat", err); });
  }
  addEventListener("click", klik, true);

  function formular(b, zprava) {
    document.title = "Evido";
    document.body.innerHTML = '<main class="evs"><img src="icon-192.png" alt="" width="88" height="88">'
      + '<h1>' + esc(T[0]) + '</h1><p>' + esc(T[1]) + '</p>'
      + '<form><input type="text" name="username" value="Evido" autocomplete="username" hidden><label for="evs-h">' + esc(T[2]) + '</label><input id="evs-h" type="password" autocomplete="current-password" required>'
      + '<button type="submit">' + esc(T[3]) + '</button><p class="evs-m" role="status" aria-live="polite"></p></form>'
      + '<p class="evs-pozn">' + esc(T[4]) + '</p></main>';
    var st = document.createElement("style");
    st.textContent = "body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:#f3f6f5;color:#1b1b1b}"
      + "@media (prefers-color-scheme:dark){body{background:#141a19;color:#eef2f1}.evs input{background:#1f2826!important;color:#eef2f1!important}}"
      + ".evs{max-width:380px;margin:0 auto;padding:12vh 24px 24px;text-align:center}.evs img{border-radius:20px}"
      + ".evs h1{font-size:1.5rem;margin:20px 0 8px}.evs p{line-height:1.5;margin:0 0 20px}"
      + ".evs form{display:flex;flex-direction:column;gap:8px;text-align:left}.evs label{font-weight:600}"
      + ".evs input{font:inherit;min-height:44px;padding:8px 12px;border:1px solid #8a9895;border-bottom:2px solid #0f6c5f;border-radius:6px;background:#fff}"
      + ".evs button{font:inherit;font-weight:600;min-height:44px;border:0;border-radius:6px;background:#0f6c5f;color:#fff;cursor:pointer}"
      + ".evs button:disabled{opacity:.6}.evs-m{min-height:1.5em;margin:4px 0 0!important;color:#b10e1c}.evs-pozn{font-size:.875rem;opacity:.75;margin-top:24px!important}";
    document.head.appendChild(st);
    var f = document.querySelector(".evs form"), h = document.getElementById("evs-h"), m = document.querySelector(".evs-m"), bt = f.querySelector("button");
    if (zprava) m.textContent = zprava;
    h.focus();
    f.onsubmit = function (e) {
      e.preventDefault(); bt.disabled = true; m.style.color = "inherit"; m.textContent = T[5];
      var k;
      odvod(h.value).then(function (x) { k = x; return text(k, b); }).then(function (t) {
        klic = k; return ulozKlic(k).then(function () { zobraz(t); });
      }, function () { bt.disabled = false; m.style.color = ""; m.textContent = T[6]; h.select(); });
    };
  }

  var p = document.getElementById("evs");
  if (!p) return;
  if (!window.crypto || !crypto.subtle || !window.indexedDB) {
    document.body.textContent = T[7];
    return;
  }
  var b = p.textContent.trim();
  nactiKlic().then(function (k) {
    if (!k) return formular(b);
    return text(k, b).then(function (t) { klic = k; zobraz(t); },
      function () { zapomen(); formular(b, T[8]); });
  });
})();
