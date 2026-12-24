FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY --chown=101:101 nginx.conf /etc/nginx/conf.d/default.conf
COPY --chown=101:101 index.html hosting.html hosting.css hosting.js /usr/share/nginx/html/
COPY --chown=101:101 assets/ /usr/share/nginx/html/assets/
EXPOSE 8080
