"""PC BFLIST special-role extraction and Discord roster rendering regression tests."""
import ast
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / 'serverwatcher.py'
NAMES = {'bflist_special_roles', 'append_special_roles', 'compact_roster_messages', 'roster_header'}
tree = ast.parse(SOURCE.read_text())
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in NAMES]
namespace = {'as_int': lambda value: int(value) if value is not None else None,
             'player_display_name': lambda player: str(player.get('name') or 'Unknown').strip(),
             'normalize_player_name': lambda value: str(value or '').strip().casefold(),
             're': __import__('re'), 'split_messages': lambda chunks, limit: chunks}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(SOURCE), 'exec'), namespace)


class SpecialRoleTests(unittest.TestCase):
    def setUp(self):
        self.payload = {'players': [
            {'name': 'Active', 'type': 0, 'typeLabel': 'Player', 'team': 1},
            {'name': 'B-Spec', 'type': 1, 'typeLabel': 'Spectator', 'team': 0},
            {'name': 'a-Spec', 'type': 1, 'typeLabel': 'Spectator', 'team': 0},
            {'name': 'Commander', 'type': 2, 'typeLabel': 'Commander', 'team': 1},
            {'name': 'a-spec', 'type': 1, 'typeLabel': 'Spectator', 'team': 0},
        ]}

    def test_excludes_players_and_deduplicates_special_roles(self):
        roles = namespace['bflist_special_roles'](self.payload)
        self.assertEqual(roles['spectators'], ['a-Spec', 'B-Spec'])
        self.assertEqual(roles['commanders'], ['Commander'])

    def test_type_is_authoritative_and_label_only_fallback(self):
        roles = namespace['bflist_special_roles']({'players': [
            {'name': 'Label only', 'typeLabel': 'Spectator'},
            {'name': 'Conflicting', 'type': 0, 'typeLabel': 'Spectator'},
            {'name': 'Other', 'type': 99, 'typeLabel': 'Commander'},
        ]})
        self.assertEqual(roles, {'spectators': ['Label only'], 'commanders': []})

    def test_roster_appended_and_fenced(self):
        teams = [{'team_id': '1', 'faction': 'US', 'names': ['Active'], 'numbered': True}]
        chunks = namespace['compact_roster_messages'](teams, 'AAA')
        rendered = namespace['append_special_roles'](chunks, namespace['bflist_special_roles'](self.payload))
        self.assertIn('TEAM 1 - US (1)', rendered[0])
        self.assertIn('SPECTATORS (2)', '\n'.join(rendered))
        self.assertIn('COMMANDERS (1)', '\n'.join(rendered))
        self.assertEqual(rendered[-1].count('```') % 2, 0)
        self.assertTrue(all(len(chunk) <= 1900 for chunk in rendered))

    def test_no_special_roles_no_change(self):
        chunks = ['one']
        self.assertEqual(namespace['append_special_roles'](chunks, {'spectators': [], 'commanders': []}), chunks)

    def test_large_roster_separate_safe_message(self):
        chunks = ['👥 **BF4 Players — AAA**\n```text\n' + ('x' * 1860) + '\n```']
        roles = {'spectators': ['Spec'], 'commanders': []}
        rendered = namespace['append_special_roles'](chunks, roles)
        self.assertEqual(len(rendered), 2)
        self.assertTrue(all(len(x) <= 1900 for x in rendered))
        self.assertIn('SPECTATORS (1)', rendered[-1])

    def test_malicious_names_cannot_break_code_block(self):
        chunks = ['👥 **BF4 Players — AAA**\n```text\nTEAM 1\n```']
        rendered = namespace['append_special_roles'](chunks, {'spectators': ['bad```name\nline'], 'commanders': []})
        self.assertNotIn('bad```name', '\n'.join(rendered))
        self.assertIn("bad'''name line", '\n'.join(rendered))


if __name__ == '__main__':
    unittest.main()
