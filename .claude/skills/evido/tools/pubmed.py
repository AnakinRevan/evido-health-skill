#!/usr/bin/env python3
"""Vědecké databáze: PubMed (citace, hledání), OpenAlex (publikace autora), ClinicalTrials.gov (registr studií).
Posílá jen PMID, jméno veřejné osoby nebo obecný dotaz – nikdy osobní údaje uživatele.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  pubmed.py overit <PMID> [PMID …]   název, první autor, rok, časopis, DOI, druh práce [SR] [RCT] [Guideline]…;
                                      „!! NEEXISTUJE“ u PMID, který v PubMedu není (vymyšlená citace?), „!! STAŽENO“ u stažené studie (retrakce),
                                      „! pochybnosti“ u vyjádření znepokojení časopisu, „oznámení o stažení“ u samotného oznámení
  pubmed.py zdroje                    ověří všechny zdroje s PMID v data/zdroje.json: sedí rok a název? není stažená?
  pubmed.py hledat "<dotaz>" [--mesice N] [--typ review|rct|guideline|cochrane|vse] [--pocet K] [--razeni relevance|datum] [--lide]
                                      nejnovější práce k obecnému tématu (např. "vitamin D supplementation adults");
                                      výchozí období: přehledy a postupy 60 měsíců, rct a vse 12 měsíců; --mesice 0 =
                                      bez omezení (starší zásadní přehledy jinak nenajde). Přehledy, postupy a Cochrane
                                      se řadí podle relevance, ostatní od nejnovějších; --lide vynechá studie jen na zvířatech;
                                      preprint se označí „! PREPRINT – nerecenzováno“
  pubmed.py abstrakt <PMID>           text abstraktu
  pubmed.py autor "<jméno>" [--pocet K]
                                      OpenAlex: profily autora (veřejné osoby, která něco tvrdí) – počet prací, citace,
                                      h-index, pracoviště, témata, ORCID. Stejné jméno = často víc lidí: vyber profil podle
                                      oboru a pracoviště; jeden člověk může mít i víc profilů. Počet prací zahrnuje i
                                      nerecenzované (kapitoly, konference) – do autori.json piš „podle OpenAlex“.
  pubmed.py prace <OpenAlex id autora> [--pocet K]
                                      jeho práce (rok, název, typ, časopis/vydavatel, DOI) – co je kniha a co odborný článek
  pubmed.py registr "<dotaz>" [--pocet K] [--stav dokonceno|probiha|vse]
                                      ClinicalTrials.gov: registrované studie k tématu – stav, počet účastníků, sponzor,
                                      zda jsou výsledky v registru. Dokončené před víc než rokem bez výsledků v registru
                                      označí „!“ (možná nezveřejněné – ověř v PubMed podle čísla NCT).

Limit NCBI: nejvýš 3 dotazy za sekundu (nástroj čeká sám; při odpovědi 429 nebo výpadku serveru počká a zkusí znovu). OpenAlex bez klíče sdílí malý denní limit; vlastní klíč
(zdarma, vyžaduje e-mail – zakládá jen uživatel sám) lze dát do proměnné prostředí OPENALEX_API_KEY. Výsledek hledání není ověřená citace – před zápisem
do zdroje.json projdi abstrakt a pravidla v reference/zdroje.md.
"""
import json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import nacti

EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TYPY = {"review": '(systematic review[pt] OR meta-analysis[pt])', "rct": "randomized controlled trial[pt]",
        "guideline": "(practice guideline[pt] OR guideline[pt])",
        "cochrane": '"Cochrane Database Syst Rev"[ta]', "vse": ""}
_posledni = [0.0]


OPAKOVAT = (2, 4, 8, 16)   # sekundy čekání při 429 / 5xx (víc pomocníků najednou překročí limit NCBI)


