# Backend Developer - Technical Assessment

**Project:** External Supplier Data Integration Service

## 1. Overview

The company receives product information from external suppliers. The backend must retrieve this data and keep the database updated. The system must handle duplicates, outdated information, incomplete data, and supplier unavailability.

## 2. Technology Stack

- Python
- FastAPI
- Supabase
- PostgreSQL
- REST API

No frontend required.

## 3. Assessment Requirements

### Task 1 — External API Integration

- Integrate with a mock supplier API.
- Validate records before storing (e.g. missing ID, negative price, invalid timestamp).
- Continue processing valid records when others are invalid.
- Record skip reasons for invalid records.

### Task 2 — Reliable Database Updates

- Upsert by organisation + supplier + external product ID.
- Newer data updates existing rows; older or identical data must not overwrite.
- Explain concurrent import behavior (how simultaneous imports are handled).

### Task 3 — Handle External Service Failures

- Appropriate error handling.
- Limited retry for temporary failures; record failure reason.
- Distinguish retryable vs permanent failures.

### Task 4 — Track Import Operations

- Track: import id, organisation, supplier, start/complete times, status (`Pending` / `Processing` / `Completed` / `Failed`), processed/skipped counts, errors.
- API for authorized status checks.
- Explain crash recovery approach (full implementation not required).

### Task 5 — Database and Organisation Security

- Multi-tenant design.
- RLS + backend authentication.
- Never trust organisation id from the request without verifying the user.
- Test cross-organisation access denial.

### Task 6 — Testing and Production Readiness

- Tests for: success paths, duplicates/outdated data, invalid data, API failures, unauthorized access.
- Brief production notes: background imports, recovery, monitoring, onboarding new suppliers.

## 4. Submission

- GitHub repository.
- README with local run instructions.
- Database changes and policies.
- Tests.
- Explanation of backend organisation.
- Documentation of handling duplicates, outdated data, and failures.
- Production readiness approach.

## 5. Deadline and Priorities

- **Deadline:** Sunday 13 December 2026.
- **Prioritize:** reliable database updates, access restrictions, failure handling.
- Mention AI use in README if applicable.