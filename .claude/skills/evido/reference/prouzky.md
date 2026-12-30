# Močový testovací proužek (URS-14 a podobné) – ruční odečet

Domácí proužek je **orientační screening**, ne diagnóza. Pozitivní nález je důvod k vyšetření moči v laboratoři,
negativní nevylučuje nemoc. Zdroje jsou v šabloně `zdroje.json` pod uvedenými id (ověřeno 2026-12-30). V datech
uživatele je doplň, než je cituješ.

## Postup (Claude i chat)
1. **Jak odečíst.** Proužek namočit do čerstvé moči ze středního proudu a odečíst **v časech podle návodu výrobce**.
   Každé políčko má svůj čas, odečet pozdě i brzy zkresluje. Porovnávat se stupnicí na obalu **stejného výrobce**
   (pořadí políček i barvy se liší) při denním světle. Vzorek vyšetřit do 2 hodin od odběru (`simerville_moc_2005`).
2. **Zeptat se** na datum, značku proužku a hodnoty políček, která proužek má (`prouzek.py polozky`). Nedomýšlet:
   nejistou barvu zapsat jako tu nižší z obou možností a do `--poznamka` uvést „mezi stopy a 1+“.
3. **Zapsat:** `prouzek.py zapsat <datum> leu=neg nit=neg … --znacka URS-14`. Nástroj převede hodnoty na slova
   v jazyce uživatele, doplní normu a příznak H/L a zapíše přes `zapis.py`. Žádné ruční JSON.
4. **Vysvětlit lidsky** podle tabulky níže: co je mimo normu, co to může znamenat (víc možností, bez diagnózy),
   co může výsledek zkreslit a **kdy k lékaři**. Opakovaný nebo trvalý nález má větší váhu než jeden proužek.
5. Pozitivní **nitrity nebo leukocyty s potížemi** (pálení, časté močení, horečka, bolest v boku) → případ podle
   `pripady.md`. Horečka s bolestí v boku, viditelná krev v moči nebo silná bolest = k lékaři ještě dnes.

## Políčka a výklad
| Klíč | Políčko | Norma | Co může znamenat nález |
|---|---|---|---|
| leu | leukocyty | negativní | zánět močových cest (s nitrity pravděpodobnější infekce) |
| nit | nitrity | negativní | bakterie, které mění dusičnany na dusitany. Negativní výsledek infekci nevylučuje |
| ubg | urobilinogen | normální | zvýšený u onemocnění jater nebo rozpadu červených krvinek |
| pro | bílkovina | negativní | přechodně po námaze, horečce nebo v zakoncentrované moči. **Trvalá** bílkovina patří k vyšetření (`simerville_moc_2005`) |
| ph | pH | 4,5–8 | samo o sobě málo vypovídá, záleží na stravě |
| bld | krev | negativní | menstruace, námaha, ledvinové kameny, zánět i vážnější příčiny. Opakovaný nález řešit s lékařem (`simerville_moc_2005`) |
| sg | hustota | 1,005–1,030 | ukazatel zavodnění: vysoká = málo pití (`simerville_moc_2005`) |
| ket | ketony | negativní | hladovění, nízkosacharidová strava, u cukrovky známka nedostatku inzulinu (pak k lékaři) |
| bil | bilirubin | negativní | onemocnění jater nebo žlučových cest |
| glu | glukóza | negativní | vysoký cukr v krvi (cukrovka) nebo vzácně porucha ledvin. Ověřit glykemií |
| vc | vitamin C | negativní (bez příznaku) | **není nemoc**, ale ruší ostatní políčka: falešně negativní glukóza, krev a leukocyty (`lee_vitc_prouzek_2017`) |
| mal | mikroalbumin | pod 30 mg/l | od 30 mg/l ověřit **poměr albumin/kreatinin** v laboratoři. Normální je pod 3 mg/mmol (`kdigo_ckd_2024`) |
| cre | kreatinin | bez normy | slouží k přepočtu koncentrace moči, samostatně se nehodnotí |
| ca | vápník | bez normy | samostatně se nehodnotí. Při kamenech řeší lékař sběr moči |

Rozmezí pH a hustoty jsou orientační (`simerville_moc_2005`). Laboratorní postupy shrnuje `eflm_mocovy_2023`.

## Co zkresluje výsledek
- **Vitamin C** (doplňky, šumivé tablety, džusy): zkontroluj doplňky uživatele. Je-li políčko vitaminu C pozitivní,
  negativní glukóza, krev a leukocyty neplatí jistě. Zopakovat proužek po 24 hodinách bez vitaminu C.
- Menstruace (krev), zakoncentrovaná ranní moč (bílkovina, hustota), dlouho stojící vzorek, pozdní odečet.

## Z fotky (zatím ne)
Odečet z fotky je v plánu (programově: proužek a stupnice na téže fotce, porovnání barev). Do té doby barvy odečítá
uživatel sám a Claude z fotky proužku hodnoty **nevyvozuje**.
