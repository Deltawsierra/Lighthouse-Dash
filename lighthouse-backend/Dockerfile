# --- Container Backend --- 
# from /lighthouse-backend
# Build using: docker build -t lighthouse-backend .
# Run using: docker run -p 8080:8080 lighthouse-backend
FROM repo.genworth.net:9443/python:3.12.2 AS base

WORKDIR /lighthouse-backend

ENV PIP_INDEX_URL=https://repo.genworth.net/repository/pypi-all/simple \
    PIP_TRUSTED_HOST=repo.genworth.net

COPY . /lighthouse-backend

RUN apt-get update && apt-get install -y openssl && \
    rm -rf /var/lib/apt/lists/* && \
    python -m pip install --no-cache-dir -r requirements.txt && \
    echo quit | openssl s_client -showcerts \
        -servername login.microsoftonline.com \
        -connect login.microsoftonline.com:443 < /dev/null 2>/dev/null \
    | sed -n '/-----BEGIN CERTIFICATE-----/,/-----END CERTIFICATE-----/p' \
    > /tmp/partial_cacert.pem && \
    cat $(python -c "import certifi; print(certifi.where())") \
        /tmp/partial_cacert.pem \
    > /etc/ssl/newcacert.pem && \
    chmod 644 /etc/ssl/newcacert.pem

ENV REQUESTS_CA_BUNDLE=/etc/ssl/newcacert.pem


EXPOSE 8080
RUN useradd app && chown -R app:app /lighthouse-backend
USER app

FROM base AS dev
CMD ["uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8080"]

# ---- PROD (default) ----
FROM base AS prod

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
