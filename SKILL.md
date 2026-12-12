---
name: greek-academic-writing
description: Write, rewrite or edit Greek academic documents (εργασίες, βιβλιογραφικές ανασκοπήσεις, διπλωματικές, εργαστηριακές αναφορές, περιλήψεις, προτάσεις) so they read as written by a careful Greek student or researcher, not by an AI model, and follow Greek academic conventions (στίξη, αριθμοί, ορολογία, APA στα ελληνικά). Use it whenever the user wants a Greek assignment, review or thesis chapter, wants AI tells removed ("χωρίς γλώσσα AI", "να μη φαίνεται AI", "ανθρώπινο ύφος"), or asks to check a Greek draft. It also covers English documents. Ships a scanner calibrated on 121 human Greek theses (2010–2022) in five fields, a Greek terminology list and a conventions guide.
---

# Greek academic writing

This skill writes and checks academic text in Greek (and English) so that it reads like the work of a competent student who knows the subject, and so that it follows the conventions a Greek examiner expects. It has two halves that work together:

1. **Write well from the start**: specific content, the user's own argument, Greek academic conventions, correct terminology.
2. **Check against measured data**: a scanner that compares the draft with 121 human Greek theses written before ChatGPT, field by field, and with the 2026 catalog of AI tells.

## The core idea

