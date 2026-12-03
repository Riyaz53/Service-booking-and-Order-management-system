# Frontend image, built in two stages:
# 1. "build": install everything and build the Next.js app
# 2. final: only what is needed to run it

FROM node:22-alpine AS build
WORKDIR /app

# Install packages first (cached until package files change)
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# The browser calls the API at this address. NEXT_PUBLIC_ values are
# baked into the JavaScript at build time, so it is a build argument.
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build


FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production

# Copy the built app from the first stage
COPY --from=build /app/package.json /app/package-lock.json ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/.next ./.next
COPY --from=build /app/public ./public
COPY --from=build /app/next.config.ts ./next.config.ts

# Run as the non-root "node" user that comes with the image
USER node

EXPOSE 3000
CMD ["npm", "start"]
