"""Locked English witnesses for the chapter 20 finite frame extension."""
import copy
import json
import os
from collections import Counter
from pathlib import Path
import unittest

from stacks_zh.math_text import find_slots, nodes, validate_regions, validate_translation
from stacks_zh.math_text_p0 import natural_rules, notation, policy_chapters, source_match
from stacks_zh.math_text_p0_catalog import SOURCE_FRAMES
from stacks_zh.records import RecordError
from stacks_zh.source_containers import Containers, lower_container
from stacks_zh.source_reextractions import byte_hash, source_tex

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / 'tests/fixtures/cohomology-math-selectors.json').read_bytes())
REGISTRATION = f'  cohomology: "{FIXTURE["chapter_hash"]}"\n'


class ChapterFrames(unittest.TestCase):
    def test_exact_opt_in(self):
        header = 'p0_locked_math_frames:\n'
        self.assertEqual(policy_chapters(header + REGISTRATION), {'cohomology'})
        with self.assertRaises(ValueError):
            policy_chapters(header + REGISTRATION.replace('fa97', 'fa98'))
        with self.assertRaises(ValueError):
            policy_chapters(header + REGISTRATION * 2)

    def test_roles_and_symbols(self):
        frames = SOURCE_FRAMES['cohomology']
        self.assertEqual(len(frames), 46)
        roles = Counter(r[0] for v in frames.values() for r in v.values())
        self.assertEqual(roles, {'plain': 44, 'symbol': 23, 'reference': 2})
        self.assertEqual({r[2] for v in frames.values() for r in v.values() if r[0] == 'symbol'},
                         {'fix', 'sgn', 'sign', 'gr'})
        self.assertIsNone(notation(r'$x_{\text{fix}}$', 4, 'cohomology', 'text', 'fix'))

    def test_reject_changed_operand_and_key(self):
        frame = (r'$$' + '\n' + r'\check{H}^p(\mathcal{V}, \mathcal{F}) \to' + '\n'
                 + r'\check{H}^p(\mathcal{U}, \mathcal{F})' + '\n'
                 + r'\xrightarrow{\text{Lemma \ref{lemma-cech-cohomology}}}' + '\n'
                 + r'H^p(X, \mathcal{F})' + '\n$$')
        rules = natural_rules(['cohomology'])
        self.assertEqual([r['value'] for r in find_slots(frame, rules, p0_chapter='cohomology')],
                         ['Lemma '])
        self.assertFalse(find_slots(frame, rules, p0_chapter='sites-cohomology'))
        for bad in (frame.replace('X,', 'Y,'), frame.replace('lemma-cech', 'lemma-other'),
                    frame.replace('Lemma ', 'Lemma  '), frame.replace('Lemma ', 'Remark ')):
            self.assertFalse(find_slots(bad, rules, p0_chapter='cohomology'))


@unittest.skipUnless(os.environ.get('HARVEST_DIR'), 'requires the locked read-only English tree')
class ChapterSource(unittest.TestCase):
    def test_all_blocked_containers_and_both_reference_suffixes(self):
        harvest = Path(os.environ['HARVEST_DIR']).resolve()
        policy = (ROOT / 'config/macro-policy.yml').read_text(encoding='utf-8')
        prior = policy.replace(REGISTRATION, '')
        header = 'p0_locked_math_frames:\n'
        added = prior.replace(header, header + REGISTRATION)
        before = Containers(ROOT, harvest, policy_bytes=prior.encode())
        after = Containers(ROOT, harvest, policy_bytes=added.encode())
        self.assertEqual(after.english.commit, FIXTURE['source_commit'])
        raw, rows, diagnostics = after.document('cohomology')
        self.assertEqual(byte_hash(raw), FIXTURE['chapter_hash'])
        self.assertFalse(diagnostics)
        self.assertEqual(len(rows), 757)
        self.assertEqual(len(FIXTURE['selectors']), 27)
        refs = set()
        witnessed = set()
        for selector in FIXTURE['selectors']:
            with self.subTest(selector=selector):
                with self.assertRaisesRegex(RecordError, 'explicit text inside locked math'):
                    before.select(selector)
                selected = after.select(selector)
                units = lower_container(selected, after.policy)
                self.assertEqual(''.join(map(source_tex, units)), selected['fragment'])
                for unit in units:
                    self.assertFalse(validate_regions(unit))
                    self.assertFalse(validate_translation(unit, unit['source_text']))
                    for frame in ([v for k, v in unit['placeholders'].items() if k.startswith('MATH_')]
                                  + [r['source'] for r in unit.get('math_text_regions', [])]):
                        digest = byte_hash(frame)
                        if digest not in SOURCE_FRAMES['cohomology']:
                            continue
                        witnessed.add(digest)
                        for idx, role in SOURCE_FRAMES['cohomology'][digest].items():
                            node = nodes(frame)[idx]
                            self.assertTrue(source_match(frame, idx, node, 'cohomology', role[0]))
                            self.assertFalse(source_match(frame + ' ', idx, node, 'cohomology', role[0]))
                            self.assertFalse(source_match(frame, idx, node, 'sheaves', role[0]))
                    if unit['schema_version'] != 4:
                        continue
                    refs.add(unit['unit_id'])
                    slot, = [s for r in unit['math_text_regions'] for s in r['slots']
                             if 'parameter_reference' in s]
                    left, right = ['<' + x + '>' for x in slot['boundary_placeholders']]
                    text = unit['source_text']
                    valid = text.replace(left + slot['source'] + right, left + 'A ' + right)
                    self.assertNotEqual(valid, text)
                    self.assertFalse(validate_translation(unit, valid))
                    self.assertTrue(validate_translation(unit, valid.replace(left, right, 1)))
                    broken = copy.deepcopy(unit)
                    altered = next(s for r in broken['math_text_regions'] for s in r['slots']
                                   if 'parameter_reference' in s)
                    altered['parameter_reference']['reference_label'] = 'other'
                    self.assertTrue(validate_regions(broken))
        self.assertEqual(witnessed, set(SOURCE_FRAMES['cohomology']))
        self.assertEqual(refs, {'tag:09UY:prose-0001', 'tag:0FP3:statement'})
        before.assert_unchanged()
        after.assert_unchanged()
