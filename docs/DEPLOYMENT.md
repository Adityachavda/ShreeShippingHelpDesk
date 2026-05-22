# Deployment Guide

## AlmaLinux VPS

Install Docker, open ports 80/443, copy the project to `/opt/helpdesk`, configure `.env`, then run:

```bash
docker compose up -d --build
```

## Nginx

The reverse proxy config is in `deploy/nginx/helpdesk.conf`.

Update:

- `server_name helpdesk.yourdomain.com`
- certificate paths after issuing Let's Encrypt certificate

## SSL Renewal

Add a cron entry:

```cron
0 3 * * * docker run --rm -v /opt/helpdesk/deploy/certbot/www:/var/www/certbot -v /opt/helpdesk/deploy/certbot/conf:/etc/letsencrypt certbot/certbot renew && docker compose -f /opt/helpdesk/docker-compose.yml restart nginx
```

## Business Central Connectivity

Prefer a private VPN or firewall allow-list from the VPS to the BC240 On-Prem host. The backend must reach the BC OData/API URL configured by `BC_AUTH_URL`; the frontend must not.
