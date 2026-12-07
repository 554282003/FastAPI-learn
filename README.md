# FastAPI-learn

## Authentication (Task 6)

Run `uv sync` to refresh dependencies and the lockfile after the Argon2 extra correction.

PowerShell:

```powershell
$env:JWT_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
uv run uvicorn main:app --reload
```

Keep the key private and reuse it across restarts if existing tokens should remain valid.
The previous hardcoded key is no longer accepted.

The old SQLite schema does not have task ownership. Stop the server and back up
the existing database (for example, `Rename-Item task.db task.db.backup` in
PowerShell, using a unique backup name). Start the server to create a fresh
database. Existing data remains in the backup; it is not automatically assigned
to a user. Do not delete the backup. A data migration is needed to reuse old data.

Register via POST /create-user, log in via POST /token (form username and
password), then use the bearer token in Swagger Authorize or the Authorization
header. GET /me and all task endpoints require authentication. Users can only
access their own tasks.

Run tests with `uv run pytest`.
