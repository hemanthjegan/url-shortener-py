# URL Shortener (Flask + MS SQL Server + Docker)

## Features
- Shorten long URLs -> `http://host:8000/<code>`
- Redirects short code to original URL
- Store mappings in MS SQL Server
- Click tracking, custom codes, optional expiry
- QR code generation for each short URL
- Docker + docker-compose (includes MS SQL Server for local testing)

## Quick local run (with Docker)
1. Clone/copy project
2. Build & start:
   ```bash
   docker compose up --build
