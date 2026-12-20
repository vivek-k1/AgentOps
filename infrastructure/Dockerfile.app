FROM node:20-bookworm-slim AS web-deps
WORKDIR /repo
RUN corepack enable
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/shared/package.json packages/shared/
RUN pnpm install --frozen-lockfile

FROM node:20-bookworm-slim AS web-build
WORKDIR /repo
RUN corepack enable
COPY --from=web-deps /repo/node_modules ./node_modules
COPY --from=web-deps /repo/apps/web/node_modules ./apps/web/node_modules
COPY --from=web-deps /repo/packages/shared/node_modules ./packages/shared/node_modules
COPY . .
WORKDIR /repo/apps/web
ENV API_INTERNAL_URL=http://127.0.0.1:8000
RUN pnpm build

FROM node:20-bookworm-slim AS nodebin

FROM python:3.12-slim-bookworm
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=nodebin /usr/local/bin/node /usr/local/bin/node
COPY pyproject.toml README.md /app/
COPY src /app/src
COPY alembic.ini /app/alembic.ini
COPY alembic /app/alembic
COPY scripts /app/scripts
RUN test -f /app/scripts/data/support_eval_v1.json && test -f /app/scripts/demo_policies/refund_policy.txt
COPY infrastructure/start-app.sh /app/start-app.sh
RUN pip install --no-cache-dir hatchling && pip install --no-cache-dir -e . && chmod +x /app/start-app.sh
COPY --from=web-build /repo/apps/web/.next/standalone /app/web
COPY --from=web-build /repo/apps/web/.next/static /app/web/apps/web/.next/static
COPY --from=web-build /repo/apps/web/public /app/web/apps/web/public
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV UPLOAD_DIR=/tmp/uploads
ENV API_INTERNAL_URL=http://127.0.0.1:8000
ENV HOSTNAME=0.0.0.0
ENV AGENTOPS_SYNC_WORKER=true
ENV PORT=3000
EXPOSE 3000
CMD ["sh", "/app/start-app.sh"]
