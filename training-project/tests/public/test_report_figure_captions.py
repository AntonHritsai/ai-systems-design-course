"""Numbered captions and narrative references belong to report source text."""
import re
from pathlib import Path

import pytest
from PIL import Image

from learning_project.report_submission import prepare_report

FIXTURES = Path(__file__).resolve().parents[2] / 'fixtures'
REPORTS = sorted(FIXTURES.glob("lab[0-9][0-9]/REPORT.md"))


@pytest.mark.parametrize('source', REPORTS, ids=lambda p: p.parent.name)
def test_every_report_fixture_has_visible_caption_and_prior_reference(tmp_path, source):
    text = source.read_text(encoding='utf-8')
    images = list(re.finditer(r'^!\[([^\]]+)\]\((screenshots/[^)]+)\)$', text, re.M))
    assert images
    assert 'наведено на рисунку' not in text
    for number, image in enumerate(images, 1):
        before = text[images[number-2].end() if number > 1 else 0:image.start()]
        assert re.search(rf'(?im)^.*(?:показано.*\bрисунку {number}\b|\bрисунку {number}\b.*показано).*$', before), source
        after = text[image.end():images[number].start() if number < len(images) else len(text)]
        caption = re.match(rf'\s*Рисунок {number} — ([^\n]+)', after)
        assert caption and '.png' not in caption[1], source
    # The source figures retain their captions and references. Lab 08 also
    # adds the post-commit figure to the generated copy only.
    expected = text
    targets = [image[2] for image in images]
    if source.parent.name == 'lab08':
        note = 'Рисунок 5 із результатом остаточної перевірки наведено лише в копії звіту для Teams.'
        final_target = 'screenshots/05-final-verification.png'
        assert len(images) == 4 and note in text and final_target not in text
        targets.append(final_target)
        expected = text.replace(
            note,
            'Результат остаточної перевірки показано на рисунку 5.\n\n'
            f'![Результат остаточної перевірки]({final_target})\n\n'
            'Рисунок 5 — Результат остаточної перевірки',
        )
    report = tmp_path/'REPORT.md'
    report.write_text(text, encoding='utf-8')
    for target in targets:
        path = tmp_path/target
        path.parent.mkdir(exist_ok=True)
        Image.new('RGB', (10, 10), 'white').save(path)
    before = report.read_bytes()
    output, count = prepare_report(report)
    packaged = output.read_text(encoding='utf-8')
    assert count == len(targets)
    assert report.read_bytes() == before
    assert re.sub(r'!\[([^\]]+)\]\([^)]+\)', r'![\1](IMAGE)', packaged) == re.sub(
        r'!\[([^\]]+)\]\([^)]+\)', r'![\1](IMAGE)', expected)
