# Evido – Meine Gesundheit

🇬🇧 [English](README.md) · 🇨🇿 [Česky](README.cs.md) · 🇸🇰 [Slovensky](README.sk.md) · 🇩🇪 **Deutsch**

![Evido – alle Ihre Gesundheitsunterlagen an einem Ort. Ein Skill für Claude Code: 3D-Körperkarte, LDL-Cholesterin-Verlauf, Gesundheitsübersicht und das Feld „Entdecken“](docs/img/banner.png)

**Alle Ihre Gesundheitsunterlagen an einem Ort – geführt von einem Gesundheitsassistenten, der sich auf belegte Quellen
stützt.** Arztberichte, Laborwerte, Medikamente, Impfungen und Vorsorge liegen in einer Sammlung auf Ihrem Computer.
Schicken Sie ihm einen Arztbericht, Ihre Blutwerte oder ein Foto einer Medikamentenpackung: Er legt alles in Ihren
Unterlagen ab, erklärt es verständlich, rechnet die Dosen Ihrer Nahrungsergänzungsmittel zusammen, sucht bekannte
Wechselwirkungen von Medikamenten in geprüften Quellen, erinnert Sie an die Vorsorge, auf die Sie Anspruch haben, und
bereitet Fragen an Ihre Ärztin oder Ihren Arzt vor. Aus all dem entsteht eine übersichtliche App für Computer und Handy.

Um mit Claude zu sprechen, brauchen Sie einen **Computer**; das Handy ist optional und dient nur zum Ansehen der App.

