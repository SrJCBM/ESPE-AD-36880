from datetime import timedelta
from secrets import compare_digest, token_urlsafe
from urllib.parse import urlencode

import requests
from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.flask_client import OAuth
from flask import Flask, abort, redirect, render_template, request, session, url_for
from joserfc.errors import JoseError


APP_ORIGIN = "http://localhost:8094"
ISSUER = "http://localhost:8184/realms/pedidos"
INTERNAL_REALM = "http://keycloak:8080/realms/pedidos"
OIDC_PATH = "/protocol/openid-connect"
CLIENT_ID = "portal-pedidos"
ORDERS = (
    ("PED-1042", "Mouse inalámbrico", 2, "Confirmado"),
    ("PED-1043", "Teclado compacto", 1, "Pendiente"),
    ("PED-1044", "Base para portátil", 3, "Confirmado"),
    ("PED-1045", "Adaptador USB-C", 1, "Pendiente"),
)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=token_urlsafe(48),
    SESSION_COOKIE_NAME="d4_portal",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=15),
    SESSION_REFRESH_EACH_REQUEST=False,
    TRUSTED_HOSTS=["localhost"],
)

keycloak = OAuth(app).register(
    "keycloak",
    client_id=CLIENT_ID,
    issuer=ISSUER,
    authorize_url=f"{ISSUER}{OIDC_PATH}/auth",
    access_token_url=f"{INTERNAL_REALM}{OIDC_PATH}/token",
    jwks_uri=f"{INTERNAL_REALM}{OIDC_PATH}/certs",
    id_token_signing_alg_values_supported=["RS256"],
    client_kwargs={
        "scope": "openid profile",
        "code_challenge_method": "S256",
        "token_endpoint_auth_method": "none",
    },
)


@app.after_request
def response_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health():
    try:
        response = requests.get(f"{INTERNAL_REALM}/.well-known/openid-configuration", timeout=2)
        response.raise_for_status()
        if response.json().get("issuer") == ISSUER:
            return {"status": "ok"}
    except (requests.RequestException, ValueError):
        pass
    return {"status": "unavailable"}, 503


@app.get("/")
def home():
    return render_template("portal.html", screen="inicio")


@app.get("/login")
def login():
    if "user" in session:
        return redirect(url_for("orders"))
    return keycloak.authorize_redirect(f"{APP_ORIGIN}/oidc/callback")


@app.get("/oidc/callback")
def callback():
    try:
        token = keycloak.authorize_access_token()
    except (OAuthError, JoseError, requests.RequestException, ValueError):
        app.logger.warning("No se pudo completar el intercambio OIDC.")
        return render_template("portal.html", screen="error"), 400

    identity = token.get("userinfo")
    if not identity or not identity.get("sub"):
        return render_template("portal.html", screen="error"), 400

    roles = identity.get("portal_roles", [])
    role = next((name for name in ("supervisor", "lector") if name in roles), None)
    session.clear()
    session["user"] = {
        "name": identity.get("preferred_username") or identity["sub"],
        "role": role,
    }
    session["logout_csrf"] = token_urlsafe(32)
    session.permanent = True
    return redirect(url_for("orders"))


@app.get("/pedidos")
def orders():
    if "user" not in session:
        return redirect(url_for("login"))
    if not session["user"]["role"]:
        return render_template("portal.html", screen="denegado"), 403
    return render_template("portal.html", screen="pedidos", orders=ORDERS)


@app.get("/supervision")
def supervision():
    if "user" not in session:
        return redirect(url_for("login"))
    if session["user"]["role"] != "supervisor":
        return render_template("portal.html", screen="denegado"), 403
    pending = [order for order in ORDERS if order[3] == "Pendiente"]
    return render_template(
        "portal.html", screen="supervision", orders=pending, order_count=len(ORDERS)
    )


@app.post("/logout")
def logout():
    expected = session.get("logout_csrf")
    if not expected or not compare_digest(
        request.form.get("csrf", "").encode("utf-8"), expected.encode("utf-8")
    ):
        abort(400)
    session.clear()
    query = urlencode(
        {"client_id": CLIENT_ID, "post_logout_redirect_uri": f"{APP_ORIGIN}/sesion-cerrada"}
    )
    return redirect(f"{ISSUER}{OIDC_PATH}/logout?{query}", code=303)


@app.get("/sesion-cerrada")
def signed_out():
    if "user" in session:
        return redirect(url_for("orders"))
    return render_template("portal.html", screen="salida")
