"""Выполнение ноутбуков из каталога отдельно от тестов генератора."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import zipfile

from handbook_catalog import load_catalog, local_file
from notebook_checks import check_notebooks
from repo_paths import REPO_ROOT


def stage(catalog, folder, selected, published=None):
    notebooks = []
    lessons = [item for item in catalog['_lessons'].values() if item['status'] != 'planned']
    chosen = {item['id'] for item in lessons if item['_folder'].resolve().is_relative_to(selected)}
    chapters = {key.rsplit('/', 1)[0] for key in chosen}
    for lesson in lessons:
        chapter_id = lesson['id'].rsplit('/', 1)[0]
        if chapter_id not in chapters:
            continue
        chapter = catalog['_chapters'][chapter_id]
        # Код учеников использует относительные пути к данным соседнего занятия.
        target = folder / chapter_id / lesson['_folder'].name
        target.mkdir(parents=True)
        for item in ((chapter, lesson) if lesson['id'] in chosen else (lesson,)):
            source = published / 'handbooks' / item['id'] if published else item['_folder']
            for resource in item.get('resources', []):
                # Проверяем запуск с теми файлами, которые предлагается скачать ученику.
                if resource.get('hidden'):
                    continue
                name = resource['path']
                if lesson['id'] not in chosen and not name.startswith('data/'):
                    continue
                file = local_file(source, name)
                if file.suffix == '.zip' and item is chapter:
                    # Распаковываем рядом с ноутбуком, как указано в инструкции ученику.
                    with zipfile.ZipFile(file) as archive:
                        for entry in archive.namelist():
                            if Path(entry).is_absolute() or '..' in Path(entry).parts:
                                raise ValueError(f'Недопустимый путь в архиве: {entry}')
                        archive.extractall(target)
                elif item is lesson or name.startswith('data/'):
                    destination = target / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    if destination.exists() and destination.read_bytes() != file.read_bytes():
                        raise ValueError(f'Расхождение файлов: {file}')
                    shutil.copyfile(file, destination)
                    if file.suffix == '.ipynb' and lesson['id'] in chosen:
                        notebooks.append(destination)
    return notebooks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', type=Path, default=REPO_ROOT / 'handbooks')
    parser.add_argument('--site', type=Path, help='Корень собранного сайта')
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        root = Path(temp)
        notebooks = stage(load_catalog(REPO_ROOT), root, args.source.resolve(), args.site)
        if not notebooks:
            parser.error('В выбранном разделе нет опубликованных ноутбуков')
        failures = 0
        for path, error in check_notebooks(notebooks, chapter_layout=True):
            print(Path(path).relative_to(root), error or 'OK', flush=True)
            failures += error is not None
        return int(failures > 0)


if __name__ == '__main__':
    raise SystemExit(main())