> [!IMPORTANT]
> **Deutsch ist im Beta-Test.** Die deutsche Oberfläche und die Regeln für Deutschland wurden mit Hilfe von KI
> übersetzt bzw. erstellt und noch nicht von Muttersprachlerinnen und Muttersprachlern geprüft. Die deutschen
> Inhalte (Vorsorgeregeln nach G-BA und STIKO) hat noch keine Ärztin und kein Arzt in Deutschland geprüft.
> Rückmeldungen sind sehr willkommen: über das [Formular für Rückmeldungen](https://github.com/MiroTheNut/evido-health-skill/issues/new/choose)
> oder – für Fachleute – über die [ärztliche Prüfung](docs/medical-review.de.md).

**Evido ersetzt weder Ihre Ärztin oder Ihren Arzt noch Ihre Apotheke oder andere Gesundheitsfachleute** (Pflegekräfte,
Physiotherapie, Ernährungsberatung, Psychotherapie und andere). Es bringt Ordnung in Ihre Unterlagen und bereitet
Informationen und Fragen für diese Fachleute vor. Zu jedem Rat werden die Quelle und die Evidenzstärke angezeigt; was
nicht durch eine Quelle belegt ist, ist als „KI-Einschätzung“ gekennzeichnet. **Im Notfall:** in Deutschland
**112** (Notruf), außerhalb der Sprechzeiten der ärztliche Bereitschaftsdienst **116117**; in seelischen Krisen die
TelefonSeelsorge **0800 111 0 111**, **0800 111 0 222** oder **116 123** (kostenlos, rund um die Uhr). In der EU gilt
112, im Vereinigten Königreich 999, in den USA 911.

### Wofür Evido gedacht ist
Evido ist ein **Werkzeug für Information und Ordnung** für eine erwachsene Person, die ihre eigenen
Gesundheitsunterlagen verstehen und im Blick behalten möchte – zur Information und persönlichen Dokumentation. Es ist
**kein Medizinprodukt**: Es stellt keine Diagnosen, empfiehlt oder ändert keine Behandlung einer Erkrankung, entscheidet
nicht über Medikamente und ist weder für Notfälle noch für die Überwachung einer Krankheit gedacht. Allgemeine
Ratschläge (z. B. zu Bewegung, Ernährung oder Vorsorge) stammen aus veröffentlichten Leitlinien und sind keine
individuelle ärztliche Beratung. Scores und Simulationen (z. B. das Herz-Kreislauf-Risiko) sind Schätzungen für
Bevölkerungsgruppen aus veröffentlichten Modellen und dienen dem Verständnis – sie sind keine Vorhersage für Sie. Die
Suche nach Wechselwirkungen kann etwas übersehen; fragen Sie immer Ihre Ärztin, Ihren Arzt oder Ihre Apotheke.
Entscheidungen über Ihre Gesundheit treffen Sie gemeinsam mit Ihrer Ärztin oder Ihrem Arzt.

**Die medizinischen Inhalte wurden noch nicht ärztlich geprüft.** Jede Empfehlung muss eine Leitlinie oder Studie
nennen, eine fachliche Prüfung fehlt aber noch – siehe [Ärztliche Prüfung](#ärztliche-prüfung--mitarbeit-gesucht).

**Vor allem für Tschechien gebaut, Deutschland im Beta-Test:** Die Demo und die ersten fertigen Vorsorgeregeln stammen
aus Tschechien; für Deutschland gibt es eigene Vorsorgeregeln, Notrufnummern und Laboreinheiten im Beta-Test, und die
Oberfläche der App gibt es auch auf Deutsch und Englisch (Beta). Claude spricht Ihre Sprache und kann die Regeln
anderer Länder nachschlagen, rechnen Sie dort aber mit mehr Handarbeit.

## So sieht es aus

Die Bildschirmfotos zeigen die **tschechische Oberfläche** mit einer **erfundenen Demo-Person**; auf Deutsch sieht die
App gleich aus, nur mit deutschen Texten.

| | |
|---|---|
| ![Laborwerte mit Verlaufsgrafiken und Referenzbereichen](docs/img/laborator.png) | ![Seite Diagnosen mit der 3D-Körperkarte (eigene Unterlagen des Autors)](docs/img/mapa.png) |
| **Laborwerte** – Verläufe für den gewählten Zeitraum, Referenzbereiche und die Einschätzung, ob eine Veränderung wahrscheinlich echt ist oder nur normale Schwankung | **Körperkarte in 3D** – wo im Körper Ihre Einträge hingehören; angezeigt werden nur Organe mit einem Eintrag |
| ![Simulation Herz und Gefäße](docs/img/simulace.png) | ![Blatt für den Arztbesuch](docs/img/navsteva.png) |
| **„Was wäre, wenn“-Simulationen** – die Schätzung eines veröffentlichten Modells, wie hoch das 10-Jahres-Risiko für Herzinfarkt und Schlaganfall bei Menschen mit Werten wie Ihren ist und welche Änderungen es senken | **Für den Arztbesuch** – Fragen, Beschwerden, Medikamente und Ergebnisse auf einem druckbaren Blatt |
| <img src="docs/img/hra.png" width="280" alt="Gesundheitsspiel auf dem Handy (tschechische Oberfläche)"> | <img src="docs/img/telefon.png" width="280" alt="Übersicht auf dem Handy"> |
| **Spiele** – spielerisch Gesundheitsbehauptungen prüfen, am Computer oder auf dem Handy; auf Deutsch gibt es das Quiz und „Wahr oder falsch?“ (das abgebildete Spiel mit tschechischen Lebensmittelportionen wird auf Deutsch nicht angeboten) | **Auf dem Handy** – dieselbe App, nur zum Ansehen |

![Aus der Forschung: eine Gesundheitsbehauptung, geprüft anhand von Studien](docs/img/myty.png)
**Aus der Forschung** – neue Studien zu Ihren Themen und Gesundheitsbehauptungen aus Podcasts oder Videos, geprüft anhand von Studien: was die Studien sagen, wer die Behauptung aufstellt und ob ein belegtes finanzielles Interesse besteht, mit offenen Quellen. Suche und Filter nach Art und Thema.

![Chat mit Claude in der App am Computer](docs/img/chat.png)
**Claude direkt in der App fragen** – wenn die App auf Ihrem Computer läuft (über Claude Code oder per Doppelklick auf `Evido.bat` / `Evido.command`), beantwortet ein Chatfenster Fragen aus Ihren eigenen Unterlagen, kann neue Angaben speichern und bietet anklickbare Vorschläge. Nicht in der Handy-Version.

![Schritte, Schlaf und Ruhepuls von iPhone und Uhr als Monatsdiagramme](docs/img/hodinky.png)
**Uhr und Handy** – exportieren Sie Ihre Daten aus der Health-App auf dem iPhone und geben Sie das ZIP Claude: Schritte, Schlaf, Ruhepuls, Herzfrequenzvariabilität und VO2max als 30-Tage-Durchschnitte und Monatsdiagramme des letzten Jahres. Gelesen wird auf Ihrem Computer, gespeichert werden nur Tageswerte. (Erfundene Daten, tschechische Oberfläche.)

![Kontrolle der geschwärzten Kopie eines Arztbefunds, bevor Claude sie sieht](docs/img/kontrola.png)
**Befund hochladen, zuerst prüfen** – ziehen Sie ein Foto oder PDF in den Chat: Persönliche Angaben werden auf Ihrem Computer geschwärzt, Sie prüfen jede Seite (und können von Hand nachschwärzen), erst dann liest Claude die Kopie. Das Original bleibt in Ihrem Ordner; die Befundseite zeigt dann die Kopie, das Original ist einen Klick entfernt. (Erfundener Befund, tschechische Oberfläche.)


Die Demo-Person ist erfunden (Testdaten in `.claude/skills/evido/tests/ukazka/`). Einzige Ausnahme ist die **Seite
Diagnosen mit der 3D-Körperkarte**: Sie stammt aus den eigenen Unterlagen des Autors, mit dessen Einverständnis (nur
Körperbereiche und Anzahlen – keine Diagnosenamen oder Daten).

## Was Sie brauchen
- Einen Computer mit Windows, macOS oder Linux und **Python 3.10 oder neuer**. Getestet unter Windows 11; macOS und
  Linux sollten funktionieren – Rückmeldungen willkommen.
- Ein kostenpflichtiges [Claude](https://claude.com/pricing)-Abonnement mit Claude Code (dem Assistenten, mit dem Sie
  sprechen) – **Claude Pro genügt**. Der kostenlose Claude-Tarif enthält Claude Code nicht; statt eines Abos können Sie nach
  Verbrauch über ein Claude-Console-Konto (API) zahlen (geprüft im Dezember 2026, aktuelle Preise unter dem Link).
- Etwa 20 Minuten für die Installation. Programmieren müssen Sie nicht – alles läuft über normale Sätze, die Sie
  eintippen. Programme installieren ist nicht Ihr Ding? Jemand mit mehr Erfahrung kann die Installation für Sie
  übernehmen (etwa 20 Minuten); danach tippen Sie nur noch.
- Nur für den optionalen Zugriff vom Handy: ein kostenloses Cloudflare-Konto und Node.js (Claude führt Sie durch,
  siehe unten).

**Wie viel Ihres Abonnements es verbraucht (gemessen im Dezember 2026, Claude Opus 5.5):** Der Schnellstart – von
„let's start“ über Sprache, Einwilligung, Ihr Ziel und fünf Fragen bis zur ersten Einschätzung und Ihrer App – dauerte
7 Nachrichten und etwa 45 Modellaufrufe. Das sind rund **4,7 Millionen Eingabe-Tokens (etwa 98 % aus dem Cache erneut
gelesen, was günstig ist) und 26.000 Ausgabe-Tokens**, also etwa **2,3 USD zu API-Preisen**. Mit einem Pro- oder
Max-Abo zählt das einfach zu Ihren Nutzungslimits und passt bequem in eine Sitzung. Alltägliche Fragen danach sind viel
kleiner: Die erste Nachricht eines Gesprächs lädt etwa 25.000–30.000 Tokens, und das Erstellen der App selbst kostet
fast nichts, weil es in Python auf Ihrem Computer läuft. Mehr verbraucht das Lesen eines langen Arztberichts oder das
vollständige Aufnahmegespräch.

**Unbekannte Begriffe, je ein Satz:** *Python* ist ein kostenloses Programm, in dem die Hilfswerkzeuge von Evido
laufen. *VS Code* ist ein kostenloser Editor, in dem Sie mit Claude chatten. *Claude Code* ist die Version von Claude,
die mit Dateien auf Ihrem Computer arbeiten kann. *GitHub* ist die Website, auf der Evido veröffentlicht ist. Ein *ZIP*
ist eine einzelne gepackte Datei, die einen ganzen Ordner enthält. Ein *Befehl* ist eine Anweisung, die Claude auf
Ihrem Computer ausführt (die eigenen Werkzeuge von Evido sind vorab erlaubt, alles andere erlauben Sie selbst).

## Installation Schritt für Schritt
1. **Python 3.10 oder neuer** (Hilfswerkzeuge): Laden Sie es von [python.org](https://www.python.org/downloads/)
   herunter und installieren Sie es. Unter Windows bei der Installation **„Add python.exe to PATH“ anhaken** (öffnet
   der Befehl `python` den Microsoft Store, schalten Sie in den Windows-Einstellungen die „App-Ausführungsaliase“ für
   Python aus). Unter macOS und Linux heißt der Befehl meist `python3` – Claude weiß das. Installieren Sie Python unter
   macOS von python.org, auch wenn das System eine eigene Version anbietet; zur Kontrolle im Terminal
   `python3 --version` eingeben (es sollte 3.10 oder höher erscheinen).
2. **VS Code** (das Programm, in dem Sie mit Claude sprechen): von
   [code.visualstudio.com](https://code.visualstudio.com/) herunterladen und installieren.
3. **Erweiterung Claude Code:** Klicken Sie in VS Code links auf das Symbol „Erweiterungen“ (vier Quadrate), suchen Sie
   „Claude Code“, klicken Sie auf „Installieren“ und melden Sie sich mit Ihrem Claude-Konto an. *Sie sollten das
   Claude-Symbol in VS Code und nach der Anmeldung ein Eingabefeld sehen.*
4. **Evido:** Klicken Sie auf der GitHub-Seite des Projekts (https://github.com/MiroTheNut/evido-health-skill) auf
   die grüne Schaltfläche **Code → Download ZIP**. Entpacken Sie die Datei in einen Ordner, den Sie behalten
   (z. B. Dokumente/Evido).
5. Wählen Sie in VS Code **Datei → Ordner öffnen…** und den entpackten Ordner. Fragt VS Code, ob Sie dem Ordner
   vertrauen, bestätigen Sie.
6. Öffnen Sie das Claude-Feld (Claude-Symbol oben rechts oder in der linken Leiste) und tippen Sie
   **„Installiere die Bibliotheken für Evido“**. Claude erledigt das für Sie (antworten Sie „Ja“, wenn es fragt, ob
   es Befehle ausführen darf). *Sie sollten sehen, dass Claude die Installation der Bibliotheken meldet.*
7. Tippen Sie **„let's start“** (oder „Lass uns anfangen“). *Sie sollten sehen, dass Claude Ihren Ordner
   `personal-data/` anlegt und fragt, in welcher Sprache Sie sprechen möchten.*

Lieber das Terminal? Claude Code gibt es auch als Kommandozeilenprogramm (CLI): Öffnen Sie im Evido-Ordner ein
Terminal, starten Sie `claude` und tippen Sie dieselben Sätze.

**Ohne VS Code – nur die App mit Chat:** Installieren Sie Python (Schritt 1) und Claude Code als
Kommandozeilenprogramm ([claude.com/claude-code](https://claude.com/claude-code)), melden Sie sich einmal mit dem
Befehl `claude` im Terminal an und doppelklicken Sie dann im Evido-Ordner auf **`Evido.bat`** (Windows) oder
**`Evido.command`** (macOS; unter Linux `./Evido.command`). Es bietet die Installation der Bibliotheken an, legt den
Ordner `personal-data/` an, erstellt Ihre App und öffnet sie im Browser – klicken Sie dort auf „Chat“, und der
Chat führt durch das Erstgespräch. Lassen Sie das schwarze Fenster während der Arbeit offen. Der Chat erledigt die Grundlagen –
Fragen, Erklärungen, Einträge in Ihre Daten, Befunde verarbeiten. Namensschwärzung, Handy-Kopie oder Backups
richten Sie weiterhin in Claude Code ein.

**Rückfragen zu Befehlen:** Die eigenen Werkzeuge von Evido (`python -I -X utf8 .claude/skills/evido/tools/…`) sind in
der Projektdatei `.claude/settings.json` vorab erlaubt, Claude führt sie also ohne Nachfrage aus. Bei allem anderen
fragt Claude vorher. Wenn Ihnen ein Befehl unbekannt vorkommt, etwas löscht oder Daten ins Internet sendet, antworten
Sie „Nein“ und fragen Sie Claude, was er tut. **Einfache Regel: Wenn Sie unsicher sind, fragen Sie „Was macht dieser
Befehl?“, bevor Sie ihn erlauben.**

## So funktioniert es
- **Der Start (10 Minuten):** Claude fragt, welche Sprache Sie möchten und wo Sie leben, erklärt, wie mit Ihren Daten
  umgegangen wird, und fragt, **woran Sie arbeiten möchten** – Vorsorge, Gewicht, Fitness, Medikamente und
  Nahrungsergänzung, eine bestimmte Beschwerde oder eine Erkrankung, wegen der Sie behandelt werden. Nach fünf Fragen
  bekommen Sie den ersten Rat und Ihre App.
- **Dann Schritt für Schritt:** Ergänzen Sie Arztberichte, Ergebnisse und Medikamente (Fotos oder PDFs genügen), und
  Claude fragt nach dem Rest. Nichts ist Pflicht; jede Frage können Sie überspringen.
- **Die App öffnen** Sie mit dem Satz „Öffne die Web-App“. Sie läuft nur auf Ihrem Computer.
- **Zugriff vom Handy (experimentell):** Sagen Sie „Ich möchte es auf dem Handy“, und Claude richtet es Schritt für
  Schritt ein. Eine Kopie der App **mit Ihren Daten** wird dann in **Ihr eigenes Cloudflare-Konto** hochgeladen, hinter
  einer Cloudflare-Access-Anmeldung (Ihre E-Mail-Adresse und ein Einmalcode); nur Sie können sich anmelden. Empfohlen:
  Verschlüsseln Sie die Kopie mit einem eigenen Passwort, dann speichert Cloudflare nur unlesbare Daten. Auf dem Handy gibt es dann zwei Schritte: Die Cloudflare-Anmeldung
  (E-Mail und Code) prüft, dass Sie es sind, und Ihr Passwort entsperrt die Daten – nur einmal pro Gerät. Warum beides:
  Die Anmeldung hält Fremde fern, aber ohne Ihr Passwort könnte Cloudflare selbst die Kopie lesen. Lassen Sie
  diesen Schritt weg, wenn alles auf Ihrem Computer bleiben soll.
- **Vom Handy aus mit Claude chatten (Remote Control):** Die Handy-App oben dient zum Ansehen. Um vom Telefon aus mit
  Evido zu *sprechen* – einen Bericht hinzufügen, etwas fragen –, starten Sie im Evido-Ordner in einem Terminal
  `claude remote-control`, lassen es laufen und öffnen die Sitzung in der Claude-App auf dem Handy. Alles läuft
  weiterhin auf Ihrem Computer (er muss eingeschaltet bleiben), und nichts wird zu Cloudflare hochgeladen. Dafür
  brauchen Sie Claude Code im Terminal und mindestens ein Pro-Abo; siehe die
  [Dokumentation zu Remote Control](https://code.claude.com/docs/en/remote-control.md). Auf dem Handy noch nicht
  getestet – Rückmeldungen willkommen.
- **Lieber eine App als VS Code?** Die Claude-Desktop-App (Windows, macOS) hat einen Reiter **Code**, der mit einem
  lokalen Ordner arbeitet: Öffnen Sie dort den Evido-Ordner und tippen Sie dieselben Sätze
  ([Dokumentation](https://code.claude.com/docs/en/desktop.md)).
- **Evido als Projekt in der Claude-App (nur lesen, ohne Computer):** Sagen Sie „Ich möchte Evido in der Claude-App“.
  Claude bereitet zwei Dateien vor, die Sie selbst hochladen: den Skill (ohne persönliche Daten) und einen Schnappschuss
  Ihrer Daten, dazu eine Anleitung für ein Projekt in der Claude-App (Web, Handy, Desktop). Dort können Sie Fragen
  stellen und Videos oder Artikel zur Prüfung schicken, auch wenn Ihr Computer aus ist, aber es wird nichts
  gespeichert: Claude fasst zusammen, was festgehalten werden sollte, und Sie fügen es zu Hause in Claude Code ein. Mit
  dem Hochladen des Schnappschusses werden Ihre Gesundheitsdaten in Ihrem Claude-Konto gespeichert – Ihre
  Entscheidung; ein privates Konto ist besser als ein dienstliches. In claude.ai müssen Skills und Codeausführung
  aktiviert sein.
- **Chat in der lokalen App:** Wenn die App über Claude Code auf Ihrem Computer läuft, können Sie über die Schaltfläche
  **Chat** unten rechts direkt auf der Seite mit Evido chatten (Prototyp; nicht in der Handy-Version). Weil er nie um Erlaubnis fragt, darf er nur Ihren
  persönlichen Ordner und den Skill lesen und Seiten nur von geprüften Gesundheitsquellen laden (PubMed, WHO, NICE
  u. Ä.); einen anderen Link, etwa einen Artikel, geben Sie Claude in Claude Code.

### Was Sie Claude sagen können

| Situation | Tippen Sie |
|---|---|
| Sie waren beim Arzt | „Ich war beim Arzt, hier ist der Bericht“ + Foto oder PDF |
| Blutwerte sind da | „Hier sind meine Laborwerte“ + Foto |
| Etwas macht Ihnen zu schaffen | „Ich habe Sodbrennen“, „mein Rücken tut seit einer Woche weh“ |
| Sie haben etwas gemessen | „Blutdruck 128/82, Gewicht 72 kg“ |
| Ein neues Medikament oder Nahrungsergänzungsmittel | „Ich nehme seit Kurzem …“ + Foto der Packung |
| Arzttermin steht an | „Bereite mir ein Blatt für den Arztbesuch vor“ |
| Evido ohne Ihren Computer | „Ich möchte Evido in der Claude-App“ |
| Vorsorge | „Wie steht es um meine Vorsorge?“ |
| Ernährung, Abnehmen | „Ich möchte abnehmen“, „Wie viel sollte ich essen?“ |

## Was es kann
- **Übersicht:** wie es Ihnen auf einen Blick geht, ein Kasten „Achtung – mit Ärztin/Arzt besprechen“ (z. B. eine
  riskante Medikamentenkombination, ein sehr ungewöhnlicher Wert oder eine Beschwerde, die zu lange anhält), Ihre
  nächsten Aufgaben und eine 3D-Karte Ihres Körpers.
- **Arztberichte und Laborwerte:** Abschrift und Erklärung von Berichten (auch von Fotos), Laborwerte mit Verläufen für
  den gewählten Zeitraum und einer Zusammenfassung in einem Satz, Warnungen bei sehr ungewöhnlichen Werten. Deutsche
  Laboreinheiten wie mg/dl (Glukose, Cholesterin, Kreatinin) und g/dl (Hämoglobin) werden verstanden.
  Urin-Teststreifen für zu Hause (URS-14 u. Ä.): Ergebnis eingeben oder aus einem Foto neben der Farbskala ablesen
  lassen, auch im Chatfenster (Testversion).
- **Arznei & Ergänzungen** (Medikamente und Nahrungsergänzungsmittel): Einnahmeplan, Gesamtdosen im Vergleich zu sicheren Höchstmengen, bekannte
  Wechselwirkungen, die beim Hinzufügen eines Medikaments oder auf Nachfrage in geprüften Quellen gesucht werden
  (z. B. ein Blutverdünner zusammen mit Ginkgo oder Ibuprofen; der in Deutschland verbreitete Blutverdünner
  Marcumar (Phenprocoumon) wird erkannt) – ersetzt nicht Ihre Apotheke.
- **Impfungen und Vorsorge:** was Ihre Krankenkasse bezahlt und wann – was Sie schon erledigt haben, was jetzt ansteht,
  was in den nächsten fünf Jahren und später je nach Alter kommt, dazu Selbstuntersuchungen; Plan und Kalender. Für
  Deutschland (Beta) gibt es fertige Regeln für die gesetzliche Krankenversicherung (GKV) nach den Richtlinien des
  G-BA und den Empfehlungen der STIKO, unter anderem:
  - Gesundheits-Check-up beim Hausarzt: einmal zwischen 18 und 34, ab 35 alle 3 Jahre
  - Hautkrebs-Früherkennung ab 35 (alle 2 Jahre)
  - Darmkrebs-Früherkennung ab 50 (Stuhltest oder Darmspiegelung)
  - Mammographie-Screening von 50 bis 75 (alle 2 Jahre)
  - Gebärmutterhalskrebs-Früherkennung ab 20
  - Impfungen nach STIKO (z. B. Tetanus/Diphtherie/Keuchhusten, Grippe, Pneumokokken, Gürtelrose)

  Für Tschechien gibt es eigene fertige Regeln; in anderen Ländern schlägt Claude die Regeln nach.
- **Beschwerden:** kurze Zusammenfassung und Verlauf, Warnzeichen, auf die Sie achten sollten (immer mit dem Rat, zur
  Ärztin oder zum Arzt zu gehen), Tipps zur Selbsthilfe aus Leitlinien, Fragen an die Ärztin / den Arzt und ein Hinweis
  „Zeit für einen Arztbesuch“, wenn eine Beschwerde länger dauert als sie sollte.
- **Ärztin und Arzt:** ein Notfallausweis für den Rettungsdienst und neue Ärztinnen und Ärzte, ein druckbares Blatt für
  den Arztbesuch.
- **Daten von Uhr und Handy (Health auf dem iPhone):** exportieren Sie alle Daten aus der Health-App und geben Sie das
  ZIP Claude – Schritte, Schlaf, Ruhepuls, Herzfrequenzvariabilität und VO2max erscheinen als Monatsdiagramme unter
  Lebensstil. Gelesen wird auf Ihrem Computer, gespeichert werden nur Tageswerte (GPS-Routen und EKGs werden nicht
  gelesen). Android noch nicht.
- **Suche** in allen Ihren Unterlagen, mit hervorgehobenen Treffern.
- **Extras:** Ernährungsgrundsätze und wie viel Sie essen sollten, „Was wäre, wenn“-Simulationen, Spiele (auf Deutsch:
  Quiz und „Wahr oder falsch?“), Aus der Forschung (neue Studien und anhand von Studien geprüfte
  Gesundheitsbehauptungen).

## Wo Ihre Daten liegen und wer sie liest
- **Gesundheitsdaten sind etwas sehr Persönliches.** Sie gehören zum Sensibelsten, was es über Sie gibt – was Sie
  davon Claude anvertrauen, ist Ihre Entscheidung und Ihr Risiko. Lesen Sie diesen Abschnitt ganz, bevor Sie beginnen.
- **Ehrlich vorweg:** Die Dateien bleiben bei Ihnen, aber alles, was Claude liest (Berichte, Werte, Ihr Gespräch),
  wird zur Verarbeitung an die Server von Anthropic in den USA geschickt. Vollständige Privatsphäre ist das also nicht –
  entscheiden Sie mit diesem Wissen (Details unten).
- Alles Persönliche liegt im Ordner `personal-data/` auf Ihrem Computer. Es wird **nie** an das Projekt auf GitHub
  **gesendet**. Evido hat **keinen Server und keine Benutzerdatenbank** – der Autor sieht Ihre Daten nie, es gibt also
  nichts, was zentral abfließen könnte. Geschützt werden sie durch Ihren Computer: Verwenden Sie ein Anmeldepasswort und
  schalten Sie die Festplattenverschlüsselung ein (BitLocker unter Windows, FileVault auf dem Mac); Claude erinnert Sie
  daran.
- Was Claude liest, wird von Anthropic verarbeitet (wie bei jeder Cloud-KI). Der Skill erklärt das zuerst und bittet
  um Ihre Einwilligung. Ob Ihre Chats zum Training der Modelle von Anthropic verwendet werden dürfen, entscheiden Sie:
  Prüfen Sie die Einstellung „Model Improvement“ in den Datenschutzeinstellungen von Claude
  ([so funktioniert es](https://privacy.claude.com/en/articles/10023580-is-my-data-used-for-model-training)).
  Anthropic verarbeitet die Daten außerhalb der EU (überwiegend in den USA) nach eigenen Bedingungen – lesen Sie diese,
  bevor Sie sich entscheiden, besonders bei Gesundheitsdaten. Bei einem dienstlichen Konto steuert die Administration
  Ihrer Organisation diese Einstellungen; für Gesundheitsdaten ist ein privates Konto besser.
- **Soll Claude weniger sehen?** Anonymisieren Sie Dokumente, bevor Sie sie Claude geben: Schwärzen oder schneiden Sie
  Namen, Adresse, Versichertennummer und den Praxisstempel weg (auf Papier vor dem Scannen mit einem Stift, in einem PDF
  oder Foto mit einem beliebigen Bearbeitungsprogramm). Evido funktioniert ohne diese Angaben genauso. Den
  medizinischen Inhalt selbst (Diagnosen, Ergebnisse, Medikamente) muss es aber lesen, sonst gibt es nichts
  auszuwerten. **Schwärzen ist aber keine Anonymität:** Anthropic weiß, von welchem Konto die Dokumente kommen, und die
  Kombination aus Diagnosen, Medikamenten und Untersuchungsdaten kann eine Person auch ohne Namen erkennbar machen.
  Schwärzen entfernt nur zusätzliche Angaben.
  **PDFs mit Text werden automatisch geschwärzt:** Bevor Claude ein solches PDF liest, verdeckt `pdf_text.py` auf
  Ihrem Computer Versichertennummer, Telefonnummern, E-Mail-Adressen, Kontonummern (IBAN) und Adressen – nach einer
  einmaligen Einrichtung, die Sie selbst im Terminal starten (`zacernit.py nastavit`, gespeichert werden nur gesalzene
  Hashes), auch Ihren Namen und Ihre Wohnadresse. **Fotos und Scans** lassen sich ebenfalls schwärzen, wenn Sie das kostenlose
  lokale Texterkennungsprogramm Tesseract installieren: Speichern Sie sie im Ordner `dokumenty/`, statt sie in den Chat
  einzufügen, und Claude erstellt eine Kopie mit schwarzen Balken. Prüfen Sie diese Kopie selbst, bevor Claude sie
  liest – die Texterkennung kann einen Stempel, Handschrift oder eine schlecht lesbare Zeile übersehen.
- Wenn Sie den Zugriff vom Handy einschalten, liegt eine Kopie der App mit Ihren Daten in Ihrem eigenen
  Cloudflare-Konto (siehe oben). Anmeldung und Fingerabdruck-Sperre bestimmen, **wer hineinkommt**. **Schalten Sie die
  Verschlüsselung mit einem eigenen Passwort ein** (Claude bietet sie an; Sie geben das Passwort selbst in einem
  Terminal ein), dann wird die Kopie vor dem Hochladen verschlüsselt – Cloudflare speichert nur unlesbare Daten, und
  Ihr Handy entschlüsselt sie, nachdem Sie das Passwort einmal eingegeben haben. Ohne diese Verschlüsselung ist die
  Kopie nicht mit einem eigenen Passwort geschützt.
- **Sensible Einträge bleiben auf Ihrem Computer:** Eine Diagnose, ein Befund oder ein Eintrag zur Familienanamnese,
  den Sie als sensibel markieren (z. B. Psychiatrie oder Genetik – Claude fragt nach), kommt nicht in die Handy-Kopie
  und nicht auf den Notfallausweis. Claude liest ihn weiterhin.
- Ausweisnummern, Versichertennummern und Passwörter werden nie gespeichert.
- **Datensicherung:** Zu Beginn vereinbart Claude mit Ihnen eine Sicherung (Ordnersynchronisation über Google Drive /
  OneDrive oder ein verschlüsseltes Archiv). Ohne Sicherung verlieren Sie Ihre Daten, wenn Sie Ihren Computer
  verlieren.

## Aktualisieren und Löschen
- **Evido meldet Updates:** zu Beginn eines Gesprächs, höchstens einmal pro Woche, fragt Evido bei GitHub die Nummer
  der neuesten Version ab. Nichts über Sie wird gesendet – GitHub sieht nur Ihre Internetadresse. Gibt es eine neuere
  Version, sagt Claude es Ihnen und bietet das Update an. Nicht gewünscht? Sagen Sie Claude „keine Updates prüfen“.
- **Neue Version:** Ihre Daten liegen nur in `personal-data/`. Laden Sie das neue ZIP herunter, entpacken Sie es in
  einen **neuen** Ordner, **verschieben** Sie dann den Ordner `personal-data/` aus dem alten in den neuen Ordner und
  öffnen Sie den neuen Ordner in VS Code. Behalten Sie den alten Ordner, bis Sie geprüft haben, dass alles
  funktioniert. (Mit git: `git pull` – Ihre Daten sind nicht im Repository und bleiben unberührt.) Was sich geändert
  hat, steht im [Änderungsprotokoll](.claude/skills/evido/CHANGELOG.md) (auf Englisch).
- **Alles löschen:** Löschen Sie den Evido-Ordner (samt `personal-data/`), seine Sicherungskopie und – falls Sie den
  Zugriff vom Handy eingerichtet haben – das Projekt in Ihrem Cloudflare-Konto.

## Sprachen und Länder
- Der Assistent spricht und schreibt in Ihrer Sprache. Inhalte, die er verfasst (Empfehlungen, Abschriften,
  Ernährungsgrundsätze), bleiben in dieser Sprache – nichts wird automatisch übersetzt.
- Die Oberfläche der App gibt es auf **Tschechisch**, **Slowakisch**, **Englisch** und **Deutsch** (Slowakisch, Englisch und Deutsch im Beta-Test –
  mit Hilfe von KI übersetzt und noch nicht von Muttersprachlerinnen und Muttersprachlern geprüft). Der Untertitel des
  Logos („Meine Gesundheit“) folgt Ihrer Sprache. Für eine andere Sprache bietet Claude an, die Oberfläche zu
  übersetzen (nach Aktualisierungen des Skills muss die Übersetzung eventuell ergänzt werden).
- **Länder:** Fertige Vorsorgeregeln, Notrufnummern und Einheiten gibt es für **Tschechien** und im Beta-Test für
  **die Slowakei** und **Deutschland** (gesetzliche Krankenversicherung – Regeln von G-BA und STIKO; deutsche Laboreinheiten mg/dl werden
  verstanden). Für andere Länder schlägt Claude die örtlichen Regeln für Sie nach.
- Die internen Anweisungen des Skills sind auf Tschechisch geschrieben; Claude befolgt sie in jeder Sprache.

## Häufige Fragen
- **Was kostet es?** Evido ist kostenlos. Sie zahlen nur Claude: einen Pro-Tarif oder höher oder API-Guthaben nach Verbrauch – der
  kostenlose Tarif enthält Claude Code nicht.
- **Kann es sich irren?** Ja. Claude kann einen Bericht falsch lesen oder eine Wechselwirkung übersehen, und Leitlinien
  ändern sich. Deshalb zeigt jeder Rat seine Quelle, Annahmen sind als „KI-Einschätzung“ gekennzeichnet, und an
  Medikamenten ändert sich nichts ohne Ihre Ärztin oder Ihren Arzt. Prüfen Sie alles Wichtige mit Ihrer Ärztin, Ihrem
  Arzt oder Ihrer Apotheke.
- **Was, wenn ich aufhöre?** Ihre Daten bleiben als normale Dateien (JSON, PDF) in Ihrem Ordner. Die App funktioniert
  ohne Claude weiter; sie wird nur nicht mehr aktualisiert.
- **Funktioniert es in Deutschland?** Ja, im Beta-Test: Oberfläche auf Deutsch, Vorsorgeregeln der GKV, deutsche
  Notrufnummern und Laboreinheiten. Die Demo-Daten und einige Spiele sind tschechisch, und die deutschen Inhalte sind
  noch nicht ärztlich geprüft – gleichen Sie Ergebnisse mit Ihrer Ärztin oder Ihrem Arzt ab. Für Österreich, die
  Schweiz und andere Länder muss Claude die Regeln Ihres Landes nachschlagen, und die Herz-Risiko-Scores müssen der
  Risikoregion Ihres Landes zugeordnet werden; rechnen Sie mit mehr Handarbeit.

## Rückmeldungen
Einen Fehler gefunden oder eine Idee? Sagen Sie Claude „Bereite einen Bericht für den Autor von Evido vor“. Claude
schreibt einen kurzen Bericht ohne Ihre persönlichen Daten, zeigt ihn Ihnen und speichert ihn als Datei. Sie senden ihn
selbst über das [Formular auf GitHub](https://github.com/MiroTheNut/evido-health-skill/issues/new/choose) (Meldungen
sind öffentlich, deshalb lässt das Formular Sie bestätigen, dass keine persönlichen oder Gesundheitsdaten enthalten
sind). Die gleiche Anleitung finden Sie in der App: Fußzeile → „Fehler melden“. Wenn Sie Bildschirmfotos anhängen,
schneiden Sie vorher alles Persönliche weg oder decken es ab. Claude sendet nie etwas von sich aus.
Sicherheitsprobleme oder versehentlich veröffentlichte persönliche Daten: siehe [SECURITY.md](SECURITY.md) (auf
Englisch).

## Ärztliche Prüfung – Mitarbeit gesucht
Sind Sie Ärztin oder Arzt, Apothekerin oder Apotheker, Pflegefachkraft oder in einem anderen Gesundheitsberuf tätig?
Die technische Seite von Evido ist getestet, die medizinischen Inhalte – Sicherheitsregeln, die Vorsorgeregeln für
Deutschland und Tschechien, Risikorechner, das Mythen-Spiel – sollte aber jemand vom Fach prüfen, statt sie der KI zu
überlassen. Schon ein Bereich oder eine einzelne Regel hilft, eine Installation ist nicht nötig:
**[was zu prüfen ist und wie Sie es melden](docs/medical-review.de.md)**.

## Für Fortgeschrittene
- **OpenAI Codex oder Google Antigravity statt Claude Code:** beide lesen `AGENTS.md` und den Skill in `.agents/skills/`,
  und der Chat im lokalen Web nutzt sie, wenn Claude Code nicht installiert ist. Die Datenschutz-Sperren sind dort
  schwächer: Codex sperrt nur Befehle (`.codex/rules/`, nachdem Sie dem Projekt vertrauen), Antigravity nur Regeln, die
  Sie einmal mit `python -I -X utf8 .claude/skills/evido/tools/agenti.py antigravity --zapsat` eintragen, und keiner
  kann das Lesen eines Ordners verbieten. Ihr Text geht an OpenAI oder Google statt an Anthropic. Details:
  `.claude/skills/evido/reference/instalace.md`.
- Klonen statt ZIP: `git clone https://github.com/MiroTheNut/evido-health-skill.git`
- Bibliotheken von Hand: `pip install -r .claude/skills/evido/requirements.txt` (Fallstricke unter Windows:
  `.claude/skills/evido/reference/instalace.md`, auf Tschechisch).
- Verlauf Ihrer Daten: Machen Sie `personal-data/` zu einem eigenen privaten git-Repository (`git init` darin); der
  Skill speichert Ihre Daten dann nach jedem Schritt dort.
- Struktur:

  ```text
  .claude/skills/evido/   der Skill: SKILL.md, Anleitungen (reference/), Werkzeuge (tools/), Vorlage (template/), erfundene Testpersonen (tests/)
  .claude/skills/evido/zeme/DE/   Vorsorgeregeln und Quellen für Deutschland (Beta)
  .claude/skills/evido/zeme/SK/   Vorsorgeregeln und Quellen für die Slowakei (Beta)
  docs/img/               Bildschirmfotos für dieses README (erfundene Demo-Person; Körperkarte aus den Unterlagen des Autors)
  personal-data/          Ihre persönlichen Daten – werden beim ersten Start angelegt, nie committet
  ```

## Haftungsausschluss
Evido wird „wie besehen“ bereitgestellt, ohne jegliche Gewährleistung (siehe die MIT-Lizenz in [LICENSE](LICENSE)). Es
arbeitet mit einem KI-Modell (Claude), dessen Ausgaben falsch oder unvollständig sein können. Der Autor ist nicht
verantwortlich für das, was die KI vorschlägt, für Entscheidungen, die auf dieser Grundlage getroffen werden, oder dafür,
wie andere diese Software nutzen, verändern oder weitergeben. Sie nutzen Evido auf eigene Verantwortung; prüfen Sie
alles, was für Ihre Gesundheit wichtig ist, mit Ihrer Ärztin, Ihrem Arzt, Ihrer Apotheke oder anderen
Gesundheitsfachleuten. Welche Gesundheitsdaten Sie Claude (Anthropic) und gegebenenfalls Cloudflare anvertrauen,
entscheiden Sie ebenfalls auf eigenes Risiko – der Autor hat keinen Zugriff auf Ihre Daten und kann sie daher weder
schützen noch löschen.

Maßgeblich ist die englische Fassung dieses README ([README.md](README.md)).

## Lizenz
MIT – siehe [LICENSE](LICENSE). Schriften, Symbole, das 3D-Körpermodell, three.js und die Lebensmitteldaten haben
eigene Lizenzen – siehe [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Wenn Sie veränderte Versionen weitergeben,
behalten Sie die Nennung des Autors und einen Link auf dieses Repository bei (die Fußzeile der App enthält ihn).

Der WHO-5-Fragebogen zum Wohlbefinden (Fragebogentext) ist © Weltgesundheitsorganisation, lizenziert unter
[CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/) – nur für nichtkommerzielle Nutzung; er
fällt nicht unter die MIT-Lizenz.