def stahni(url):
    """GET s limitem 3 dotazy/s; při „příliš mnoho dotazů“ (429) nebo výpadku serveru (5xx) počká a zkusí znovu
    (respektuje hlavičku Retry-After)."""
    for i in range(len(OPAKOVAT) + 1):
        cekat = 0.35 - (time.time() - _posledni[0])
        if cekat > 0:
            time.sleep(cekat)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "evido-skill"}), timeout=30) as r:
                _posledni[0] = time.time()
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as ex:
            _posledni[0] = time.time()
            if ex.code != 429 and ex.code < 500 or i == len(OPAKOVAT):
                raise
            ra = ex.headers.get("Retry-After", "") if ex.headers else ""
            pauza = min(60, int(ra)) if ra.isdigit() else OPAKOVAT[i]
            print(f"(server odpověděl {ex.code} – čekám {pauza} s a zkusím znovu)", file=sys.stderr)
            time.sleep(pauza)


def get(nazev, **param):
    param["tool"] = "evido-skill"
    return stahni(EU + nazev + "?" + urllib.parse.urlencode(param))


def get_json(url, **param):
    """Obecný JSON dotaz (OpenAlex, ClinicalTrials.gov) – bez osobních údajů, pomalu."""
    return json.loads(stahni(url + "?" + urllib.parse.urlencode(param)))


def autor(jmeno, pocet=5):
    param = {"search": jmeno, "per_page": pocet}
    if os.environ.get("OPENALEX_API_KEY"):
        param["api_key"] = os.environ["OPENALEX_API_KEY"]
    d = get_json("https://api.openalex.org/authors", **param)
    print(f'OpenAlex: {d["meta"]["count"]} profilů pro „{jmeno}“ (zobrazuji {len(d["results"])}). Více profilů = možná víc lidí.')
    for a in d["results"]:
        st = a.get("summary_stats") or {}
        prac = ", ".join(i.get("display_name", "") for i in a.get("last_known_institutions") or []) or "—"
        temata = ", ".join(t["display_name"] for t in (a.get("topics") or [])[:3]) or "—"
        print(f'{a["display_name"]} | prací {a.get("works_count")} | citací {a.get("cited_by_count")} | h-index {st.get("h_index", "—")}'
              f' | ORCID {a.get("orcid") or "—"}\n    pracoviště: {prac}\n    témata: {temata}\n    {a.get("id")}')


def prace(aid, pocet=20):
    aid = aid.rstrip("/").split("/")[-1]
    d = get_json("https://api.openalex.org/works", filter=f"author.id:{aid}", per_page=pocet, sort="publication_year:desc")
    print(f'OpenAlex: {d["meta"]["count"]} prací autora {aid} (zobrazuji {len(d["results"])}).')
    for w in d["results"]:
        zdroj = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "—"
        print(f'{w.get("publication_year")} | {w.get("type")} | {zdroj} | DOI {w.get("doi") or "—"} | citací {w.get("cited_by_count")}\n    {w.get("title")}')


STAVY = {"dokonceno": "COMPLETED", "probiha": "RECRUITING|ACTIVE_NOT_RECRUITING|ENROLLING_BY_INVITATION|NOT_YET_RECRUITING", "vse": ""}


def registr(dotaz, pocet=10, stav="vse"):
    param = {"query.term": dotaz, "pageSize": pocet, "countTotal": "true", "sort": "LastUpdatePostDate:desc"}
    if STAVY.get(stav):
        param["filter.overallStatus"] = STAVY[stav].replace("|", ",")
    d = get_json("https://clinicaltrials.gov/api/v2/studies", **param)
    print(f'ClinicalTrials.gov: {d.get("totalCount")} studií pro „{dotaz}“ (zobrazuji {len(d.get("studies", []))}).')
    dnes = time.strftime("%Y-%m-%d")
    for st in d.get("studies", []):
        p = st.get("protocolSection", {})
        idm, sm, dm = p.get("identificationModule", {}), p.get("statusModule", {}), p.get("designModule", {})
        konec = (sm.get("completionDateStruct") or {}).get("date", "")
        stav_s = sm.get("overallStatus", "")
        bez = stav_s == "COMPLETED" and not st.get("hasResults") and konec and konec < str(int(dnes[:4]) - 1) + dnes[4:7]
        sponzor = ((p.get("sponsorCollaboratorsModule") or {}).get("leadSponsor") or {}).get("name", "—")
        n = (dm.get("enrollmentInfo") or {}).get("count", "—")
        print(f'{"! " if bez else ""}{idm.get("nctId")} | {stav_s} | konec {konec or "—"} | {dm.get("studyType", "")} | n={n}'
              f' | výsledky v registru: {"ano" if st.get("hasResults") else "ne"} | sponzor: {sponzor}\n    {idm.get("briefTitle")}')


