# Evido – My Health

🇬🇧 **English** · 🇨🇿 [Česky](README.cs.md) · 🇸🇰 [Slovensky](README.sk.md) · 🇩🇪 [Deutsch](README.de.md)

![Evido – all your health records in one place. A Claude Code skill: 3D body map, LDL cholesterol chart, health overview and the Discover panel](docs/img/banner.png)

**All your health records in one place – kept for you by a health assistant built on evidence.** Reports, lab results,
medications, vaccines and preventive care live in one record on your computer. Send it a doctor's report, your blood
results or a photo of a medicine box: it files them in your record, explains them in plain language, adds up supplement doses, looks
up known medicine interactions in verified sources, reminds you of the preventive care you are entitled to and prepares questions for your doctor.
It turns all of it into a clear app for your computer and phone.

To talk to Claude you need a **computer**; the phone is an optional way to view the app.

**It does not replace your doctor, pharmacist or any other health professional** (nurse, physiotherapist,
dietitian, psychologist and others). It organises your records and prepares information and questions for them. Every piece of advice shows its source and how strong the evidence is; anything not backed by a source is
labelled "AI reasoning". In an emergency, call your local emergency number: 112 in the EU, 999 in the United Kingdom, 911 in the USA.

### Intended use
Evido is an **information and organisation tool** for one adult who wants to understand and keep track of their own
health records, for education and personal record-keeping. It is **not a medical device**: it does not diagnose,
does not recommend or change treatment for a condition, does not decide about medicines and is not meant for
emergencies or for monitoring an illness. General advice (e.g. on exercise, food or prevention) comes from published
guidelines and is not tailored medical advice. Scores and simulations (e.g. heart
risk) are population estimates from published models, shown for education – not a prediction for you. Interaction
look-ups can miss things; always ask your doctor or pharmacist. Decisions about your health belong to you and your
doctor.

