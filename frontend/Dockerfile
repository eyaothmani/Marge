# frontend/Dockerfile — build Vite puis service statique nginx

FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:1.27-alpine
# Le lecteur PDF est un module .mjs, inconnu des types MIME par défaut.
RUN sed -i "s/ js;/ js mjs;/" /etc/nginx/mime.types
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
