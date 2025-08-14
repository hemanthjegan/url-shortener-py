# Dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install dependencies for pyodbc + msodbcsql17 and pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl gnupg2 apt-transport-https build-essential gcc g++ unixodbc-dev ca-certificates \
    libjpeg62-turbo-dev zlib1g-dev \
  && curl https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor > /usr/share/keyrings/microsoft.gpg \
  && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" \
     > /etc/apt/sources.list.d/mssql-release.list \
  && apt-get update \
  && ACCEPT_EULA=Y apt-get install -y msodbcsql17 \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=8000
EXPOSE 8000

# Use gunicorn in production (bind to 0.0.0.0:8000)
CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:app", "--workers", "3", "--threads", "2"]
