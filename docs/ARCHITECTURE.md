# Architecture Notes

## Clean Layers

- API layer: request/response, HTTP status codes, dependency injection.
- Service layer: business rules, BC validation, ticket workflow, upload rules.
- Repository layer: SQLAlchemy persistence.
- Model layer: database mapping.
- Schema layer: Pydantic DTOs.

## Role Model

- Employee: create and track own tickets.
- IT Executive: assign, reply, change status.
- IT Admin: admin metadata and full support operations.
- Management: analytics and reporting.

## Future-Ready Extension Points

- Mobile apps can consume the same JWT-secured APIs.
- AI ticket assistant can be introduced as a service behind the ticket API.
- OCR can be added to the attachment service.
- Teams/WhatsApp adapters can publish replies into `ticket_messages`.
- Multi-company can be added with a `companies` table and tenant scoping columns.
