# Constat ekranı ve kapısı (T-12 a) — önce React ekranı derlenir (Node, sürümler package-lock'ta sabit), sonra nginx onu sunar ve
# /api isteklerini arka uca geçirir. Yapım bağlamı depo kökü (compose.yaml).
FROM node:22.18.0-alpine AS derleme
WORKDIR /arayuz
COPY arayuz/package.json arayuz/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY arayuz/ ./
RUN npm run build

FROM nginx:1.28.0-alpine
COPY kutu/nginx.conf /etc/nginx/conf.d/default.conf
COPY kutu/nginx-basliklar.conf /etc/nginx/constat-basliklar.conf
COPY kutu/nginx-gib-basliklar.conf /etc/nginx/constat-gib-basliklar.conf
COPY --from=derleme /arayuz/dist /usr/share/nginx/html
EXPOSE 80