**The medical content has not yet been reviewed by a physician.** Every recommendation must cite a guideline or study,
but a professional check is still missing – see [Medical review](#medical-review--help-wanted).

**Built mainly for Czechia, Germany in beta:** the demo and the ready-made preventive-care rules are Czech; Germany has
its own rules, emergency numbers and lab units in beta, and the app interface is also in English and German (beta).
Claude talks in your language and can look up the rules of another country, but expect more manual steps.

## What it looks like

| | |
|---|---|
| ![Lab results with charts and normal ranges](docs/img/laborator.png) | ![Diagnoses page with the 3D body map (the author's own records)](docs/img/mapa.png) |
| **Lab results** – charts for the period you choose, normal ranges and whether a change is likely real or ordinary variation | **Body map in 3D** – where in the body your records belong; only organs with a record are shown |
| ![Heart and vessels simulation](docs/img/simulace.png) | ![Doctor visit sheet](docs/img/navsteva.png) |
| **"What if" simulations** – a published model's estimate of 10-year heart risk for people with numbers like yours, and which changes lower it | **Doctor visit sheet** – questions, complaints, medicines and results on one printable page |
| <img src="docs/img/hra.png" width="280" alt="More or less? food game on a phone"> | <img src="docs/img/telefon.png" width="280" alt="Overview on a phone"> |
| **Health games** – learn about food and health claims by playing, on a computer or a phone | **On your phone** – the same app, view-only |

![From research: a health claim checked against studies](docs/img/myty.png)
**From research** – new studies on your topics and health claims from podcasts or videos checked against studies: what the studies say, who makes the claim and whether they have a documented financial interest, with open sources. Search and filters by kind and topic.

![Chat with Claude in the app on a computer](docs/img/chat.png)
**Ask Claude right in the app** – when the app runs on your computer (from Claude Code or by double-clicking `Evido.bat` / `Evido.command`), a chat window answers from your own records, can save new information and offers clickable hints. Not in the phone copy.

![Steps, sleep and resting heart rate from an iPhone and watch, as monthly charts](docs/img/hodinky.png)
**Your watch and phone** – export your data from the Health app on your iPhone and give the ZIP to Claude: steps, sleep, resting heart rate, heart rate variability and VO2max as 30-day averages and monthly charts for the last year. It is read on your computer and only daily totals are kept. (Fictional data.)

![Checking the blacked-out copy of a medical report before Claude sees it](docs/img/kontrola.png)
**Upload a report, check it first** – drop a photo or PDF into the chat: personal details are blacked out on your computer, you check every page (and can black out more by hand) and only then does Claude read the copy. The original never leaves your folder; the report page then shows the copy, and the original is one click away. (Fictional report.)


Screenshots show a **fictional demo person** (test data in `.claude/skills/evido/tests/ukazka/`). The only exception
is the **Diagnoses page with the 3D body map**: it comes from the author's own records, with the author's consent
(body areas and counts only – no diagnosis names or dates). The interface in the screenshots is Czech; the app is also available in Slovak, English and German.

## What you need
- A computer with Windows, macOS or Linux and **Python 3.10 or newer**. Tested on Windows 11; macOS and Linux should
  work – feedback welcome.
- A paid [Claude](https://claude.com/pricing) subscription that includes Claude Code (the assistant you will talk to) –
  **Claude Pro is enough**. The free Claude plan does not include Claude Code; instead of a subscription you can pay per
  use with a Claude Console (API) account (checked December 2026; current prices at the link).
- About 20 minutes to install. No programming – you control everything by typing ordinary sentences.
  Not comfortable installing programs? Someone more experienced can do the installation for you (about 20 minutes);
  after that you just type.
- Only for the optional phone access: a free Cloudflare account and Node.js (Claude guides you; see below).

**How much of your plan it uses (measured, December 2026, Claude Opus 5.5):** the quick start – from "let's start"
through language, consent, your goal and five questions to a first assessment and your app – took 7 messages and
about 45 model calls. That is roughly **4.7 million input tokens (about 98 % re-read from the cache, which is cheap)
and 26,000 output tokens**, about **2.3 USD at API prices**. On a Pro or Max plan it simply counts toward your usage
limits and fits comfortably into one session. Later, everyday questions are much smaller: the first message of a
conversation loads about 25,000–30,000 tokens and building the app itself costs almost nothing, because it runs in
Python on your computer. Reading a long medical report or the full intake interview uses more.

**Unfamiliar words, one sentence each:** *Python* is a free program that runs Evido's helper tools. *VS Code* is a free
editor in which you chat with Claude. *Claude Code* is the version of Claude that can work with files on your computer.
*GitHub* is the website where Evido is published. A *ZIP* is one compressed file that contains a whole folder.
A *command* is an instruction that Claude runs on your computer (Evido's own tools are allowed in advance, you allow anything else).

## Installation, step by step
1. **Python 3.10 or newer** (helper tools): download it from [python.org](https://www.python.org/downloads/) and
   install it. On Windows, **tick "Add python.exe to PATH"** during installation (if typing `python` opens the
   Microsoft Store, turn off the "App execution aliases" for Python in Windows settings). On macOS and Linux the
   command is usually `python3` – Claude knows this. On macOS, install Python from python.org even if the system
   offers its own; to check, open Terminal and type `python3 --version` (you should see 3.10 or higher).
2. **VS Code** (the program in which you talk to Claude): download it from
   [code.visualstudio.com](https://code.visualstudio.com/) and install it.
3. **Claude Code extension:** in VS Code, click the Extensions icon on the left (four squares), search for
   "Claude Code", click Install and sign in with your Claude account. *You should see the Claude icon in VS Code and
   a chat box after signing in.*
4. **Evido:** on the project's GitHub page (https://github.com/MiroTheNut/evido-health-skill) click the green
   **Code → Download ZIP** button. Unzip it into a folder you
   will keep (e.g. Documents/Evido).
5. In VS Code choose **File → Open Folder…** and pick the unzipped folder. If VS Code asks whether you trust the folder,
   confirm.
6. Open the Claude panel (the Claude icon at the top right or in the left bar) and type
   **"Install the libraries for Evido"**. Claude does it for you (answer "Yes" when it asks to run commands).
   *You should see Claude report that the libraries are installed.*
7. Type **"let's start"**. *You should see Claude create your `personal-data/` folder and ask which language you want.*

Prefer the terminal? Claude Code also works as a command-line tool (CLI): open a terminal in the Evido folder, run
`claude` and type the same sentences.

**Without VS Code – just the app with chat:** install Python (step 1) and Claude Code as a command-line tool
([claude.com/claude-code](https://claude.com/claude-code)), sign in once by typing `claude` in a terminal, then
double-click **`Evido.bat`** (Windows) or **`Evido.command`** (macOS; on Linux run `./Evido.command`) in the Evido
folder. It offers to install the libraries, creates your `personal-data/` folder, builds your app and opens it in the
browser; click "Chat" there and the chat runs the intake interview. Keep the black window open while you use Evido.
The chat covers the basics – questions, explanations, writing to your records, processing a report. Setting up
name blackout, the phone copy or backups still happens in Claude Code.

**Permission prompts:** Evido's own tools (`python -I -X utf8 .claude/skills/evido/tools/…`) are allowed in advance
in the project's `.claude/settings.json`, so Claude runs them without asking. For anything else Claude asks first. If a command looks unfamiliar, deletes
something or sends data online, answer "No" and ask Claude what it does. **Simple rule: if you are not sure, ask
"what does that command do?" before you allow it.**

## How it works
- **The start (10 minutes):** Claude asks which language you want and where you live, explains how your data is
  handled and asks **what you want to work on** – prevention, weight, fitness, medicines and supplements, a specific
  complaint, or a condition you are treated for. After five questions you get your first advice and your app.
- **Then, step by step:** add reports, results and medicines (photos or PDFs are fine) and Claude asks about the rest.
  Nothing is mandatory; you can skip any question.
- **Open the app** by typing "open the web app". It runs only on your computer.
- **Phone access (experimental):** say "I want it on my phone" and Claude sets it up step by step. A copy of the app
  **with your data** is then uploaded to **your own Cloudflare account**, behind a Cloudflare Access login (your e-mail
  and a one-time code); only you can log in. Recommended: encrypt the copy with your own password, so Cloudflare
  stores only unreadable data. On the phone you then go through two steps: the Cloudflare login (e-mail and code)
  checks that it is you, and your own password unlocks the data – needed only once per device. Why both: the login
  keeps strangers out, but without your password Cloudflare itself could read the copy. Skip this if you prefer everything to stay
  on your computer.
- **Chat with Claude from your phone (Remote Control):** the phone app above is for viewing. To *talk* to Evido from
  your phone – add a report, ask a question – run `claude remote-control` in a terminal in the Evido folder, leave it
  running and open the session in the Claude mobile app. Everything still runs on your computer (it must stay on) and
  nothing is uploaded to Cloudflare. Needs Claude Code in the terminal and a Pro plan or higher; see the
  [Remote Control docs](https://code.claude.com/docs/en/remote-control.md). Not tested on a phone yet – feedback welcome.
- **Prefer an app to VS Code?** The Claude desktop app (Windows, macOS) has a **Code** tab that works with a local
  folder: open the Evido folder there and type the same sentences ([docs](https://code.claude.com/docs/en/desktop.md)).
- **Evido as a Claude Project (read-only, no computer needed):** say "I want Evido in the Claude app". Claude prepares
  two files for you to upload yourself: the skill (no personal data) and a snapshot of your data, plus instructions
  for a Project in the Claude app (web, phone, desktop). There you can ask questions and send videos or articles to
  check even when your computer is off, but nothing is saved: Claude sums up what should be recorded and you paste it
  into Claude Code at home. Uploading the snapshot stores your health data in your Claude account – your choice;
  a personal account is better than a work one. Needs skills and code execution enabled in claude.ai.
- **Chat in the local app:** when the app runs from Claude Code on your computer, a **Chat** button in the
  bottom-right corner lets you chat with Evido right on the page (prototype; not on the phone copy). Because it never asks for
  permission, it may read only your personal folder and the skill and fetch pages only from verified health sources
  (PubMed, WHO, NICE, SÚKL and similar); to check another link, such as an article, use Claude Code.

### What you can tell Claude

| Situation | Type |
|---|---|
| You saw a doctor | "I was at the doctor's, here is the report" + photo or PDF |
| Blood results arrived | "Here are my results" + photo |
| Something bothers you | "I have heartburn", "my back has hurt for a week" |
| You measured something | "Blood pressure 128/82, weight 72 kg" |
| A new medicine or supplement | "I started taking…" + photo of the box |
| Going to the doctor | "Prepare a sheet for my doctor visit" |
| Evido without your computer | "I want Evido in the Claude app" |
| Prevention | "How am I doing with prevention?" |
| Food, weight loss | "I want to lose weight", "how much should I eat?" |

## What it does
- **Overview:** how you are doing at a glance, a "Watch out – discuss with your doctor" box (e.g. a risky medicine
  combination, a very unusual result or a complaint lasting too long), your next tasks and a 3D map of your body.
- **Reports and results:** transcribes and explains reports (photos too), lab results with charts for a period you
  choose and a one-sentence summary, warnings for very unusual values. Home urine test strips (URS-14 and similar):
  type in the result or let it be read from a photo next to the colour chart, also in the chat window (experimental).
- **Medicines and supplements:** schedule, total doses vs. safe upper limits, known interactions looked up in verified
  sources when you add a medicine or ask (e.g. a blood thinner with ginkgo or ibuprofen) – not a substitute for your
  pharmacist.
- **Vaccination and prevention:** what your health insurance covers and when – what you have done, what to do now,
  what is coming within five years and later by age, plus self-examination (ready for Czechia; elsewhere Claude looks
  the rules up); plan and calendar.
- **Complaints:** a short summary and timeline, warning signs to watch for (always with the advice to see a doctor),
  self-care tips from guidelines, questions for your doctor, and a "time to see a doctor" note when a complaint lasts
  longer than it should.
- **Doctor:** a patient card for paramedics and a new doctor, a printable sheet for your visit.
- **Watch and phone data (iPhone Health):** export everything from the Health app and give the ZIP to Claude – steps,
  sleep, resting heart rate, heart rate variability and VO2max become monthly charts under Lifestyle. It is read on your
  computer and only daily totals are kept (GPS routes and ECGs are not read). Android is not supported yet.
- **Search** across all your records, with the matches highlighted.
- **Extras:** diet principles and how much to eat, "what if" simulations, health games, From research (new studies and health claims checked
  against studies).

## Where your data is and who reads it
- **Health records are deeply personal.** They are among the most sensitive things about you – what you share with
  Claude is your decision and your risk. Read this whole section before you start.
- **To be clear up front:** the files stay with you, but whatever Claude reads (reports, results, your conversation)
  is sent to Anthropic's servers in the USA to be processed. So this is not full privacy – decide with that in mind
  (details below).
- Everything personal lives in the `personal-data/` folder on your computer. It is **never sent** to the project on
  GitHub. Evido has **no server and no user database** – the author never sees your data, so there is nothing to leak
  centrally. Your computer is what protects it: use a login password and turn on disk encryption (BitLocker on
  Windows, FileVault on a Mac); Claude reminds you.
- What Claude reads is processed by Anthropic (as with any cloud AI). The skill explains this first and asks for your
  consent. Whether your chats may be used to train Anthropic's models is your choice: check the "Model Improvement"
  setting in Claude's privacy settings ([how it works](https://privacy.claude.com/en/articles/10023580-is-my-data-used-for-model-training)).
  Anthropic processes the data outside the EU (mostly in the USA) under its own terms – read them before you decide,
  especially for health data. On a work account your organisation's admin controls these settings; a personal account
  is better for health data.
- **Want Claude to see less?** Anonymise documents before you give them to Claude: black out or crop your name,
  national ID number, address, insurance number and the doctor's stamp (on paper with a marker before scanning, in
  a PDF or photo with any editor). Evido works the same without them. The health content itself (diagnoses,
  results, medicines) still has to be read, otherwise there is nothing to evaluate. **Blacking out is not anonymity,
  though:** Anthropic knows which account the documents came from, and a combination of diagnoses, medicines and test
  dates can identify a person even without a name. Blacking out only removes the extra details.
  **PDFs with text are blacked out automatically:** before Claude reads such a PDF, `pdf_text.py` hides national ID
  and insurance numbers, phone numbers, e-mails, bank accounts (IBAN) and addresses on your computer – and, after a
  one-time setup you run yourself in a terminal (`zacernit.py nastavit`, only salted hashes are stored), also your name
  and home address. **Photos and scans** can be blacked out too, if you install the free local OCR program
  Tesseract: save them into the `dokumenty/` folder instead of pasting them into the chat, and Claude makes a copy
  with black boxes. Check that copy yourself before Claude reads it – OCR can miss a stamp, handwriting or a badly
  readable line.
- If you turn on phone access, a copy of the app with your data is stored in your own Cloudflare account (see above).
  The login and the fingerprint lock control **who gets in**. **Turn on encryption with your own password** (Claude
  offers it; you type the password yourself in a terminal) and the copy is encrypted before upload – Cloudflare then
  stores only unreadable data, and your phone decrypts it after you enter the password once. Without it the copy is
  not encrypted with a password of yours.
- **Sensitive records stay on your computer:** a diagnosis, report or family-history entry you mark as sensitive
  (e.g. psychiatry or genetics – Claude asks) is left out of the phone copy and the patient card. Claude still reads it.
- National ID numbers, insurance numbers and passwords are never stored.
- **Backup:** at the start Claude agrees a backup with you (folder sync via Google Drive / OneDrive, or an encrypted
  archive). Without a backup you lose your data if you lose your computer.

## Updating and deleting
- **Evido tells you about updates:** at the start of a conversation, at most once a week, Evido asks GitHub for the
  number of the latest version. Nothing about you is sent – GitHub only sees your internet address. If there is a newer
  version, Claude tells you and offers to update. Don't want this? Tell Claude "don't check for updates".
- **New version:** your data is only in `personal-data/`. Download the new ZIP, unzip it into a **new** folder, then
  **move** the `personal-data/` folder from the old folder into the new one and open the new folder in VS Code. Keep
  the old folder until you have checked that everything works. (With git: `git pull` – your data is not in the
  repository and stays untouched.) What changed is in the [changelog](.claude/skills/evido/CHANGELOG.md).
- **Delete everything:** delete the Evido folder (including `personal-data/`), its backup copy and, if you set up
  phone access, the project in your Cloudflare account.

## Languages
- The assistant talks and writes in your language. Content it writes (recommendations, transcripts, diet principles) stays
  in that language – nothing is auto-translated.
- The app interface is available in **Czech**, **Slovak**, **English** and **German** (Slovak, English and German are in beta – translated
  with AI help and not yet checked by native-speaking reviewers). The logo subtitle ("My health") follows your
  language. For another language, Claude offers to translate the interface into it (it may need topping up after
  updates of the skill).
- **Countries:** the ready-made preventive-care rules, emergency numbers and units are for **Czechia** and, in beta,
  **Slovakia** and **Germany** (statutory health insurance – G-BA and STIKO rules; German lab units mg/dl are understood). For other
  countries Claude looks up the local rules for you.
- The skill's own instructions are written in Czech; Claude follows them in any language.

## Frequently asked questions
- **What does it cost?** Evido is free. You only pay for Claude: a Pro plan or higher, or pay-per-use API credit – the free plan does
  not include Claude Code.
- **Can it be wrong?** Yes. Claude can misread a report or miss an interaction, and guidelines change. That is why
  every piece of advice shows its source, assumptions are labelled "AI reasoning", and nothing about medicines
  changes without your doctor. Check anything important with your doctor or pharmacist.
- **What if I stop?** Your data stays in your folder as ordinary files (JSON, PDF). The app keeps working without
  Claude; it just stops updating.
- **Does it work outside Czechia?** Germany is supported in beta: German or English interface, German preventive-care
  rules (GKV check-ups and cancer screening, STIKO vaccinations) and German units (mg/dl). Elsewhere it works partly:
  Claude talks in your language and the interface can be Czech, English or German, but Claude has to look up your
  country's preventive-care rules, and the heart-risk scores have to be matched to your country's risk region. Expect
  more manual steps and check the results with your doctor. The *More or less?* food game uses Czech dishes and
  portions, so it is offered only in Czech.

## Feedback
Found a bug or have an idea? Tell Claude "prepare a report for the author of Evido". It writes a short report without
your personal data, shows it to you and saves it as a file. You send it yourself through the
[issue form](https://github.com/MiroTheNut/evido-health-skill/issues/new/choose) (issues are public, so the form asks you to
confirm there is no personal or health data). The same guide is in the app: footer → "Nahlásit chybu" (Report a bug).
If you add screenshots, crop or cover anything personal first. Claude never sends anything on its own.
Security problems or personal data posted by mistake: see [SECURITY.md](SECURITY.md).

## Medical review – help wanted
Are you a doctor, pharmacist, nurse or another health professional? The technical side of Evido is tested, but the
medical content – safety rules, Czech preventive-care rules, risk calculators, the myths game – should be checked by
someone from the field, not left to the AI. One area or even one rule helps, no installation needed:
**[what to look at and how to report it](docs/medical-review.md)**.

## For advanced users
- **OpenAI Codex or Google Antigravity instead of Claude Code:** both read `AGENTS.md` and the skill in `.agents/skills/`,
  and the local web chat can use them when Claude Code isn't installed. Privacy locks are weaker there: Codex enforces
  only blocked commands (`.codex/rules/`, after you trust the project), Antigravity only rules you add once with
  `python -I -X utf8 .claude/skills/evido/tools/agenti.py antigravity --zapsat`, and neither can block reading a folder.
  Your text goes to OpenAI or Google instead of Anthropic. Details: `.claude/skills/evido/reference/instalace.md`.
- Clone instead of ZIP: `git clone https://github.com/MiroTheNut/evido-health-skill.git`
- Libraries by hand: `pip install -r .claude/skills/evido/requirements.txt` (Windows pitfalls:
  `.claude/skills/evido/reference/instalace.md`).
- History of your data: make `personal-data/` its own private git repository (`git init` inside it); the skill then
  saves your data there after each step.
- Structure:

  ```text
  .claude/skills/evido/   the skill: SKILL.md, guides (reference/), tools (tools/), template (template/), fictional test users (tests/)
  docs/img/               screenshots for this README (fictional demo person; body map from the author's records)
  personal-data/          your personal data – created on first start, never committed
  ```

## Disclaimer
Evido is provided "as is", without warranty of any kind (see the MIT [LICENSE](LICENSE)). It works with an AI model
(Claude), whose output can be wrong or incomplete. The author is not responsible for what the AI suggests, for
decisions made on the basis of it, or for how others use, change or redistribute this software. You use Evido at your
own responsibility; check anything important for your health with your doctor, pharmacist or another health professional.
Which health data you share with Claude (Anthropic) and, if you choose, Cloudflare is also your decision and your risk –
the author has no access to your data and so can neither protect nor delete it.

## License
MIT – see [LICENSE](LICENSE). Fonts, icons, the 3D body model, three.js and food data keep their own licences – see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). When sharing modified versions, keep the author attribution and a link to this
repository (the app footer includes it).

The WHO-5 Well-Being Index (questionnaire text) is © World Health Organization, licensed
[CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/) – non-commercial use only; it is not covered
by the MIT license.
