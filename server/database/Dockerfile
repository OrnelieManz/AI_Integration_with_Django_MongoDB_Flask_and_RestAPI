FROM node:22-bookworm-slim@sha256:c88745c2d38bc82ba20d2bdfdb18423b1d2b8968dbcfc6dbae140044ed14b31e

WORKDIR /app
COPY package.json package-lock.json ./
# The base image bundles an older npm with cross-spawn 7.0.6.
RUN npm install --global --no-audit --no-fund npm@12.2.3 \
    && npm ci --omit=dev \
    && npm cache clean --force
ADD app.js .
ADD review.js .
ADD dealership.js .
ADD connection.js .
ADD seed-dealerships.js .
ADD data/dealerships.json ./data/dealerships.json

EXPOSE 3030

CMD [ "node", "app.js" ]
