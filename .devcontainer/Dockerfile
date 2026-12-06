FROM ghcr.io/astral-sh/uv:0.13.13 AS uv
FROM mcr.microsoft.com/devcontainers/base:trixie

ARG PYTHON_VERSION=3.13

COPY --from=uv /uv /uvx /usr/local/bin/

USER vscode
ENV PATH="/home/vscode/.local/bin:${PATH}"
RUN uv python install "${PYTHON_VERSION}" --default --no-cache
