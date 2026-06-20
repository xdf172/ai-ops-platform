FROM nginx:1.25-alpine

# 生成自签名证书 (HTTPS 可选)
RUN mkdir -p /etc/nginx/certs && \
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout /etc/nginx/certs/selfsigned.key \
      -out /etc/nginx/certs/selfsigned.crt \
      -subj "/C=CN/ST=Beijing/L=Beijing/O=AI-Ops/CN=localhost"

# 清理默认配置
RUN rm -f /etc/nginx/conf.d/default.conf

# 复制配置
COPY nginx.conf /etc/nginx/nginx.conf
COPY conf.d/ /etc/nginx/conf.d/

EXPOSE 80 443

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -qO- http://localhost/nginx-status || exit 1

CMD ["nginx", "-g", "daemon off;"]
