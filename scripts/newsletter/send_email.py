#!/usr/bin/env python3
"""Send a built Kanda IA newsletter email.html via info@kandaia.ao SMTP (dry-run by default)."""

from __future__ import annotations

import argparse
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV = REPO_ROOT.parent / ".env"


def load_env(env_path: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not env_path.is_file():
        return vals
    for line in env_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        vals[k] = v
    return vals


def personalize_html(html_text: str, name: str | None) -> str:
    if name and name.strip():
        return html_text.replace("Olá,</div>", f"Olá {name.strip()},</div>", 1)
    return html_text


def main() -> int:
    parser = argparse.ArgumentParser(description="Send Kanda IA newsletter email (dry-run unless --live).")
    parser.add_argument("email_html", type=Path, help="Path to built email.html")
    parser.add_argument("--subject", required=True, help="Email subject line")
    parser.add_argument("--to", required=True, help="Recipient email address")
    parser.add_argument("--name", default="", help="Optional recipient first name for greeting")
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV, help="Path to local .env file")
    parser.add_argument("--live", action="store_true", help="Actually send via SMTP_SSL (default is dry-run)")
    args = parser.parse_args()

    if not args.email_html.is_file():
        print(f"ERROR: Missing email HTML: {args.email_html}")
        return 1

    env_vals = load_env(args.env_file)
    host = os.environ.get("KANDA_SMTP_HOST") or env_vals.get("KANDA_SMTP_HOST", "mx107.angoweb.net")
    port = int(os.environ.get("KANDA_SMTP_PORT") or env_vals.get("KANDA_SMTP_PORT", "465"))
    user = os.environ.get("KANDA_SMTP_USER") or env_vals.get("KANDA_SMTP_USER", "info@kandaia.ao")
    password = os.environ.get("KANDA_SMTP_PASS") or env_vals.get("KANDA_SMTP_PASS", "")
    from_name = os.environ.get("KANDA_FROM_NAME") or env_vals.get("KANDA_FROM_NAME", "Kanda IA")

    html_body = personalize_html(args.email_html.read_text(encoding="utf-8"), args.name)

    print(f"Mode:    {'LIVE' if args.live else 'DRY-RUN'}")
    print(f"From:    {from_name} <{user}>")
    print(f"To:      {args.to}")
    print(f"Subject: {args.subject}")
    print(f"SMTP:    {host}:{port}")
    print(f"HTML:    {len(html_body)} chars")

    if not args.live:
        print("Dry-run complete. Pass --live to send.")
        return 0

    if not password or password == "PUT_YOUR_PASSWORD_HERE":
        print(f"ERROR: KANDA_SMTP_PASS is not set in {args.env_file} or environment.")
        return 1

    msg = EmailMessage()
    msg["From"] = formataddr((from_name, user))
    msg["To"] = args.to
    msg["Subject"] = args.subject
    msg.set_content("Lê a edição completa no site: https://kandaia.ao/newsletter/")
    msg.add_alternative(html_body, subtype="html")

    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)

    print("SENT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
