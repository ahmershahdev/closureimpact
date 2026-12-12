FROM ghcr.io/astral-sh/uv:0.13.14 AS uv
FROM scratch AS wheelhouse
FROM python:3.12-slim AS runtime

COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /opt/closureimpact
ENV PYTHONPATH=/opt/closureimpact/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    MPLCONFIGDIR=/tmp/matplotlib \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1

COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
ARG PIP_NO_INDEX=0
RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=bind,from=wheelhouse,target=/wheelhouse \
    uv export --locked --no-dev --extra app --extra report --no-emit-project \
      --format requirements-txt --output-file /tmp/requirements.txt > /dev/null \
    && python -m venv /opt/venv \
    && PIP_NO_INDEX=$PIP_NO_INDEX /opt/venv/bin/pip install \
      --disable-pip-version-check --timeout 20 --retries 2 --no-compile \
      --cache-dir /root/.cache/pip --no-deps --require-hashes --only-binary=:all: \
      --find-links=/wheelhouse -r /tmp/requirements.txt

FROM runtime AS explorer
COPY app.py ./
COPY app_assets ./app_assets
COPY .streamlit/config.toml ./.streamlit/config.toml
USER 65532:65532
CMD ["/opt/venv/bin/streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.headless=true"]

FROM runtime AS site
COPY mkdocs.yml ./
COPY docs ./docs
COPY website ./website
COPY app_assets ./app_assets
RUN /opt/venv/bin/python -m closureimpact.site --output /opt/site

FROM nginx:1.30.9-alpine AS gateway
COPY --from=site /opt/site /usr/share/nginx/html
COPY deploy/nginx.conf /etc/nginx/nginx.conf
USER nginx
ENTRYPOINT []
CMD ["nginx", "-g", "daemon off;"]
