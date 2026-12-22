#!/usr/bin/env python3
"""Send a built Kanda IA newsletter email.html via Resend HTTPS API or SMTP (dry-run by default)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import smtplib
import ssl
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV = REPO_ROOT.parent / ".env"
RESEND_URL = "https://api.resend.com/emails"
DEFAULT_D1_IDS = {"kanda-signups": "1da2b2ea-248f-4180-9eea-437729ba9255"}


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


def _interpolate_sql_params(sql: str, params: list[str]) -> str:
    out = sql
    for val in params:
        s = str(val)
        if not re.fullmatch(r"[A-Za-z0-9._:@+-]*", s):
            raise ValueError(f"Unsafe parameter for CLI SQL interpolation: {s!r}")
        out = out.replace("?", f"'{s}'", 1)
    return out


def d1_query(
    db_name: str,
    sql: str,
    params: list[str] | None = None,
    env_vals: dict[str, str] | None = None,
) -> list[dict]:
    """Execute SQL against Cloudflare D1 via REST API (cloud) or wrangler CLI (local fallback)."""
    ev = env_vals or {}
    cf_token = os.environ.get("CLOUDFLARE_API_TOKEN") or ev.get("CLOUDFLARE_API_TOKEN", "")
    cf_account = os.environ.get("CLOUDFLARE_ACCOUNT_ID") or ev.get("CLOUDFLARE_ACCOUNT_ID", "")
    cf_db_id = (
        os.environ.get("CLOUDFLARE_D1_DATABASE_ID")
        or ev.get("CLOUDFLARE_D1_DATABASE_ID")
        or DEFAULT_D1_IDS.get(db_name, "")
    )

    if cf_token and cf_account and cf_db_id:
        url = f"https://api.cloudflare.com/client/v4/accounts/{cf_account}/d1/database/{cf_db_id}/query"
        payload = json.dumps({"sql": sql, "params": params or []}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {cf_token}",
                "Content-Type": "application/json",
                "User-Agent": "KandaIA-Newsletter/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not data.get("success"):
            raise RuntimeError(f"Cloudflare D1 API error: {data.get('errors')}")
        result_list = data.get("result") or []
        return (result_list[0] or {}).get("results") or [] if result_list else []

    final_sql = _interpolate_sql_params(sql, params or [])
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
        final_sql,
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
    return (payload[0] or {}).get("results") or []


def fetch_d1_subscribers(db_name: str, env_vals: dict[str, str] | None = None) -> list[tuple[str, str]]:
    """Fetch (email, first_name) subscribers from Cloudflare D1."""
    rows = d1_query(
        db_name,
        "SELECT email, nome FROM signups ORDER BY created_at ASC;",
        env_vals=env_vals,
    )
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


def fetch_d1_sent_hashes(db_name: str, edition: str, env_vals: dict[str, str] | None = None) -> set[str]:
    rows = d1_query(
        db_name,
        "SELECT email_hash FROM newsletter_sends WHERE edition = ?;",
        params=[edition],
        env_vals=env_vals,
    )
    return {str(r.get("email_hash") or "").strip() for r in rows if r.get("email_hash")}


def record_d1_send(
    db_name: str,
    edition: str,
    email_hash: str,
    resend_id: str,
    env_vals: dict[str, str] | None = None,
) -> None:
    sent_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    d1_query(
        db_name,
        "INSERT OR IGNORE INTO newsletter_sends (edition, email_hash, resend_id, sent_at) VALUES (?, ?, ?, ?);",
        params=[edition, email_hash, resend_id, sent_at],
        env_vals=env_vals,
    )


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
        "--edition",
        default="",
        help="Edition slug (e.g. 2026-12-22) for cloud D1 deduplication in newsletter_sends",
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
        raw_recipients = fetch_d1_subscribers(args.d1, env_vals=env_vals)
    else:
        raw_recipients = [(args.to.strip(), args.name.strip())]

    sent_hashes = load_sent_hashes(args.state)
    if args.d1 and args.edition:
        sent_hashes |= fetch_d1_sent_hashes(args.d1, args.edition, env_vals=env_vals)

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
        addr_hash = hash_email(addr)
        try:
            if provider == "resend":
                msg_id = send_via_resend(resend_key, from_header, addr, args.subject, html_body)
                print(f"[OK] {masked} (resend id={msg_id})")
            else:
                msg_id = "smtp"
                send_via_smtp(host, port, user, password, from_header, addr, args.subject, html_body)
                print(f"[OK] {masked} (smtp)")
            sent_hashes.add(addr_hash)
            save_sent_hashes(args.state, sent_hashes)
            if args.d1 and args.edition:
                record_d1_send(args.d1, args.edition, addr_hash, msg_id, env_vals=env_vals)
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
