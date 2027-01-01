# Medical review – help wanted

[Česky](medical-review.cs.md) · [Deutsch](medical-review.de.md)

Evido helps one person keep their health records in order and understand them, using Claude (an AI model). The
technical side is tested automatically. **The medical content has not yet been reviewed by a physician.** The AI
should not have the last word on it, so the project is looking for doctors and other health professionals (pharmacists,
nurses, nutrition therapists…) willing to check parts of it.

You do not need to install anything or review everything. One area, or even one rule, helps.

## Status

| Area | Reviewed by a professional |
|---|---|
| Safety rules and red flags | not yet |
| Czech preventive-care rules | not yet |
| Risk calculators | not yet (formulas checked against published examples by automated tests) |
| Lab results: what counts as a real change | not yet |
| Symptoms, cases, bones | not yet |
| Intake interview | not yet |
| Myths game statements | not yet |
| Preventive rules for Germany (beta) | not yet |

Once an area is reviewed, it is listed here with the date and (if you agree) your name and profession.

## What to look at

The skill's internal files are in Czech, because the ready-made content is Czech. Each item says what to check.

1. **Safety rules** – [SKILL.md](../.claude/skills/evido/SKILL.md) (section „Tři pravidla, která platí vždy“) and
   [bezpecnost.md](../.claude/skills/evido/reference/bezpecnost.md). Is the red-flag list complete? Are the three kinds of
   statements (recommended by guidelines / discuss with a doctor / AI reasoning) drawn in the right place?
2. **Sources** – [zdroje.md](../.claude/skills/evido/reference/zdroje.md). Is the order of sources sensible? Is anything
   trusted that should not be?
3. **Czech preventive-care rules** –
   [pravidla_prevence.json](../.claude/skills/evido/template/personal-data/data/pravidla_prevence.json) (29 rules:
   screenings, check-ups, vaccinations, insurance contributions). Ages, intervals, exclusions, wording for lay people.
4. **Risk calculators** – SCORE2, LIFE-CVD2, eGFR (CKD-EPI 2009) and FINDRISC in
   [web.py](../.claude/skills/evido/tools/web.py) (functions `score2`, `life_cvd2`, `egfr_ckdepi2009`, `findrisc_skala`).
   Right model for the purpose, and is the explanation for the user honest about what the number means?
5. **Lab results** – [biologicka_variabilita.json](../.claude/skills/evido/web_assets/biologicka_variabilita.json)
   (within-person variation used to say whether a change is real) and how reports are read:
   [zpravy.md](../.claude/skills/evido/reference/zpravy.md).
6. **Symptoms and cases** – [potize.md](../.claude/skills/evido/reference/potize.md),
   [pripady.md](../.claude/skills/evido/reference/pripady.md), [kosti.md](../.claude/skills/evido/reference/kosti.md).
   When does Evido send the person to a doctor, and is that early enough?
7. **Intake interview** – [rozhovor.md](../.claude/skills/evido/reference/rozhovor.md). Are the questions appropriate
   for a lay person, and is anything important missing?
8. **Myths game** – [kviz.json](../.claude/skills/evido/web_assets/hra/kviz.json) (55 statements with sources). Is each
   verdict correct and fairly worded?

9. **Preventive rules for Germany (beta)** –
   [zeme/DE/pravidla_prevence.json](../.claude/skills/evido/zeme/DE/pravidla_prevence.json) (20 rules from G-BA
   directives and STIKO, each with source and date; details in German: [medical-review.de.md](medical-review.de.md)).
   The exclusions by diagnosis (ICD-10 codes) were chosen by the AI and need a doctor's check.

To see the app itself without installing it, look at the screenshots in the [README](../README.md#what-it-looks-like)
(a made-up demo person, no real data).

## How to report

- **[Medical review form](https://github.com/MiroTheNut/evido-health-skill/issues/new?template=medical-review.yml)**
  on GitHub – one finding per form is easiest to act on. The form is public: never include patient data.
- No GitHub account? Comment wherever you found the project, or contact the author through GitHub.

Corrections go into the skill with the source you give. The author decides what changes and is responsible for it;
reviewing does not make you responsible for the software or for how anyone uses it.
