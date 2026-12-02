#!/usr/bin/env python3
"""
Computes SHA-256 checksums and exact sizes for all model assets in ./assets,
updates models.json, signs models.json with an Ed25519 private key (models.json.sig),
verifies the signature, writes SHA256SUMS.txt, and generates RELEASE_NOTES.md.

Requires: pip install pynacl
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path
from urllib.parse import urlparse

MAX_GITHUB_ASSET_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB GitHub Release limit


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_asset_integrity(path: Path) -> None:
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"Asset {path.name} is empty (0 bytes)")
    if size >= MAX_GITHUB_ASSET_BYTES:
        raise ValueError(f"{path.name} exceeds 2 GB GitHub limit ({size} bytes)")
    if path.suffix == ".zip":
        with zipfile.ZipFile(path, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise ValueError(f"Corrupt zip entry '{bad}' in {path.name}")


def generate_keypair(out_dir: Path) -> None:
    from nacl.signing import SigningKey
    sk = SigningKey.generate()
    pk = sk.verify_key
    (out_dir / "ed25519_private.hex").write_text(sk.encode().hex() + "\n")
    (out_dir / "ed25519_public.hex").write_text(pk.encode().hex() + "\n")
    print("Generated Ed25519 keypair.")
    print("Public key hex (embed in app):", pk.encode().hex())


def sign_and_verify_manifest(manifest_path: Path, sig_path: Path, private_key_hex: str) -> str:
    from nacl.signing import SigningKey
    raw_hex = private_key_hex.strip()
    if len(raw_hex) != 64:
        raise ValueError("ED25519_PRIVATE_KEY_HEX must be a 64-character hex seed (32 bytes)")
    sk = SigningKey(bytes.fromhex(raw_hex))
    data = manifest_path.read_bytes()
    signature = sk.sign(data).signature
    sig_b64 = base64.b64encode(signature).decode("ascii")
    sig_path.write_text(sig_b64 + "\n")

    # Self-verify immediately with the derived public key before publishing
    sk.verify_key.verify(data, base64.b64decode(sig_b64))
    return sk.verify_key.encode().hex()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("models.json"))
    parser.add_argument("--assets-dir", type=Path, default=Path("assets"))
    parser.add_argument("--tag", type=str, default="models-v1")
    parser.add_argument("--repo", type=str, default="Acropin/notekro")
    parser.add_argument("--private-key-hex", type=str, default=os.environ.get("ED25519_PRIVATE_KEY_HEX", ""))
    parser.add_argument("--release-notes", type=Path, default=Path("RELEASE_NOTES.md"))
    parser.add_argument("--checksums-file", type=Path, default=Path("SHA256SUMS.txt"))
    parser.add_argument("--keygen", action="store_true")
    args = parser.parse_args()

    if args.keygen:
        generate_keypair(Path("."))
        return 0

    if not args.private_key_hex:
        print("ERROR: ED25519_PRIVATE_KEY_HEX secret is not set", file=sys.stderr)
        return 1

    manifest = json.loads(args.manifest.read_text())
    manifest["modelsVersion"] = args.tag

    total_bytes = 0
    notes_rows = []
    checksum_lines = []

    for entry in manifest["models"]:
        filename = Path(urlparse(entry["url"]).path).name
        asset_path = args.assets_dir / filename
        if not asset_path.exists():
            print(f"ERROR: Missing asset file {asset_path}", file=sys.stderr)
            return 1

        verify_asset_integrity(asset_path)
        size = asset_path.stat().st_size
        digest = sha256_file(asset_path)

        entry["compressedSizeBytes"] = size
        entry["sha256"] = digest
        entry["url"] = f"https://github.com/{args.repo}/releases/download/{args.tag}/{filename}"
        total_bytes += size

        checksum_lines.append(f"{digest}  {filename}")
        notes_rows.append(f"| `{filename}` | {size / (1024 * 1024):.1f} MB | `{digest}` |")

    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n")

    sig_path = args.manifest.with_suffix(".json.sig")
    pub_hex = sign_and_verify_manifest(args.manifest, sig_path, args.private_key_hex)

    manifest_sha = sha256_file(args.manifest)
    checksum_lines.append(f"{manifest_sha}  {args.manifest.name}")
    args.checksums_file.write_text("\n".join(checksum_lines) + "\n")

    notes = [
        f"# Voice Models {args.tag}",
        "",
        f"- **Manifest version**: `{args.tag}` (minAppVersion: `{manifest.get('minAppVersion', '1.0.0')}`)",
        f"- **Total download size (all models)**: {total_bytes / (1024 * 1024):.1f} MB",
        f"- **Manifest Ed25519 public key**: `{pub_hex}`",
        "",
        "| Asset | Size | SHA-256 |",
        "| --- | ---: | --- |",
        *notes_rows,
        ""
    ]
    args.release_notes.write_text("\n".join(notes))
    print(f"Verified assets, signed {sig_path} (pubkey {pub_hex}), wrote {args.checksums_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
