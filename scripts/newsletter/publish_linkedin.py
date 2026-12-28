#!/usr/bin/env python3
"""Publish or draft Kanda IA LinkedIn PDF carousels, images, or text posts via Buffer GraphQL + Tus API."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from publish_ig import (
    CREATE_POST_MUTATION,
    buffer_gql,
    discover_channel,
    load_buffer_token,
    upload_asset_tus,
    wait_and_retry_live_post,
    wait_for_asset_ready,
)

MAX_CAPTION_CHARS = 3000


def build_linkedin_post_input(
    channel_id: str,
    text: str,
    mode: str,
    document_asset: tuple[str, str] | None = None,
    image_asset_ids: list[str] | None = None,
    first_comment: str | None = None,
) -> dict:
    """Build Buffer CreatePostInput dictionary for a LinkedIn Company Page post."""
    share_mode = "shareNow" if mode == "now" else "addToQueue"
    save_to_draft = mode == "draft"

    assets: list[dict] = []
    if document_asset is not None:
        asset_id, doc_title = document_asset
        if not doc_title.strip():
            raise ValueError("LinkedIn document title must be non-empty.")
        assets = [{"document": {"id": asset_id, "title": doc_title.strip()}}]
    elif image_asset_ids:
        assets = [{"image": {"id": aid}} for aid in image_asset_ids]

    post_input: dict = {
        "channelId": channel_id,
        "text": text,
        "schedulingType": "automatic",
        "mode": share_mode,
        "saveToDraft": save_to_draft,
        "needsApproval": False,
        "assets": assets,
    }
    clean_comment = (first_comment or "").strip()
    if clean_comment:
        post_input["metadata"] = {"linkedin": {"firstComment": clean_comment}}
    return post_input


def create_linkedin_post(token: str, post_input: dict) -> dict:
    """Submit a LinkedIn CreatePost mutation to Buffer."""
    data = buffer_gql(token, CREATE_POST_MUTATION, {"input": post_input})
    res = data.get("createPost") or {}
    if res.get("message"):
        raise RuntimeError(f"Buffer createPost error (linkedin): {res['message']}")
    return res.get("post") or res


def _resolve_pack_metadata(
    pack_dir: Path,
    pdf_override: Path | None,
    doc_title_override: str | None,
    caption_override: Path | None,
    first_comment_override: str | None,
    post_format: str,
) -> dict:
    meta: dict = {}
    meta_path = pack_dir / "meta.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

    caption_path = caption_override.resolve() if caption_override else (pack_dir / "caption.txt")
    if not caption_path.is_file():
        raise RuntimeError(f"Caption file not found: {caption_path}")
    caption = caption_path.read_text(encoding="utf-8").strip()
    if not caption:
        raise RuntimeError(f"LinkedIn caption is empty: {caption_path}")
    if len(caption) > MAX_CAPTION_CHARS:
        raise RuntimeError(f"LinkedIn caption exceeds {MAX_CAPTION_CHARS} chars ({len(caption)})")

    pdf_path: Path | None = None
    doc_title = (doc_title_override or "").strip() or str(meta.get("document_title") or "").strip()
    image_files: list[Path] = []

    if post_format == "pdf":
        if pdf_override:
            pdf_path = pdf_override.resolve()
        elif meta.get("pdf_file"):
            pdf_path = (pack_dir / str(meta["pdf_file"])).resolve()
        else:
            pdfs = sorted(pack_dir.glob("*.pdf"))
            if len(pdfs) == 1:
                pdf_path = pdfs[0]
            elif len(pdfs) > 1:
                raise RuntimeError(f"Multiple PDFs found in {pack_dir}; specify --pdf explicitly.")
            else:
                raise RuntimeError(f"No PDF file found in {pack_dir}.")

        if not pdf_path.is_file() or pdf_path.stat().st_size <= 0:
            raise RuntimeError(f"PDF file missing or empty: {pdf_path}")
        if not doc_title:
            doc_title = pdf_path.stem.replace("-", " ").strip()
    elif post_format == "images":
        slides_dir = pack_dir / "slides"
        if slides_dir.is_dir():
            image_files = sorted(slides_dir.glob("*.png"))
        else:
            image_files = sorted(pack_dir.glob("*.png"))
        if not image_files:
            raise RuntimeError(f"No PNG slides found in {pack_dir}")

    first_comment = (
        first_comment_override.strip()
        if first_comment_override is not None
        else str(meta.get("first_comment") or "").strip()
    )

    return {
        "caption": caption,
        "caption_path": caption_path,
        "pdf_path": pdf_path,
        "doc_title": doc_title,
        "image_files": image_files,
        "first_comment": first_comment,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish or draft Kanda IA LinkedIn pack via Buffer API.")
    parser.add_argument("pack_dir", nargs="?", type=Path, help="Path to generated LinkedIn pack directory")
    parser.add_argument("--check", action="store_true", help="Verify Buffer token and connected LinkedIn page")
    parser.add_argument(
        "--mode",
        choices=["dry-run", "draft", "queue", "now"],
        default="dry-run",
        help="Action mode (default: dry-run)",
    )
    parser.add_argument(
        "--format",
        dest="post_format",
        choices=["pdf", "images", "text"],
        default="pdf",
        help="LinkedIn post format (default: pdf)",
    )
    parser.add_argument("--pdf", type=Path, default=None, help="Explicit PDF file path")
    parser.add_argument("--doc-title", type=str, default=None, help="Explicit LinkedIn document title")
    parser.add_argument("--caption-file", type=Path, default=None, help="Explicit caption text file path")
    parser.add_argument("--first-comment", type=str, default=None, help="Optional first comment text")
    parser.add_argument("--channel-id", type=str, default=None, help="Explicit Buffer LinkedIn channel ID")
    args = parser.parse_args()

    token = load_buffer_token()
    org_id, channel = discover_channel(
        token,
        "linkedin",
        explicit_channel_id=args.channel_id,
        preferred_type="page",
    )
    print(
        f"Buffer connected: org={org_id} channel={channel['id']} "
        f"({channel.get('displayName') or channel.get('name')}, {channel.get('service')}/{channel.get('type')})"
    )

    if args.check:
        return 0

    if not args.pack_dir:
        parser.error("pack_dir is required unless --check is used")

    pack_dir = args.pack_dir.resolve()
    resolved = _resolve_pack_metadata(
        pack_dir=pack_dir,
        pdf_override=args.pdf,
        doc_title_override=args.doc_title,
        caption_override=args.caption_file,
        first_comment_override=args.first_comment,
        post_format=args.post_format,
    )

    caption = resolved["caption"]
    pdf_path: Path | None = resolved["pdf_path"]
    doc_title: str = resolved["doc_title"]
    image_files: list[Path] = resolved["image_files"]
    first_comment: str = resolved["first_comment"]

    if args.mode == "dry-run":
        print(f"[DRY-RUN] Pack: {pack_dir}")
        print(f"  Format: {args.post_format}")
        if args.post_format == "pdf" and pdf_path is not None:
            size_mb = pdf_path.stat().st_size / (1024 * 1024)
            print(f"  PDF: {pdf_path.name} ({size_mb:.2f} MB)")
            print(f"  Document title: {doc_title}")
        elif args.post_format == "images":
            print(f"  Images: {len(image_files)} slides ({image_files[0].name} .. {image_files[-1].name})")
        print(f"  Caption: {len(caption)} / {MAX_CAPTION_CHARS} chars")
        if first_comment:
            print(f"  First comment: {len(first_comment)} chars")
        preview_line = caption.splitlines()[0] if caption.splitlines() else ""
        print(f"  Opening line: {preview_line[:160]}")
        print("  No uploads or Buffer posts created. Use --mode draft | queue | now to execute.")
        return 0

    document_asset: tuple[str, str] | None = None
    image_asset_ids: list[str] | None = None

    if args.post_format == "pdf" and pdf_path is not None:
        print(f"Uploading PDF {pdf_path.name} ({pdf_path.stat().st_size / (1024 * 1024):.2f} MB)...")
        asset_id = upload_asset_tus(token, org_id, pdf_path)
        print(f"Waiting for Buffer asset {asset_id} to be ready...")
        asset_status = wait_for_asset_ready(token, org_id, asset_id)
        print(f"  Asset status: {asset_status}")
        document_asset = (asset_id, doc_title)
    elif args.post_format == "images":
        print(f"Uploading {len(image_files)} slide images...")
        image_asset_ids = [upload_asset_tus(token, org_id, fp) for fp in image_files]

    post_input = build_linkedin_post_input(
        channel_id=channel["id"],
        text=caption,
        mode=args.mode,
        document_asset=document_asset,
        image_asset_ids=image_asset_ids,
        first_comment=first_comment,
    )
    post = create_linkedin_post(token, post_input)
    if args.mode == "now":
        post = wait_and_retry_live_post(token, post, "LinkedIn post", max_polls=8)
    link_suffix = f" url={post['externalLink']}" if post.get("externalLink") else ""
    print(f"[OK] LinkedIn ({args.mode}): id={post.get('id')} status={post.get('status')}{link_suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
