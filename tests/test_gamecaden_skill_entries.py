import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins/gamecaden/scripts'))
from skill_entry_checks import _LINK, _anchors, _prose, validate_skill_entries


class SkillEntryChecksTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.entry = self.root / 'skills/example/SKILL.md'
        self.entry.parent.mkdir(parents=True)

    def write(self, metadata, body=''):
        self.entry.write_text(f'---\nname: example\n{metadata}\n---\n{body}', encoding='utf-8')

    def validate(self):
        validate_skill_entries(self.root, [self.entry])

    def test_invalid_description_reports_entry_and_field(self):
        for metadata in (
            '', 'description:', 'description: ""', 'description: null', 'description: false',
            'description: []', 'description: # comment\nother: value', 'description:\nother: value',
            'description: |\nother: value\n  nested: value', 'description: > # empty block',
            'description: text\ndescription: null', 'description: invalid: mapping', r'description: "\t"',
        ):
            with self.subTest(metadata=metadata):
                self.write(metadata)
                with self.assertRaisesRegex(ValueError, r'skills/example/SKILL\.md: description'):
                    self.validate()

    def test_missing_section_reports_source_and_target(self):
        self.write('description: valid', '[broken](#missing)')
        with self.assertRaisesRegex(ValueError, r'skills/example/SKILL\.md: section target #missing'):
            self.validate()
        self.write('description: valid', '[broken](other.md#missing)')
        (self.entry.parent / 'other.md').write_text('# Present\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, r'other\.md#missing'):
            self.validate()

    def test_real_links_and_code_examples(self):
        (self.entry.parent / 'other.md').write_text(
            '# 中文 标题\n<a name="named-anchor"></a>\n<a id="custom-id"></a>\n', encoding='utf-8')
        self.write('description: "A valid description"', '''# Local Heading
## Using `foo`
## Repeat
## Repeat-1
## Repeat
[code heading](#using-foo) [duplicate](#repeat-2)
[local](#local-heading) [Chinese](other.md#中文-标题)
[named](other.md#named-anchor) [custom](other.md#custom-id)
[external](https://example.com/missing#section)
`[inline](missing.md#bad)`
```markdown
[example](missing.md#bad)
```
~~~
[example](#bad)
~~~
''')
        self.validate()

    def test_bom_and_target_boundaries(self):
        self.write('description: valid', '[binary](image.png#anything)')
        self.entry.write_text('\ufeff' + self.entry.read_text(encoding='utf-8'), encoding='utf-8')
        self.validate()
        self.write('description: valid', '[outside](../../../outside.md#heading)')
        with self.assertRaisesRegex(ValueError, r'outside\.md#heading.*outside the root'):
            self.validate()

    def test_block_description(self):
        for metadata in ('description: |\n  A description\nother: value',
                         'description: "A # in the description" # comment', 'description:\n  Text'):
            with self.subTest(metadata=metadata):
                self.write(metadata)
                self.validate()

    def test_current_nine_entries(self):
        root = Path(__file__).resolve().parents[1]
        package = root / 'plugins/gamecaden'
        entries = [package / 'SKILL.md', *sorted((package / 'skills').glob('*/SKILL.md'))]
        self.assertEqual(len(entries), 9)
        validate_skill_entries(package, entries)

    def test_reference_paths_and_section_links(self):
        """Follow local guidance links beyond the first Skill entry."""
        package = Path(__file__).resolve().parents[1] / 'plugins/gamecaden'
        documents = {p: p.read_text(encoding='utf-8-sig') for p in package.rglob('*.md')}
        anchors = {p: _anchors(body) for p, body in documents.items()}
        edges = {p: set() for p in documents}
        for source, body in documents.items():
            for match in _LINK.finditer(_prose(body)):
                url = urlsplit(match[1] or match[2])
                if url.scheme or url.netloc:
                    continue
                target = (source.parent / unquote(url.path)).resolve() if url.path else source
                if target.suffix.lower() != '.md':
                    continue
                location = f'{source.relative_to(package)} -> {match[0]}'
                self.assertTrue(target in documents, location)
                if url.fragment:
                    self.assertTrue(unquote(url.fragment) in anchors[target], location)
                edges[source].add(target)

        reachable = set()
        pending = [package / 'SKILL.md']
        while pending:
            current = pending.pop()
            if current not in reachable:
                reachable.add(current)
                pending.extend(edges[current] - reachable)
        for reference in [*package.glob('skills/*/references/*.md'), *package.glob('shared/*.md')]:
            self.assertTrue(reference in reachable, f'No guidance path to {reference.relative_to(package)}')


if __name__ == '__main__':
    unittest.main()
