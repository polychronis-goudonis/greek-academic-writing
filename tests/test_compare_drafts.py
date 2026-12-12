"""Synthetic regression cases. No student documents or external calls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from scripts.compare_drafts import compare, read


def para(s, n=1, kind='para'):
    return (n, kind, s, 0)


class CompareDrafts(unittest.TestCase):
    def test_no_edit(self):
        doc = [para('Η απόδοση έφτασε το 18,5 % κ.β. στους 450 °C [2, 4].')]
        result = compare(doc, doc)
        self.assertEqual(result['review'], [])
        self.assertEqual(result['identical_sentences'], 1)

    def test_units_and_citations(self):
        a = [para('Η συγκέντρωση ήταν 2,5 mg/L [1, 3].')]
        b = [para('Η συγκέντρωση ήταν 2,5 g/L [1, 4].', 7)]
        found = {r['token']: r for r in compare(a, b)['review']}
        self.assertEqual(set(found), {'2,5mg/L', '2,5g/L', '[1,3]', '[1,4]'})
        self.assertEqual(found['2,5g/L']['after'], [7])

    def test_repeated_values(self):
        x = para('Η δοκιμή έγινε στους 20 °C και επαναλήφθηκε στους 20 °C.')
        changes = compare([x], [para('Η δοκιμή έγινε στους 20 °C.')])['review']
        self.assertEqual(changes[0]['before'], [1, 1])

    def test_pending_marker_even_if_unchanged(self):
        doc = [para('Η μεταβολή απαιτεί τεκμηρίωση [ΠΗΓΗ;].')]
        self.assertEqual(compare(doc, doc)['review'][0]['kind'], 'marker')

    def test_heading_and_table(self):
        a = [para('Περιεχόμενα 12', 1, 'toc'), para('80 °C', 2, 'table'),
             para('Βιβλιογραφία', 3, 'heading'), para('[5] Example 2011.', 4)]
        result = compare(a, [])
        self.assertEqual(result['before']['bibliography_at'], 3)
        self.assertIsNone(result['before']['cv'])
        self.assertEqual([x['token'] for x in result['review']], ['80°C'])

    def test_joined_sentences(self):
        a = [para('Το στερεό ψύχθηκε. Το υγρό συλλέχθηκε.')]
        b = [para('Το στερεό ψύχθηκε· το υγρό συλλέχθηκε.')]
        result = compare(a, b)
        self.assertEqual(result['before']['sentences'], 2)
        self.assertEqual(result['after']['sentences'], 1)
        self.assertEqual(result['after']['ano_teleia'], 1)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'κείμενο.md'
            path.write_text('Η θερμοκρασία μετρήθηκε στους 85 °C [2].', encoding='utf-8')
            script = Path(__file__).resolve().parents[1] / 'scripts' / 'compare_drafts.py'
            data = subprocess.check_output([sys.executable, '-X', 'utf8', str(script),
                                            str(path), str(path), '--json'])
            self.assertEqual(json.loads(data)['identical_sentences'], 1)

    def test_empty_and_unsupported(self):
        with tempfile.TemporaryDirectory() as folder:
            for ext in ('.txt', '.xyz'):
                path = Path(folder) / ('empty' + ext)
                path.touch()
                with self.assertRaises(ValueError):
                    read(path)

    def test_word_table(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.docx'
            xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                   '<w:body><w:tbl><w:tr><w:tc><w:p><w:r><w:t>2,7 V</w:t></w:r></w:p>'
                   '</w:tc></w:tr></w:tbl></w:body></w:document>')
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('word/document.xml', xml)
            result = compare(read(path), [])
            self.assertEqual(result['review'][0]['token'], '2,7V')
            self.assertEqual(result['before']['sentences'], 0)
