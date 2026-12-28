# Reproducible render + dev container for the 3D printing models pipeline.
#
# Blender 5.2.6 LTS (Linux x64) is the renderer. There is no official Linux
# arm64 Blender build, so Apple Silicon users should use the default
# `platform: linux/amd64` emulation (slow but functional).
#
# Build:
#   docker build -f docker/Dockerfile -t 3d-printing-models-render:local .

FROM debian:bookworm-slim

ARG BLENDER_VERSION=5.2.6
ARG BLENDER_SHA256=cb46b4a3f2cb033e4a1813d024ca5b184bd8738194e5aca8e6d313cd8a4cde4e
ARG TASK_VERSION=3.55.0
ARG USER_UID=1000
ARG USER_GID=1000

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONUNBUFFERED=1

# Base tools + Blender runtime libraries.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        xz-utils \
        git \
        python3 \
        python3-venv \
        libxi6 \
        libxxf86vm1 \
        libxfixes3 \
        libxrender1 \
        libgl1 \
        libglu1-mesa \
        libsm6 \
        libice6 \
        libxkbcommon0 \
        libegl1 \
        libgomp1 \
        libx11-6 \
        libxext6 \
        libxrandr2 \
        libxcursor1 \
        libxinerama1 \
        libfontconfig1 \
        libfreetype6 \
        libdbus-1-3 \
        ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Official Blender LTS binary.
RUN set -eux; \
    case "$(dpkg --print-architecture)" in \
        amd64) \
            url="https://download.blender.org/release/Blender5.2/blender-${BLENDER_VERSION}-linux-x64.tar.xz"; \
            sha="${BLENDER_SHA256}"; \
            ;; \
        *) \
            echo "No official Blender ${BLENDER_VERSION} Linux build for $(dpkg --print-architecture)." >&2; \
            echo "Use platform linux/amd64 (e.g. DOCKER_PLATFORM=linux/amd64 docker compose build)." >&2; \
            exit 1; \
            ;; \
    esac; \
    curl -fsSL "$url" -o /tmp/blender.tar.xz; \
    echo "${sha}  /tmp/blender.tar.xz" | sha256sum -c -; \
    mkdir -p /opt/blender; \
    tar -xJf /tmp/blender.tar.xz -C /opt/blender --strip-components=1; \
    rm /tmp/blender.tar.xz; \
    ln -s /opt/blender/blender /usr/local/bin/blender; \
    blender --version

# Task (go-task) binary.
RUN set -eux; \
    case "$(dpkg --print-architecture)" in \
        amd64) arch=amd64; sha="82ed42072d958476ee5da1619366bcc6bff06cc567eb1403e83be3b03a21dd03";; \
        arm64) arch=arm64; sha="6dadcfe592c04b1ac4cbb3175cf4388a61e01359ce699164a2ddf441a50d36db";; \
        *) echo "Unsupported architecture $(dpkg --print-architecture)" >&2; exit 1;; \
    esac; \
    url="https://github.com/go-task/task/releases/download/v${TASK_VERSION}/task_linux_${arch}.tar.gz"; \
    curl -fsSL "$url" -o /tmp/task.tar.gz; \
    echo "${sha}  /tmp/task.tar.gz" | sha256sum -c -; \
    tar -xzf /tmp/task.tar.gz -C /usr/local/bin task; \
    rm /tmp/task.tar.gz; \
    chmod +x /usr/local/bin/task; \
    task --version

# Python tooling managed by uv (prek, ruff, PyYAML, pytest, Pillow, numpy) plus
# the render pipeline runtime deps (litellm, python-dotenv). ffmpeg/ffprobe from
# apt above encode and validate clips, video exports and case study media.
# `uv sync` is used by the Taskfile so dev and container share one lockfile.
COPY --from=ghcr.io/astral-sh/uv:0.11.3 /uv /uvx /bin/
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}"
COPY pyproject.toml uv.lock /tmp/
RUN cd /tmp && uv sync --locked --no-install-project \
    && chmod -R a+rX /opt/venv \
    && rm -f /tmp/pyproject.toml /tmp/uv.lock

# Non-root user matching the host UID/GID by default.
RUN set -eux; \
    groupadd --gid "${USER_GID}" dev; \
    useradd --uid "${USER_UID}" --gid dev --create-home --shell /bin/bash dev

USER dev
WORKDIR /workspace
ENV HOME=/home/dev

CMD ["bash"]
