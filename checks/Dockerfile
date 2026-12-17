# Lighthouse with Chromium, used by check.sh
FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium \
 && rm -rf /var/lib/apt/lists/* \
 && npm install -g lighthouse@13.9.0
ENV CHROME_PATH=/usr/bin/chromium HOME=/tmp
