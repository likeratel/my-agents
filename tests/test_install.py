import os
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='my-agents-test-')
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name) / 'home with spaces'
        self.home.mkdir()
        self.custom = Path(self.temp.name) / 'custom'

    def install(self, *args):
        env = dict(os.environ, MY_AGENTS_HOME=str(self.home), CODEX_HOME=str(self.custom))
        return subprocess.run(['bash', str(ROOT / 'install.sh'), *args], env=env,
                              text=True, capture_output=True)

    def test_fresh_repeat_and_shared_skill(self):
        for _ in range(2):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
        a = self.home / '.claude/skills/delivery-loop'
        b = self.home / '.agents/skills/delivery-loop'
        self.assertEqual(a.resolve(), b.resolve())
        self.assertTrue((a / 'SKILL.md').is_file())
        self.assertTrue((self.home / '.codex/AGENTS.md').is_file())
        self.assertFalse(self.custom.exists())

    def test_preserve_files_foreign_links_and_broken_links(self):
        directory = self.home / '.claude'
        directory.mkdir()
        global_file = directory / 'CLAUDE.md'
        global_file.write_text('keep me')
        agents = directory / 'agents'
        agents.mkdir()
        foreign = Path(self.temp.name) / 'foreign'
        foreign.write_text('foreign')
        (agents / 'scout.md').symlink_to(foreign)
        (agents / 'auditor.md').symlink_to(foreign.parent / 'missing')
        self.assertEqual(self.install('--claude').returncode, 1)
        self.assertEqual(global_file.read_text(), 'keep me')
        self.assertEqual((agents / 'scout.md').readlink(), foreign)
        self.assertEqual((agents / 'auditor.md').readlink(), foreign.parent / 'missing')

    def test_legacy_migration_and_other_agent_preserved(self):
        directory = self.home / '.claude'
        directory.mkdir()
        (directory / 'CLAUDE.md').symlink_to(ROOT / '.claude/CLAUDE.md')
        (directory / 'rules').symlink_to(ROOT / '.claude/rules')
        agents = directory / 'agents'
        agents.mkdir()
        (agents / 'custom.md').write_text('custom')
        result = self.install('--claude')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((directory / 'rules').is_symlink())
        self.assertEqual((agents / 'custom.md').read_text(), 'custom')
        self.assertFalse((self.home / '.codex').exists())

    def test_codex_only(self):
        self.assertEqual(self.install('--codex').returncode, 0)
        self.assertFalse((self.home / '.claude').exists())

    def test_codex_roles_are_regular_files_readable_without_following_links(self):
        self.assertEqual(self.install('--codex').returncode, 0)
        for path in (self.home / '.codex/agents').glob('*.toml'):
            self.assertFalse(path.is_symlink())
            descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
            os.close(descriptor)
        self.assertEqual(self.install('--codex').returncode, 0)

    def test_owned_codex_links_migrate_and_foreign_links_stay(self):
        directory = self.home / '.codex/agents'
        directory.mkdir(parents=True)
        scout = directory / 'scout.toml'
        scout.symlink_to(ROOT / '.codex/agents/scout.toml')
        foreign = Path(self.temp.name) / 'foreign-role.toml'
        foreign.write_text('keep')
        reviewer = directory / 'reviewer.toml'
        reviewer.symlink_to(foreign)
        self.assertEqual(self.install('--codex').returncode, 1)
        self.assertFalse(scout.is_symlink())
        self.assertEqual(scout.read_bytes(), (ROOT / 'generated/codex/agents/scout.toml').read_bytes())
        self.assertTrue(reviewer.is_symlink())
        self.assertEqual(foreign.read_text(), 'keep')

    def test_codex_managed_update_and_user_edit_protection(self):
        self.assertEqual(self.install('--codex').returncode, 0)
        directory = self.home / '.codex/agents'
        scout = directory / 'scout.toml'
        manifest = directory / '.my-agents-installed.json'
        old_content = b'# previous managed version\n'
        scout.write_bytes(old_content)
        state = json.loads(manifest.read_text())
        state['scout.toml'] = hashlib.sha256(old_content).hexdigest()
        manifest.write_text(json.dumps(state))
        self.assertEqual(self.install('--codex').returncode, 0)
        self.assertEqual(scout.read_bytes(), (ROOT / 'generated/codex/agents/scout.toml').read_bytes())
        scout.write_text('user edit')
        self.assertEqual(self.install('--codex').returncode, 1)
        self.assertEqual(scout.read_text(), 'user edit')

    def test_codex_manifest_link_is_preserved(self):
        directory = self.home / '.codex/agents'
        directory.mkdir(parents=True)
        foreign = Path(self.temp.name) / 'foreign-manifest'
        foreign.write_text('{}')
        (directory / '.my-agents-installed.json').symlink_to(foreign)
        self.assertEqual(self.install('--codex').returncode, 1)
        self.assertEqual(foreign.read_text(), '{}')
        self.assertEqual(list(directory.glob('*.toml')), [])

    def test_foreign_parent_link_not_written(self):
        foreign = Path(self.temp.name) / 'foreign_dir'
        foreign.mkdir()
        (self.home / '.claude').symlink_to(foreign)
        self.assertEqual(self.install('--claude').returncode, 1)
        self.assertEqual(list(foreign.iterdir()), [])

    def test_custom_codex_home(self):
        env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.custom))
        env.pop('MY_AGENTS_HOME', None)
        result = subprocess.run(['bash', str(ROOT / 'install.sh'), '--codex'], env=env,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.custom / 'AGENTS.md').resolve(),
                         (self.home / '.codex/AGENTS.md').resolve())
        self.assertTrue((self.custom / 'agents/scout.toml').is_file())
        self.assertFalse((self.custom / 'agents/scout.toml').is_symlink())

    def test_custom_home_ancestor_link_is_preserved(self):
        foreign = Path(self.temp.name) / 'foreign'
        foreign.mkdir()
        alias = self.home / 'alias'
        alias.symlink_to(foreign)
        env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(alias / 'custom'))
        env.pop('MY_AGENTS_HOME', None)
        result = subprocess.run(['bash', str(ROOT / 'install.sh'), '--codex'], env=env,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(list(foreign.iterdir()), [])
        self.assertTrue((self.home / '.codex/AGENTS.md').is_file())

    def test_file_parent_does_not_abort_other_destinations(self):
        (self.home / '.agents').write_text('keep')
        result = self.install()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual((self.home / '.agents').read_text(), 'keep')
        self.assertTrue((self.home / '.claude/CLAUDE.md').is_file())
        self.assertTrue((self.home / '.codex/AGENTS.md').is_file())

    def test_global_conflict_keeps_old_rules(self):
        directory = self.home / '.claude'
        directory.mkdir()
        (directory / 'CLAUDE.md').write_text('custom guidance')
        (directory / 'rules').symlink_to(ROOT / '.claude/rules')
        self.assertEqual(self.install('--claude').returncode, 1)
        self.assertTrue((directory / 'rules').is_symlink())

    def test_stray_generated_role_blocks_installation(self):
        fixture = Path(self.temp.name) / 'repo'
        fixture.mkdir()
        for name in ('scripts', 'shared', 'adapters'):
            shutil.copytree(ROOT / name, fixture / name)
        shutil.copy2(ROOT / 'install.sh', fixture / 'install.sh')
        subprocess.run([sys.executable, str(fixture / 'scripts/generate.py')],
                       check=True, capture_output=True)
        stray = fixture / 'generated/claude/agents/removed-role.md'
        stray.write_text('obsolete role')
        env = dict(os.environ, MY_AGENTS_HOME=str(self.home))
        result = subprocess.run(['bash', str(fixture / 'install.sh')], env=env,
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('UNEXPECTED', result.stderr)
        self.assertEqual(stray.read_text(), 'obsolete role')
        self.assertEqual(list(self.home.iterdir()), [])

    def test_stale_owned_links_are_removed_and_foreign_links_stay(self):
        self.assertEqual(self.install().returncode, 0)
        agents = self.home / '.claude/agents'
        removed_role = agents / 'removed-role.md'
        removed_role.symlink_to(ROOT / 'generated/claude/agents/removed-role.md')
        removed_skill = self.home / '.agents/skills/removed-skill'
        removed_skill.symlink_to(ROOT / 'shared/skills/removed-skill')
        old_template = self.home / '.claude/PROJECT_TEMPLATE.md'
        old_template.symlink_to(ROOT / '.claude/PROJECT_TEMPLATE.md')
        foreign = agents / 'foreign.md'
        foreign.symlink_to(Path(self.temp.name) / 'missing-foreign.md')
        user_file = agents / 'custom.md'
        user_file.write_text('custom')
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        for path in (removed_role, removed_skill, old_template):
            self.assertFalse(path.is_symlink(), path)
        self.assertTrue(foreign.is_symlink())
        self.assertEqual(user_file.read_text(), 'custom')
        self.assertTrue((agents / 'scout.md').exists())
        self.assertTrue((self.home / '.agents/skills/delivery-loop/SKILL.md').is_file())

    def test_claude_only_install_keeps_stale_codex_side_links(self):
        self.assertEqual(self.install().returncode, 0)
        removed_skill = self.home / '.agents/skills/removed-skill'
        removed_skill.symlink_to(ROOT / 'shared/skills/removed-skill')
        self.assertEqual(self.install('--claude').returncode, 0)
        self.assertTrue(removed_skill.is_symlink())

    def test_removed_codex_role_is_deleted_only_when_unmodified(self):
        self.assertEqual(self.install('--codex').returncode, 0)
        directory = self.home / '.codex/agents'
        manifest = directory / '.my-agents-installed.json'
        managed = b'# managed role that no longer has a source\n'
        (directory / 'gone.toml').write_bytes(managed)
        (directory / 'edited.toml').write_text('user edit')
        (directory / 'unmanaged.toml').write_text('never installed by this repository')
        state = json.loads(manifest.read_text())
        state['gone.toml'] = hashlib.sha256(managed).hexdigest()
        state['edited.toml'] = hashlib.sha256(b'original').hexdigest()
        state['missing.toml'] = hashlib.sha256(b'already deleted').hexdigest()
        state['../outside.toml'] = hashlib.sha256(b'x').hexdigest()
        outside = self.home / '.codex/outside.toml'
        outside.write_bytes(b'x')
        manifest.write_text(json.dumps(state))
        self.assertEqual(self.install('--codex').returncode, 1)
        self.assertFalse((directory / 'gone.toml').exists())
        self.assertEqual((directory / 'edited.toml').read_text(), 'user edit')
        self.assertEqual((directory / 'unmanaged.toml').read_text(), 'never installed by this repository')
        self.assertEqual(outside.read_bytes(), b'x')
        state = json.loads(manifest.read_text())
        self.assertEqual(set(state), {path.name for path in (ROOT / 'generated/codex/agents').glob('*.toml')})
        self.assertTrue((directory / 'scout.toml').is_file())
        # Kept files now belong to the user and are not reported again.
        again = self.install('--codex')
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual((directory / 'edited.toml').read_text(), 'user edit')

    def test_removed_codex_role_that_is_a_link_or_directory_is_kept(self):
        self.assertEqual(self.install('--codex').returncode, 0)
        directory = self.home / '.codex/agents'
        manifest = directory / '.my-agents-installed.json'
        content = b'# same bytes as the recorded hash\n'
        target = Path(self.temp.name) / 'target.toml'
        target.write_bytes(content)
        (directory / 'linked.toml').symlink_to(target)
        (directory / 'folder.toml').mkdir()
        state = json.loads(manifest.read_text())
        state['linked.toml'] = hashlib.sha256(content).hexdigest()
        state['folder.toml'] = hashlib.sha256(content).hexdigest()
        manifest.write_text(json.dumps(state))
        self.assertEqual(self.install('--codex').returncode, 1)
        self.assertTrue((directory / 'linked.toml').is_symlink())
        self.assertEqual(target.read_bytes(), content)
        self.assertTrue((directory / 'folder.toml').is_dir())

    def test_codex_only_install_keeps_stale_claude_links(self):
        self.assertEqual(self.install().returncode, 0)
        removed_role = self.home / '.claude/agents/removed-role.md'
        removed_role.symlink_to(ROOT / 'generated/claude/agents/removed-role.md')
        self.assertEqual(self.install('--codex').returncode, 0)
        self.assertTrue(removed_role.is_symlink())

    def test_cleanup_ignores_foreign_parent_link_contents(self):
        foreign = Path(self.temp.name) / 'foreign_dir'
        (foreign / 'agents').mkdir(parents=True)
        (foreign / 'agents/mine.md').write_text('mine')
        stale = foreign / 'agents/removed-role.md'
        stale.symlink_to(ROOT / 'generated/claude/agents/removed-role.md')
        (self.home / '.claude').symlink_to(foreign)
        result = self.install('--claude')
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('mine.md', result.stderr)
        self.assertNotIn('PROJECT_TEMPLATE', result.stderr)
        self.assertTrue(stale.is_symlink())
        self.assertEqual((foreign / 'agents/mine.md').read_text(), 'mine')

    def test_invalid_option_has_no_install_effects(self):
        self.assertNotEqual(self.install('--unknown').returncode, 0)
        self.assertEqual(list(self.home.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
