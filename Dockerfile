# The map on a world folder. See compose.yml for how it's run.

FROM oven/bun:1.3.11 AS web
WORKDIR /src/web
COPY web/package.json web/bun.lock ./
RUN bun install --frozen-lockfile
COPY web/ ./
RUN bun run build

FROM debian:trixie-slim AS server
ARG CALX_VERSION=0.1.0-nightly.202612252353
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl xz-utils libc6-dev
RUN curl -fsSL https://calxlang.com/install.sh | CALX_VERSION=$CALX_VERSION CALX_NO_MODIFY_PATH=1 sh
WORKDIR /src
COPY server/ server/
RUN /root/.calx/bin/calx build --release server/sunstone.calx -o /sunstone

# Minecraft's client jar, for the textures. It's Mojang's: don't publish an image that holds it.
FROM debian:trixie-slim AS jar
ARG MINECRAFT_VERSION=26.4
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl jq
RUN set -eu; \
    url=$(curl -fsSL https://piston-meta.mojang.com/mc/game/version_manifest_v2.json \
        | jq -er --arg v "$MINECRAFT_VERSION" '.versions[] | select(.id == $v) | .url'); \
    client=$(curl -fsSL "$url" | jq -er '.downloads.client | "\(.sha1) \(.url)"'); \
    curl -fsSL -o /client.jar "${client#* }"; \
    echo "${client%% *}  /client.jar" | sha1sum -c -

FROM debian:trixie-slim
WORKDIR /app
COPY --from=server /sunstone ./
COPY --from=jar /client.jar ./
COPY --from=web /src/web/dist web/dist
COPY data/blocks.json data/parts.json data/
USER 1000:1000
ENTRYPOINT ["./sunstone", "/world", "--jar", "client.jar"]
# compose.yml adds --mods, with the folder it mounts there.
