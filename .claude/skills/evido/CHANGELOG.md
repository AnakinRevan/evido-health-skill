# Changelog – evido skill

Versioning follows [SemVer](https://semver.org/): MAJOR = incompatible change of the data format (migration of
`personal-data/data/` needed), MINOR = new feature / tool / field, PATCH = fix or clarified guides. This file is
public – write generically, never details about a particular user.

A new version number is given only when a release is published on GitHub. Changes made in between are collected
under "Unreleased" and become the next version at the next release.

## 0.4.0 – 2026-12-31

- **Watch and phone data (`tools/aktivita.py`):** `aktivita.py apple <export.zip>` reads the iPhone Health export
  (streams `export.xml` from the ZIP, nothing is extracted or sent; workout routes and ECGs are ignored) into daily
  totals in `data/aktivita.json` – steps (the device with the most steps that day, so iPhone + watch are not added up),
  sleep (asleep stages only, per wake-up day), resting heart rate, HRV (SDNN), VO2max and weight; implausible values are
  dropped and re-importing a newer export merges the days. The Body → Lifestyle tab shows "From your watch and phone":
  30-day averages and monthly charts for the last year; the 30-day step average is used by the steps simulation when it
  is newer than steps from the interview.
- **Update check:** `kontrola.py` asks GitHub for the version tags at most once a week (no user data; cached in
  `pracovni/aktualizace.json`) and prints `AKTUALIZACE:` when a newer version exists; Claude tells the user and offers
  the update. Off with the profile field `hlidat_aktualizace: false`; tests and personas (`EVIDO_ROOT`) never ask.
- **Local web chat permissions narrowed:** the chat runs without permission prompts, so `Read`/`Glob`/`Grep` are now
  limited to the personal folder and the skill, and `WebFetch` to a list of verified health domains (PubMed, WHO, NICE,
  SÚKL …) – a prompt injected through a report or web page can no longer read other files or send data to an unknown
  address. Other links (an article to check) go through Claude Code. Tests check that no unrestricted rule is back.
