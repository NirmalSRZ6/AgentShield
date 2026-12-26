FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --ignore-scripts --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-alpine3.25
WORKDIR /opt/lab
ENV PYTHONDONTWRITEBYTECODE=1 PATH="/opt/venv/bin:${PATH}" HOME="/home/agentshield"
ARG PIP_RELEASE=26.3.1
RUN apk upgrade --no-cache \
    && python -m venv /opt/venv \
    && python -m pip install --no-cache-dir --only-binary=:all: --upgrade "pip==${PIP_RELEASE}" \
    && /usr/local/bin/python -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python3.12/ensurepip
COPY backend/requirements.txt backend/
# The final lab runs from wheels and has no need for pip or its vendored code.
RUN python -m pip install --no-cache-dir --only-binary=:all: -r backend/requirements.txt \
    && python -m pip check \
    && python -m pip uninstall --yes pip \
    && mkdir data "$HOME" && chown 10001:10001 data "$HOME"
COPY backend/app/ backend/app/
COPY backend/serve.py backend/
COPY --from=web /web/dist/ frontend/dist/
USER 10001:10001
CMD ["python","backend/serve.py","--container"]
