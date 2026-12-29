import unittest

from stacks_zh.source_terms import _qualified_declaration_parts


class CohomologyDeclarations(unittest.TestCase):
    def test_only_complete_ordinal_declarations(self):
        unit = dict(chapter='cohomology', placeholders={'MATH_0001': '$i$', 'MATH_0002': r'$\mathcal{F}$'})
        for phrase, expected in [('of the abelian sheaf', ['cohomology group', 'abelian sheaf']),
                                 ('of', ['cohomology group'])]:
            body = '<MATH_0001>th cohomology group ' + phrase + ' <MATH_0002>'
            self.assertEqual(_qualified_declaration_parts(body, unit), expected)
            self.assertIsNone(_qualified_declaration_parts(body, dict(unit, chapter='sites-cohomology')))
            self.assertIsNone(_qualified_declaration_parts(body + ' extra', unit))
            self.assertIsNone(_qualified_declaration_parts(body.replace('>th', '> th'), unit))
            bad = dict(unit, placeholders=dict(unit['placeholders'], MATH_0001='$$i$$'))
            self.assertIsNone(_qualified_declaration_parts(body, bad))

    def test_only_exact_caron_and_complete_noun(self):
        unit = dict(chapter='cohomology', placeholders={
            'GROUPOPEN_0002': '{', 'ACCENT_0003': r'\v C', 'GROUPCLOSE_0002': '}'})
        name = '<GROUPOPEN_0002><ACCENT_0003><GROUPCLOSE_0002>ech '
        for head, noun in [('alternating ', 'complex'), ('ordered ', 'complex'), ('', 'hypercohomology')]:
            phrase = head + name + noun
            expected = ([head.strip()] if head else []) + [noun]
            self.assertEqual(_qualified_declaration_parts(phrase, unit), expected)
            self.assertIsNone(_qualified_declaration_parts(phrase.replace('0002>', '0005>', 1), unit))
            other = dict(unit, placeholders=dict(unit['placeholders'], ACCENT_0003=r'\v S'))
            self.assertIsNone(_qualified_declaration_parts(phrase, other))
            self.assertIsNone(_qualified_declaration_parts(phrase + ' extra', unit))
            self.assertIsNone(_qualified_declaration_parts(phrase, dict(unit, chapter='other')))
