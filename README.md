# PJCloud - Personal File Cloud Drive

A monolithic web application built with **FastAPI** for college coursework on Network Programming.

## Features

- User Registration & Login with password hashing (bcrypt)
- Email Verification (simulated via console logs or real SMTP)
- File Dashboard: Upload, Download, Delete files
- Data Isolation: users can only access their own files
- HTTP Error Pages (400, 401, 404, 500) with informative messages
- Exception handling on file I/O and database operations

## Tech Stack

| Component      | Technology                     |
|----------------|--------------------------------|
| Framework      | FastAPI (Python)               |
| Template Engine| Jinja2 + Bootstrap 5 (CDN)     |
| Database       | SQLite + SQLAlchemy            |
| Auth           | JWT (PyJWT) + bcrypt           |
| Email          | SMTP (smtplib) with simulation mode |
| Package Mgr    | uv (Astral)                    |

## Project Structure

```
pjcloud/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app entry point
│   ├── config.py         # Configuration via env vars
│   ├── database.py       # SQLAlchemy engine & session
│   ├── models.py         # User & File ORM models
│   ├── auth.py           # Password hashing & JWT utils
│   ├── email_service.py  # SMTP email sender
│   ├── tpl.py            # Jinja2 templates setup
│   └── routers/
│       ├── auth.py       # /register, /login, /verify, /logout
│       ├── files.py      # /dashboard, /upload, /download, /delete
│       └── errors.py     # Custom HTTP error handlers
│   └── templates/        # Jinja2 HTML templates (Bootstrap 5)
├── uploads/              # User file storage (auto-created)
├── static/               # Static assets
├── .env                  # Environment variables
├── .gitignore
└── pyproject.toml        # Project config & dependencies
```

## How to Run

### Prerequisites

- Python >= 3.11
- [uv](https://docs.astral.sh/uv/) (package manager)

### 1. Install dependencies

```bash
cd pjcloud
uv sync
```

### 2. Configure environment

Edit `.env` to customize settings:

- `SIMULATE_EMAIL=true` — prints verification links to console (no real SMTP needed)
- Set `SIMULATE_EMAIL=false` and configure SMTP credentials for real email delivery
- Change `SECRET_KEY` to a random value in production

### 3. Run the server

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or simply:

```bash
uv run python -m app.main
```

### 4. Open the app

Visit **http://localhost:8000** in your browser.

## Usage Flow

1. Register a new account
2. Check the console (or your email inbox) for the verification link
3. Click the verification link to activate your account
4. Login with your credentials
5. Upload, download, and delete files from the dashboard
6. Logout when done

## API Endpoints (Non-Exhaustive)

| Method | Path              | Description          |
|--------|-------------------|----------------------|
| GET    | /                 | Landing page         |
| GET    | /register         | Registration form    |
| POST   | /register         | Create new user      |
| GET    | /verify/{token}   | Verify email         |
| GET    | /login            | Login form           |
| POST   | /login            | Authenticate user    |
| GET    | /logout           | Logout user          |
| GET    | /dashboard        | File dashboard       |
| POST   | /upload           | Upload a file        |
| GET    | /download/{id}    | Download a file      |
| POST   | /delete/{id}      | Delete a file        |