def souhrny(pmidy):
    out = {}
    for i in range(0, len(pmidy), 150):
        d = json.loads(get("esummary.fcgi", db="pubmed", id=",".join(pmidy[i:i + 150]), retmode="json"))["result"]
        for uid in d.get("uids", []):
            r = d[uid]
            if r.get("error") or not r.get("title"):   # neexistující PMID: PubMed vrátí {"error": "cannot get document summary"}
                continue
            typy = set(r.get("pubtype") or [])
            out[uid] = {"pmid": uid, "nazev": r.get("title", ""), "autor": (r.get("authors") or [{}])[0].get("name", ""),
                        "rok": (r.get("pubdate") or "")[:4], "casopis": r.get("source", ""), "typ": typ_znacka(typy),
                        "preprint": "Preprint" in typy,
                        "doi": next((a["value"] for a in r.get("articleids", []) if a.get("idtype") == "doi"), ""),
                        **stav_clanku(r)}
    return out


def typ_znacka(typy):
    """Krátká značka druhu práce podle PubMedu – aby šlo na první pohled odlišit přehled, RCT a postup."""
    for t, z in (("Practice Guideline", "Guideline"), ("Guideline", "Guideline"), ("Systematic Review", "SR"), ("Meta-Analysis", "MA"),
                 ("Randomized Controlled Trial", "RCT"), ("Observational Study", "Obs"), ("Review", "Review – jen přehledový článek"),
                 ("Comment", "Komentář"), ("Editorial", "Úvodník"), ("Letter", "Dopis")):
        if t in typy:
            return z
    return ""


def stav_clanku(r):
    """Retrakce podle PubMedu: typ publikace a odkazy na oznámení (Retraction in / Expression of concern in)."""
    typy = set(r.get("pubtype") or [])
    odkazy = {(x.get("reftype") or "").lower() for x in r.get("references") or []}
    return {"stazeno": "Retracted Publication" in typy or "retraction in" in odkazy,
            "pochyby": "expression of concern in" in odkazy or "Expression of Concern" in typy,
            "oznameni": bool(typy & {"Retraction of Publication", "Retraction Notice"}) or "retraction of" in odkazy}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


def podobnost(a, b):
    a, b = set(norm(a)), set(norm(b))
    return len(a & b) / max(1, len(a | b))


