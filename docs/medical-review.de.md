# Ärztliche Prüfung – Mitarbeit gesucht

[English](medical-review.md) · [Česky](medical-review.cs.md)

Evido hilft einer einzelnen Person, ihre Gesundheitsunterlagen mit Hilfe von Claude (einem KI-Modell) zu ordnen und zu
verstehen. Die technische Seite wird automatisch getestet. **Die medizinischen Inhalte wurden noch nicht ärztlich
geprüft.** Das letzte Wort darüber sollte nicht die KI haben. Deshalb sucht das Projekt Ärztinnen und Ärzte sowie
andere Gesundheitsfachleute (Apothekerinnen und Apotheker, Pflegefachkräfte, Ernährungsfachkräfte …), die Teile davon
prüfen möchten.

Die Unterstützung für Deutschland ist im **Beta-Test**: Die Vorsorgeregeln für Deutschland und die deutsche Oberfläche
wurden mit Hilfe von KI erstellt bzw. übersetzt und noch von niemandem in Deutschland fachlich geprüft. Gerade hier ist
Ihr Blick besonders wertvoll.

Sie müssen nichts installieren und nicht alles prüfen. Schon ein Bereich oder eine einzelne Regel hilft.

## Stand

| Bereich | Fachlich geprüft |
|---|---|
| Vorsorgeregeln für Deutschland | noch nicht |
| Sicherheitsregeln und Warnzeichen (Red Flags) | noch nicht |
| Tschechische Vorsorgeregeln | noch nicht |
| Risikorechner | noch nicht (Formeln durch automatische Tests mit veröffentlichten Beispielen abgeglichen) |
| Laborwerte: was als echte Veränderung gilt | noch nicht |
| Beschwerden, Fallbeispiele, Knochen | noch nicht |
| Aufnahmegespräch | noch nicht |
| Aussagen im Mythen-Spiel | noch nicht |

Sobald ein Bereich geprüft ist, steht er hier mit Datum und (wenn Sie einverstanden sind) Ihrem Namen und Beruf.

## Was zu prüfen ist

Die internen Dateien des Skills sind auf Tschechisch, weil die ersten fertigen Inhalte tschechisch sind. Die Regeln für
Deutschland sind auf Deutsch formuliert. Bei jedem Punkt steht, worauf zu achten ist.

1. **Vorsorgeregeln für Deutschland** –
   [pravidla_prevence.json](../.claude/skills/evido/zeme/DE/pravidla_prevence.json) (20 Regeln aus den Richtlinien des
   G-BA – GU-RL, KFE-RL, oKFE-RL, SI-RL – und den Empfehlungen der STIKO, jede mit Quelle und Prüfdatum; die Quellen
   stehen in [zdroje.json](../.claude/skills/evido/zeme/DE/zdroje.json)). Stimmen Altersgrenzen, Intervalle und
   Bedingungen mit den geltenden Regeln der gesetzlichen Krankenversicherung überein? Ist der Text für Laien
   verständlich und korrekt (Feld `podminka`)? **Die Ausschlüsse nach ICD-10 (Feld `vyluka_mkn`, z. B. keine
   Darmkrebs-Früherkennung bei bekanntem Kolonkarzinom) hat die KI ausgewählt und sie müssen geprüft werden:** Sind sie
   vollständig und sinnvoll?
2. **Sicherheitsregeln** – [SKILL.md](../.claude/skills/evido/SKILL.md) (Abschnitt „Tři pravidla, která platí vždy“)
   und [bezpecnost.md](../.claude/skills/evido/reference/bezpecnost.md). Ist die Liste der Warnzeichen vollständig? Sind
   die drei Arten von Aussagen (laut Leitlinien empfohlen / mit Ärztin oder Arzt besprechen / KI-Einschätzung) an der
   richtigen Stelle abgegrenzt?
3. **Quellen** – [zdroje.md](../.claude/skills/evido/reference/zdroje.md). Ist die Rangfolge der Quellen sinnvoll? Wird
   etwas als vertrauenswürdig eingestuft, das es nicht sein sollte?
4. **Tschechische Vorsorgeregeln** –
   [pravidla_prevence.json](../.claude/skills/evido/template/personal-data/data/pravidla_prevence.json) (29 Regeln:
   Früherkennung, Vorsorgeuntersuchungen, Impfungen, Zuschüsse der Krankenkassen). Altersgrenzen, Intervalle,
   Ausschlüsse, Formulierung für Laien.
5. **Risikorechner** – SCORE2, LIFE-CVD2, eGFR (CKD-EPI 2009) und FINDRISC in
   [web.py](../.claude/skills/evido/tools/web.py) (Funktionen `score2`, `life_cvd2`, `egfr_ckdepi2009`,
   `findrisc_skala`). Ist das Modell für den Zweck das richtige, und erklärt Evido ehrlich, was die Zahl bedeutet?
6. **Laborwerte** – [biologicka_variabilita.json](../.claude/skills/evido/web_assets/biologicka_variabilita.json)
   (intraindividuelle Variabilität, mit der beurteilt wird, ob eine Veränderung echt ist) und wie Befunde gelesen werden:
   [zpravy.md](../.claude/skills/evido/reference/zpravy.md).
7. **Beschwerden und Fallbeispiele** – [potize.md](../.claude/skills/evido/reference/potize.md),
   [pripady.md](../.claude/skills/evido/reference/pripady.md), [kosti.md](../.claude/skills/evido/reference/kosti.md).
   Wann schickt Evido die Person zur Ärztin oder zum Arzt, und ist das früh genug?
8. **Aufnahmegespräch** – [rozhovor.md](../.claude/skills/evido/reference/rozhovor.md). Sind die Fragen für Laien
   angemessen, und fehlt etwas Wichtiges?
9. **Mythen-Spiel** – [kviz.json](../.claude/skills/evido/web_assets/hra/kviz.json) (55 Aussagen mit Quellen). Ist jedes
   Urteil korrekt und fair formuliert?

Um die App ohne Installation zu sehen, schauen Sie sich die Bildschirmfotos im
[README](../README.de.md#so-sieht-es-aus) an (eine erfundene Demo-Person, keine echten Daten; tschechische Oberfläche).

## Wie Sie es melden

- **[Formular für die ärztliche Prüfung](https://github.com/MiroTheNut/evido-health-skill/issues/new?template=medical-review.yml)**
  auf GitHub – ein Befund pro Formular lässt sich am besten bearbeiten. Das Formular ist öffentlich und auf Englisch und Tschechisch;
  Sie können es auf Deutsch ausfüllen. Geben Sie niemals Patientendaten an.
- Kein GitHub-Konto? Kommentieren Sie dort, wo Sie auf das Projekt gestoßen sind, oder kontaktieren Sie den Autor über
  GitHub.

Korrekturen werden mit der von Ihnen genannten Quelle in den Skill übernommen. Der Autor entscheidet, was geändert wird,
und trägt dafür die Verantwortung; durch Ihre Prüfung werden Sie weder für die Software noch für ihre Nutzung durch
andere verantwortlich.
