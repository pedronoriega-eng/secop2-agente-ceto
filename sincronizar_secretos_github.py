#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SINCRONIZADOR CRIPTOGRÁFICO DE SECRETOS (.env -> GitHub Actions Encrypted Secrets)
Cifra localmente las credenciales con LibSodium (SealedBox) y las sube a la bóveda
de GitHub Actions sin exponer jamás las contraseñas en el código ni en los logs.
"""

import os
import sys
import base64
import getpass
import subprocess
import requests

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(WORKSPACE_DIR, ".env")
REPO = "pedronoriega-eng/secop2-agente-ceto"
SECRET_KEYS = [
    "SMTP_SERVER",
    "SMTP_PORT",
    "SMTP_USER",
    "SMTP_PASS",
    "SECOP_USER",
    "SECOP_PASS"
]


def load_env_dict():
    data = {}
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    data[k.strip()] = v.strip().strip("'\"")
    return data


def save_env_vars(updates: dict):
    lines = []
    existing_keys = set()
    if os.path.exists(ENV_PATH):
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, _ = s.split("=", 1)
                    k = k.strip()
                    if k in updates:
                        lines.append(f"{k}={updates[k]}\n")
                        existing_keys.add(k)
                    else:
                        lines.append(line if line.endswith("\n") else line + "\n")
                else:
                    lines.append(line if line.endswith("\n") else line + "\n")
    for k, v in updates.items():
        if k not in existing_keys:
            lines.append(f"{k}={v}\n")
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)


def get_github_token():
    env_tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_PAT")
    if env_tok:
        return env_tok.strip()
    env = os.environ.copy()
    env["GCM_INTERACTIVE"] = "never"
    proc = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\nusername=pedronoriega-eng\n\n",
        text=True,
        capture_output=True,
        env=env
    )
    for line in proc.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return None


def sync_secrets_to_github():
    try:
        from nacl import encoding, public
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pynacl", "--quiet"])
        from nacl import encoding, public

    token = get_github_token()
    if not token:
        print("[ERROR] No se encontró token de GitHub en el administrador de credenciales.")
        return False

    env_vars = load_env_dict()
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    pk_resp = requests.get(f"https://api.github.com/repos/{REPO}/actions/secrets/public-key", headers=headers, timeout=20)
    pk_resp.raise_for_status()
    pk_data = pk_resp.json()

    public_key = public.PublicKey(pk_data["key"].encode("utf-8"), encoding.Base64Encoder())
    sealed_box = public.SealedBox(public_key)

    uploaded = []
    missing = []
    for k in SECRET_KEYS:
        val = env_vars.get(k, "").strip()
        if not val:
            missing.append(k)
            continue
        encrypted_bytes = sealed_box.encrypt(val.encode("utf-8"))
        encrypted_b64 = base64.b64encode(encrypted_bytes).decode("utf-8")
        r = requests.put(
            f"https://api.github.com/repos/{REPO}/actions/secrets/{k}",
            headers=headers,
            json={"encrypted_value": encrypted_b64, "key_id": pk_data["key_id"]},
            timeout=20
        )
        if r.status_code in (201, 204):
            uploaded.append(k)
        else:
            print(f"[ERROR] Falló carga del secreto {k}: HTTP {r.status_code}")

    print(f"[OK] Secretos cifrados y sincronizados en GitHub Actions ({len(uploaded)}): {', '.join(uploaded)}")
    if missing:
        print(f"[PENDIENTES] Variables aún no definidas en .env: {', '.join(missing)}")
    return True


def prompt_secop_credentials():
    print("\n=== CONFIGURACIÓN SEGURA DE CREDENCIALES SECOP II ===")
    user = input("Ingresa tu usuario de SECOP II (SECOP_USER): ").strip()
    pwd = getpass.getpass("Ingresa tu contraseña de SECOP II (SECOP_PASS - escritura oculta): ").strip()
    if not user or not pwd:
        print("[WARN] Usuario o contraseña vacíos. Operación cancelada.")
        return
    save_env_vars({"SECOP_USER": user, "SECOP_PASS": pwd})
    print("[OK] Credenciales SECOP_USER y SECOP_PASS guardadas localmente en .env (protegido por .gitignore).")
    sync_secrets_to_github()


if __name__ == "__main__":
    if "--configurar-secop" in sys.argv:
        prompt_secop_credentials()
    else:
        sync_secrets_to_github()
