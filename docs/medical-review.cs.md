# Odborná revize – hledám lékaře

[English](medical-review.md) · [Deutsch](medical-review.de.md)

Evido pomáhá jednomu člověku mít pořádek ve vlastní zdravotní dokumentaci a rozumět jí, s pomocí Clauda (model umělé
inteligence). Technická stránka se testuje automaticky. **Zdravotní obsah ale zatím neprošel rukama lékaře.** Poslední
slovo v něm nemá mít AI, proto hledám lékaře a lékařky i další zdravotníky (lékárníky, sestry, nutriční terapeuty…),
kteří by byli ochotní projít jeho část.

Nemusíte nic instalovat ani procházet všechno. Pomůže i jedna oblast, nebo jediné pravidlo.

## Stav

| Oblast | Prošel odborník |
|---|---|
| Bezpečnostní pravidla a varovné příznaky | zatím ne |
| Česká pravidla prevence | zatím ne |
| Výpočty rizik | zatím ne (vzorce ověřují automatické testy proti publikovaným příkladům) |
| Laboratoř: kdy je změna skutečná | zatím ne |
| Potíže, případy, kosti | zatím ne |
| Vstupní rozhovor | zatím ne |
| Výroky ve hře o mýtech | zatím ne |
| Pravidla prevence pro Německo (zkušební) | zatím ne |

Prošlá oblast se sem zapíše s datem a (budete-li souhlasit) se jménem a profesí.

## Co projít

1. **Bezpečnostní pravidla** – [SKILL.md](../.claude/skills/evido/SKILL.md) (oddíl „Tři pravidla, která platí vždy“)
   a [bezpecnost.md](../.claude/skills/evido/reference/bezpecnost.md). Je seznam varovných příznaků úplný? Jsou tři druhy
   výroků (doporučeno podle postupů / probrat s lékařem / úvaha AI) rozdělené na správném místě?
2. **Zdroje** – [zdroje.md](../.claude/skills/evido/reference/zdroje.md). Dává pořadí zdrojů smysl? Nevěří se něčemu,
   čemu by se nemělo?
3. **Česká pravidla prevence** –
   [pravidla_prevence.json](../.claude/skills/evido/template/personal-data/data/pravidla_prevence.json) (29 pravidel:
   screeningy, prohlídky, očkování, příspěvky pojišťoven). Věk, intervaly, výluky, srozumitelnost pro laika.
4. **Výpočty rizik** – SCORE2, LIFE-CVD2, eGFR (CKD-EPI 2009) a FINDRISC ve [web.py](../.claude/skills/evido/tools/web.py)
   (funkce `score2`, `life_cvd2`, `egfr_ckdepi2009`, `findrisc_skala`). Je model vhodný k účelu a říká vysvětlení
   uživateli poctivě, co číslo znamená a co ne?
5. **Laboratoř** – [biologicka_variabilita.json](../.claude/skills/evido/web_assets/biologicka_variabilita.json)
   (biologická variabilita, podle které Evido říká, jestli je změna skutečná) a čtení zpráv:
   [zpravy.md](../.claude/skills/evido/reference/zpravy.md).
6. **Potíže a případy** – [potize.md](../.claude/skills/evido/reference/potize.md),
   [pripady.md](../.claude/skills/evido/reference/pripady.md), [kosti.md](../.claude/skills/evido/reference/kosti.md).
   Kdy Evido posílá k lékaři, a je to dost brzy?
7. **Vstupní rozhovor** – [rozhovor.md](../.claude/skills/evido/reference/rozhovor.md). Jsou otázky vhodné pro laika
   a nechybí nic důležitého?
8. **Hra o mýtech** – [kviz.json](../.claude/skills/evido/web_assets/hra/kviz.json) (55 výroků se zdroji). Je verdikt
   správný a férově formulovaný?

9. **Pravidla prevence pro Německo (zkušební provoz)** –
   [zeme/DE/pravidla_prevence.json](../.claude/skills/evido/zeme/DE/pravidla_prevence.json) (20 pravidel podle směrnic
   G-BA a STIKO, každé se zdrojem a datem; podrobně německy: [medical-review.de.md](medical-review.de.md)). Výluky
   podle diagnóz (kódy MKN-10) vybrala AI a musí je zkontrolovat lékař.

Aplikaci si bez instalace prohlédnete na snímcích v [README](../README.cs.md#jak-to-vypadá) (vymyšlená ukázková osoba,
žádná skutečná data).

## Jak dát vědět

- **[Formulář pro odbornou revizi](https://github.com/MiroTheNut/evido-health-skill/issues/new?template=medical-review.yml)**
  na GitHubu – nejlépe jedno zjištění na jeden formulář. Formulář je veřejný: nikdy do něj nepište údaje pacientů.
- Nemáte účet na GitHubu? Napište komentář tam, kde jste na projekt narazili, nebo kontaktujte autora přes GitHub.

Opravy se do skillu dostanou i se zdrojem, který uvedete. O změnách rozhoduje a odpovídá za ně autor; revizí
nepřebíráte odpovědnost za software ani za to, jak ho kdo používá.
