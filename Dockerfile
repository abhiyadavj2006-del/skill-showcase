# skill-showcase API — Flask service (Python 3.12 slim + gunicorn).
# Build from the repo root:  docker build -t skill-showcase-api .
# Run:  docker run -p 5000:5000 skill-showcase-api
FROM python:3.12-slim
WORKDIR /app
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api/ .
ENV PORT=5000
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
