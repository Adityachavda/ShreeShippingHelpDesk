# Security Checklist

- Frontend never calls Business Central.
- Backend validates BC credentials via the configured BC OData/API endpoint only.
- BC passwords are never stored.
- JWT access tokens are short-lived.
- Refresh tokens are hashed before storing.
- Login success and failure attempts are written to `audit_logs`.
- SQL injection is mitigated through SQLAlchemy parameterized queries.
- Upload extension and MIME checks are enforced.
- Executable upload types are rejected.
- Nginx enforces HTTPS headers.
- CORS is environment-specific.
- Rate limiting is enabled globally and tightened on login.
- Audit log table exists for security event capture.

Production hardening still recommended:

- Add file malware scanning.
- Add structured audit log writes to every mutation endpoint.
- Add Redis-backed rate limiting for multi-container scaling.
- Add object storage/NAS integration for attachments.
- Add SSO/MFA if BC auth policy allows it.