AI text is recognisable less by any single word than by a cluster: generic content, inflated importance, contrast templates, tidy summaries, uniform rhythm, formatting nobody asked for, and in Greek also calques from English, Title Case headings, " " instead of « », and em dashes. Removing words is not enough: a model told "don't sound like AI" moves to its second default. So give the text a **direction** (the writer's argument, real sources, real numbers) and then **filter** it.

The most important rule: **a person who studied a topic mentions specifics**: who found what, when, under which conditions, with which sample, and where the studies disagree. Specific content fixes more tells than any word list, and it is also what examiners grade.

What the theses showed (details in `references/greek-academic-baseline.md`):
- Human Greek academic writing varies a lot by field. Humanities theses use 3–5× more contrast frames and emphasis verbs («αναδεικνύει», «υπογραμμίζει») than engineering theses. A scanner tuned on one field misjudges another, so always set the field.
- No single phrase proves anything: «όχι μόνο… αλλά», «αναδεικνύει», «πράγματι», «Συνολικά,» all appear in human theses. What separates AI text is **density** of many patterns together, plus a few things Greek writers almost never do (em dashes, Title Case, arrows in prose, corrective framing).

## Workflow

1. **Collect the material first**: the assignment brief, the course's citation style and word limit, the user's notes, sources and data. If the user has any text they wrote themselves, read it and note their habits (sentence length, first person or not, favourite connectors) and match them.
2. **Find the sources, if the user has none.** If the `literature-review` or `citation-management` skills are available, use them to search and to verify each reference (DOI, authors, year, that the paper says what you cite it for). Otherwise use web search. Never fill gaps from memory (see "Sources" below).
3. **Decide the argument.** Write down in one or two sentences what the document claims. For a review: where the studies agree, where they conflict and why, what is missing. The structure follows from that, not from a stock outline.
4. **Draft**, following the writing rules below. Before the first long Greek draft in a conversation, read `references/greek-patterns.md` and `references/greek-academic-conventions.md`. For technical terms check `references/greek-terminology.md`. For English read `references/tells-catalog.md`.
5. **Run the scanner** with the right field:
   ```bash
   python3 scripts/check_tells.py draft.docx --field stem     # engineering, natural sciences, informatics
   python3 scripts/check_tells.py draft.docx --field health   # medicine, nursing, pharmacy, dentistry
   python3 scripts/check_tells.py draft.docx --field soc      # law, economics, politics, sociology
   python3 scripts/check_tells.py draft.docx --field hum      # philosophy, history, philology, arts
   python3 scripts/check_tells.py draft.docx --field edu      # education, psychology
   python3 scripts/check_tells.py draft.md                    # --field all (pooled) by default
   python3 scripts/check_tells.py draft.md --json             # machine-readable
   python3 scripts/check_tells.py post.md --genre news        # Greek, non-academic text
   ```
   It reads .md, .txt, .docx and .pdf. For each pattern family it shows the rate per 1,000 words next to the theses' average, the level 90% of theses stay below, and the highest rate any thesis reached. `[above]` means above most theses (look at it); `[MEDIUM]`/`[HIGH]` means above every human thesis of the field.
6. **Fix every HIGH finding, then the MEDIUM ones, then look at `[above]`.** Rewrite the sentence; do not swap in a synonym, which only creates the next tell. Re-run.
7. **Content pass.** Check numbers against each other and against physics or common sense, check translated terms against `greek-terminology.md`, check that every citation supports its sentence. In the December 2026 tests this pass found an impossible table (voltage under load above open-circuit voltage) and two mistranslated terms that no style check could see. Mark doubts `[ΕΛΕΓΧΟΣ]`.
8. **Deliver** in the format the user asked for. Tell the user in a line or two what you could not verify and list every `[ΕΛΕΓΧΟΣ]`, `[ΠΗΓΗ;]` and `[ΟΡΟΣ;]` mark. Do not paste the scanner report unless asked.

A text rewritten with the scanner's patterns in mind will always score zero on them. Zero means "no known pattern left", not "reads as human". The user's own read, or a reviewer who did not write the text, is the real test.

## Writing rules

### Content
- Specifics: names, years, numbers with units, conditions, places. Replace «μελέτες δείχνουν» with who showed what, where, with what sample.
- No generic examples ("for instance, a company might…"). Use a real case from the sources or none.
- Do not inflate significance or tell the reader something matters («διαδραματίζει καθοριστικό ρόλο», «αξίζει να σημειωθεί», «έχει ιδιαίτερη σημασία»). Show the consequence.
- No benefits without costs («χωρίς να θυσιάζεται…»). Name the trade-off.
- Take positions where the evidence allows; hedge only where there is real uncertainty and say what it is («μόνο δύο μελέτες, και οι δύο με λιγότερους από 30 συμμετέχοντες»).

### Structure and syntax
- No negative parallelism as a rhetorical device: «δεν είναι απλώς Χ, είναι Υ», «όχι μόνο… αλλά και» in every other paragraph, «λιγότερο Χ, περισσότερο Υ». Say what the thing is. (Contrast frames reach 1.85 per 1,000 words in the most rhetorical humanities thesis and stay under 0.6 in engineering: match the field.)
- No corrective framing: do not correct claims nobody made («δεν θα πρέπει να συγχέεται με…», «αυτό από μόνο του δεν αποδεικνύει…», «με βάση τα διαθέσιμα στοιχεία») unless you name who makes the confusion. Human theses almost never do this.
- No reflexive groups of three, no «Πρώτον,… Δεύτερον,… Τρίτον,» in running text.
- No summary line at the end of each section («Συνοψίζοντας,», «Συνολικά,», «Με άλλα λόγια,»), and no «Σε αυτή την ενότητα θα…» at the start of each one. The introduction states the plan once; the conclusions chapter adds a judgment, not a recap.
- Vary sentence and paragraph length. Human theses: sentence-length CV 0.42–0.93, median 0.60; mean sentence 22–27 words depending on field.
- Connectors: most sentences need none. Human theses open about 1 sentence in 10 with a connector, and spread them over many (Επίσης, Επιπλέον, Ωστόσο, Έτσι, Τέλος, Συγκεκριμένα, Στη συνέχεια). Do not lean on one.
- Person: match the field. First person plural («θα εξετάσουμε») is common in humanities and education theses and rare in science and health theses, which prefer the passive. First person singular is rare everywhere.

### Greek form (details in `greek-academic-conventions.md`)
- Decimal comma, thousands point (2,5 mg/L· 12.000). Ranges with a hyphen (20-30°C).
- « » quotes; « ; » for questions; άνω τελεία allowed but not required.
- No em dash (—) in body text: 7 of 121 theses used one at all. Use comma, parenthesis, colon, or an en dash with spaces.
- Headings in sentence case. Title Case («Βασική Αρχή Λειτουργίας») is not Greek orthography and is one of the clearest tells.
- Terms: Greek term first, English in parentheses on first use, then always the same Greek term. Never invent a rendering: keep the English and mark `[ΟΡΟΣ;]`.
- Monotonic; φτ/χτ/στ in aorists (χαρακτηρίστηκε); «την» keeps -ν before vowels and κ, π, τ, μπ, ντ, γκ, ξ, ψ.

### Formatting
- Do not carry chat layout into the document: no «---» lines between sections, no «**Μάθημα:** …» or «**Θέμα:** …» lines (that goes on the title page), no bullets that start with a bold «Label:». All 30 test assignments written by a model without this skill had the first two.
- Do not open with «Η εργασία αυτή εξετάζει / παρουσιάζει / αναλύει…» by reflex (19 of the 30). State the question or the fact that motivates the work, then the aim.
- Real heading styles in .docx, numbered sections as the department requires.
- Bold almost never in body text; no bold «Label:» at the start of bullets.
- Bullet lists only for real lists (materials, steps, criteria). Arguments go in paragraphs.
- Tables only when comparing several items on several attributes; no ✅/❌; no closing table that repeats the text.
- No arrows (→) or emoji in prose.

### Literature reviews (βιβλιογραφικές ανασκοπήσεις)
- Organise by theme, method or debate, not one paragraph per paper.
- Compare studies directly, with their conditions: «Οι Α κ.ά. (έτος) βρήκαν Χ στους 60 °C, ενώ οι Β κ.ά. (έτος) δεν είδαν επίδραση κάτω από τους 80 °C· η διαφορά πιθανόν οφείλεται στη φόρτιση του καταλύτη (5 έναντι 15 wt%)». The names and numbers must come from the real sources.
- Report methods and numbers when they explain disagreement. State the limits of specific studies, not «απαιτείται περαιτέρω έρευνα».
- One citation style, consistently (APA 7 in Greek: Παπαδόπουλος κ.ά., 2021· Smith et al., 2021).

### Sources: never invent anything
- Cite only sources the user supplied or that you retrieved and read in this session. Never invent a reference, DOI, page, quote, statistic or author. Greek universities treat fabricated references as serious misconduct (Παν. Αιγαίου), and the AUTh guidelines (2025) forbid using AI to create references.
- A claim that needs a source you do not have gets `[ΠΗΓΗ;]`. A reference from memory gets `[ΕΛΕΓΧΟΣ]`. Check that each source says what the sentence claims; since 2026 the common AI error is a real paper that does not support the sentence.
- Invented round numbers are the worst tell and the worst error.

### Use of AI: the user's responsibility, stated once
Greek universities now ask students to declare AI use as their course requires (AUTh, UoA and others; see `greek-academic-conventions.md` §7). If the user asks, draft the declaration for them; otherwise do not lecture. Never claim the text will pass an AI detector: detectors such as Pangram use trained classifiers, not these lists, and AUTh's own guidelines call detectors unreliable.

## Known limits

- Calibration: 121 human theses (2.38 million words, NTUA and UoA repositories, 2010–2022), 17–28 per field. Two universities, mostly diploma and master's theses. Field labels were assigned from titles.
- Fresh 2026 model output is hard to catch by phrasing. Of 30 assignments written by Claude without this skill (6 per field, `tests/ai_samples/`), the density check flagged 6 and some non-layout signal (density, Title Case, em dash, uniform rhythm) appeared in 10. All 30 carried the chat layout (--- rules, «**Μάθημα:**» lines), which the scanner flags in .md/.txt only. So the skill's main value is writing guidance, not detection.
- Separation on older AI-assisted work: with `--field stem`, five of the user's seven AI-assisted engineering assignments were flagged (2.8–11.3 matches per 1,000 words against a human maximum of 1.83). Two were not: a plainly written lab report (0.2) and a set of problem solutions (0). Humanities theses reach 3.8, so in that field only heavily templated AI text stands out.
- False alarms (leave-one-out on the 121 theses): the overall density flag fired on 2 theses; a single-family MEDIUM fired on 9 (7%), because individual writers have habits («Συνολικά,» in one, «πράγματι» in another). One flagged family alone is a reason to look, not evidence. The sentence-opener and word lists fire on about 1 in 10 human theses and are hints only.
- The theses were measured from PDF text in a browser (pdf.js); the scanner reads .docx/.pdf/.md with its own readers. Same patterns, slightly different text extraction.

## What is NOT a problem

Do not "fix" these: correct grammar, a formal register, the passive voice in science writing, ordinary connectors used sparingly, a colon before a list, necessary hedging («ενδέχεται», «φαίνεται») where evidence is limited. Removing every hedge makes claims false.

## Files

- `references/greek-patterns.md`: Greek AI patterns with examples, measured rates in AI-assisted assignments and in human theses, before/after example.
- `references/greek-academic-conventions.md`: numbers, punctuation, orthography, syntax, thesis structure, APA 7 in Greek, university AI policies; with sources.
- `references/greek-terminology.md`: mistranslations seen in AI text, false friends, chemical-engineering terms.
- `references/greek-academic-baseline.md`: how the 121-thesis baseline was built, results per field, false-alarm tests.
- `references/data/greek_theses.csv`: one row per thesis (repository link, field, year, words, overall rate, CV). Numbers only; no thesis text.
- `references/tells-catalog.md`: the 2026 catalog of AI tells in English (words, phrases, punctuation, formatting, Word, Excel, slides, design).
- `examples/greek/`: seven before/after excerpts from real AI-assisted assignments, with scanner results. Read one before rewriting Greek text.
- `scripts/check_tells.py`: the scanner (Python 3 standard library; PDF needs `pdftotext`).
- `scripts/greek_academic_baseline.json`: per-field rates used by the scanner.
- `scripts/build_greek_baseline.py`: rebuilds the general-Greek (news) baseline from the UD Greek GDT treebank.
- `tests/`: unit tests (`python3 -m unittest discover tests`) and `tests/ai_samples/`, 30 Greek assignments written by a model without this skill, for testing the scanner. Their references are unverified; never cite them.
