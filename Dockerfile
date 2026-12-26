FROM python:3.12-slim AS builder

WORKDIR /build

COPY python/pyproject.toml python/README.md python/LICENSE python/MANIFEST.in /build/python/
COPY python/src /build/python/src

RUN pip wheel --no-cache-dir --no-deps --wheel-dir /wheels /build/python


FROM python:3.12-slim

LABEL org.opencontainers.image.title="france-indemnite-2027" \
      org.opencontainers.image.description="CLI calculator for 2026-2027 French severance pay, tax (1 PASS cap, case 0XX, CSG/CRDS), public-sector ISRC (decree 2026-746), and mutual termination timelines." \
      org.opencontainers.image.url="https://licenciementnet.com/" \
      org.opencontainers.image.documentation="https://licenciementnet.com/" \
      org.opencontainers.image.source="https://github.com/lzlz4466/france-indemnite-licenciement-2027" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.vendor="LicenciementNet" \
      org.opencontainers.image.version="1.0.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-index --find-links=/wheels france-indemnite-licenciement \
    && rm -rf /wheels \
    && groupadd --system app \
    && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app

USER app

ENTRYPOINT ["france-indemnite"]
CMD ["--demo"]
