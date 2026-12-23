# ECP Architecture Overview (Placeholder)

> **ACTION REQUIRED:** Replace this placeholder with your actual architecture docs.
> Copy from your repo's README, architecture decision records, or wiki pages.

## High-Level Components

- **Builder** — Content authoring tool (UI + backend)
- **CDC (Content Delivery Channel)** — Partner API for content delivery
- **LES (Learning Entitlement Service)** — Entitlements and access control
- **KATie** — Practice system ordering and provisioning
- **LSC** — Cloud Foundry deployment layer
- **APIM** — API Management gateway

## Tech Stack

- Backend: [your backend technology]
- Frontend: [your frontend technology]
- Database: [your database]
- Deployment: SAP BTP / Cloud Foundry (cflinuxfs4 → cflinuxfs5 migration in progress)
- API Gateway: SAP APIM

## Module Boundaries

[Document which modules own which endpoints, services, and data models]

## Testing Conventions

[Document your team's testing patterns, naming conventions, and coverage expectations]
