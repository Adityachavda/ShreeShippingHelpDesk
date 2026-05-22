# Enterprise Help Desk / IT Ticket Management System

Production-ready starter for a standalone Help Desk application integrated with Microsoft Dynamics 365 Business Central BC240 On-Prem for authentication and user validation only.

Business Central boundaries:

- The Help Desk is a completely separate application.
- Tickets, replies, attachments, notifications, audit logs, and settings are stored in MySQL, not Business Central.
- The React frontend never connects to Business Central.
- Only the FastAPI backend calls Business Central OData/API.
- BC passwords are validated transiently and are never stored.
- Login validation calls `http://erp2025server:61048/SSSPL/ODataV4/Company('SSSPL%202025')/PayHead_PBI` from the backend only.

## Architecture

```mermaid
flowchart LR
    Browser["React + Vite Frontend"] --> Nginx["Nginx Reverse Proxy + SSL"]
    Nginx --> API["FastAPI Backend"]
    API --> MySQL["MySQL Help Desk DB"]
    API --> Storage["Local/NAS Upload Folder"]
    API --> BC["Business Central BC240 OData/API"]
    API --> SMTP["SMTP Email"]
```

## Technology

Frontend:

- React, Vite, Tailwind CSS, React Router, Axios, React Query, Zustand
- Responsive sidebar layout, dashboard cards, dark/light mode, ticket pages, chat-style replies

Backend:

- Python FastAPI, SQLAlchemy 2, Pydantic, Alembic, JWT, repository/service layers
- Global error handling, rate limiting, OpenAPI docs, upload validation

Database:

- MySQL 8 with foreign keys, indexes, timestamps, soft-delete columns

Deployment:

- Docker, Docker Compose, Nginx, Certbot-ready SSL paths, systemd service sample

## Folder Structure

```text
backend/
  app/
    api/               REST endpoints and dependencies
    core/              config, database, security, logging, errors
    models/            SQLAlchemy models
    repositories/      database access layer
    schemas/           Pydantic DTOs
    services/          business logic and BC integration
    scripts/           seed data
  alembic/             migrations
frontend/
  src/
    api/               Axios client
    components/        layout and reusable UI
    pages/             route pages
    stores/            Zustand state
deploy/
  nginx/               reverse proxy config
  systemd/             automatic restart service
docker-compose.yml
```

## Database Tables

Core tables:

- `users`, `roles`, `user_roles`, `refresh_tokens`
- `tickets`, `ticket_messages`, `ticket_attachments`
- `notifications`, `departments`, `categories`, `audit_logs`

Important design points:

- Tickets are indexed by ticket number, status, priority, branch, department, assignee, creator, and due date.
- Attachments store only file metadata and file path in MySQL.
- All major mutable tables include `created_at`, `updated_at`, `deleted_at`, and `is_active`.
- User identity comes from BC username and local role mapping.

## Authentication Flow

1. User enters Business Central username/password in React.
2. React sends credentials to `POST /api/v1/auth/login`.
3. FastAPI calls BC OData/API using those credentials.
4. If BC returns HTTP 200, FastAPI creates the local user if missing.
5. FastAPI returns JWT access and refresh tokens.
6. React stores tokens locally and sends only JWTs to the backend afterward.

BC credentials are not stored, logged, returned, or exposed to the browser after submission.

New users are created with `username`, `role = Employee`, `is_active = true`, and `created_from_bc = true`. Profile fields such as `full_name`, `email`, `phone`, `department`, and `branch` remain empty until a Help Desk admin updates them.

## First Admin Setup

The seed script creates a local default Help Desk admin:

```text
username: admin
password: admin111
```

This account is authenticated locally with a hashed password and does not go to Business Central. BC users still authenticate through BC Basic Auth and their passwords are never stored.

All new BC-authenticated users start as `Employee`. To promote a BC user to admin/support, run:

```bash
docker compose exec backend python -m app.scripts.promote_user "COASTAL@SABBIR" --role "IT Admin"
```

After that, the admin can manage users through the admin API:

- `GET /api/v1/admin/users`
- `PATCH /api/v1/admin/users/{user_id}`

Supported roles are `Employee`, `IT Executive`, `IT Admin`, and `Management`.

## REST API Structure

Authentication:

- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

Tickets:

- `GET /api/v1/tickets`
- `POST /api/v1/tickets`
- `GET /api/v1/tickets/{ticket_id}`
- `PATCH /api/v1/tickets/{ticket_id}`
- `POST /api/v1/tickets/{ticket_id}/assign`
- `POST /api/v1/tickets/{ticket_id}/status`
- `POST /api/v1/tickets/{ticket_id}/messages`
- `POST /api/v1/tickets/{ticket_id}/attachments`

