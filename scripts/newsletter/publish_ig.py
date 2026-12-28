#!/usr/bin/env python3
"""Publish or draft Kanda IA Instagram Carousels & Stories via Buffer GraphQL + Tus API."""

from __future__ import annotations

import argparse
import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BUFFER_GQL_URL = "https://api.buffer.com"
BUFFER_UPLOAD_URL = "https://uploads.buffer.com/uploads"
USER_AGENT = "KandaIA-IG-Publisher/1.0"

CREATE_POST_MUTATION = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess {
      post {
        id
        status
        text
        externalLink
        error {
          message
        }
      }
    }
    ... on MutationError {
      message
    }
  }
}
"""

GET_POST_QUERY = """
query GetPost($input: PostInput!) {
  post(input: $input) {
    id
    status
    externalLink
    error {
      message
    }
  }
}
"""

PUBLISH_POST_NOW_MUTATION = """
mutation PublishPostNow($input: PublishPostNowInput!) {
  publishPostNow(input: $input) {
    ... on PostActionSuccess {
      post {
        id
        status
        externalLink
        error {
          message
        }
      }
    }
    ... on MutationError {
      message
    }
  }
}
"""

ASSETS_STATUS_QUERY = """
query AssetsStatus($input: AssetsInput!) {
  assets(input: $input) {
    edges {
      node {
        id
        status
      }
    }
  }
}
"""

MIME_BY_EXT = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
    "pdf": "application/pdf",
}


def load_buffer_token() -> str:
    """Load BUFFER_API_KEY from environment or local .env files."""
    env_val = os.environ.get("BUFFER_API_KEY", "").strip()
    if env_val and "PASTE" not in env_val:
        return env_val

    for env_path in (REPO_ROOT.parent / ".env", REPO_ROOT / ".env"):
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            if key.strip() == "BUFFER_API_KEY":
                cleaned = val.strip().strip('"').strip("'")
                if cleaned and "PASTE" not in cleaned:
                    return cleaned
    raise RuntimeError("BUFFER_API_KEY not found in environment or ../.env")


def buffer_gql(token: str, query: str, variables: dict | None = None) -> dict:
    """Execute a GraphQL request against Buffer API."""
    payload = {"query": query}
    if variables is not None:
        payload["variables"] = variables
    req = urllib.request.Request(
        BUFFER_GQL_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "ignore")[:500]
        raise RuntimeError(f"Buffer API HTTP {exc.code}: {body}") from exc

    if data.get("errors"):
        raise RuntimeError(f"Buffer GraphQL errors: {data['errors']}")
    return data.get("data") or {}


def discover_channel(
    token: str,
    service: str,
    explicit_channel_id: str | None = None,
    preferred_type: str | None = None,
) -> tuple[str, dict]:
    """Return (organization_id, channel_dict) matching service (and optionally preferred_type)."""
    acc = buffer_gql(token, "{ account { id organizations { id name } } }")
    orgs = (acc.get("account") or {}).get("organizations") or []
    if not orgs:
        raise RuntimeError("No Buffer organizations found for this token.")

    fallback: tuple[str, dict] | None = None
    for org in orgs:
        oid = org["id"]
        ch_data = buffer_gql(
            token,
            """
            query Channels($orgId: OrganizationId!) {
              channels(input: { organizationId: $orgId }) {
                id
                name
                displayName
                service
                type
              }
            }
            """,
            {"orgId": oid},
        )
        channels = ch_data.get("channels") or []
        for ch in channels:
            if explicit_channel_id:
                if ch["id"] == explicit_channel_id:
                    return oid, ch
            elif ch.get("service") == service:
                if preferred_type and ch.get("type") == preferred_type:
                    return oid, ch
                if not preferred_type:
                    return oid, ch
                if fallback is None:
                    fallback = (oid, ch)

    if fallback is not None:
        return fallback
    raise RuntimeError(f"No {service} channel found in Buffer account.")


def discover_instagram_channel(token: str, explicit_channel_id: str | None = None) -> tuple[str, dict]:
    """Return (organization_id, instagram_channel_dict)."""
    return discover_channel(token, "instagram", explicit_channel_id=explicit_channel_id)


def _b64(value: str) -> str:
    return base64.b64encode(value.encode("utf-8")).decode("ascii")


def upload_asset_tus(token: str, org_id: str, file_path: Path) -> str:
    """Upload a local image or PDF document to Buffer via Tus and return the resulting assetId."""
    raw = file_path.read_bytes()
    ext = file_path.suffix.lower().lstrip(".")
    mime = MIME_BY_EXT.get(ext, f"image/{ext or 'png'}")
    metadata = ",".join(
        [
            f"filename {_b64(file_path.name)}",
            f"filetype {_b64(mime)}",
            f"organizationId {_b64(org_id)}",
        ]
    )

    create_req = urllib.request.Request(
        BUFFER_UPLOAD_URL,
        data=b"",
        headers={
            "Authorization": f"Bearer {token}",
            "Tus-Resumable": "1.0.0",
            "Upload-Length": str(len(raw)),
            "Upload-Metadata": metadata,
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(create_req, timeout=20) as resp:
            location = resp.headers.get("Location")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "ignore")[:500]
        raise RuntimeError(f"Tus POST failed ({exc.code}) for {file_path.name}: {body}") from exc

    if not location:
        raise RuntimeError(f"Tus POST did not return Location header for {file_path.name}")

    patch_url = urllib.parse.urljoin(BUFFER_UPLOAD_URL, location)
    patch_req = urllib.request.Request(
        patch_url,
        data=raw,
        headers={
            "Authorization": f"Bearer {token}",
            "Tus-Resumable": "1.0.0",
            "Upload-Offset": "0",
            "Content-Type": "application/offset+octet-stream",
            "User-Agent": USER_AGENT,
        },
        method="PATCH",
    )
    try:
        with urllib.request.urlopen(patch_req, timeout=120) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            resp_body = resp.read().decode("utf-8", "ignore").strip()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "ignore")[:500]
        raise RuntimeError(f"Tus PATCH failed ({exc.code}) for {file_path.name}: {body}") from exc

    for hkey in ("x-asset-id", "asset-id", "buffer-asset-id"):
        if headers.get(hkey):
            return headers[hkey].strip()

    if resp_body:
        try:
            parsed = json.loads(resp_body)
            for jkey in ("id", "assetId", "asset_id"):
                if parsed.get(jkey):
                    return str(parsed[jkey])
        except json.JSONDecodeError:
            pass

    tail = urllib.parse.urlparse(patch_url).path.rstrip("/").rsplit("/", 1)[-1]
    if not tail:
        raise RuntimeError(f"Could not determine assetId from Tus response for {file_path.name}")
    return tail


def create_ig_post(
    token: str,
    channel_id: str,
    asset_ids: list[str],
    post_type: str,
    text: str,
    mode: str,
) -> dict:
    """Create an Instagram carousel or story post in Buffer."""
    share_mode = "shareNow" if mode == "now" else "addToQueue"
    save_to_draft = mode == "draft"
    post_input = {
        "channelId": channel_id,
        "text": text,
        "schedulingType": "automatic",
        "mode": share_mode,
        "saveToDraft": save_to_draft,
        "needsApproval": False,
        "assets": [{"image": {"id": aid}} for aid in asset_ids],
        "metadata": {
            "instagram": {
                "type": "post" if post_type == "carousel" else post_type,
                "shouldShareToFeed": post_type == "carousel",
            }
        },
    }
    data = buffer_gql(token, CREATE_POST_MUTATION, {"input": post_input})
    res = data.get("createPost") or {}
    if res.get("message"):
        raise RuntimeError(f"Buffer createPost error ({post_type}): {res['message']}")
    return res.get("post") or res


def wait_for_asset_ready(
    token: str,
    org_id: str,
    asset_id: str,
    max_polls: int = 15,
    interval: float = 2.0,
) -> str | None:
    """Poll Buffer asset status until 'ready', raising if 'failed'."""
    status: str | None = None
    for _ in range(max_polls):
        data = buffer_gql(
            token,
            ASSETS_STATUS_QUERY,
            {"input": {"ids": [asset_id], "organizationId": org_id}},
        )
        edges = (data.get("assets") or {}).get("edges") or []
        node = (edges[0].get("node") or {}) if edges else {}
        if node:
            status = node.get("status")
            if status == "ready":
                return status
            if status == "failed":
                raise RuntimeError(f"Buffer asset processing failed (asset_id={asset_id})")
        time.sleep(interval)
    return status


def wait_and_retry_live_post(
    token: str,
    post: dict,
    label: str,
    max_retries: int = 2,
    max_polls: int = 4,
) -> dict:
    """Poll a live Buffer post until settled and retry on error before moving on."""
    post_id = post.get("id")
    if not post_id:
        return post

    current = post
    retries = 0
    while True:
        poll_count = 0
        while current.get("status") == "sending" and poll_count < max_polls:
            time.sleep(5)
            poll_count += 1
            data = buffer_gql(token, GET_POST_QUERY, {"input": {"id": post_id}})
            fetched = data.get("post")
            if fetched:
                current = fetched

        status = current.get("status")
        if status != "error":
            return current

        err_msg = (current.get("error") or {}).get("message") or "Unknown Buffer error"
        if retries >= max_retries:
            raise RuntimeError(f"Buffer post failed for {label} (id={post_id}): {err_msg}")

        retries += 1
        print(f"[WARN] {label} (id={post_id}) errored ({err_msg}); retrying in 10s ({retries}/{max_retries})...")
        time.sleep(10)
        data = buffer_gql(token, PUBLISH_POST_NOW_MUTATION, {"input": {"id": post_id}})
        res = data.get("publishPostNow") or {}
        if res.get("message"):
            raise RuntimeError(f"Buffer publishPostNow error ({label}): {res['message']}")
        current = res.get("post") or current


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish or draft Kanda IA IG pack via Buffer API.")
    parser.add_argument("pack_dir", nargs="?", type=Path, help="Path to generated IG pack directory")
    parser.add_argument("--check", action="store_true", help="Verify Buffer token and connected Instagram channel")
    parser.add_argument("--type", choices=["carousel", "stories", "all"], default="all", help="What to publish")
    parser.add_argument(
        "--mode",
        choices=["dry-run", "draft", "queue", "now"],
        default="dry-run",
        help="Action mode (default: dry-run)",
    )
    parser.add_argument("--limit", type=int, default=0, help="Limit number of stories (0 = all)")
    parser.add_argument(
        "--carousel-delay",
        type=int,
        default=15,
        help="Seconds to wait between Carousel and Stories in --mode now (default: 15)",
    )
    parser.add_argument("--channel-id", type=str, default=None, help="Explicit Buffer Instagram channel ID")
    args = parser.parse_args()

    token = load_buffer_token()
    org_id, channel = discover_instagram_channel(token, args.channel_id)
    print(
        f"Buffer connected: org={org_id} channel={channel['id']} "
        f"(@{channel.get('displayName') or channel.get('name')}, {channel.get('service')}/{channel.get('type')})"
    )

    if args.check:
        return 0

    if not args.pack_dir:
        parser.error("pack_dir is required unless --check is used")

    pack_dir = args.pack_dir.resolve()
    carousel_files = sorted((pack_dir / "carousel").glob("*.png"))
    story_files = sorted((pack_dir / "stories").glob("story-*.png"))
    if args.limit > 0:
        story_files = story_files[: args.limit]

    caption_path = pack_dir / "caption.txt"
    caption = caption_path.read_text(encoding="utf-8").strip() if caption_path.is_file() else ""

    do_carousel = args.type in ("carousel", "all")
    do_stories = args.type in ("stories", "all")

    if do_carousel and not carousel_files:
        raise RuntimeError(f"No carousel/*.png found in {pack_dir}")
    if do_stories and not story_files:
        raise RuntimeError(f"No stories/story-*.png found in {pack_dir}")

    if args.mode == "dry-run":
        print(f"[DRY-RUN] Pack: {pack_dir}")
        if do_carousel:
            print(f"  Carousel: {len(carousel_files)} slides ({carousel_files[0].name} .. {carousel_files[-1].name})")
            print(f"  Caption: {len(caption)} chars")
        if do_stories:
            print(f"  Stories: {len(story_files)} slides ({story_files[0].name} .. {story_files[-1].name})")
        print("  No uploads or Buffer posts created. Use --mode draft | queue | now to execute.")
        return 0

    if do_carousel:
        print(f"Uploading {len(carousel_files)} carousel slides...")
        car_assets = [upload_asset_tus(token, org_id, fp) for fp in carousel_files]
        post = create_ig_post(token, channel["id"], car_assets, "carousel", caption, args.mode)
        if args.mode == "now":
            post = wait_and_retry_live_post(token, post, "Carousel")
        link_suffix = f" url={post['externalLink']}" if post.get("externalLink") else ""
        print(f"[OK] Carousel ({args.mode}): id={post.get('id')} status={post.get('status')}{link_suffix}")
        if args.mode == "now" and do_stories and args.carousel_delay > 0:
            print(f"Waiting {args.carousel_delay}s before publishing stories...")
            time.sleep(args.carousel_delay)

    if do_stories:
        print(f"Uploading {len(story_files)} stories...")
        for fp in story_files:
            aid = upload_asset_tus(token, org_id, fp)
            post = create_ig_post(token, channel["id"], [aid], "story", "", args.mode)
            if args.mode == "now":
                post = wait_and_retry_live_post(token, post, f"Story {fp.name}")
            link_suffix = f" url={post['externalLink']}" if post.get("externalLink") else ""
            print(f"[OK] Story {fp.name} ({args.mode}): id={post.get('id')} status={post.get('status')}{link_suffix}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
