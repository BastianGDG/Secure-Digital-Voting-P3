# Secure Digital Voting

A basic Flask application for a secure digital voting workflow. It includes:

- Voter login and eligibility checks
- Time-based two-factor authentication
- Encrypted ballots using TenSEAL
- Session expiry, rate limiting, and duplicate-vote protection
- Vote receipts and encrypted result tallying
- SQLite storage for voters, sessions, candidates, parties, and votes

## Setup

Python 3 and OpenSSL are required.

Create and activate a virtual environment:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

Install the Python dependencies:

```bash
pip install flask flask-limiter bcrypt pyotp python-dotenv tenseal
```

Create a `.env` file in the project root and set a private application secret:

```env
SECRET=replace-with-a-long-random-secret
```

The `SECRET` value is used when creating anonymous vote identifiers. Keep it private and do not commit `.env`.

The server uses HTTPS, so `cert.pem` and a matching private key named `key.pem` must exist in the project root. Do not share or commit `key.pem`. For local development, a self-signed certificate can be generated with:

```bash
openssl req -x509 -newkey rsa:4096 -nodes -keyout key.pem -out cert.pem -days 365
```

The included `voting.db` must also be present in the project root.

## Run

Start the server from the project root:

```bash
python src/server.py
```

Open `https://127.0.0.1` in a browser. The application uses port 443, so elevated permissions may be required on some systems. A self-signed certificate will normally show a browser security warning for local development.