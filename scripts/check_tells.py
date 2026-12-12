#!/usr/bin/env python3
"""
check_tells.py - flag AI writing tells (late-2026 catalog) in a draft.

Usage:
    python3 check_tells.py FILE [--lang en|el|auto] [--json] [--max-hits N]

FILE can be .md, .txt, .docx or .pdf (.pdf needs the `pdftotext` program).
Standard library only.

What it reports:
  * pattern families (contrast frames, importance flags, summary closers,
    signposting, ...) as rates per 1,000 words, compared with a human
    baseline. For Greek the baseline is measured on the Universal
    Dependencies Greek GDT treebank (news, Wikipedia, European Parliament,
    tourism texts, 2005-2012, ~55k words). A family is flagged only when the
    draft uses it clearly more often than human text does.
  * the individual matches, with line numbers, so they can be rewritten
  * over-used words (Greek: compared with the same baseline)
  * punctuation, formatting density and sentence-length variation

A flag is a prompt to rewrite, not proof of AI authorship. Ordinary Greek
uses many of these constructions; what gives text away is density.
"""

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import unicodedata
import zipfile
from collections import Counter
from xml.etree import ElementTree as ET

# --------------------------------------------------------------------------
# Normalisation (lowercase, strip accents, final sigma) with index mapping
# --------------------------------------------------------------------------


def normalise_with_map(text):
    out_chars, idx_map = [], []
    for i, ch in enumerate(text):
        for d in unicodedata.normalize("NFD", ch):
            if unicodedata.category(d) == "Mn":
                continue
            d = d.lower()
            if d == "ς":
                d = "σ"
            if d in "’‘`´":
                d = "'"
            out_chars.append(d)
            idx_map.append(i)
    return "".join(out_chars), idx_map


def norm(text):
    return normalise_with_map(text)[0]


H, M, L = "HIGH", "MEDIUM", "LOW"

# --------------------------------------------------------------------------
# Pattern families. Each family: (label, severity, [regex...]) in NORMALISED
# form. Greek baseline rates per 1,000 words are filled in BASE_EL.
# --------------------------------------------------------------------------

S = r"(?:^|(?<=[.;·!?:]\s)|(?<=[.;·!?:]))\s*"   # sentence start (normalised text)

