# A reproducible dbt runtime: the same image on every laptop and in CI.
FROM python:3.13-slim

# Don't buffer logs; don't write .pyc files into the mounted project.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DBT_SEND_ANONYMOUS_USAGE_STATS=False

# dbt shells out to git (`dbt deps` installs packages with it; `dbt debug` checks it).
RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/app/shopflow

# Copy ONLY requirements first: this layer is cached until the pins change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# The container *is* dbt: `docker compose run --rm dbt debug` runs `dbt debug`.
ENTRYPOINT ["dbt"]
CMD ["--help"]