def tisk(r):
    znacka = (("  !! STAŽENO (retrakce) – nepoužívat jako zdroj" if r.get("stazeno") else "")
              + ("  ! pochybnosti (vyjádření znepokojení časopisu)" if r.get("pochyby") else "")
              + ("  (oznámení o stažení jiné práce, ne studie)" if r.get("oznameni") else "")
              + ("  ! PREPRINT – nerecenzováno, nepoužívat jako podklad doporučení" if r.get("preprint") else ""))
    print(f'{r["pmid"]} | {r["rok"]} | {r["autor"]} | {r["casopis"]} | DOI {r["doi"] or "—"}'
          f'{" | [" + r["typ"] + "]" if r.get("typ") else ""}{znacka}\n    {r["nazev"]}')


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    prikaz = argv[1]
    if prikaz == "overit":
        nalez = souhrny(argv[2:])
        for p in argv[2:]:
            if p in nalez:
                tisk(nalez[p])
            else:
                print(f"{p} | !! NEEXISTUJE v PubMedu – překlep, nebo vymyšlená citace; nepoužívat")
        return 1 if any(p not in nalez for p in argv[2:]) else 0
    elif prikaz == "abstrakt":
        print(get("efetch.fcgi", db="pubmed", id=argv[2], rettype="abstract", retmode="text"))
    elif prikaz == "zdroje":
        zdr = [z for z in nacti("zdroje") if z.get("pmid")]
        nalez = souhrny([str(z["pmid"]) for z in zdr])
        problemy = 0
        for z in zdr:
            r = nalez.get(str(z["pmid"]))
            if not r:
                print(f'CHYBA  {z["id"]}: PMID {z["pmid"]} v PubMedu nenalezen'); problemy += 1; continue
            if r.get("stazeno"):
                print(f'CHYBA  {z["id"]}: PMID {z["pmid"]} je STAŽENÁ studie (retrakce) – odstranit z doporučení, najít náhradu'); problemy += 1; continue
            vady = []
            if r.get("pochyby"):
                vady.append("časopis vydal vyjádření znepokojení (pochybnosti o datech) – ověřit, zda se na ni dál spoléhat")
            if str(z.get("rok")) != r["rok"]:
                vady.append(f'rok {z.get("rok")} × PubMed {r["rok"]}')
            if podobnost(z.get("nazev", ""), r["nazev"]) < 0.6:
                vady.append(f'název se liší: „{r["nazev"][:90]}“')
            if z.get("doi") and r["doi"] and z["doi"].lower() != r["doi"].lower():
                vady.append(f'DOI {z["doi"]} × PubMed {r["doi"]}')
            if vady:
                problemy += 1
                print(f'POZOR  {z["id"]}: ' + "; ".join(vady))
        print(f'Ověřeno {len(zdr)} zdrojů s PMID, k prověření {problemy}.')
        return 1 if problemy else 0
    elif prikaz == "hledat":
        dotaz = argv[2]
        typ = argv[argv.index("--typ") + 1] if "--typ" in argv else "review"
        # přehledy a doporučené postupy vycházejí řidčeji – výchozí období 5 let, jinak 1 rok; 0 = bez omezení
        mesice = int(argv[argv.index("--mesice") + 1]) if "--mesice" in argv else 60 if typ in ("review", "guideline", "cochrane") else 12
        # přehledy, postupy a Cochrane: výchozí řazení podle relevance (zásadní práce nahoře), jinak od nejnovějších
        razeni = argv[argv.index("--razeni") + 1] if "--razeni" in argv else "relevance" if typ in ("review", "guideline", "cochrane") else "datum"
        pocet = int(argv[argv.index("--pocet") + 1]) if "--pocet" in argv else 10
        term = (f"({dotaz})" + (f" AND {TYPY[typ]}" if TYPY.get(typ) else "")
                + (" NOT (animals[mh] NOT humans[mh])" if "--lide" in argv else ""))
        obdobi = {"datetype": "pdat", "reldate": mesice * 30} if mesice > 0 else {}
        d = json.loads(get("esearch.fcgi", db="pubmed", term=term, retmode="json", sort="relevance" if razeni == "relevance" else "pub_date",
                           retmax=pocet, **obdobi))["esearchresult"]
        print(f'Nalezeno {d.get("count")} (zobrazuji {len(d.get("idlist", []))}, '
              f'{f"posledních {mesice} měsíců" if mesice > 0 else "bez omezení data"}, řazení: {razeni}), dotaz: {term}')
        nalez = souhrny(d.get("idlist", []))
        for p in d.get("idlist", []):   # v pořadí hledání (relevance / datum)
            if p in nalez:
                tisk(nalez[p])
    elif prikaz == "autor":
        autor(argv[2], int(argv[argv.index("--pocet") + 1]) if "--pocet" in argv else 5)
    elif prikaz == "prace":
        prace(argv[2], int(argv[argv.index("--pocet") + 1]) if "--pocet" in argv else 20)
    elif prikaz == "registr":
        registr(argv[2], int(argv[argv.index("--pocet") + 1]) if "--pocet" in argv else 10,
                argv[argv.index("--stav") + 1] if "--stav" in argv else "vse")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