EL_FAMILIES = {
    "contrast": ("Contrast frames (δεν… αλλά, όχι μόνο… αλλά, δεν είναι απλώς)", H, [
        r"\bοχι\s+μονον?\b[^.;·!\n]{1,100}?\bαλλα\b",
        r"\bδεν\s+(?:ειναι|αποτελει|αποτελουν|προκειται\s+για|περιοριζεται\s+σε)\s+(?:απλωσ|απλα|μονον?|τοσο)\b",
        r"\bδεν\b[^.;·!\n]{3,90}?,\s*αλλα\b",
        r"\bλιγοτερο\b[^.;·!\n]{1,50}?\bπερισσοτερο\b",
        r"\bκατι\s+(?:παραπανω|περισσοτερο)\s+απο\b",
        r"\bδεν\s+(?:ειναι|αφορα)\s+τοσο\b[^.;·!\n]{1,80}?\bοσο\b",
    ]),
    "importance": ("Importance flags (έχει σημασία, αξίζει να σημειωθεί, κρίσιμος ρόλος)", H, [
        r"\b(?:εχει|εχουν|αποκτα|αποκτουν)\s+(?:ιδιαιτερη\s+|μεγαλη\s+|καθοριστικη\s+|κρισιμη\s+|πρακτικη\s+|ουσιαστικη\s+)?σημασια\b",
        r"\b(?:ιδιαιτερη|μεγαλη|καθοριστικη|κρισιμη)\s+σημασια\s+(?:εχει|εχουν)\b",
        r"\bσημαντικο\s+ειναι\b",
        r"\bειναι\s+(?:σημαντικο|κρισιμο|χαρακτηριστικο|ενδεικτικο|ενδιαφερον|αξιοσημειωτο|σκοπιμο|σημαντικο\s+να\s+σημειωθει)\s+(?:οτι|να|πωσ)\b",
        r"\bαξιζει\s+να\s+(?:σημειωθει|αναφερθει|τονιστει|επισημανθει|σημειωσουμε|αναφερουμε|τονισουμε)\b",
        r"\bδιαδραματιζ\w*\s+(?:[^\s.;·]+\s+){0,2}ρολο\b",
        r"\b(?:καθοριστικ|κρισιμ|κομβικ|καιρι|ζωτικ)\w*\s+(?:ρολο|σημασια|παραγοντα|σημειο|βημα|ζητημα|κριτηριο|μεγεθοσ)\b",
    ]),
    "emphasis_verbs": ("Emphasis verbs (αναδεικνύει, υπογραμμίζει, καταδεικνύει)", M, [
        r"\b(?:αναδεικνυ|αναδειχθ|αναδεικ|υπογραμμιζ|υπογραμμισ|καταδεικνυ|καταδειχθ)\w*",
    ]),
    "closers": ("Summary openers (Συνοψίζοντας, Συνολικά, Με άλλα λόγια)", H, [
        S + r"(?:συνοψιζοντασ|συνολικα|συμπερασματικα|εν\s+κατακλειδι|εν\s+ολιγοισ|με\s+αλλα\s+λογια|εν\s+τελει|συνοπτικα|καταληγοντασ|ουσιαστικα)\s*,",
    ]),
    "signposting": ("Signposting (όπως αναφέρθηκε, στην επόμενη ενότητα, θα παρουσιαστεί)", M, [
        r"\bοπωσ\s+(?:αναφερθηκε|ειπωθηκε|περιγραφηκε|ειδαμε|αναλυθηκε|παρουσιαστηκε|εξηγηθηκε|ηδη\s+αναφερθηκε)\b",
        r"\bστην\s+(?:προηγουμενη|επομενη|τελικη)\s+ενοτητα\b",
        r"\b(?:η\s+ενοτητα\s+αυτη|αυτη\s+η\s+ενοτητα|σε\s+αυτη\s+την\s+ενοτητα)\b",
        r"\bθα\s+(?:παρουσιαστ|εξεταστ|συζητηθ|αναλυθ|περιγραφ)\w*",
        r"\bπαρακατω\s+(?:παρουσιαζ|παρατιθ|περιγραφ|θα\s+παρουσιαστ)\w*",
    ]),
    "clarity_adverbs": ("'Clearly/explicitly' adverbs (ρητά, με σαφήνεια, δείχνει καθαρά)", M, [
        r"\bρητα\b",
        r"\bμε\s+σαφηνεια\b",
        r"\b(?:δειχν\w*|φαινεται|αποδεικνυ\w*|επιβεβαιων\w*)\s+(?:καθαρα|ξεκαθαρα|σαφωσ)\b",
        r"\bπραγματι\b",
    ]),
    "enumeration": ("Enumerations (Πρώτον… Δεύτερον…, «τρεις βασικοί…»)", M, [
        S + r"(?:πρωτον|δευτερον|τριτον|τεταρτον)\s*,",
        r"\b(?:δυο|τρεισ|τρια|τεσσερισ|τεσσερα|τριων|τεσσερων)\s+(?:βασικ|κεντρικ|κυρι)\w*\s+\w+",
    ]),
    "calques": ("Calques and stock phrases (πολλά υποσχόμενο, -κλειδί, ολιστικός, γέφυρα)", M, [
        r"\bπολλα\s+υποσχομεν\w*",
        r"-κλειδι\b|\bκλειδι\s+(?:ιδιοτητ|παραμετρ|παραγοντ)\w*",
        r"\bολιστικ\w*",
        r"\bπαιζ\w*\s+(?:σημαντικο\s+|σπουδαιο\s+|βασικο\s+|κεντρικο\s+)?ρολο\b",
        r"\bκανει\s+νοημα\b",
        r"\bλειτουργ\w*\s+ωσ\s+(?:γεφυρα|εργαλειο|καταλυτησ)\b",
        r"\btrade-?off\b|\bscale[- ]?up\b",
        r"\bστη(?:ν)?\s+σημεριν\w*\s+εποχη\b|\bταχεωσ\s+(?:μεταβαλλομεν|εξελισσομεν)\w*",
        r"\bανοιγ\w*\s+(?:το|τον)\s+δρομο\b|\bριχν\w*\s+φωσ\b|\bθετ\w*\s+τα\s+θεμελια\b|\bακρογωνιαι\w*\s+λιθ\w*",
    ]),
    "corrective": ("Corrective framing (με βάση τα διαθέσιμα, δεν αποδεικνύει από μόνο)", H, [
        r"\bδεν\s+(?:αποδεικνυ\w*|τεκμηριων\w*|στοιχειοθετ\w*)\s+(?:απο\s+μον\w*|καθ'?\s*εαυτ\w*|αφ'?\s*εαυτ\w*)",
        r"\bμε\s+βαση\s+τα\s+διαθεσιμα\s+(?:στοιχεια|δεδομενα|πληροφοριεσ)\b",
        r"\b(?:δεν|μην|μη)\s+(?:πρεπει\s+να\s+|θα\s+πρεπει\s+να\s+)?(?:συγχεεται|συγχεονται|συγχεουμε)\b",
    ]),
    "no_tradeoff": ("No-cost promises (χωρίς να θυσιάζεται, χωρίς συμβιβασμούς)", H, [
        r"\bχωρισ\s+(?:να\s+θυσιαζ\w*|να\s+θυσιασ\w*|συμβιβασμ\w*|να\s+χανεται)",
    ]),
    "chatbot": ("Chatbot phrasing (Ελπίζω να βοήθησα, ας εμβαθύνουμε)", H, [
        r"\bελπιζω\s+να\s+(?:σε|σασ)\s+βοηθ\w*|\bμη(?:ν)?\s+διστασ\w*\s+να\b|\bειτε\s+εισαι\b",
        r"\bασ\s+(?:εμβαθυνουμε|βουτηξουμε|ριξουμε\s+μια|εξερευνησουμε)\b",
    ]),
}

# Human Greek baselines, rates per 1,000 words.
# Academic (default): 121 Greek theses from the NTUA and UoA repositories,
#   2010-2022 (before ChatGPT was in common use), 2.38 million words of body
#   prose, split into five fields. Loaded from greek_academic_baseline.json;
#   see references/greek-academic-baseline.md for the method.
# "news" genre: UD Greek GDT treebank (news, Wikipedia, Europarl), 54,917 words.
_BASE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "greek_academic_baseline.json")
try:
    with open(_BASE_PATH, encoding="utf-8") as _fh:
        ACAD = json.load(_fh)
except OSError:
    ACAD = None
FIELDS = ["all", "stem", "health", "soc", "hum", "edu"]
# sentence-initial connectors measured in the theses (normalised, no accents)
EL_CONNECTORS = ["επιπλεον", "επισησ", "ωστοσο", "επομενωσ", "συνεπωσ", "ακομη", "παραλληλα",
                 "ειδικοτερα", "αντιθετα", "ετσι", "ομωσ", "τελοσ", "αρχικα", "στη συνεχεια",
                 "με αλλα λογια", "επιπροσθετα", "συγκεκριμενα", "πιο συγκεκριμενα", "συνολικα",
                 "ταυτοχρονα"]
