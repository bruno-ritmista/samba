"""Build the website into _site/: the pages in site/ plus the Python code they run."""

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / '_site'


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / 'site', OUT, ignore=shutil.ignore_patterns('tests', '__pycache__'))
    # The top-level folder makes the zip content importable as the sheets_to_banana package.
    with zipfile.ZipFile(OUT / 'sheets_to_banana' / 'sheets_to_banana.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for file in sorted((ROOT / 'sheets_to_banana' / 'src').glob('*.py')):
            z.write(file, f'sheets_to_banana/{file.name}')
    print(f'Built {OUT}')


if __name__ == '__main__':
    main()
