#!/usr/bin/env bash
set -euo pipefail
npm --prefix utils/site ci
PRESS_RENDER_TESTS=1 python3 -m unittest discover -s utils/scripts/tests -p test_handbook_press.py
python3 utils/scripts/build-handbook-pdf.py handbooks/ml --book-only --profile belarus-textbook --press-ready
