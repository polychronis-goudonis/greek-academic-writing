# greek-academic-writing

[![tests](https://github.com/polychronis-goudonis/greek-academic-writing/actions/workflows/tests.yml/badge.svg)](https://github.com/polychronis-goudonis/greek-academic-writing/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Γλώσσα: Ελληνικά](https://img.shields.io/badge/γλώσσα-ελληνικά-0d5eaf)

**Οδηγίες και έλεγχος για ελληνικά ακαδημαϊκά κείμενα γραμμένα με AI: Claude, ChatGPT, Gemini ή οποιοδήποτε άλλο εργαλείο. Βαθμονομημένο σε 121 ανθρώπινες διπλωματικές.**

Εργασίες, βιβλιογραφικές ανασκοπήσεις, διπλωματικές: να διαβάζονται σαν γραμμένες από φοιτητή που ξέρει το θέμα, όχι σαν απάντηση chat, και να ακολουθούν τις ελληνικές ακαδημαϊκές συμβάσεις (στίξη, αριθμοί, ορολογία, APA στα ελληνικά).

> **Πριν** (εργασία γραμμένη με AI):
> Συνοψίζοντας, η αξία της XCT στη μελέτη μπαταριών στερεάς κατάστασης βασίζεται σε τρεις κυρίως τεχνικές. Πρώτον, επιτρέπει τρισδιάστατη χαρτογράφηση…
>
> **Μετά** (με το skill, ίδιες πηγές):
> Στο κελί LPS των Hao et al. (2025) η ρωγμή διαπερνούσε όλη την πελέτα μετά τον πρώτο κύκλο, ενώ το βραχυκύκλωμα εμφανίστηκε στον 15ο. Σε όλο αυτό το διάστημα το κελί φαινόταν ηλεκτροχημικά να λειτουργεί κανονικά.

## Γρήγορη εκκίνηση

1. **Claude** (και εργαλεία με Agent Skills): κατέβασε το `greek-academic-writing.skill` από τα [Releases](../../releases) και πρόσθεσέ το στα skills σου.
   **ChatGPT, Gemini, Copilot ή οποιοδήποτε άλλο AI:** αντέγραψε τις οδηγίες από το [`PROMPT.md`](PROMPT.md) στις προσαρμοσμένες οδηγίες, σε ένα Custom GPT ή σε ένα Gem.
2. Ζήτα: «Γράψε μου βιβλιογραφική ανασκόπηση 1500 λέξεων για… με αυτές τις πηγές».
3. Για να ελέγξεις οποιοδήποτε κείμενο, όποιο AI κι αν το έγραψε:

```bash
python3 scripts/check_tells.py εργασία.docx --field stem   # stem, health, soc, hum, edu ή all
```

*English summary below.*

## Τι κάνει

- **Γράφει με κανόνες που προέρχονται από μετρήσεις.** Συγκεκριμένο περιεχόμενο αντί για γενικότητες, χωρίς τα σχήματα που επαναλαμβάνουν τα μοντέλα («δεν είναι απλώς…», «Συνοψίζοντας,» σε κάθε ενότητα, Title Case στους τίτλους, μακριές παύλες), σωστή ελληνική στίξη, αριθμοί και ορολογία.
- **Ελέγχει ένα κείμενο** (.docx, .pdf, .md, .txt) και το συγκρίνει με **121 ανθρώπινες ελληνικές διπλωματικές** γραμμένες πριν το ChatGPT (2010–2022, ~2,4 εκατ. λέξεις), χωριστά για πέντε τομείς: θετικές επιστήμες και μηχανικοί, υγεία, κοινωνικές επιστήμες, ανθρωπιστικές, εκπαίδευση.
- **Δεν επινοεί πηγές.** Όπου λείπει πηγή βάζει `[ΠΗΓΗ;]`, όπου η πηγή είναι από μνήμη `[ΕΛΕΓΧΟΣ]`, όπου δεν είναι βέβαιος για όρο `[ΟΡΟΣ;]`.

## Τι ΔΕΝ κάνει

- **Δεν είναι εργαλείο για να «περνάει» κείμενο από ανιχνευτές AI.** Ανιχνευτές όπως το Pangram χρησιμοποιούν νευρωνικά δίκτυα, όχι λίστες φράσεων, και κανείς δεν μπορεί να εγγυηθεί αποτέλεσμα. Το skill βελτιώνει το κείμενο· δεν το κρύβει.
- **Δεν αντικαθιστά τους κανόνες του μαθήματός σου.** Τα ελληνικά πανεπιστήμια ζητούν πλέον δήλωση χρήσης AI (π.χ. Γενικές Αρχές ΤΝ ΑΠΘ, 2025). Αν το μάθημά σου τη ζητά, ισχύει όσο ανθρώπινο κι αν είναι το κείμενο. Το skill μπορεί να σου συντάξει τη δήλωση.

## Πόσο αξιόπιστος είναι ο έλεγχος

| Δοκιμή | Αποτέλεσμα |
|---|---|
| 121 ανθρώπινες διπλωματικές (leave-one-out) | Σήμανση συνολικής πυκνότητας σε 2. Σήμανση μίας οικογένειας μοτίβων σε 9 (7%). |
| 7 πραγματικές εργασίες Χημικών Μηχανικών, κυρίως με AI | 5 σημάνθηκαν (2,8–11,3 μοτίβα ανά 1.000 λέξεις· οι διπλωματικές μηχανικών φτάνουν έως 1,83). |
| 30 εργασίες που έγραψε μοντέλο του 2026 χωρίς το skill, 6 ανά τομέα | Η πυκνότητα μοτίβων ξεχώρισε μόνο 6. Η διάταξη chat («---», «**Μάθημα:**») βρέθηκε και στις 30. |

Με απλά λόγια: τα σύγχρονα μοντέλα γράφουν ελληνικά πολύ πιο «καθαρά» από πριν, και μια λίστα φράσεων δεν αρκεί για να τα πιάσει. Γι' αυτό το skill δίνει βάρος στο πώς γράφεται ένα καλό κείμενο: συγκεκριμένο περιεχόμενο, πραγματικές πηγές, σωστά ελληνικά.

Ο τομέας μετράει: ένα φιλολογικό κείμενο έχει φυσιολογικά 3 έως 5 φορές περισσότερα «αναδεικνύει» και «όχι μόνο… αλλά» από ένα κείμενο μηχανικού. Γι' αυτό υπάρχει το `--field`.

Λεπτομέρειες: `references/greek-academic-baseline.md`. Τα δεδομένα ανά εργασία (χωρίς κείμενο, μόνο αριθμοί και σύνδεσμος στο αποθετήριο): `references/data/greek_theses.csv`.

### Παράδειγμα εξόδου (συντομευμένο)

```
$ python3 scripts/check_tells.py xct.docx --field stem
Language: el · Prose words: 4048 · Greek baseline: academic, field stem
All pattern matches: 25 (6.18/1,000 words; 90% of human theses below 1.51)

== Pattern families (per 1,000 words; human theses: average / 90% below / highest) ==
  [MEDIUM]  0.74 (0.19/0.37/0.55)  ×3   Contrast frames (δεν… αλλά, όχι μόνο… αλλά, δεν είναι απλώς)
  [MEDIUM]  0.99 (0.08/0.27/0.68)  ×4   Emphasis verbs (αναδεικνύει, υπογραμμίζει, καταδεικνύει)
  [HIGH]    2.47 ( 0.1/0.22/0.24)  ×10  Enumerations (Πρώτον… Δεύτερον…, «τρεις βασικοί…»)

== Formatting and rhythm flags ==
  [HIGH] all pattern families together: 25 matches, 6.18/1,000 words (human theses, field 'stem': at most 1.83)
  [HIGH] Title Case in 13 headings: not Greek orthography

== Matches to rewrite (24) ==
  line 58: [contrast] “…Η τεχνική αυτή δεν βασίζεται μόνο στο πόσο απορροφάται η ακτινοβολία…, αλλά και στη μεταβολή της φάσης…”
```

## Αρχεία

| Αρχείο | Περιεχόμενο |
|---|---|
| `SKILL.md` | Οδηγίες για το μοντέλο: ροή εργασίας και κανόνες γραφής |
| `PROMPT.md` | Συμπυκνωμένη έκδοση για επικόλληση σε ChatGPT, Gemini και άλλα εργαλεία |
| `references/greek-patterns.md` | Μοτίβα AI στα ελληνικά, με μετρήσεις και παράδειγμα πριν/μετά |
| `references/greek-academic-conventions.md` | Αριθμοί, στίξη, ορθογραφία, δομή εργασίας, APA 7 στα ελληνικά, πολιτικές AI πανεπιστημίων |
| `references/greek-terminology.md` | Λάθη μετάφρασης όρων, ψευδόφιλοι, όροι χημικών μηχανικών |
| `references/greek-academic-baseline.md` | Πώς χτίστηκε το baseline των 121 διπλωματικών |
| `references/tells-catalog.md` | Κατάλογος σημαδιών AI 2026 (αγγλικά): λέξεις, στίξη, μορφοποίηση, Word, Excel, slides |
| `examples/greek/` | 7 αποσπάσματα πριν/μετά από πραγματικές εργασίες |
| `scripts/check_tells.py` | Ο έλεγχος (Python 3, μόνο standard library· για PDF χρειάζεται το `pdftotext` από το πακέτο poppler-utils) |
| `tests/` | Αυτόματα tests και 30 δείγματα κειμένων AI (`python3 -m unittest discover tests`) |
| `CHANGELOG.md` | Αλλαγές ανά έκδοση |

## Εγκατάσταση και άλλα εργαλεία

- **Claude (εφαρμογή):** πρόσθεσε το `.skill` από τα Releases στα skills σου.
- **Claude Code:** αντέγραψε τον φάκελο στο `~/.claude/skills/`.
- **Άλλα εργαλεία με Agent Skills** (π.χ. Codex, Gemini CLI): η μορφή είναι το ανοιχτό πρότυπο Agent Skills, οπότε ο φάκελος φορτώνεται κατά κανόνα με τον ίδιο τρόπο. Δεν έχει δοκιμαστεί ακόμα εκεί· αν το δοκιμάσεις, άνοιξε issue.
- **ChatGPT, Gemini, Copilot και κάθε άλλο chat:** το [`PROMPT.md`](PROMPT.md) έχει τους κανόνες γραφής σε μορφή για επικόλληση, και λέει πού να τους βάλεις. Για περισσότερη ακρίβεια ανέβασε και τα αρχεία του `references/` ως αρχεία γνώσης. Τον έλεγχο τον τρέχεις στον υπολογιστή σου με Python 3.
- Οι δοκιμές μέχρι τώρα έγιναν με Claude. Αν το χρησιμοποιήσεις με άλλο εργαλείο, πες μας πώς πήγε σε ένα issue.

Ο έλεγχος θέλει μόνο Python 3 (standard library). Για PDF χρειάζεται και το `pdftotext` (πακέτο poppler-utils).

Τα σημάδια AI αλλάζουν με κάθε νέο μοντέλο. Ο κατάλογος αφορά τα μοντέλα του 2026 (GPT-6, Claude 5.5, Gemini 3)· έκδοση 0.1.0, Δεκέμβριος 2026. Στόχος είναι ενημέρωση κάθε έξι μήνες.

## Συνεισφορά

Το μεγαλύτερο κενό είναι εργασίες γραμμένες με ChatGPT ή Gemini, και από τομείς εκτός θετικών. Αν έχεις τέτοιες και θέλεις να βοηθήσεις, άνοιξε issue. Κρατάμε μόνο αριθμούς, ποτέ το κείμενο.

---

## English summary

An AI writing skill (Claude Agent Skill, plus a copy-paste prompt for ChatGPT, Gemini and others) for writing and editing Greek academic documents so they read as written by a careful student and follow Greek academic conventions. Its scanner compares a draft with 121 human Greek theses written before ChatGPT (2010–2022, 2.4 million words), per field (STEM, health, social sciences, humanities, education), plus a 2026 catalog of AI writing tells. Tested on 30 assignments written by a 2026 model: phrase density flagged only 6, so the skill's main value is writing guidance rather than detection. It never invents sources. It is an editing aid, not a way to evade AI detectors, and it does not replace a course's AI-disclosure rules. Works for English too.

## Άδεια / License

MIT. Βλ. `LICENSE`. Οι διπλωματικές που μετρήθηκαν ανήκουν στους συγγραφείς τους· το repository περιέχει μόνο συγκεντρωτικούς αριθμούς και συνδέσμους προς τα δημόσια αποθετήρια.