BASE_EL = {"contrast": 0.67, "importance": 0.15, "emphasis_verbs": 0.31, "closers": 0.04, "signposting": 0.09, "clarity_adverbs": 0.22, "enumeration": 0.27, "calques": 0.05, "corrective": 0.0, "no_tradeoff": 0.0, "chatbot": 0.0}
BASE_EL_WORDS = {"σημαντικ": 1.675, "κρισιμ": 0.036, "καθοριστικ": 0.018, "ουσιαστικ": 0.31, "ιδιαιτερ": 0.492, "εξαιρετικ": 0.31, "αξιοποι": 0.036, "βελτιστοποι": 0.0, "ενισχυ": 0.328, "αναδεικνυ": 0.0, "υπογραμμιζ": 0.091, "τεκμηριων": 0.0, "θεμελιωδ": 0.127, "ρητα": 0.018, "σαφην": 0.073, "πολυδιαστατ": 0.0, "πολυπλευρ": 0.018, "ολιστικ": 0.0, "πληθωρ": 0.036, "καινοτομ": 0.073, "πρωτοποριακ": 0.018, "επαναστατικ": 0.091, "συνεργει": 0.055, "τοπιο": 0.055, "πραγματικα": 0.364, "πραγματι": 0.801, "απλωσ": 0.127, "συνολικα": 0.036, "αποτελεσματικ": 0.273, "αποδοτικ": 0.018, "βιωσιμ": 0.036, "εκτενωσ": 0.0}

# Greek stems to watch for over-use (rate compared with BASE_EL_WORDS)
EL_WATCH_STEMS = [
    "κρισιμ", "καθοριστικ", "ουσιαστικ", "ιδιαιτερ", "εξαιρετικ", "αναδεικνυ",
    "υπογραμμιζ", "τεκμηριων", "ρητα", "σαφην", "πολυδιαστατ", "πολυπλευρ",
    "ολιστικ", "πληθωρ", "καινοτομ", "πρωτοποριακ", "επαναστατικ", "συνεργει",
    "τοπιο", "πραγματικα", "πραγματι", "απλωσ", "συνολικα", "εκτενωσ", "θεμελιωδ",
]

EN_FAMILIES = {
    "contrast": ("Contrast frames (not X but Y, it's not X it's Y, rather than merely)", H, [
        r"\b(?:it'?s|it is|this is|that'?s|that is|they'?re|they are)\s+not\s+(?:just\s+|only\s+|merely\s+|simply\s+|about\s+)?[^.;:!?\n]{1,60}?[,;:\u2014\u2013-]\s*(?:it'?s|it is|they'?re|they are|this is|but)\b",
        r"\bnot\s+(?:just|only|merely|simply)\b[^.;!?\n]{1,80}?\bbut\b",
        r"\bless\s+(?:like\s+)?[^.;!?\n]{1,40}?(?:,|and)\s+more\s+(?:like\s+)?",
        r"\b(?:is|was|are|were)\s+more\s+than\s+(?:a|an|just|merely)\b[^.;!?\n]{1,40}?[,;]\s*(?:it|they|this)\b",
        r"\brather\s+than\s+(?:merely|simply|just)\b",
        r"\bis\s+not\s+simply\b",
    ]),
    "corrective": ("Corrective framing (does not establish, based on available information)", H, [
        r"\bdoes\s+not\s+(?:by\s+itself\s+|on\s+its\s+own\s+)?establish\b",
        r"\bbased\s+on\s+(?:the\s+)?available\s+(?:information|evidence|data|sources)\b",
        r"\bshould\s+not\s+be\s+confused\s+with\b",
        r"\b(?:treated|seen|understood|viewed|read)\s+as\b[^.;!?\n]{1,60}?\brather\s+than\b",
    ]),
    "rather_than": ("'rather than' (check: correcting a claim nobody made?)", M, [r"\brather\s+than\b"]),
    "importance": ("Importance flags (this matters, it is worth noting, plays a pivotal role)", H, [
        r"\b(?:this|that|it|which)\s+matters\b",
        r"\bwhy\s+[^.;!?\n]{1,40}?\s+matters\b",
        r"\bmatters\s+(?:because|more\s+than|most)\b",
        r"\bdistinction\s+matters\b",
        r"\b(?:it'?s|it\s+is)\s+(?:important|crucial|worth|essential|key)\s+(?:to\s+(?:note|remember|emphasi[sz]e|highlight|recogni[sz]e)|noting)\b",
        r"\bplay(?:s|ed|ing)?\s+(?:a|an)\s+(?:pivotal|crucial|vital|key|significant|central|critical|essential|instrumental|important)\s+role\b",
        r"\b(?:a\s+)?testament\s+to\b|\bstands\s+as\s+a\b",
        r"\b(?:lasting|enduring|rich)\s+(?:legacy|heritage)\b|\bpivotal\s+moment\b|\bbroader\s+movement\b",
    ]),
    "closers": ("Summary openers (In conclusion, Overall, Ultimately)", H, [
        S + r"(?:in\s+conclusion|in\s+summary|to\s+sum\s+up|overall|ultimately|in\s+short|all\s+in\s+all|taken\s+together)\s*,",
    ]),
    "transitions": ("2026 transitions (looking ahead, what comes next, together these)", H, [
        r"\blooking\s+ahead\b|\bwhat\s+comes\s+next\b|\badds?\s+another\s+layer\b|\banother\s+dimension\b|\btogether,?\s+these\b",
        S + r"(?:moreover|furthermore|additionally)\b",
    ]),
    "signposting": ("Signposting (in this section we will, let's dive in)", H, [
        r"\blet'?s\s+(?:dive|delve|take\s+a\s+(?:closer\s+)?look|explore|unpack|break\s+(?:it|this)\s+down)\b",
        r"\bin\s+this\s+(?:section|article|report|paper|chapter),?\s+we\s+(?:will\s+)?(?:explore|examine|discuss|delve|look)\b",
        r"\bas\s+(?:mentioned|discussed|noted)\s+(?:above|earlier|previously)\b",
    ]),
    "chatbot": ("Chatbot phrasing", H, [
        r"\b(?:certainly|sure|absolutely|great\s+question)!|\bhere'?s\s+(?:what|a|an|the|how|why)\b|\bi'?d\s+be\s+happy\s+to\b",
        r"\bi\s+hope\s+this\s+helps\b|\blet\s+me\s+know\s+if\b|\bexciting\s+times\b|\bfuture\s+(?:looks|is)\s+bright\b",
        r"\bwhether\s+you'?re\b",
        r"\bin\s+today'?s\s+(?:fast[- ]paced|digital|ever[- ]changing|rapidly|modern|interconnected)\b",
    ]),
    "no_tradeoff": ("No-cost promises (without sacrificing/compromising)", H, [
        r"\bwithout\s+(?:sacrificing|compromising|losing|requiring)\b",
    ]),
    "vague_authority": ("Vague authorities (studies show, experts say)", M, [
        r"\b(?:experts|researchers|scientists)\s+(?:say|agree|suggest|believe|argue)\b|\b(?:studies|research)\s+(?:show|shows|suggest|suggests|has\s+shown|have\s+shown|indicates?)\b",
    ]),
    "ing_tail": ("Trailing -ing significance clauses", M, [
        r",\s+(?:emphasi[sz]ing|highlighting|underscoring|reflecting|showcasing|signal(?:l)?ing|marking|illustrating)\s+(?:the|its|their|a|an|how)\b",
    ]),
    "superlative": ("Superlatives (single most, every single)", M, [
        r"\bsingle\s+most\b|\barguably\s+the\s+most\b|\bevery\s+single\b",
    ]),
}

