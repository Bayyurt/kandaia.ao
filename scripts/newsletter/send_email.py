#!/usr/bin/env python3
"""Send a built Kanda IA newsletter email.html via Resend HTTPS API or SMTP (dry-run by default)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import smtplib
import ssl
import subprocess
import time
import urllib.request
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV = REPO_ROOT.parent / ".env"
RESEND_URL = "https://api.resend.com/emails"


def load_env(env_path: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not env_path.is_file():
        return vals
    for line in env_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def personalize_html(html_text: str, name: str | None) -> str:
    clean = (name or "").strip()
    if not clean:
        return html_text
    if "Olá,</div>" in html_text:
        return html_text.replace("Olá,</div>", f"Olá {clean},</div>", 1)
    if "Ol&aacute;,</div>" in html_text:
        return html_text.replace("Ol&aacute;,</div>", f"Ol&aacute; {clean},</div>", 1)
    return html_text


def mask_email(addr: str) -> str:
    local, _, domain = addr.partition("@")
    if not domain:
        return "***"
    head = local[0] if local else "*"
    return f"{head}***@{domain}"


def hash_email(addr: str) -> str:
    return hashlib.sha256(addr.strip().lower().encode("utf-8")).hexdigest()


def load_sent_hashes(state_path: Path | None) -> set[str]:
    if not state_path or not state_path.is_file():
        return set()
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        return set(data.get("sent_hashes") or [])
    except Exception:
        return set()


def save_sent_hashes(state_path: Path | None, hashes: set[str]) -> None:
    if not state_path:
        return
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps({"sent_hashes": sorted(hashes)}, indent=2) + "\n",
        encoding="utf-8",
    )


def fetch_d1_subscribers(db_name: str) -> list[tuple[str, str]]:
    """Fetch (email, first_name) subscribers from Cloudflare D1 using local wrangler auth."""
    env = {**os.environ, "WRANGLER_HIDE_BANNER": "true"}
    npx_bin = shutil.which("npx") or "npx"
    cmd = [
        npx_bin,
        "--yes",
        "wrangler",
        "d1",
        "execute",
        db_name,
        "--remote",
        "--json",
        "--command",
        "SELECT email, nome FROM signups ORDER BY created_at ASC;",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        shell=(os.name == "nt" and not npx_bin.lower().endswith(".exe")),
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"wrangler d1 execute failed ({proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}")

    raw = proc.stdout
    idx = raw.find("[")
    if idx == -1:
        raise RuntimeError(f"Unexpected wrangler JSON output: {raw[:300]}")
    payload = json.loads(raw[idx:])
    rows = (payload[0] or {}).get("results") or []

    seen: set[str] = set()
    subscribers: list[tuple[str, str]] = []
    for row in rows:
        email = str(row.get("email") or "").strip()
        if "@" not in email:
            continue
        low = email.lower()
        if low in seen:
            continue
        seen.add(low)
        nome_raw = str(row.get("nome") or "").strip()
        first_name = nome_raw.split()[0] if nome_raw else ""
        subscribers.append((email, first_name))
    return subscribers


def send_via_resend(api_key: str, from_header: str, to_addr: str, subject: str, html_body: str) -> str:
    payload = json.dumps({
        "from": from_header,
        "to": [to_addr],
        "subject": subject,
        "html": html_body,
        "text": "Lê a edição completa no site: https://kandaia.ao/newsletter/",
    }).encode("utf-8")
    req = urllib.request.Request(
        RESEND_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "KandaIA-Newsletter/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return str(data.get("id", "unknown"))


def send_via_smtp(host: str, port: int, user: str, password: str, from_header: str, to_addr: str, subject: str, html_body: str) -> None:
    msg = EmailMessage()
    msg["From"] = from_header
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content("Lê a edição completa no site: https://kandaia.ao/newsletter/")
    msg.add_alternative(html_body, subtype="html")

    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=ctx, timeout=20) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Send Kanda IA newsletter email (dry-run unless --live).")
    parser.add_argument("email_html", type=Path, help="Path to built email.html")
    parser.add_argument("--subject", required=True, help="Email subject line")
    parser.add_argument("--to", default="", help="Single recipient email address")
    parser.add_argument("--name", default="", help="Optional recipient first name for --to greeting")
    parser.add_argument(
        "--d1",
        nargs="?",
        const="kanda-signups",
        default=None,
        help="Fetch subscribers directly from Cloudflare D1 database (default: kanda-signups)",
    )
    parser.add_argument(
        "--state",
        type=Path,
        default=None,
        help="Optional local JSON file outside Git storing SHA-256 hashes of sent addresses",
    )
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV, help="Path to local .env file")
    parser.add_argument("--provider", choices=["auto", "resend", "smtp"], default="auto", help="Mail transport")
    parser.add_argument("--live", action="store_true", help="Actually send (default is dry-run)")
    args = parser.parse_args()

    if bool(args.to.strip()) == bool(args.d1):
        parser.error("Provide exactly one of --to or --d1")

    if not args.email_html.is_file():
        print(f"ERROR: Missing email HTML: {args.email_html}")
        return 1

    env_vals = load_env(args.env_file)
    resend_key = os.environ.get("RESEND_API_KEY") or env_vals.get("RESEND_API_KEY", "")
    host = os.environ.get("KANDA_SMTP_HOST") or env_vals.get("KANDA_SMTP_HOST", "mx107.angoweb.net")
    port = int(os.environ.get("KANDA_SMTP_PORT") or env_vals.get("KANDA_SMTP_PORT", "465"))
    user = os.environ.get("KANDA_SMTP_USER") or env_vals.get("KANDA_SMTP_USER", "info@kandaia.ao")
    password = os.environ.get("KANDA_SMTP_PASS") or env_vals.get("KANDA_SMTP_PASS", "")
    from_name = os.environ.get("KANDA_FROM_NAME") or env_vals.get("KANDA_FROM_NAME", "Kanda IA")

    has_resend = bool(resend_key and resend_key != "PUT_YOUR_RESEND_API_KEY_HERE")
    provider = ("resend" if has_resend else "smtp") if args.provider == "auto" else args.provider

    if args.d1:
        raw_recipients = fetch_d1_subscribers(args.d1)
    else:
        raw_recipients = [(args.to.strip(), args.name.strip())]

    sent_hashes = load_sent_hashes(args.state)
    pending: list[tuple[str, str]] = []
    skipped = 0
    for addr, first_name in raw_recipients:
        if hash_email(addr) in sent_hashes:
            skipped += 1
        else:
            pending.append((addr, first_name))

    base_html = args.email_html.read_text(encoding="utf-8")
    from_header = formataddr((from_name, user))

    print(f"Mode:       {'LIVE' if args.live else 'DRY-RUN'}")
    print(f"Provider:   {provider + ' (HTTPS 443)' if provider == 'resend' else f'smtp ({host}:{port})'}")
    print(f"From:       {from_header}")
    print(f"Subject:    {args.subject}")
    print(f"Recipients: {len(pending)} pending (total={len(raw_recipients)}, skipped={skipped})")
    for addr, first_name in pending:
        label = f"{mask_email(addr)} ({first_name})" if first_name else mask_email(addr)
        print(f"  - {label}")
    print(f"HTML:       {len(base_html)} chars")

    if not args.live:
        print("Dry-run complete. Pass --live to send.")
        return 0

    if not pending:
        print("Nothing to send (all recipients already recorded in state).")
        return 0

    if provider == "resend" and not has_resend:
        print(f"ERROR: RESEND_API_KEY is not set in {args.env_file} or environment.")
        return 1
    if provider == "smtp" and (not password or password == "PUT_YOUR_PASSWORD_HERE"):
        print(f"ERROR: KANDA_SMTP_PASS is not set in {args.env_file} or environment.")
        return 1

    sent_ok = 0
    failed = 0
    for idx, (addr, first_name) in enumerate(pending):
        html_body = personalize_html(base_html, first_name)
        masked = mask_email(addr)
        try:
            if provider == "resend":
                msg_id = send_via_resend(resend_key, from_header, addr, args.subject, html_body)
                print(f"[OK] {masked} (resend id={msg_id})")
            else:
                send_via_smtp(host, port, user, password, from_header, addr, args.subject, html_body)
                print(f"[OK] {masked} (smtp)")
            sent_hashes.add(hash_email(addr))
            save_sent_hashes(args.state, sent_hashes)
            sent_ok += 1
        except Exception as exc:
            print(f"[FAIL] {masked}: {exc}")
            failed += 1

        if idx < len(pending) - 1:
            time.sleep(0.6)

    print(f"Summary: Sent={sent_ok}/{len(pending)}, Skipped={skipped}, Failed={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