Dashboard and admin:

- `GET /api/v1/dashboard/summary`
- `GET /api/v1/notifications`
- `GET/POST /api/v1/admin/categories`
- `GET/POST /api/v1/admin/departments`

Swagger UI is available at `/docs`.

## UI Page List

- Login
- Employee/IT/Management dashboard shell
- Ticket list with search-ready structure
- Create ticket
- Ticket detail with WhatsApp-style conversation area
- Admin metadata page
- Notifications entry point
- Dark/light mode shell

## Local Development

1. Copy environment files:

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

2. Edit `backend/.env` with MySQL credentials, CORS origin, a strong `SECRET_KEY`, and `BC_AUTH_URL` if the BC endpoint changes.

3. Start services:

```bash
docker compose up --build
```

4. Open:

- Frontend: `http://localhost`
- API docs: `http://localhost/docs`
- Health: `http://localhost/health`

## Recommended Python Packages

Included in `backend/requirements.txt`:

- `fastapi`, `uvicorn`
- `sqlalchemy`, `pymysql`, `alembic`
- `pydantic-settings`, `email-validator`
- `python-jose`, `passlib[bcrypt]`
- `httpx`
- `python-multipart`
- `slowapi`

Recommended next additions for hardening:

- `structlog` or OpenTelemetry for observability
- `celery` and `redis` for background email/SLA jobs
- `clamd` for antivirus scanning uploaded files
- `pytest`, `pytest-asyncio`, `httpx` test client, `ruff`, `mypy`

## Hostinger VPS / AlmaLinux Deployment

1. Install Docker:

```bash
sudo dnf update -y
sudo dnf install -y dnf-plugins-core firewalld git
sudo dnf config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker firewalld
```

2. Configure firewall:

```bash
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

3. Copy project to `/opt/helpdesk`, configure `.env` files, and update `deploy/nginx/helpdesk.conf` with your domain.

4. First SSL certificate:

```bash
sudo mkdir -p /opt/helpdesk/deploy/certbot/www /opt/helpdesk/deploy/certbot/conf
docker compose up -d nginx
docker run --rm -it \
  -v /opt/helpdesk/deploy/certbot/www:/var/www/certbot \
  -v /opt/helpdesk/deploy/certbot/conf:/etc/letsencrypt \
  certbot/certbot certonly --webroot \
  -w /var/www/certbot \
  -d helpdesk.yourdomain.com \
  --email admin@yourdomain.com --agree-tos --no-eff-email
```

5. Start full application:

```bash
docker compose up -d --build
```

6. Enable automatic restart with systemd:

```bash
sudo cp deploy/systemd/helpdesk.service /etc/systemd/system/helpdesk.service
sudo systemctl daemon-reload
sudo systemctl enable --now helpdesk
```

## Backup Recommendations

- Nightly MySQL dump to a separate disk/NAS/object storage.
- Daily upload folder backup because database stores only paths.
- Keep `.env` files in secure backup storage, not public git.
- Test restore monthly.

Example:

```bash
docker compose exec mysql mysqldump -u root -p helpdesk > backup-helpdesk.sql
tar -czf backup-uploads.tgz /var/lib/docker/volumes/helpdesk_uploads/_data
```

## Security Best Practices

- Terminate HTTPS at Nginx and keep HSTS enabled.
- Do not expose Business Central publicly unless required; prefer private network/VPN between VPS and BC.
- Never connect to BC SQL directly.
- Rotate `SECRET_KEY` using a planned token invalidation window.
- Use strong MySQL passwords and restrict MySQL to the Docker network.
- Add antivirus scanning before large-scale attachment rollout.
- Use rate limits on login and upload endpoints.
- Keep `CORS_ORIGINS` limited to the production domain.
- Configure centralized logs and alerting for repeated auth failures and upload rejections.

## Step-by-Step Implementation Plan

1. Confirm BC240 OData endpoint names and user/profile fields.
2. Run the Docker stack locally and validate `/docs`.
3. Add automated tests for auth, ticket lifecycle, RBAC, uploads, and dashboard analytics.
4. Expand admin screens for SLA, priorities, departments, categories, roles, and system settings.
5. Add background jobs for email notifications and SLA overdue checks.
6. Add audit log writes for ticket changes, login events, admin changes, and upload events.
7. Add file download endpoint with permission checks instead of exposing raw upload paths.
8. Harden production with monitoring, backup automation, SSL renewal cron, and restore drills.
9. Add mobile API compatibility for future Android/iOS apps.
10. Add optional integrations: Teams, WhatsApp, OCR, and AI ticket assistant.