# English: no local corpus, so fixed thresholds per 1,000 words (from the
# published 2026 measurements; conservative).
BASE_EN = {"contrast": 0.3, "corrective": 0.05, "rather_than": 0.25, "importance": 0.2,
           "closers": 0.15, "transitions": 0.15, "signposting": 0.05, "chatbot": 0.02,
           "no_tradeoff": 0.05, "vague_authority": 0.2, "ing_tail": 0.2, "superlative": 0.05}

EN_WORDS = {
    H: ["delve", "delves", "delving", "tapestry", "testament", "realm", "genuinely",
        "dependable", "multifaceted", "pivotal", "meticulous", "meticulously",
        "underscore", "underscores", "underscoring", "showcase", "showcases",
        "showcasing", "seamless", "seamlessly", "paramount", "groundbreaking",
        "kaleidoscope", "plenty of", "incredibly", "enormously"],
    M: ["truly", "honestly", "essentially", "roughly", "clearer", "steady",
        "steadily", "quietly", "meaningful", "deliberate", "profound", "immense",
        "universally", "prioritize", "prioritise", "foster", "fosters", "fostering",
        "leverage", "leverages", "leveraging", "crucial", "intricate", "vibrant",
        "navigate", "navigating", "landscape", "unprecedented", "revolutionary",
        "invaluable", "remarkably", "absolutely", "streamline", "unlock", "elevate",
        "nuanced", "commendable", "align with", "aligns with", "enhance", "enhances"],
}

UI_EMOJI = set("✅✔❌✖⚠🚀✨🧠💡📌🔥👉⭐🎯📊📈🔑⚡🛠🔍💪🙌") | {"1️⃣", "2️⃣", "3️⃣", "4️⃣"}
ODD_UNICODE = set("─━│┃→←⇒⇔≈✓✗•▪▸►◆◇■□●○")

THRESHOLDS = {  # human baseline, flag limit (per 1,000 words)
    "em_dash": (0.75, 1.5),
    "colon": (3.8, 7.0),
    "bold": (0.2, 2.0),
    "bullet_lines": (2.5, 6.0),
    "emoji": (0.11, 0.3),
    "arrows_in_prose": (0.05, 1.0),
}

# --------------------------------------------------------------------------
# Reading files -> list of units (line_no, kind, text, bold_runs)
# kinds: heading, para, bullet, table, caption, toc, quote, front
# --------------------------------------------------------------------------

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_styles(z):
    names = {}
    try:
        root = ET.fromstring(z.read("word/styles.xml"))
    except KeyError:
        return names
    for st in root.iter(W + "style"):
        sid = st.get(W + "styleId", "")
        n = st.find(W + "name")
        names[sid] = (n.get(W + "val", "") if n is not None else sid).lower()
    return names


def read_docx(path):
    with zipfile.ZipFile(path) as z:
        styles = _docx_styles(z)
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    out, n = [], 0
    # paragraphs inside tables are marked as table cells
    table_paras = set()
    for tbl in body.iter(W + "tbl"):
        for p in tbl.iter(W + "p"):
            table_paras.add(id(p))
    for p in body.iter(W + "p"):
        n += 1
        ppr = p.find(W + "pPr")
        sid, is_list = "", False
        if ppr is not None:
            ps = ppr.find(W + "pStyle")
            if ps is not None:
                sid = ps.get(W + "val", "")
            if ppr.find(W + "numPr") is not None:
                is_list = True
        sname = styles.get(sid, sid.lower())
        texts, bold_runs = [], 0
        for r in p.iter(W + "r"):
            t = "".join(x.text or "" for x in r.iter(W + "t"))
            if t.strip():
                rpr = r.find(W + "rPr")
                if rpr is not None:
                    b = rpr.find(W + "b")
                    if b is not None and b.get(W + "val", "true") not in ("0", "false"):
                        bold_runs += 1
            texts.append(t)
        text = "".join(texts)
        if not text.strip():
            continue
        if id(p) in table_paras:
            kind = "table"
        elif re.search(r"toc|πίνακας περιεχομένων|περιεχ", sname):
            kind = "toc"
        elif re.search(r"caption|λεζάντα", sname):
            kind = "caption"
        elif re.search(r"heading|title|επικεφαλ|τίτλ|τιτλ", sname):
            kind = "heading"
        elif is_list or "list" in sname or "λίστ" in sname:
            kind = "bullet"
        else:
            kind = "para"
        out.append((n, kind, text, bold_runs))
    return _post_classify(out)


