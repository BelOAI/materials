FROM node:24-bookworm-slim AS node

# В Ghostscript 10.00.0 из Bookworm при переводе учебника в CMYK искажается
# извлекаемый текст. Собираем gs отдельно, чтобы не включать исходники в образ CI.
FROM debian:bookworm-slim AS ghostscript
RUN apt-get update && apt-get install -y --no-install-recommends build-essential pkg-config xz-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
ADD --checksum=sha256:1cdb766de8db8f1e589c817f09c5855ea5f65dfc8540e465a69ac14c18416025 \
    https://github.com/ArtifexSoftware/ghostpdl-downloads/releases/download/gs10071/ghostscript-10.07.1.tar.xz gs.tar.xz
RUN tar -xJf gs.tar.xz --strip-components=1 \
 && ./configure --prefix=/opt/ghostscript --without-x --disable-cups --without-tesseract \
 && make -j4 \
 && make install

FROM python:3.14-slim-bookworm
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash make texlive-latex-base texlive-latex-recommended texlive-latex-extra \
    texlive-fonts-recommended texlive-lang-cyrillic texlive-pictures texlive-science \
    poppler-utils pandoc texlive-xetex cm-super fontconfig fonts-liberation fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*
COPY handbooks/ml/00-intro/01-environment/requirements.txt /opt/ci/handbook-requirements.txt
# gensim не публикует wheel для Python 3.14, а в его архиве с исходниками лежит C-код
# от старого Cython. В git-теге только .pyx, поэтому расширения пересобираются текущим
# Cython; компилятор нужен лишь для этой сборки. Версия совпадает с requirements.txt.
RUN apt-get update && apt-get install -y --no-install-recommends build-essential git \
 && python -m pip install --no-cache-dir torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu \
 && python -m pip install --no-cache-dir "gensim @ git+https://github.com/piskvorky/gensim@4.4.0" \
 && python -m pip install --no-cache-dir -r /opt/ci/handbook-requirements.txt \
 && rm -rf /var/lib/apt/lists/*
COPY .github/ci/requirements.txt /opt/ci/requirements.txt
RUN python -m pip install --no-cache-dir -r /opt/ci/requirements.txt
COPY utils/pdf/requirements.txt /opt/ci/pdf-requirements.txt
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
RUN python -m pip install --no-cache-dir -r /opt/ci/pdf-requirements.txt \
 && python -m playwright install --with-deps --no-shell chromium \
 && chmod -R a+rX /opt/playwright \
 && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends git lmodern \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghostscript /opt/ghostscript /opt/ghostscript
ENV PATH="/opt/ghostscript/bin:${PATH}"
RUN test "$(gs --version)" = "10.07.1"
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
WORKDIR /work