- **Phone password explained:** the lock screen of the encrypted phone copy now says that the Cloudflare login is
  done and the data password unlocks the data (in the web's language – cs/sk/de/en, before Czech only); README,
  `nasadit.py heslo` and the phone guide explain the two steps up front.
- **Tests in about 75 seconds instead of ~20 minutes:** built pages are checked from the build's memory
  (`EVIDO_PAMET=1`, pages over stdout) instead of re-reading fresh files, which Windows antivirus scans in full on first
  read (~0.4 s per page); translation coverage extracts the keys once for all languages (`preklad.py pokryti vse`) and
  runs both passes in parallel; translation tables are loaded once per build. `testy.py` prints the total time and the
  slowest parts.
- **README:** the free Claude plan does not include Claude Code (Pro or higher, or pay-per-use via Claude Console);
  one screenshot of the blacked-out report instead of two near-identical ones.

- **OpenAI Codex and Google Antigravity:** besides Claude Code, the skill now works in Codex and in Antigravity CLI
  (Gemini CLI's successor). `AGENTS.md` (Gemini reads it via `.gemini/settings.json`), `.agents/skills/evido/` and Codex command rules
  (`.codex/rules/evido.rules`) are generated from `CLAUDE.md` and `SKILL.md` by `tools/agenti.py`; `agenti.py
  antigravity --zapsat` adds Evido's deny/ask rules to the user's Antigravity settings. The local web chat falls back to
  Codex (`codex exec --json`, workspace-write sandbox) or Antigravity (`agy -p`) when Claude Code isn't installed
  (`EVIDO_AGENT` picks one); the chat window then names the tool that answers ("Codex · Evido", "Antigravity · Evido"). The consent text names the company that runs the chosen model. Folder read locks can't be
  enforced there – the guides say so.

- **Original and copy without personal data side by side:** the report page has "View report" and a "Download" menu
  (copy without personal data / original). The viewer switches between "Without personal data | Original" (the copy by
  default, the choice is remembered) and downloads the version shown. With only one version there is a plain
  "Download original" (or "Download copy without personal data" on the phone site) button. The blacked-out copy is now
  called "copy without personal data" everywhere in the app.
- **Unfinished review on the report page:** while a blackout review is pending, the button says "Finish review" and a
  note says the copy without personal data is waiting for approval.
- **What's new, in plain words:** each version gets user-facing release notes (`novinky/X.Y.Z.md`, English and Czech,
  also used for the GitHub Release); after an update Claude tells the user once, in their language, what is new.
- **Phone copy with a second interface language:** encryption also handles the language folders (`en/`, `de/` …),
  which made the upload stop.
- **Logging out of the encrypted phone copy** now forgets the password (it is asked again next time), and files
  downloaded from it (calendar, report copies) are decrypted again.
- **Overview:** on phones the "How we rate" button is a small question mark in the top-right corner of the card
  (the text button stays on larger screens).
- **Translations: a blind spot fixed.** The translation check built the app from anonymised data, so screens that
  only appear with real values (the report viewer, critical-value and blood-thinner warnings, lab variation, blood
  pressure chart, running simulation, "What changed" list) were never checked and stayed Czech in German, Slovak and
  English. The check now also builds the fictional test persons with those values kept; about 300 texts per language
  were translated.
- **QA round before 0.4.0:** the copy without personal data is refreshed right after a new approval; "Approve all"
  reports a failed report in its summary; phone layouts of the report viewer and the review dialog fit 360 px; urine
  strip entry rejects values off the scale and a number without a unit; the smoking tile is gender-neutral.
- **Release notes rewritten:** `novinky/0.4.0.md` now says concretely what is covered, what the encryption protects
  and what the locks block, instead of general "more privacy".
- **Zoom menu:** in the report viewer and the blackout review the percentage between − and + became a menu button: at
  rest it says "Fit" (or "Width") instead of an ever-changing number, and opens Fit to window · Fit to width · 50 % ·
  100 % (actual size) · 200 %. Keys: +/−, 0 = fit, 1 = 100 %.
- **Fixes in the blackout review:** "Approve all" no longer stops at the first report that fails (the rest is approved
  and a short message says what failed); PDFs whose pages are only drawings (no text, no image) are rendered with
  `pypdfium2` (new in `requirements.txt`), otherwise the tool says so right away instead of creating an empty review; the primary footer
  button has a fixed width and "Add blackout" sits on the left, so the buttons no longer jump between pages.
- **Warning before approving an empty blackout:** approving a copy on which nothing is covered asks first ("Nothing is
  covered … Approve anyway?"); the default button goes back to the review.

- **Bigger review dialog:** the blackout review dialog fills almost the whole window, the hint moved into the left
  column (so the photo gets the full height) and on phones the "What to look for" list folds away.

- **Choose what gets blacked out on photos:** the program only proposes what to cover (name, birth number, phone…);
  in the review dialog each black box can be clicked to keep it visible (e.g. the ward's phone number) and new boxes
  can be dragged over anything it missed. The copy is drawn from the original according to the choice; the
  unblacked image is deleted before Claude gets the copy. Works in the chat window and from Claude Code
  (`zacernit.py obrazek` opens the same dialog in the browser). Claude first asks how: propose and review (the dialog),
  fully manual (the same dialog without proposals – the user covers everything) or automatically without review
  (everything found is covered – with a note that the program can miss stamps or handwriting).
  Several reports are reviewed in one step-by-step dialog (Previous / Next, one "Approve all" at the end, a checkbox to
  skip a report), and a summary window replaces the message in the chat. An approved copy can be **checked again**
  (`zacernit.py znovu <id>`, "Edit blackout" in the window or on the report's detail page) with the earlier choice kept;
  Claude doesn't see it until it is approved again, and "Skip" keeps the earlier copy.
  A page can be rotated in the dialog (left / right) when the photo was not turned upright; the boxes rotate with it,
  and the rotation is kept when the copy is checked again. Rotating, choosing and approving the same copy run one at a
  time, so a double click can't misplace the boxes.
- **View the original in the app:** the report detail has "Show original" next to the title – photos open in a window
  with rotate and zoom (− / percentage / +, stops at "fit" and 100 %, keys + and −, Ctrl + wheel, drag to pan; the
  rotation is remembered per file); the review dialog has the same zoom control. iPhone HEIC photos are converted to JPG
  for viewing at build time, PDFs are embedded where the browser can show them (on the deployed site they open in a new
  tab); "Download original" stays as a quiet button. When the report has an approved blacked-out copy, "Show
  original" displays that copy and "Download original" still gives the unredacted original (both are uploaded when
  originals go to the phone).
- **Mobile copy: originals, blacked-out copies or transcript only** – profile `ulozeni.pdf_online` can now be
  `"zacernene"`: `nasadit.py` uploads only the approved blacked-out copies instead of originals – photo pages as they
  were approved and text pages of PDFs drawn as images with each hidden item shown as a black label ("birth number");
  characters missing from the web font fall back to a system font, long words wrap, ordinary brackets stay text. The
  copy gets a neutral file name (not the original's name, which often contains the patient's name).
- **Home urine test strips (URS-14 and similar):** the user reads the colours against the chart and tells Claude or the
  chat; `prouzek.py` writes the 14 pads into the lab results ("Urine – glucose (dipstick)") in the user's language,
  with the normal value and an out-of-range flag. Guide `prouzky.md`: what each pad can mean, what distorts the
  result (vitamin C hides glucose, blood and leukocytes) and when to see a doctor – the result is a screening, not a
  diagnosis. Sources: EFLM European Urinalysis Guideline 2023, KDIGO 2024.
- **Urine strip from a photo (experimental):** `prouzek.py foto` reads a photo of the strip lying on a dark surface
  next to the manufacturer's colour chart on the bottle – programmatically, without AI and without new libraries. It
  finds the pads and the chart squares (chart in one or two columns, photo rotated), balances colours against the
  white strip and label around each square and picks the nearest step (CIEDE2000). Pads it is not sure about are
  marked for the user to confirm; nothing is saved until the user agrees. A check image shows what was found.
  Tested on generated photos so far. **In the chat window:** the paperclip offers "Urine test strip"; the card shows
  the check image, the values to confirm or correct and the sample date, then saves them to Lab results (can be
  undone). The photo stays on the computer – Claude only gets the saved values.
- **Lab page:** the summary also counts word results ("positive", "2+"), the normal value can be words
  (`ref_text`), and lab group names and the "out of range" summary are translated into Slovak, German and English.

- **Fixes in the app:** the "Discover" cards on the Overview no longer leave an empty first slot on desktop (the scroll
  fade of the phone layout took a grid cell); in German and English, citations say "et al." instead of the Czech
  "a kol." and the simulation card title is translated. The game's first-card hint moves more slowly, pauses 5 s and
  plays only twice.

- **Chat in the local app grows up:** a "What can you do?" panel; three clickable hints right above the input
  (for the page, or the answer options Claude offers as `[[volby: …]]`); the button in the corner is simply "Chat"
  (no "Ask Claude" links on the cards); phrases like "tell Claude „let's start“" on the pages become links
  that open the chat. Medical reports can be uploaded with the paperclip or by dragging: the server blacks out
  personal details on the computer, the user checks every page in a preview (and can black out more by hand) and only
  then does Claude get the approved copy – the original is never opened in the chat. Saving data to history and
  deleting a record are only proposed by Claude (`navrh.py`); the user confirms in a card and can undo.
  Claude Code's deny rules keep originals and unchecked copies unreadable, and the tools refuse them when run from the
  chat (`EVIDO_CHAT`). On Windows the chat can now run Evido's tools (PowerShell was missing). The chat may run only a named list of
  everyday tools (no deploying, backups, publishing or paths with `..`). The chat window is
  translated into Slovak, German and English with the rest of the app (own `chat` part of the translation tables).
- **Start without VS Code:** double-click `Evido.bat` (Windows) or `Evido.command` (macOS/Linux) – it offers to
  install the libraries, creates `personal-data/`, builds the app, starts the local server and opens the browser. The app is
  built in the system's language; when a new user opens the chat (it never opens by itself), it greets them in that
  language – no language picker – and runs the intake interview. The chat is meant for everyday
  basics; setup steps that need a terminal stay in Claude Code.

- **Automatic blacking out of text PDFs:** `pdf_text.py` now hides personal details on the user's computer before
  Claude reads the text – national ID numbers (CZ/SK, checked for validity), insurance numbers, IBANs, phone numbers,
  e-mails, address lines and birth dates. New tool `zacernit.py`: after a one-time `nastavit` that the user runs in a
  terminal, the user's own name and address are hidden too (including inflected forms); only salted hashes are stored
  in the personal folder. Only counts are printed, never the hidden values.
- **Blacking out photos and scans:** `zacernit.py obrazek <file|folder>` reads a photo, phone HEIC or scanned PDF page
  with local OCR (Tesseract, installed by the user; it never leaves the computer), turns it upright if needed, applies
  the same rules and draws black boxes into a copy in `pracovni/kontrola/` (saved without EXIF/GPS metadata). Long
  numbers and poorly read numbers are hidden as a precaution, because OCR misreads would slip past the rules. The user
  checks the copy themselves before Claude reads it; Claude never opens the original.
- **Fixed checks for lab numbers:** a shared table of physiologically possible ranges per parameter and unit
  (`spolecne.py`, e.g. total cholesterol 56 mmol/l or potassium 45 mmol/l are impossible – usually a shifted decimal
  point or a mixed-up unit). `kontrola.py` warns about such values and about numbers missing from the report's
  transcript. The app marks impossible and unverified photo-transcribed values "check" on the Lab page and leaves them
  out of simulations and risk calculations (SCORE2, eGFR…).
- **Sensitive records stay off the phone:** new field `citlive: true` on diagnoses, reports, family history, cases,
  procedures and lab results. `nasadit.py nahrat` then uploads a separately built copy without them (and without the
  results and originals of a sensitive report); the patient card leaves them out too. Claude and the local app still
  see them.
- **More honest about privacy and AI transcription:** the READMEs' privacy section now says up front that whatever
  Claude reads is processed on Anthropic's servers in the USA (the heading no longer says the data "stays with you").
  Numbers Claude reads from a scan or photo must be shown to the user and checked against the original before they are
  saved (unverified ones are marked), because charts, warnings and simulations are built on them. Family history keeps
  only the relationship, disease and age – never a relative's name or documents.
  The READMEs and the consent at the start now also say plainly that health records are deeply personal and that
  what the user shares with Claude (and Cloudflare) is their own decision and risk.
- **Slovak interface and Slovakia as a country (beta):** the app can be built in Slovak; new country package `zeme/SK`
  (`zeme.py SK`) with 12 preventive-care rules from Act 577/2004 Coll. (Annex 2), the national screening programmes
  (NOI) and the vaccination decree 585/2008 Coll., with 5 national sources; Slovak glossary and `README.sk.md`. Safety
  checks now recognise Slovak lab names (Hemoglobín, Kreatinín, Kálium, Vápnik – before, a critical haemoglobin written
  with the Slovak long vowel would have gone unnoticed), smoking status ("nefajčím"), time limits ("dlhšie ako 3
  týždne") and diagnoses (fibrilácia predsiení, cievna mozgová príhoda). New fictional test person `zuzana` (Slovakia).
- **German and English interface, Germany as a second country (beta):** the app can now be built in German as well
  as Czech and English (UI language and country are separate settings). Both translations were made with AI help and
  are labelled beta until native speakers and a physician in Germany have checked them. New
  country package `zeme/DE` (applied with `zeme.py DE`): 20 preventive-care rules from the G-BA guidelines and the
  STIKO vaccination calendar (GKV check-up, skin, bowel, breast and cervical cancer screening, vaccinations) with 9
  national sources (new source type "national guidelines"), and a German glossary. Dates, decimal commas and number
  formats follow the language. The *More or less?* food game (Czech dishes and portions) is offered only in Czech, and quiz
  questions about Czech rules (insurance-covered screening, helplines) are shown only to users in Czechia.
  New README in German (`README.de.md`) and German medical-review page.
- **Translation checks:** `preklad.py pokryti` lists interface texts missing from (or no longer used in) a language
  table across all test persons, `preklad.py prohlizec` opens every page in a headless browser and reports Czech words
  left on screen. Fixed along the way: a short phrase could overwrite part of a longer sentence before the sentence was
  translated, and texts with a semicolon in the games were not translated at all. Search in a non-Czech interface
  (also English since 0.3) showed Czech result types, descriptions and keywords: the search index is now translated
  too, and English and German search terms find the right pages.
- **Safety checks now understand German lab reports and medicines** (first step towards German support, beta):
  critical lab values are recognised in mg/dl and g/dl and under German names (Glukose, Hämoglobin, Thrombozyten,
  Neutrophile, Kalzium) – before, a critical glucose or haemoglobin from a German lab would have gone unnoticed.
  Phenprocoumon (Marcumar, Falithrom), the most common blood thinner in Germany, now triggers the same checks as
  warfarin (INR, vitamin K, bleeding risk with painkillers). German lab names (Cholesterin gesamt, Triglyceride…),
  smoking status, time limits ("länger als 3 Wochen"), diagnoses (Schlaganfall, Vorhofflimmern, Hypertonie) and the
  German on-call number 116117 are recognised. New fictional test person `lena` (Germany, German data) checks all
  of this automatically.
- **Medical review – help wanted:** the READMEs and the app's "How it works" page now say plainly that the medical
  content has not yet been reviewed by a physician. New `docs/medical-review.md` (and Czech version) tells health
  professionals what to check – safety rules, sources, Czech preventive-care rules, risk calculators, lab change
  thresholds, symptoms, intake interview, myths game – with a review status table and a new GitHub issue form.
- **Hard privacy locks, enforced by Claude Code and git rather than by instructions:** `.claude/settings.json` now
  always asks a human before `git push` and denies `git add -f`, `--no-verify`, `core.hooksPath`, `curl`/`wget` and
  edits to the settings file or git hooks. New `zamky.py` (run on first setup and checked at the start of each
  conversation) installs git pre-push hooks: the skill repository can only be pushed when the personal-data check
  reports clean, and the personal folder's own repository can never be pushed. The skill's rules for git, uploads and
  passwords are now written in SKILL.md itself, and the install guide explains the optional Claude Code sandbox.
- **Phone copy encrypted with your own password (optional, recommended):** `nasadit.py heslo` (the user types the
  password in a terminal; only a key derived from it is kept on the computer) makes every upload encrypt the copy
  first – pages, search index, original reports and calendar files (AES-256-GCM, key via PBKDF2-SHA256 with 600,000
  rounds). Cloudflare stores only unreadable data; the phone asks for the password once, keeps a non-exportable key
  and decrypts in the browser. Logging out or removing the app lock forgets the key. An unknown file type stops the
  upload, so new kinds of personal files cannot slip out unencrypted. The local web is unchanged.
- **Privacy explained more plainly** (README, the consent Claude asks for at the start, the web's "How it works"):
  Evido has no server or user database; processing by Anthropic happens outside the EU (mostly the USA); the
  "Model Improvement" setting decides whether chats may be used for training; a personal account is better than a
  work one for health data; the phone copy's login and fingerprint lock control access, but the copy is not encrypted
  with the user's password; protect the computer with a password and disk encryption.

## 0.3.0 – 2026-12-29

- **Evido as a Claude Project (read-only):** new tool `claude_ai.py` prepares, for the user to upload themselves, a ZIP
  of the skill for claude.ai (no personal data), a one-file snapshot of the data and instructions for a Project in the
  Claude app. There the user can ask questions and have videos or articles checked without the computer running;
  nothing is written – Claude sums up what to record and the user pastes it into Claude Code at home. `claude_ai.py
  rozbal` rebuilds a working copy of the data in the claude.ai sandbox so the checks and dose totals still run
  (`reference/claude-ai.md`, README, the web's "How it works" page).
- **Guide: chat with Claude from your phone** via Remote Control (everything stays on the computer) and using Evido
  in the Claude desktop app's Code tab instead of VS Code (README, `reference/mobil.md`).
- **Chat with Claude in the local web (prototype):** an "Ask Claude" button on pages served by `web.py serve`
  runs Claude Code headless with the Evido skill and streams the answer; only Evido tools, reading, web search and
  notes are allowed, nothing that needs a permission prompt. Hidden on the deployed site.

## 0.2.0 – 2026-12-27

- **Games clearer:** "More or less?" never compares two items with the same value (in every mode, including the
  fallback picks); dishes whose contents are not obvious from the name say what is in them (e.g. baked pasta with ham
  and cheese). "True or false?" uses only affirmative statements (something happens, not "doesn't"), awkward
  wording rewritten in plain language; a few quiz questions clarified. A test keeps statements affirmative.
- **Meal plan page is now "Strava" (diet): principles and how much to eat only.** The sample week of meals is no
  longer generated or shown (too many complications for now); `kontrola.py` lists old sample-week days so they can be
  deleted with the user's consent.
- **Protein only in "How much to eat":** the Food simulation no longer has a protein slider (the protein target is
  calculated on the diet page) and links to it instead.
- **Intake interview:** an 8-step overview shown at the start and a "Step N of 8" line at each new step, so the user
  always knows what is left; questions with fixed answers are offered as clickable choices.
- **Web right after the quick start:** `zapis.py` rebuilds the local web after every write once the goal is recorded
  (`--bez-webu` skips it) and says when the local server is not running; the user gets the link at the end of the
  quick start and at the start of every later conversation.
- **Lifestyle round shortened:** sitting is asked once (not again under work), activity questions merged, sitting
  and strength training offered as clickable ranges.
- **Body map:** the neck / thyroid marker moved to mid-neck, just below the larynx (it sat just under the chin); the
  tonsils are shown only when there is a diagnosis on the neck (not for an out-of-range result such as TSH).

## 0.1.0 – 2026-12-25 (first public release)

- **Intake interview** in short rounds: language and country first, consent to AI processing, a quick start by goal
  (prevention, weight, fitness, medicines, a complaint, an illness), where to keep the data and its backup, then
  basics, illnesses and family, supplements, lifestyle (incl. food frequency, strength training, falls from 65,
  health insurer, blood, plasma and bone-marrow donation). National ID numbers, insurance numbers and passwords are
  never stored.
- **Doctor's reports and lab results:** transcription (photos and PDFs), what is new against last time, questions for
  the next visit; lab charts with normal ranges and whether a change is real or ordinary variation.
- **Medicines and supplements:** daily schedule, total doses against safe upper limits (EFSA), Claude looks up known
  interactions in verified sources on request (not a substitute for a pharmacist); medicines are never changed –
  "discuss with your doctor".
- **Prevention:** rules of the user's country with sources and dates (ready for Czechia), "Eligible now", timeline,
  self-examination, vaccinations, health-insurer contributions the user is eligible for.
- **Complaints:** red flags first, when to see a doctor, what to try at home, questions for the doctor.
- **Overall assessment:** validated scores (SCORE2 / SCORE2-OP, LIFE-CVD2, FINDRISC, BMI, waist-to-height), risk
  areas incl. bones, joints and muscles by age, three priorities.
- **Local web app** (Microsoft Fluent 2): Overview, Body and fitness, Lab, Diagnoses with a 3D body map, Risks, Plan,
  Recommendations, Prevention, Complaints, Meal plan, Medicines, Reports, Doctors, Doctor-visit sheet, Patient card,
  News, Myths and facts, Glossary, Sources; light and dark mode, phone layout, clear page titles with a link back,
  optional phone access behind Cloudflare Access, optional interface translation.
- **Also in the app:** appointments from the Plan can be added to a calendar (Google, Outlook or an `.ics` file);
  the Patient card for emergencies comes with a guide to showing it in the phone's Medical ID / emergency
  information; an optional Mental well-being section with the WHO-5 questionnaire (on the web only if the user
  agrees).
- **Simulations** from the user's own numbers: heart and vessels, blood pressure, diabetes, steps, strength training,
  sitting and screen time, fitness, smoking, food, sugary drinks, alcohol – one result layout (big number, band
  scale, one "Now → With changes" row), printable from the simulation's page, every number from a verified source.
- **Health games:** More or less?, True or false?, Quiz – learning without points for
  logging, streaks or guilt.
- **Same web for every user:** one rule per value across pages, and a documented list of the deliberate differences
  by sex, age, illnesses, country and data.
- **Feedback:** "Report a bug" in every footer; Claude prepares a report without personal data and the user sends it
  through the GitHub issue form.
- **Tools:** data writing and checks (`zapis.py`, `kontrola.py`), doses, web build and server, translation, layout
  check, test users (incl. a fictional demo person for the README screenshots), privacy check before publishing.
- **Safety and robustness:** the local web can be opened only on your own computer; links in your data open only
  ordinary web pages; a damaged data file stops the web update instead of silently losing data; the data format has
  a version number for future updates; runs on Python 3.10+; unfinished features stay out of the app.
- **Accessibility and clarity:** emergency numbers with sufficient contrast, red flags shown as "you have / you don't
  have" (no green tick), out-of-range values in orange everywhere, charts without overlapping labels.
- **Documentation:** intended use (an information tool, not a medical device), "built mainly for Czechia", phone
  access marked experimental (a copy of the data is stored in the user's own Cloudflare account), updating and
  deleting, security reporting (`SECURITY.md`), third-party licences (`THIRD_PARTY_NOTICES.md`),
  a tip to anonymise documents before giving them to Claude.

### Release preparation (QA, design and architecture review)

- Scrolling hints: every area that scrolls inside a frame (dialogs, body-map list and sheet, wide tables, the side menu on short screens, card and tab strips, game sheets) fades out at the edge while there is more to scroll; one shared mechanism replaces the per-place fixes. Inner scrollbars now match the main content scrollbar (thin, no arrows).
- Disclaimers: Evido does not replace a doctor, pharmacist or any other health professional (README, LICENSE notice, web footer).
- Body map: the list of places has the same height as the 3D figure, so both panels end on one line on every screen size.
- Medication history: always visible (no longer collapsed), each row shows only the name and period; reason, why it was stopped, "What it is" and the leaflet link open in a wider details window. More than 50 entries are split into pages.
- Project `.claude/settings.json` allows the skill's own tools (`python -I -X utf8 .claude/skills/evido/tools/*`, Bash and PowerShell) without a prompt, so new users are not blocked on the first run.
- Medications: new `tools/sukl.py` looks up a medicine in the Czech SÚKL database (code, ATC group, package leaflet). The web shows a short plain-language "What it is" (from section 1 of the leaflet, with source) and a link to the official leaflet – in the details of current medicines and under stopped ones in the history. Only the exact product the user takes is used; if it is not found, Evido says so and does not substitute another product. A profile setting decides whether leaflets are looked up for current medicines only or for stopped ones too.
- Games: 14 new facts in True or false? and 10 new quiz questions, each based on a review or trial checked in PubMed; 40 new foods in More or less? (544 in total) with values from USDA FoodData Central or Ciqual 2025.
- Fixed game texts: "N× more/less" ratios now use the real values (no multiplier against zero), new-record celebration in Streak compares with the record of the chosen measure, brand names keep their capitals mid-sentence, Slice it! avoids double brackets and hides "Longest streak" in the Blind variant.
- Food data: sugars capped at total carbohydrates where the source lists more (milk, skim milk, kombucha, sauerkraut), a non-alcoholic beer checked against the manufacturer's sheet (alcohol upper bound added), packaged hollandaise named as such; 12 foods got their own matching icons.
- Quiz: wrong answers lengthened in 15 questions so that the length of an answer no longer gives the correct one away.
- Web: printing in dark mode uses the light colours (dark text on white, light cards) on every page.
- Search also finds vaccinations (done and recommended), preventive check-ups, Plan items, doctors (also by everyday
  words such as "dentist") and the Research and Sources pages.
- Vaccination lists no longer repeat the disease when the vaccine name already says it.
- Research: topic counts follow the chosen type and topics with nothing to show are disabled; neutral search hint.
- Heart simulation: from age 80 the lifetime-risk card explains why it is not calculated (the model gives risk up to 80).
- Diabetes simulation: the waist tip states the real FINDRISC thresholds (3 points from 94/80 cm, 4 points above
  102/88 cm), says when the slider alone cannot get below the threshold, and the slider hint no longer covers the next row.
- "How much to eat" calculator keeps carbohydrates within 45–60 % (surplus goes to fat up to 30 %, then protein up to
  1.6 g/kg); the weight-loss pace is labelled as an estimate and shows the real pace from weigh-ins.
- Body and fitness: blood pressure over time (systolic and diastolic, band of non-raised pressure, ESC 2024); weight
  change uses a true minus sign; value labels avoid threshold lines; lifestyle table shows alcohol in drinks per week
  and links sources the web already uses (WHO 2020, WHO 2023, Wood 2018).
- Simulations: steps and protein sliders show the same number as "From your data" at the default position; alcohol
  bands say "per week" and both ends of a range have a minus sign; alcohol +/− buttons have row-specific labels;
  sentence capitalisation in the strength-training data line.
- Laboratory: the summary says how many values have a trend chart and where the rest are; percentages keep a
  non-breaking space; all values of one parameter (card, chart, all-values dialog, norm band) use the same decimals and
  the norm label moves away from data points.
- Diagnoses: past diagnoses are dimmed only in the name (link and date keep full contrast) and keep the gap after the dot.
- Body map without WebGL returns to the front view after a back-side place is closed; "Zoom out" appears only when the
  view really zoomed in, otherwise the button says "Clear selection".
- Full-screen games: the rest of the page is inert while a game runs and focus returns to the first game control after
  the instructions close.
- New user: no "from your data" wording without data, no "Mark as read" in the empty "What changed" card, and the
  self-examination section asks for year of birth and sex.
- Slice game (trial): variant A description matches how it plays (6 waves of 6 foods, speed grows with the streak).
- Test personas: dated LDL question; energy and protein numbers match the calculator.
- Overview: while the 3D body loads, the heartbeat line is shown instead of the full-body poster (no flash of all organs).
- Body map: static posters (shown without WebGL and as the base for 2D markers) are rendered at the same 20° turn as the 3D view.
- Web: a long status label on the Vaccination and prevention page wraps on narrow phones instead of overflowing; the
  numbered markers of doctor questions have enough contrast.
- Installation: `requirements.txt` caps each library below its next, untested major version.
- Third-party notices: the WHO-5 questionnaire is marked as non-commercial use only.
- README (EN/CZ): a new dark banner – "All your health records in one place" with a short description, seven things
  Evido keeps track of, the sources it checks against and the Overview (English `banner.png`, Czech `banner-cs.png`); the README intro now leads with
  the health record,
  screenshots retaken from the fictional demo person; "What it does" now covers the Overview, the reordered Vaccination
  and prevention page, complaint summaries, search with highlighted matches and the From research page.
- Guides: the From research page (one page with filters and search instead of two), search rules shared by all search
  fields, organs shown only for places with a record on the body map, and the README banner layout.
- Medications: the detail of a medicine with no extra information no longer shows an empty strip under its heading.
- Tools and tests: the personal folder is found lazily and can be set with `EVIDO_ROOT`; `EVIDO_DNES` fixes "today" for
  reproducible tests and screenshots. `testy.py` never touches real `personal-data/` (each tool runs with a temporary
  test user), runs from a clean copy of the skill, and adds checks of the calculations against published reference cases
  (SCORE2, SCORE2-Diabetes, SCORE2-OP, LIFE-CVD2, eGFR CKD-EPI 2009, FINDRISC bands, vitamin D units), of link and text
  escaping, of the skill licence, and a fictional test user with malicious HTML and links in texts and enum fields (no
  dialog may open). Test users have more research items, stopped medicines and realistic review dates.
- `publikuj.py kontrola --push` also checks the added lines and messages of all commits that would be pushed and lists
  changed images in `docs/` for a visual check; the exception for the European 116 helplines is narrower.
- three.js licence is copied next to the script in the built web; the skill's LICENSE matches the repository's.
  `zaloha.py` finds `7zz`/`7za` and Google Drive on macOS. Dead code removed.
- README: a computer is needed (the phone is view-only), emergency numbers for the EU, UK and USA, honest notes on use
  outside Czechia, the Claude privacy setting for model training, "you should see…" checks after installation steps,
  Claude Pro is enough, macOS `python3`, the CLI option, short explanations of unfamiliar words and a simple rule for
  allowing commands; the Czech README gets the Languages section.

- Web layout and texts (Fluent 2 review): on phones the Overview reads "How you are doing" → warnings → tasks → body map →
  Discover; "What changed" groups changes of one kind into a single row; "Top recommendations" always shows (with an
  empty-state sentence); tiles without data share one "no data" state with a grey hint what to tell Claude and never link
  to a missing anchor; "1 high risk" reads "1 to discuss with a doctor"; a newcomer card lists what to tell Claude.
- One look for all expandable sections (whole row, arrow on the right, 24 px, 44 px on touch); search fields on pages use
  the same search box as the menu (magnifier, clear button) and the search page does not repeat the menu field.
- Health issues: status and urgency chips in the collapsed header, a single active issue opens automatically, gendered or
  neutral "what you tried". Doctor visit, patient card and meal plan get a standard page title with the print button in
  the title row. Tasks on Overview and Plan share quiet "Done" / "Add to calendar" buttons with the task name for screen
  readers. Counts removed from headings; filters hide options with no items.
- Games without gradients or emoji (line icons), full width. Weight chart: the last point is filled and larger, data
  origin only in the tooltip, value labels avoid neighbouring points, the origin legend sits under the lifestyle table.
  Drug combinations use the same warning message bar as the Overview. Smaller fixes: empty vaccinations ("not recorded
  yet"), low/zoomed landscape windows (header scrolls away, icon-only bottom bar), settings rows, report detail headings,
  one-sided lab limits ("up to X"), equal decimals in chart labels, BMI to one decimal, tooltips above the term and
  closable with Esc, footer spacing on touch, menu icons, smaller ICD codes, "Vitamin D" instead of "25(OH) vitamin D".

- Web security: Content-Security-Policy and no-referrer in every page; the deploy adds CSP with `frame-ancestors`,
  `Permissions-Policy` and `Cache-Control: no-store` for pages, the search index and original reports. Diagnosis status
  and other data values are escaped/whitelisted in the body map; `kontrola.py` rejects ids with quotes, spaces or markup
  and suggests plain `a-z0-9_-` ids. Search result links and the "Cancel lock" logout are safe on custom domains too.
- Search: the same rules everywhere (all words must match, shortening a word only when the exact form finds nothing,
  one-letter words only as whole words), highlighting also in the menu suggestions, results found only in hidden text
  show the matching line, the search page keeps `?q=` in the address, "Did you know" facts are searchable.
- Body map: opening a place adds a history entry (Back closes it), Back also closes the mobile menu; a hand/leg diagnosis
  without a side is one place "Hand (side not stated)"; the legend lists only present states, all with counts, and is
  hidden for an empty map; the canvas redraws fully after scrolling or rotating the phone.
- Overview: the body map tile shows the poster first and loads 3D only when visible and idle; it can list "Whole body",
  always shows "+N more places" when something does not fit and says "in 3D" only with WebGL. The page no longer moves
  focus to the content on first load; closing "First time here?" moves focus to "How you are doing".
- Health logic and safety (QA round): the overview shows a "Watch out – discuss with your doctor" message bar for risky
  medicine combinations, critical lab values, values to discuss soon (e.g. low ferritin while on a blood thinner) and
  complaints past their "see a doctor" deadline; the same items become suggested questions on the doctor-visit sheet.
- Complaints: when a complaint lasts longer than its "see a doctor if longer than …" limit or its review date has passed,
  it gets a "time to see a doctor" tag (complaint card, overview, plan); `kontrola.py` warns about review dates more than
  a year ahead.
- Prevention: rules are shown only for the user's country (`zeme`, missing = CZ); without rules the page asks the user to
  let Claude look them up instead of saying "nothing missing". Age-dependent intervals (`intervaly`, e.g. lipids and ECG
  every 2 years from 40); a check-up done with the next one planned is listed under "done". Empty sections keep a sentence.
- Medications: "What to watch for" block in the medication detail – a fixed general block for blood thinners (bleeding
  signs, head injury, new medicines, vitamin K and INR for warfarin) plus optional `pozor[]` / `pozor_zdroje[]`.
- Lab: ferritin warning for blood-thinner users no longer says "normal fluctuation", the tag reads "normal – ask your doctor".
- "Did you know" facts can carry `pozor_leky` (supplements that interact with blood thinners are not shown to such users).
- Country: built-in emergency numbers for CZ, SK, GB, IE, DE, AT, PL, US (otherwise 112 and a prompt to add a crisis
  line) and ESC 2021 SCORE2 risk regions by country; the patient card hides the health insurer outside CZ, always shows
  the emergency-contact row and falls back to the first GP.
- Risk colours: red tags only with the word "high" (risk levels and SCORE2 bands use the same colour scale everywhere).
- Overview: the Activity tile quotes the user's own answer when minutes per week are unknown; a "Fitness and falls"
  tile appears when a fitness test is below its threshold.

- Overview: the body map tile ("Map of your body") shows the same 3D model as the map, centred, without markers.
- From research: search box (title and main text, diacritics ignored), combined with the filters.
- Search: matches are highlighted in every search (lab, medication history, glossary, search page, from research).
- Complaints: the chevron sits halfway between the card edge and the title.
- Vaccination and prevention page reorganised: what you have done, what to do now, coming up within 5 years, later by age
  (collapsed), self-examination. Each rule appears once; lifestyle tips moved to Health risks. Prevention rules can carry
  a sex-specific note (`podminka_zena` / `podminka_muz`).
- Body map: intervertebral discs added (HRA digital object, CC BY 4.0).
- Complaints: cards start collapsed, the chevron sits next to the title, and the date is vertically centred. Status tags are
  shown only when they carry information (urgent: ambulance or doctor today; closed).
- Body map: the 3D model gained eyes, knees, spleen, larynx with trachea, tonsils, pelvic bones, prostate (male),
  uterus with ovaries and breast tissue (female) – HuBMAP CCF v1.2–v1.4. The neck, chest, pelvis, eyes and legs highlight them.
  Only organs of places with a record (diagnosis, report or result) are shown; the rest stay hidden. The whole body is turned by 20°,
  and while the 3D model loads, a pulse line (as in the logo) is shown instead of the static picture.
- Complaints card: Summary first (description, when to see a doctor, up to five key details), then the timeline collapsed,
  then questions and what to try; a warning sign the user has is shown prominently at the very top. The separate
  "What to do now" section is gone.
- Lab: charts have a period selector (from–to years), by default the last 10 years.
- Body: the weight chart shows measured data only; progress towards the weight goal stays on the Meal plan page.
- From research: claims show the verdict as "Studies: supported / partly / not supported / refuted / unclear" instead
  of a separate "Verified claim" tag.
- Overview: tiles that need attention have a border in the same colour as their segment of the bar.
- Filters on Reports, From research and the doctor visit sheet share one design: chips with counts, sentence case,
  most frequent first (ties in alphabetical order of the page language), rare options under "More" when there are many.
- Research news and Myths and facts are merged into one page, "From research" (`/research`), with filters by kind
  (myths and facts / news) and by topic; the old addresses open it with the matching filter. The menu is one item shorter.
- Side menu: Glossary and Sources are icons next to Help and Settings; on short windows (down to about 620 px)
  the whole menu fits without scrolling – group headings become divider lines and search becomes a magnifier icon.
- Recommendations: a recommendation without a short summary no longer repeats its full text under
  "Details and sources".
- Food game: all nutrition values now come from open databases (USDA FoodData Central, Ciqual 2025) and food
  labels; Czech dishes without their own entry are built as recipes from database items, each with a link to its
  source. Three foods without an open-data entry were removed.
- Intended purpose stated more carefully: Evido is for education and personal record-keeping, not a medical device;
  README (EN/CZ) has a new Disclaimer section (provided as is; the author is not responsible for AI output or for how
  others use the software), and the web footer and "How it works" page say the same.
- Complaints page: each complaint card has a fixed structure – What to do now, Questions for the doctor, What to try,
  Description, Timeline (key entries highlighted, long timelines collapsed), Outcome, Reports. Timeline dates link to
  the report from the same day; the timeline is in chronological order.
- Complaints: a long-running complaint shows how long it has lasted in days, months or years as appropriate.
- Doctor visit sheet: questions are grouped by complaint and then by medical specialty, with a filter "Questions for";
  the sheet has one consistent layout and shows only the key points of each complaint.
- Report detail page: no duplicate department tag.
- Page transitions: if the web was rebuilt with different styles while open, the next click loads the whole page
  instead of keeping stale styles.

- Phone and tablet layout: an element focused with the keyboard is no longer hidden under the bottom navigation bar
  or the top header (scroll padding).
- Settings: the app lock (fingerprint / Face ID / Windows Hello) is shown only when phone access is set up; the local
  web no longer offers it, and its texts no longer contradict each other.
- Web details: an unmeasured waist shows "no data – measure with a tape" instead of a repeated "not measured"; the
  medicines page no longer says "nobody has checked" right under a known risky combination, and the no-interaction
  note is impersonal; the app search field has an accessible label; search offers only the simulations the user
  actually has (including Smoking), named as on their cards.
- Overview (wide layout) and Simulations: font sizes and paddings moved onto the Fluent 2 type ramp and 4 px grid
  (tile values 20 px, notes and dates 12 px, card titles 16 px, units 14 px).
- Game "More or less?": the "Gives your body" line in food details and the album wraps on narrow phones instead of
  being cut off.
- Web on touch screens: breadcrumb links in page titles, emergency phone numbers in sentences and the "How to send
  a report" link have a 44 px tap area (enlarged invisibly, the line layout does not move).
- New-user template: the status note now follows the intake order (language and country, consent, quick start by
  goal, where to keep the data only after the first advice); the title of one warfarin source was corrected to match
  PubMed.
- Very high blood pressure (latest reading from 180/110): Overview and Body show a calm safety note – measure again in
  a few minutes, if it stays that high contact a doctor the same day, call the emergency number with chest pain,
  shortness of breath or speech or vision problems – instead of offering simulations.
- Data check: impossible calendar dates (e.g. 30 February) and dates written as a number are reported as errors
  instead of crashing; sex other than `muz`/`zena`, non-numeric or negative weight, height, waist and pulse, and
  blood pressure not in the form `128/82` are errors; event dates in the future, implausible birth year or height,
  complaint severity outside 0–10, swapped reference ranges and an H/L flag that contradicts the value are warnings.
  The data format is unchanged.
- New personal folders get a `.gitignore`: original documents (except their README), working files, the built web,
  encrypted backups and deployment caches stay out of an optional private git repository of the data.
- Phone access: original reports (PDFs, photos) are uploaded only with the user's explicit consent
  (`pdf_online: true`); without it they are left out and the phone shows the transcript (the local web keeps them). Original files are copied into the
  web only from inside the personal data folder.
- Layout check: text contrast now reads colours from `color-mix()` correctly (converted by the browser), so it no
  longer reports false contrast failures or skips such text.
- Tools now say on stderr which data folder they use when it was found next to the tool rather than in the current
  folder (no silent use of another data folder); automated test expectation fixed (all checks pass again).
- Dose totals tool: vitamin D given in IU is converted to µg (1 µg = 40 IU) before comparing with the upper limit
  (no more false "over the limit"); amounts in a unit that cannot be converted are no longer compared with the limit.
- Prevention: the dental check-up now uses the last dentist visit, not the date of the GP check-up; the kidney check
  shows which part is already done (blood eGFR) and what is missing (urine ACR); lab-type items ask "when did you
  have it" instead of "when were you there".
- Body map: high blood pressure and cholesterol are placed at the heart, like their lab results; a diagnosis without
  an area falls back to its ICD-10 chapter. A tap between two close markers opens the nearest one.
- Search: word endings are ignored ("shingles" in any grammatical case finds the vaccination item), results are
  ranked (match in the title first, then your own data before pages, sources and games) on both the results page and
  the menu suggestions, and internal search keywords are no longer shown as result text.
- Diabetes risk card: the label follows the latest FINDRISC score (15–20 high, over 20 very high), so it matches the
  questionnaire and the simulation.
- Health issues: "When to see a doctor" is labelled; after the review date has passed the text no longer weakens the
  "time to see a doctor" message. Demo persona: back pain already seen by the GP is marked accordingly.
- Patient card: prescription medicines with dosing; missing values are shown the same way everywhere ("not stated").
- Doctors: doctors without a known visit date are no longer filed as "earlier"; clearer intro sentence.
- Body page: explains why the waist limit from waist-to-height ratio differs from the fixed ESC limit for men.
- Overview and Recommendations: when no recommendations are written yet but the data show issues, the page says so
  and lists the areas to address instead of implying everything is fine; screen readers get the same status words
  as the legend. Plan points to the doctor questions proposed from the data.
- Lab: new groups "Vitamins" and "Blood clotting"; a draw heading no longer hides values outside the named groups.
- Plan: a task marked done hides its calendar button and overdue label.
- Games: on touch screens tapping "Next" no longer answers the next True-or-false question by itself; help and leave
  dialogs keep keyboard focus inside; in "Sort 4" un-selecting a card renumbers the rest and selected cards expose
  their pressed state.
- Simulations: the waist-limit hint no longer covers the "your waist" label under the slider.
- Meal plan: printing shows only the chosen calculator settings (no buttons or links); when the plan has no saved
  settings but the profile mentions exercise, the calculator asks to set the activity level.
- Sources: usage counts include only prevention rules for the user's country; an invalid source link is shown as
  text, not as a dead link.
- Accessibility and layout: the compact search button has an accessible name; heading levels no longer skip on
  Health issues and Research; larger touch targets for change-list links; long values in diagnosis chips wrap on
  small screens and unknown status values are not shown verbatim.
