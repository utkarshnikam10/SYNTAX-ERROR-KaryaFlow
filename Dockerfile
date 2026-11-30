FROM python:3.13-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 --create-home karya
COPY . .
RUN mkdir -p static-build && chown karya:karya static-build
USER karya
EXPOSE 8000
CMD ["sh","docker/start.sh"]

FROM runtime AS test
USER root
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
ENV RUFF_CACHE_DIR=/tmp/karyaflow-ruff PYTEST_ADDOPTS="-o cache_dir=/tmp/karyaflow-pytest"
USER karya
CMD ["python","-m","pytest","-q"]
