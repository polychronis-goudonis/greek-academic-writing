#!/usr/bin/env python3
"""
build_greek_baseline.py - rebuild the human Greek baseline used by check_tells.py.

Downloads the Universal Dependencies Greek GDT treebank (CC BY-SA 4.0,
https://github.com/UniversalDependencies/UD_Greek-GDT): news, Wikipedia,
European Parliament and tourism texts from 2005-2012, i.e. written before
public LLMs. Joins the sentences of each document into one paragraph, writes
greek_human_baseline.md and prints the per-1,000-word rates to paste into
BASE_EL and BASE_EL_WORDS in check_tells.py.

Usage: python3 build_greek_baseline.py [output_dir]
"""
import json
import os
import re
import sys
import urllib.request
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_tells as ct  # noqa: E402

URL = "https://raw.githubusercontent.com/UniversalDependencies/UD_Greek-GDT/master/el_gdt-ud-{}.conllu"


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    docs = OrderedDict()
    for split in ("train", "dev", "test"):
        with urllib.request.urlopen(URL.format(split), timeout=60) as r:
            cur = None
            for line in r.read().decode("utf-8").splitlines():
                if line.startswith("# newdoc id"):
                    cur = line.split("=", 1)[1].strip()
                    docs.setdefault(cur, [])
                elif line.startswith("# text =") and cur:
                    t = line.split("=", 1)[1].strip()
                    if not re.fullmatch(r"[\d\-: ]+", t):
                        docs[cur].append(t)
    path = os.path.join(out_dir, "greek_human_baseline.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(" ".join(v) for v in docs.values() if len(v) >= 2))
    r = ct.analyse(path, "el")
    fam = {x["family"]: round(x["per_1000"], 3) for x in r["families"] if not x["family"].startswith("en_")}
    units = ct.read_text(path)
    words = ct.WORD_RE.findall(ct.norm("\n".join(ct.strip_md(u[2]) for u in units if u[1] in ct.PROSE)))
    wr = {s: round(1000 * sum(1 for w in words if w.startswith(s)) / len(words), 3) for s in ct.EL_WATCH_STEMS}
    print(f"{len(words)} words in {len(docs)} documents -> {path}")
    print("BASE_EL =", json.dumps(fam, ensure_ascii=False))
    print("BASE_EL_WORDS =", json.dumps(wr, ensure_ascii=False))


if __name__ == "__main__":
    main()
