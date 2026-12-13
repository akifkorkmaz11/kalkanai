# Reproducible run of the KalkanAI benchmark and demo.
#
# Build (from the repository root):
#   docker build -f docker/Dockerfile -t kalkanai .
# Run the full benchmark; results appear in ./benchmarks/results on the host:
#   docker run --rm -v "$(pwd)/benchmarks/results:/app/benchmarks/results" kalkanai
# Run the demo instead:
#   docker run --rm -it kalkanai python run.py demo

FROM python:3.12-slim

# No .pyc files, unbuffered logs, UTF-8 output for Turkish text.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first (better layer caching).
COPY requirements.txt pyproject.toml README.md ./
COPY src ./src
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# Run as an unprivileged user (least privilege).
RUN useradd --create-home kalkan && chown -R kalkan /app
USER kalkan

CMD ["python", "run.py", "test", "benchmark"]
