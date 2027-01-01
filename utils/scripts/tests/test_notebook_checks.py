"""Последовательное/параллельное выполнение и ошибки изолированных ядер."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from notebook_checks import check_notebooks, execute_notebook


class NotebookChecksTests(unittest.TestCase):
    def test_parallel_and_sequential_check_same_paths_and_report_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = root / 'gliders.csv'
            data.write_text('a\n1\n')
            paths = []
            for name, code in [('good', 'from pathlib import Path\nassert Path("gliders.csv").is_file()'),
                               ('bad', 'raise ValueError("expected failure")')]:
                path = root / f'{name}.ipynb'
                path.write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {},
                    'cells': [{'id': name, 'cell_type': 'code', 'metadata': {}, 'source': code,
                               'execution_count': None, 'outputs': []}]}))
                paths.append(path)
            results = []
            for workers in ('1', '2'):
                with patch.dict(os.environ, NOTEBOOK_TEST_WORKERS=workers):
                    results.append(dict(check_notebooks(paths, data)))
            self.assertEqual(set(results[0]), set(results[1]))
            for result in results:
                self.assertIsNone(result[str(paths[0])])
                self.assertIn('expected failure', result[str(paths[1])])
            # Короткий timeout для проверки обработки зависшего ядра.
            document = json.loads(paths[0].read_text())
            document['cells'][0]['source'] = 'import time\ntime.sleep(30)'
            paths[0].write_text(json.dumps(document))
            path, error = execute_notebook((paths[0], data, 1))
            self.assertEqual(path, str(paths[0]))
            self.assertIn('timed out', error.lower())
            # Исходники не содержат результатов выполнения.
            self.assertEqual(json.loads(paths[0].read_text())['cells'][0]['outputs'], [])


class NotebookStageTests(unittest.TestCase):
    def test_chapter_archive_and_downloaded_notebook(self):
        import runpy
        import zipfile
        stage = runpy.run_path(str(Path(__file__).parents[1] / 'check-handbook-notebooks.py'))['stage']
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            chapter = root / 'handbooks/book/topic'
            lesson = chapter / 'part'
            lesson.mkdir(parents=True)
            catalog = {
                '_lessons': {'book/topic/part': dict(id='book/topic/part', _folder=root / 'src', status='draft',
                                                      resources=[dict(path='example.ipynb'),
                                                                 dict(path='data/table.csv', from_paragraph='previous'),
                                                                 dict(path='helper.py', hidden=True)])},
                '_chapters': {'book/topic': dict(id='book/topic', resources=[dict(path='input.zip')])},
            }
            (lesson / 'helper.py').write_text('# Fixture')
            other = chapter / 'previous' / 'data'
            other.mkdir(parents=True)
            (other / 'table.csv').write_text('x\n1\n')
            catalog['_lessons']['book/topic/previous'] = dict(
                id='book/topic/previous', _folder=root / '01-previous', status='draft',
                resources=[dict(path='data/table.csv'), dict(path='unused.ipynb')])
            (lesson / 'example.ipynb').write_text(json.dumps({
                'nbformat': 4, 'nbformat_minor': 5, 'metadata': {},
                'cells': [dict(id='point', cell_type='code', metadata={}, outputs=[], execution_count=None,
                               source="from pathlib import Path\nassert Path('data/table.csv').is_file()\nassert not Path('../01-previous').exists()")]}))
            with zipfile.ZipFile(chapter / 'input.zip', 'w') as archive:
                archive.writestr('data/points.csv', 'x\n2\n')
            notebook, = stage(catalog, root / 'ready', (root / 'src').resolve(), root)
            self.assertFalse((notebook.parent / 'helper.py').exists())
            self.assertIsNone(check_notebooks([notebook])[0][1])
            self.assertEqual((notebook.parent / 'data/table.csv').read_text(), 'x\n1\n')
            self.assertFalse((notebook.parent.parent / '01-previous').exists())
            (notebook.parent / 'data/table.csv').unlink()
            self.assertIn('AssertionError', check_notebooks([notebook])[0][1])
            self.assertEqual((notebook.parent / 'data/points.csv').read_text(), 'x\n2\n')
            with zipfile.ZipFile(chapter / 'input.zip', 'w') as archive:
                archive.writestr('../outside', 'bad')
            with self.assertRaisesRegex(ValueError, 'архиве'):
                stage(catalog, root / 'other', (root / 'src').resolve(), root)
