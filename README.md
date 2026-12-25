# SKYDIVE AI + JARVIS — runnable MVP starter

A local development starter for a skydiving discovery and booking-enquiry platform with a private business-owner assistant.

## What works in this MVP
- FastAPI backend with JWT authentication and customer/owner roles.
- PostgreSQL via Docker Compose (SQLite fallback for quick local experiments).
- Clearly labelled demo operator/package catalogue.
- Search and package comparison endpoints.
- Booking **enquiry** creation; status remains `PENDING_OPERATOR_CONFIRMATION`.
- No fake live availability: the API returns `UNKNOWN_NOT_CONNECTED` until a real operator API is integrated.
- Owner-only dashboard summary and audit log.
- Optional OpenAI Agents SDK chat integration.
- Next.js interface for discovery, enquiries, and JARVIS.
- Basic tests.

## Important boundaries
This is not a certified skydiving operation, reservation network, payment processor, or aviation control system. Demo catalogue records are fictional examples and are labelled as demo data. No real jump availability is represented. The MVP does not collect medical data or determine fitness to jump. It never authorizes a jump or controls aircraft/parachutes. A qualified operator must handle all safety, medical, weather, aircraft, instructor, and jump-go/no-go decisions.

Payments, WhatsApp, email, real-time voice, operator inventory, and production deployment are not activated by default. Add them only after obtaining provider credentials, operator contracts, security review, and applicable legal/regulatory approvals.

## Prerequisites
- Python 3.11 or 3.12 and Node.js 20+. Docker is optional.
- On Windows, use `README-WINDOWS.txt` and run `START-WINDOWS.ps1`; this launches both services without Docker.
- OpenAI API key is optional; without it, the chat endpoint uses a safe local fallback response.
- Copy `.env.example` to `.env` and set a strong `JWT_SECRET`.

## Run with Docker
```bash
cp .env.example .env
# Edit .env and set JWT_SECRET. Optionally set OPENAI_API_KEY.
docker compose up --build
```
Open:
- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

Register an account in the UI. The first account is a customer. To create an owner, register normally and then promote the account directly in the database during local development only:
```sql
UPDATE users SET role='owner' WHERE email='you@example.com';
```
Do not expose this manual promotion mechanism in production. Production owner provisioning must be invite-only and audited.

## Run without Docker
Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Frontend (new terminal):
```bash
cd frontend
npm install
npm run dev
```

## Windows one-command startup (no Docker)
Open PowerShell in the extracted project folder and run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\START-WINDOWS.ps1
```
The script checks Python/Node/npm, creates a virtual environment, installs dependencies, then opens backend and frontend terminals. See `README-WINDOWS.txt` for troubleshooting.

## Voice agent
The web interface supports browser microphone speech-to-text and spoken AI replies in current Chrome/Edge. Click **Talk to agent**, allow microphone access, and speak; the transcript is sent to the selected assistant and its response is read aloud. This is turn-based push-to-talk, not an always-on wake-word or full-duplex realtime voice service.

## Environment variables
See `.env.example`. Never commit `.env`, API keys, database passwords, payment secrets, or signing keys.

## API overview
- `POST /auth/register`
- `POST /auth/login`
- `GET /operators`
- `GET /packages`
- `GET /availability/{operator_id}` — returns unknown unless a verified provider adapter is configured.
- `POST /booking-enquiries` — creates an enquiry, not a confirmed booking.
- `POST /ai/chat`
- `GET /owner/summary` — owner only.
- `GET /owner/audit` — owner only.
- `GET /health`

## Production integration checklist
1. Replace demo operators/packages with contracted operator data and provenance metadata.
2. Implement one operator-specific availability adapter; verify response signatures and freshness.
3. Make booking confirmation depend on the operator's authoritative booking ID and confirmed status.
4. Integrate payment provider using hosted checkout/tokenization, server-side signature verification, idempotency, refunds, and webhook replay protection. Never store card data.
5. Add email/WhatsApp only with user consent and provider-approved templates.
6. Add managed identity, MFA for owners, rate limits, CSRF/CORS hardening, secret manager, backups, monitoring, alerting, and incident response.
7. Conduct independent security/privacy review and legal review for India and each operating jurisdiction.
8. Obtain written confirmation of applicable aviation, airspace, drop-zone, operator, insurance, and tourism requirements before advertising actual jumps.
9. Have qualified humans own all participant eligibility, briefing, weather, aircraft, equipment, instructor, emergency, and jump authorization decisions.
10. Run staging and pilot tests before production.

## Project layout
```text
backend/app/main.py      FastAPI API, models, auth, agent integration
backend/tests/           API tests
frontend/app/            Next.js UI
docker-compose.yml       PostgreSQL + API + frontend
.env.example             configuration template
```
