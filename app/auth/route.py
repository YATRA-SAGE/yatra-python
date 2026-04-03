# Auth is handled by the Node server.
# This FastAPI service only verifies JWTs using the shared secret.
# See app/auth/middleware.py — use `get_current_user` as a dependency.