def read_pdf(path):
    exe = shutil.which("pdftotext")
    if not exe:
        raise OSError("reading PDF needs the 'pdftotext' program (poppler-utils)")
    raw = subprocess.run([exe, "-enc", "UTF-8", path, "-"], capture_output=True, text=True,
                         check=True).stdout
    pages = raw.split("\f")
    # lines repeated on many pages are running headers/footers
    line_pages = Counter()
    for pg in pages:
        for l in set(x.strip() for x in pg.splitlines() if x.strip()):
            line_pages[l] += 1
    repeated = {l for l, c in line_pages.items() if c >= 3 and len(l) < 80}
    units, n, buf, start = [], 0, [], 0

    def flush():
        if buf:
            text = " ".join(buf)
            text = re.sub(r"(\w)- (\w)", r"\1\2", text)
            units.append((start, "para", text, 0))
            buf.clear()

    for pg in pages:
        for line in pg.splitlines():
            n += 1
            s = line.strip()
            if not s or s in repeated or re.fullmatch(r"\d{1,3}", s):
                flush()
                continue
            if not buf:
                start = n
            buf.append(s)
            # a short line ending a sentence usually ends a paragraph
            if re.search(r"[.;:·!?]$", s) and len(s) < 60:
                flush()
        flush()
    return _post_classify(units)


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    out, in_code = [], False
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not s:
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            out.append((i, "rule", line, 0))
            continue
        if re.match(r"^#{1,6}\s", s):
            kind = "heading"
        elif s.startswith("|"):
            kind = "table"
        elif re.match(r"^([-*+•]|\d+[.)])\s+", s):
            kind = "bullet"
        elif s.startswith(">"):
            kind = "quote"
        else:
            kind = "para"
        bold = len(re.findall(r"\*\*[^*\n]+\*\*|__[^_\n]+__", line))
        out.append((i, kind, line, bold))
    return _post_classify(out)


CAPTION_RX = re.compile(r"^\s*(Πίνακας|Σχήμα|Εικόνα|Διάγραμμα|Γράφημα|Table|Figure|Fig\.)\s*\d+", re.I)
TOC_RX = re.compile(r"(\.{4,}|\s\d{1,3}\s*$)")


def _post_classify(units):
    """Mark captions, TOC lines and short label lines so prose metrics ignore them."""
    out = []
    for (n, kind, text, b) in units:
        s = strip_md(text).strip()
        if kind in ("para", "bullet") and is_mathy(s):
            kind = "math"
        elif kind in ("para", "bullet") and CAPTION_RX.match(s):
            kind = "caption"
        elif kind == "para" and TOC_RX.search(s) and len(s.split()) < 16 and not re.search(r"[.;!?]\s*$", s):
            kind = "toc"
        elif kind == "para" and len(s.split()) <= 8 and not re.search(r"[.;·!?]\s*$", s):
            kind = "front"   # title-page lines, labels, figure placeholders, equations
        out.append((n, kind, text, b))
    return out


MATH_CHARS = re.compile(r"[\U0001D400-\U0001D7FF∂∑∫√≈≤≥⇒⇔±∞∘·×=]")


def is_mathy(s):
    """Lines dominated by equations (common in PDFs of technical reports)."""
    if re.search(r"[\U0001D400-\U0001D7FF]", s):
        letters = len(re.findall(r"[α-ωά-ώΑ-ΩA-Za-z]", s))
        return letters < 0.6 * max(1, len(s))
    sym = len(MATH_CHARS.findall(s)) + len(re.findall(r"[0-9()+\-/^]", s))
    return len(s) > 0 and sym > 0.35 * len(s)


