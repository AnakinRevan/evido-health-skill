// Evido – zašifruje KOPII webu pro mobil před nahráním (spouští nasadit.py; lokální web/dist se nemění).
// Použití: node zasifruj.mjs <složka> <soubor s klíčem: JSON {klic (hex), sul (base64), kol}>
// Šifruje se: každá .html stránka (→ malá stránka s heslem + zašifrovaný obsah), hledat.js (index hledání),
// soubory/ (originály zpráv) a kalendar/. Formát: IV (12 B) ‖ šifrový text ‖ tag (16 B), AES-256-GCM – stejně jako
// rozšifruje sifra.js v prohlížeči (Web Crypto). Neznámý soubor mimo seznam obecných = chyba, nic se nenahraje:
// nový druh souboru s osobními daty se nesmí dostat na server nezašifrovaný.
import { createCipheriv, randomBytes } from "node:crypto";
import { readFileSync, writeFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, sep, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const [slozka, klicSoubor] = process.argv.slice(2);
if (!slozka || !klicSoubor) { console.error("Použití: node zasifruj.mjs <složka> <klíč.json>"); process.exit(2); }
const { klic, sul, kol } = JSON.parse(readFileSync(klicSoubor, "utf8"));
const K = Buffer.from(klic, "hex");
if (K.length !== 32 || !sul || !(kol >= 100000)) { console.error("Klíč je neplatný – znovu: nasadit.py heslo"); process.exit(2); }

// obecné soubory bez osobních dat (písma, 3D model, ikony jídel, skripty her, PWA) – ty se nešifrují
const OBECNE_SLOZKY = new Set(["fonts", "telo", "kalorie_ikony", "three"]);
const OBECNE = new Set(["manifest.webmanifest", "sw.js", "fonts.css", "fakta.js", "kalorie.js", "chat.js", "podnuz.js",
  "three-evido.min.js", "three-LICENSE.txt", "_headers", "_redirects", "robots.txt", "sifra.js"]);
const OBECNE_PRIPONY = [".png", ".ico", ".svg", ".webp", ".woff2", ".woff", ".glb"];
const SIFROVAT_SLOZKY = new Set(["soubory", "kalendar"]);
// druhý jazyk webu (web.py: en/, de/ …) má stejnou stavbu o složku níž – třídí se bez ní
const JAZYKY = new Set(["cs", "sk", "en", "de"]);

function zasifruj(data) {
  const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", K, iv);
  return Buffer.concat([iv, c.update(data), c.final(), c.getAuthTag()]);
}
const esc = (s) => s.replace(/[&<>"]/g, (z) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[z]));

function obal(html, hloubka) {
  const pre = "../".repeat(hloubka);
  const lang = (/<html[^>]*\blang="([a-z-]+)"/i.exec(html) || [, "cs"])[1];
  const titulek = (/<title>([^<]*)<\/title>/i.exec(html) || [, "Evido"])[1].split("·").pop().trim() || "Evido";
  return `<!DOCTYPE html><html lang="${lang}"><head><meta charset="utf-8">`
    + `<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow">`
    + `<meta name="referrer" content="no-referrer"><title>${esc(titulek)}</title>`
    + `<link rel="manifest" href="${pre}manifest.webmanifest"><link rel="icon" href="${pre}favicon-32.png"><link rel="apple-touch-icon" href="${pre}icon-180.png">`
    + `</head><body><script type="application/x-evido-sifra" id="evs">${zasifruj(Buffer.from(html, "utf8")).toString("base64")}</script>`
    + `<noscript>Evido je zašifrované – zapněte JavaScript.</noscript><script src="${pre}sifra.js"></script></body></html>`;
}

const pocty = { stranky: 0, soubory: 0, obecne: 0 }, nezname = [];
function projdi(d) {
  for (const jm of readdirSync(d)) {
    const p = join(d, jm), cela = relative(slozka, p).split(sep), st = statSync(p);
    const rel = cela.length > 1 && JAZYKY.has(cela[0]) ? cela.slice(1) : cela;
    if (st.isDirectory()) {
      if (rel.length === 1 && OBECNE_SLOZKY.has(jm)) { pocty.obecne++; continue; }
      projdi(p); continue;
    }
    const v = rel[0], nazev = rel[rel.length - 1];
    if (nazev.endsWith(".html")) { writeFileSync(p, obal(readFileSync(p, "utf8"), cela.length - 1)); pocty.stranky++; }
    else if (SIFROVAT_SLOZKY.has(v) || nazev === "hledat.js") { writeFileSync(p, zasifruj(readFileSync(p))); pocty.soubory++; }
    else if (OBECNE.has(nazev) || OBECNE_PRIPONY.some((x) => nazev.toLowerCase().endsWith(x))) pocty.obecne++;
    else nezname.push(cela.join("/"));
  }
}
projdi(slozka);
if (nezname.length) {
  console.error("CHYBA: neznámé soubory – nevím, jestli obsahují osobní data, proto nic nenahrávám:\n  " + nezname.join("\n  "));
  process.exit(1);
}
const sablona = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "sifra.js"), "utf8");
writeFileSync(join(slozka, "sifra.js"), sablona.replace("__SUL__", sul).replace("__KOL__", String(kol)));
console.log(`Zašifrováno: ${pocty.stranky} stránek, ${pocty.soubory} souborů s daty (obecné soubory beze změny).`);
