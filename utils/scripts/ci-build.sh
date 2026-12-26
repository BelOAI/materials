#!/usr/bin/env bash
set -euo pipefail
mkdir -p .cache
python3 --version
node --version
printf 'Python: %s; Node.js: %s\n' "$(python3 --version)" "$(node --version)" > .cache/ci-summary.md
[[ "$(node -p 'process.versions.node.split(".")[0]')" == 24 ]]
python3 -c 'import sys; assert sys.version_info[:2] == (3, 14)'
start=$SECONDS
npm --prefix utils/site ci
echo "Установка зависимостей: $((SECONDS - start)) с" >> .cache/ci-summary.md
start=$SECONDS
make -f build/Makefile test
echo "Тесты: $((SECONDS - start)) с" >> .cache/ci-summary.md
start=$SECONDS
make -f build/Makefile site 2>&1 | tee .cache/site-build.log
{
  echo "Сборка: $((SECONDS - start)) с"
  echo "Объём сайта: $(du -sk _site | cut -f1) КиБ"
  echo "CACHE HIT: $(grep -c '^CACHE HIT' .cache/site-build.log || true)"
  echo "CACHE MISS: $(grep -c '^CACHE MISS' .cache/site-build.log || true)"
} >> .cache/ci-summary.md