def strip_md(text):
    t = re.sub(r"^#{1,6}\s+", "", text.strip())
    t = re.sub(r"^([-*+•]|\d+[.)])\s+", "", t)
    t = re.sub(r"^>\s?", "", t)
    t = re.sub(r"\*\*|__|`", "", t)
    t = re.sub(r"(?<!\w)\*(?!\s)|(?<!\s)\*(?!\w)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    return t


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------

WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
PROSE = ("para", "bullet", "quote")


def detect_lang(text):
    greek = len(re.findall(r"[\u0370-\u03ff\u1f00-\u1fff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return "el" if greek > latin else "en"


def split_sentences(text, lang):
    t = text
    for abbr in ["e.g.", "i.e.", "et al.", "etc.", "vs.", "Fig.", "fig.", "Eq.", "συν.",
                 "π.χ.", "κ.ά.", "κ.λπ.", "δηλ.", "βλ.", "σελ.", "Σχ.", "κ.α.", "μ.Χ.", "π.Χ.",
                 "περ.", "εκατ.", "κ.β.", "Επ.", "Καθ."]:
        t = t.replace(abbr, abbr.replace(".", "\u2024"))
    t = re.sub(r"(\d)\.(\d)", "\\1\u2024\\2", t)
    enders = r"[.!?;]" if lang == "el" else r"[.!?]"
    parts = re.split(r"(?<=" + enders + r")\s+", t)
    return [p.replace("\u2024", ".").strip() for p in parts if p.strip()]


def snippet(line, start, end, width=50):
    a, b = max(0, start - width), min(len(line), end + width)
    s = line[a:b].replace("\n", " ")
    return ("…" if a > 0 else "") + s + ("…" if b < len(line) else "")


def scan_families(units, families):
    compiled = {k: (lab, sev, [re.compile(r, re.M) for r in rx]) for k, (lab, sev, rx) in families.items()}
    hits, counts = [], Counter()
    for line_no, kind, text, _ in units:
        if kind not in PROSE and kind != "heading":
            continue
        ntext, idx = normalise_with_map(strip_md(text))
        plain = strip_md(text)
        for key, (lab, sev, rxs) in compiled.items():
            spans = []
            for rx in rxs:
                for m in rx.finditer(ntext):
                    if m.end() <= m.start():
                        continue
                    if any(not (m.end() <= a or m.start() >= b) for a, b in spans):
                        continue   # one hit per overlapping span within a family
                    spans.append((m.start(), m.end()))
                    s = idx[m.start()]
                    e = idx[min(m.end(), len(idx)) - 1] + 1
                    hits.append({"family": key, "severity": sev, "label": lab, "line": line_no,
                                 "match": plain[s:e].strip(), "context": snippet(plain, s, e)})
                    counts[key] += 1
    return hits, counts


def word_overuse(units, lang, genre="academic", field="all"):
    text = norm("\n".join(strip_md(u[2]) for u in units if u[1] in PROSE))
    words = WORD_RE.findall(text)
    n = max(1, len(words))
    res = []
    if lang == "el":
        for stem in EL_WATCH_STEMS:
            c = sum(1 for w in words if w.startswith(stem))
            if c < 3:
                continue
            rate = 1000.0 * c / n
            table = ACAD["stems"]["all"] if (genre == "academic" and ACAD) else BASE_EL_WORDS
            base = max(table.get(stem, 0.0), 0.05)
            ratio = rate / base
            if ratio >= 3.0:
                res.append({"word": stem + "…", "count": c, "per_1000": round(rate, 2),
                            "human_per_1000": round(table.get(stem, 0.0), 2),
                            "ratio": round(ratio, 1)})
    else:
        joined = " ".join(words)
        for sev, wl in EN_WORDS.items():
            for w in wl:
                c = len(re.findall(r"\b" + re.escape(w) + r"\b", joined))
                if c >= (1 if sev == H else 2):
                    res.append({"word": w, "count": c, "per_1000": round(1000.0 * c / n, 2),
                                "severity": sev})
    res.sort(key=lambda r: -r.get("ratio", r["count"]))
    return res


def is_title_case(heading, lang):
    words = re.findall(r"[^\W\d_]+", strip_md(heading))
    if len(words) < 3:
        return False
    small = {"and", "or", "of", "the", "a", "an", "in", "on", "for", "to", "with", "vs", "at", "by"}
    cand = [w for w in words[1:] if len(w) >= (4 if lang == "en" else 3) and w.lower() not in small]
    if len(cand) < 2 or all(w.isupper() for w in cand):
        return False
    caps = [w for w in cand if w[0].isupper() and not w.isupper()]
    return len(caps) >= max(2, int(0.8 * len(cand)))


def analyse(path, lang_opt, genre="academic", field="all"):
    low = path.lower()
    if low.endswith(".docx"):
        units = read_docx(path)
    elif low.endswith(".pdf"):
        units = read_pdf(path)
    else:
        units = read_text(path)

    prose_units = [u for u in units if u[1] in PROSE]
    prose_text = "\n".join(strip_md(u[2]) for u in prose_units)
    lang = detect_lang(prose_text or " ".join(u[2] for u in units)) if lang_opt == "auto" else lang_opt
    n_words = max(1, len(WORD_RE.findall(prose_text)))
    per_k = lambda c: round(1000.0 * c / n_words, 2)

    families = dict(EL_FAMILIES, **{"en_" + k: v for k, v in EN_FAMILIES.items() if k in ("contrast", "importance", "chatbot")}) \
        if lang == "el" else EN_FAMILIES
    hits, counts = scan_families(units, families)

    acad = lang == "el" and genre == "academic" and ACAD is not None
    fam_report = []
    for key, (lab, sev, _) in families.items():
        c = counts.get(key, 0)
        rate = per_k(c)
        if acad and key in ACAD["pooled"][field]:
            base = ACAD["pooled"][field][key]
            hi = ACAD["max"][field][key]          # highest rate in any human thesis of the field
            typ = ACAD["p90"][field][key]
            if hi == 0:
                # never (or almost never) used by the theses: two matches are already unusual
                flagged = c >= 2
                strong = c >= 4
            else:
                flagged = c >= 3 and rate > hi
                strong = flagged and rate > 2 * hi + 0.5
            fam_report.append({"family": key, "label": lab, "count": c, "per_1000": rate,
                               "human_per_1000": round(base, 2), "human_p90": typ, "human_max": hi,
                               "flag": (H if strong else M) if flagged else None,
                               "above_typical": rate > typ and c >= 2})
            continue
        if lang == "el":
            base = BASE_EL.get(key, 0.0)
        else:
            base = BASE_EN.get(key.replace("en_", ""), 0.1)
        # flagged when clearly above human use: >= 3 hits, >= 2x baseline and
        # at least 0.5 per 1,000 words above it
        limit = max(2 * base, base + 0.5)
        flagged = c >= 3 and rate > limit
        strong = flagged and rate > max(4 * base, base + 1.5)
        fam_report.append({"family": key, "label": lab, "count": c, "per_1000": rate,
                           "human_per_1000": round(base, 2),
                           "flag": (H if strong else M) if flagged else None})

    # punctuation and formatting
    raw_all = "\n".join(u[2] for u in units)
    em = sum(u[2].count("\u2014") for u in prose_units)
    spaced_em = sum(len(re.findall(r"\s\u2014\s", u[2])) for u in prose_units)
    def _prose_colons(t):
        t = strip_md(t).rstrip()
        found = [m for m in re.finditer(r":(?!//)(?=\s*\S)", t)
                 # a colon that introduces an equation is not a style choice
                 if not re.search(r"[\U0001D400-\U0001D7FF=<>]", t[m.end():m.end() + 25])]
        # label lines such as "Φοιτητής: … ΑΕΜ: … Διδάσκων: …"
        if len(found) >= 3 and len(t.split()) < 25:
            return 0
        return len(found)
    colons = sum(_prose_colons(u[2]) for u in prose_units)
    arrows = sum(strip_md(u[2]).count("→") for u in prose_units if len(u[2].split()) > 8)
    emoji = sum(raw_all.count(e) for e in UI_EMOJI)
    prose_raw = "\n".join(u[2] for u in prose_units)
    curly = sum(prose_raw.count(c) for c in "\u201c\u201d")
    straight_q = prose_raw.count('"')
    guillemets = raw_all.count("«")
    bold = sum(u[3] for u in units if u[1] in PROSE)
    bullets = sum(1 for u in units if u[1] == "bullet")
    headings = [u for u in units if u[1] == "heading"]
    bold_label_bullets = sum(
        1 for u in units if u[1] == "bullet" and (
            re.match(r"^\s*([-*+•]|\d+[.)])?\s*(\*\*|__)[^*_\n]{1,60}?:?(\*\*|__)\s*:?", u[2])
            or (low.endswith(".docx") and u[3] > 0 and ":" in u[2][:60])))

    sents = []
    for u in units:
        if u[1] in ("para", "quote"):
            sents.extend(s for s in split_sentences(strip_md(u[2]), lang) if len(WORD_RE.findall(s)) >= 2)
    lens = [len(WORD_RE.findall(s)) for s in sents]
    rhythm = {}
    if len(lens) >= 8:
        mean, sd = statistics.mean(lens), statistics.pstdev(lens)
        conj = ("and ", "but ", "so ", "or ") if lang == "en" else ("και ", "αλλα ", "ομωσ ", "ετσι ", "μα ")
        rhythm = {"sentences": len(lens), "mean_words": round(mean, 1), "stdev": round(sd, 1),
                  "cv": round(sd / mean, 2) if mean else 0,
                  "share_8_to_20_words": round(sum(1 for x in lens if 8 <= x <= 20) / len(lens), 2),
                  "shortest": min(lens), "longest": max(lens),
                  "share_starting_with_and_but_so": round(sum(1 for s in sents if norm(s).startswith(conj)) / len(sents), 3)}
    paras = [strip_md(u[2]) for u in units if u[1] == "para"]
    para_lens = [len(WORD_RE.findall(p)) for p in paras]
    para_cv = (round(statistics.pstdev(para_lens) / statistics.mean(para_lens), 2)
               if len(para_lens) >= 6 and statistics.mean(para_lens) else None)
    title_case = [h[0] for h in headings if is_title_case(h[2], lang)]

    metrics = {
        "words": n_words, "language": lang, "genre": genre, "field": field if acad else None,
        "per_1000_words": {"em_dash": per_k(em), "colon": per_k(colons), "bold": per_k(bold),
                           "bullet_lines": per_k(bullets), "emoji": per_k(emoji),
                           "arrows_in_prose": per_k(arrows)},
        "counts": {"em_dash": em, "spaced_em_dash": spaced_em, "colon": colons, "bold": bold,
                   "bullet_lines": bullets, "bold_label_bullets": bold_label_bullets,
                   "headings": len(headings), "emoji": emoji, "arrows_in_prose": arrows,
                   "curly_double_quotes": curly, "straight_double_quotes": straight_q,
                   "guillemets": guillemets, "paragraphs": len(paras)},
        "rhythm": rhythm, "paragraph_length_cv": para_cv,
        "title_case_heading_lines": title_case,
    }

    flags = []
    raw_counts = {"em_dash": em, "colon": colons, "bold": bold, "bullet_lines": bullets,
                  "emoji": emoji, "arrows_in_prose": arrows}
    th = dict(THRESHOLDS)
    if lang == "el":
        # measured on the Greek baseline (2.2 colons per 1,000 words); technical
        # Greek introduces definitions with colons, so the limit is generous
        if acad:
            # theses: colon p90 is 4.5-7.6 per 1,000 depending on field; em dash 0.02
            th["colon"] = (2.0, round(1.5 * ACAD["colon_p90"][field], 1))
            th["em_dash"] = (0.02, 0.3)
        else:
            th["colon"] = (2.2, 8.0)
    for key, (human, limit) in th.items():
        if raw_counts[key] >= (1 if key == "emoji" else 3) and metrics["per_1000_words"][key] > limit:
            v = metrics["per_1000_words"][key]
            flags.append((H if v > 2 * limit else M, f"{key.replace('_', ' ')}: {v}/1,000 words (human ≈ {human})"))
    if spaced_em >= 2:
        flags.append((M, f"spaced em dash ' — ' used {spaced_em}×: a typical AI style"))
    if bold_label_bullets >= 3:
        flags.append((H, f"{bold_label_bullets} bullets start with a bold 'Label:'"))
    # chat-style layout: horizontal rules between sections and bold "Label:" lines
    # (all 30 test assignments written by a 2026 model without this skill had both)
    rules = sum(1 for u in units if u[1] == "rule")
    bold_meta = sum(1 for u in units if u[1] in ("para", "front") and re.match(r"^\s*(\*\*|__)[^*_\n]{1,40}?:(\*\*|__)|^\s*(\*\*|__)[^*_\n]{1,40}?(\*\*|__)\s*:", u[2]))
    if rules + bold_meta >= 2:
        flags.append((M, f"chat-style layout: {rules} horizontal rules (---), {bold_meta} bold 'Label:' lines; "
                         "theses separate sections with headings, not lines"))
    if len(title_case) >= 2:
        flags.append((M if lang == "en" else H,
                      f"Title Case in {len(title_case)} headings (lines {title_case[:8]})"
                      + (": not Greek orthography" if lang == "el" else "")))
    if lang == "el" and (curly + straight_q) >= 4 and guillemets == 0:
        flags.append((M, "Greek text uses \" \" quotes instead of « »"))
    # sentence-length variation is noisy below ~25 sentences and the 0.42 limit
    # comes from English blog text; treat it as a hint, never as proof
    if rhythm and rhythm["sentences"] >= 25 and rhythm["cv"] < 0.40:
        flags.append((M,
                      f"uniform sentence length (CV {rhythm['cv']}; 121 human theses: 0.42–0.93)"))
    if para_cv is not None and para_cv < 0.25:
        flags.append((M, f"paragraphs of near-identical length (CV {para_cv})"))

    # all families together: catches short texts where many different tells
    # appear once or twice each
    own = [f for f in fam_report if not f["family"].startswith("en_")]
    total = sum(f["count"] for f in own)
    total_rate = per_k(total)
    total_base = round(sum(f["human_per_1000"] for f in own), 2)
    if acad:
        # highest rate in the human theses of the field, plus 10%
        hum_max = ACAD["max"][field]["total"]
        lim, hi = round(1.1 * hum_max, 2), round(2.2 * hum_max, 2)
        total_base = ACAD["p90"][field]["total"]
    else:
        lim, hi = 3 * total_base + 2, 6 * total_base + 4
    if total >= 4 and total_rate > lim:
        flags.insert(0, (H if total_rate > hi else M,
                         f"all pattern families together: {total} matches, {total_rate}/1,000 words"
                         + (f" (human theses, field '{field}': at most {ACAD['max'][field]['total']}, 90% below {total_base})" if acad else f" (human ≈ {total_base})")))
    # sentence-initial connectors used far more than in the theses
    conn_report = []
    if acad:
        sent_starts = Counter()
        for u in units:
            if u[1] in ("para", "quote"):
                for st in split_sentences(strip_md(u[2]), lang):
                    nst = norm(st).lstrip(" «\"(")
                    for cnn in sorted(EL_CONNECTORS, key=len, reverse=True):
                        if nst.startswith(cnn + " ") or nst.startswith(cnn + ","):
                            sent_starts[cnn] += 1
                            break
        for cnn, cc in sent_starts.most_common():
            r = per_k(cc)
            b = ACAD["connectors"][field].get(cnn, 0.05)
            if cc >= 4 and r > max(4 * b, b + 1.5):
                conn_report.append({"connector": cnn, "count": cc, "per_1000": r, "human_per_1000": b})
        # 11 of 121 human theses also over-use one opener, so this is a hint only
    metrics["connector_overuse"] = conn_report

    overuse = word_overuse(units, lang, genre, field)
    fam_flags = [f for f in fam_report if f["flag"]]
    score = round(sum(max(0.0, f["per_1000"] - f["human_per_1000"]) for f in fam_flags), 2)
    summary = {"flagged_families": len(fam_flags), "all_matches": total,
               "all_matches_per_1000": total_rate, "human_all_per_1000": total_base,
               "excess_tells_per_1000_words": score,
               "high_flags": sum(1 for f in fam_flags if f["flag"] == H) + sum(1 for s, _ in flags if s == H)}
    return {"metrics": metrics, "families": fam_report, "hits": hits, "flags": flags,
            "overused_words": overuse, "summary": summary}


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def print_report(path, r, max_hits):
    m, s = r["metrics"], r["summary"]
    print(f"AI-tell scan: {os.path.basename(path)}")
    print(f"Language: {m['language']} · Prose words: {m['words']}"
          + (f" · Greek baseline: {m.get('genre')}" + (f", field {m['field']}" if m.get('field') else "") if m['language'] == 'el' else ""))
    ref = (f"90% of human theses below {s['human_all_per_1000']}" if m.get("field") else f"human ≈ {s['human_all_per_1000']}")
    print(f"All pattern matches: {s['all_matches']} ({s['all_matches_per_1000']}/1,000 words; {ref})")
    print(f"Flagged pattern families: {s['flagged_families']} · excess tells: "
          f"{s['excess_tells_per_1000_words']} per 1,000 words above human use · HIGH flags: {s['high_flags']}")
    print()
    acad = any("human_max" in f for f in r["families"])
    print("== Pattern families (per 1,000 words; " + ("human theses: average / 90% below / highest" if acad else "human baseline in brackets") + ") ==")
    for f in r["families"]:
        if f["count"] == 0 and not f["flag"]:
            continue
        tag = f"[{f['flag']}]" if f["flag"] else ("[above]" if f.get("above_typical") else "      ")
        ref = (f"{f['human_per_1000']}/{f['human_p90']}/{f['human_max']}" if "human_max" in f else f"{f['human_per_1000']}")
        print(f"  {tag:<8} {f['per_1000']:>5} ({ref:>14})  ×{f['count']:<3} {f['label']}")
    print()
    print("== Formatting and rhythm flags ==")
    if not r["flags"]:
        print("  none")
    for sev, msg in r["flags"]:
        print(f"  [{sev}] {msg}")
    print()
    if m.get("connector_overuse"):
        print("== Sentence openers used much more than in the theses (hint, not a flag) ==")
        for c in m["connector_overuse"][:6]:
            print(f"  {c['connector']:<18} ×{c['count']:<3} {c['per_1000']}/1,000 (theses {c['human_per_1000']})")
        print()
    if r["overused_words"]:
        print("== Words used more than in human text (often topic words; check, not a flag) ==")
        for w in r["overused_words"][:15]:
            if "ratio" in w:
                print(f"  {w['word']:<16} ×{w['count']:<3} {w['per_1000']}/1,000 (human {w['human_per_1000']}, {w['ratio']}×)")
            else:
                print(f"  {w['word']:<16} ×{w['count']:<3} [{w['severity']}]")
        print()
    flagged = {f["family"] for f in r["families"] if f["flag"]}
    show = [h for h in r["hits"] if h["family"] in flagged or h["severity"] == H]
    print(f"== Matches to rewrite ({len(show)}) ==")
    for h in show[:max_hits]:
        print(f"  line {h['line']}: [{h['family']}] “{h['context']}”")
    if len(show) > max_hits:
        print(f"  … {len(show) - max_hits} more (use --max-hits)")
    if m["rhythm"]:
        rh = m["rhythm"]
        print()
        print("== Rhythm ==")
        print(f"  sentences {rh['sentences']} · mean {rh['mean_words']} words · CV {rh['cv']}"
              f" · range {rh['shortest']}–{rh['longest']} · share 8–20 words {rh['share_8_to_20_words']}")


def main():
    ap = argparse.ArgumentParser(description="Flag AI writing tells in a draft.")
    ap.add_argument("file")
    ap.add_argument("--lang", choices=["auto", "en", "el"], default="auto")
    ap.add_argument("--genre", choices=["academic", "news"], default="academic",
                    help="Greek human baseline: academic theses (default) or news/general prose")
    ap.add_argument("--field", choices=FIELDS, default="all",
                    help="academic field for the Greek baseline: stem, health, soc (law/economics/politics), "
                         "hum (humanities), edu (education/psychology), or all (default)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a text report")
    ap.add_argument("--max-hits", type=int, default=40)
    a = ap.parse_args()
    try:
        r = analyse(a.file, a.lang, a.genre, a.field)
    except (OSError, zipfile.BadZipFile, ET.ParseError, subprocess.CalledProcessError) as e:
        print(f"Cannot read {a.file}: {e}", file=sys.stderr)
        sys.exit(1)
    if a.json:
        r["flags"] = [{"severity": sv, "message": msg} for sv, msg in r["flags"]]
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print_report(a.file, r, a.max_hits)
    sys.exit(2 if r["summary"]["high_flags"] else 0)


if __name__ == "__main__":
    main()
