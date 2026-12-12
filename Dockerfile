# syntax=docker/dockerfile:1
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Run as an unprivileged user inside the container.
RUN groupadd --system app \
    && useradd --system --gid app --create-home app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --upgrade pip \
    && pip install .

# Code lives in the image; data, config and output are mounted at runtime.
RUN mkdir -p /app/config /app/data /app/output \
    && chown -R app:app /app

USER app

ENTRYPOINT ["bbdb"]
CMD ["--help"]
