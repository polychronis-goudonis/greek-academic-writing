#!/usr/bin/env python3
"""Read-only comparison of academic drafts. Python 3, standard library."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import sys
import unicodedata
import zipfile
from xml.etree import ElementTree

if __package__:
    from . import check_tells as scanner
else:
    import check_tells as scanner

READERS = {'.docx': scanner.read_docx, '.pdf': scanner.read_pdf,
           '.md': scanner.read_text, '.txt': scanner.read_text}
BIB = re.compile(r'(?:\d+(?:\.\d+)*\.?\s+)?(?:βιβλιογραφία|βιβλιογραφικές αναφορές|references|bibliography)\s*[:.]?', re.I)
CITE = re.compile(r'\[\s*\d+(?:\s*[,;–-]\s*\d+)*\s*\]')
VALUE = re.compile(
    r'(?<![\w])(?:[<>≤≥±≈]\s*)?[+−-]?\d+(?:[.,]\d+)*'
    r'(?:\s*[–-]\s*\d+(?:[.,]\d+)*)?'
    r'(?:\s*(?:%(?:\s*κ\.\s*β\.)?|°[CF]|(?:[kMGTmunμµ]?'
    r'(?:mol|Pa|bar|g|m|L|l|J|W|V|A|Hz|K|s|h|min|eV|Ω|t)'
    r'(?:[²³23])?(?:\s*/\s*[a-zA-ZμµΩ°²³23]+)*)(?!\w)))?')
MARK = re.compile(r'\[(?:ΠΗΓΗ\s*;|ΟΡΟΣ\s*;|ΕΛΕΓΧΟΣ)\]', re.I)


def collect(units):
    """Use paragraph/line IDs from check_tells. Include tables for literal checks."""
    found = defaultdict(list)
    sentences = []
    lengths = []
    dots = 0
    stopped = None
    for number, kind, raw, _ in units:
        if kind == 'toc':
            continue
        text = unicodedata.normalize('NFC', raw).strip()
        if kind != 'table' and BIB.fullmatch(text.strip('#* ')):
            stopped = number
            break
        for label, pattern in [('marker', MARK), ('citation', CITE), ('value', VALUE)]:
            if label == 'value':
                text = CITE.sub(' ', text)
            for match in pattern.finditer(text):
                token = re.sub(r'\s+', '', match.group()).replace('–', '-')
                found[(label, token)].append(number)
        if kind not in scanner.PROSE:
            continue
        prose = scanner.strip_md(raw)
        dots += prose.count('·') + prose.count('·')
        for sentence in scanner.split_sentences(prose, 'el'):
            length = len(scanner.WORD_RE.findall(sentence))
            if length >= 2:
                lengths.append(length)
                sentences.append(' '.join(sentence.split()))
    mean = statistics.mean(lengths) if lengths else None
    stats = dict(sentences=len(lengths), mean_words=round(mean, 2) if mean else None,
                 cv=round(statistics.pstdev(lengths) / mean, 3) if mean else None,
                 ano_teleia=dots, bibliography_at=stopped)
    return stats, Counter(sentences), found


def compare(before, after):
    a, left, old = collect(before)
    b, right, new = collect(after)
    changes = []
    for key in sorted(old.keys() | new.keys()):
        x, y = old.get(key, []), new.get(key, [])
        if len(x) != len(y) or key[0] == 'marker':
            changes.append(dict(kind=key[0], token=key[1], before=x, after=y))
    return dict(before=a, after=b, identical_sentences=sum((left & right).values()),
                review=changes)


def read(path):
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ValueError('Expected .docx, .pdf, .md or .txt')
    units = reader(str(path))
    if not units:
        raise ValueError(f'No readable text in {path.name}')
    return units


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        report = compare(read(args.before), read(args.after))
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, KeyError,
            ElementTree.ParseError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    for key in ('before', 'after'):
        print(key, report[key])
    print('Identical sentences:', report['identical_sentences'])
    print('Review literal counts and unresolved markers. Positions are paragraph/line IDs.')
    for item in report['review']:
        print(item['kind'], item['token'], item['before'], '->', item['after'])
    print('Check context manually. Equal counts cannot establish equivalent meaning.')


if __name__ == '__main__':
    main()
