"""Release signing helper for Shakoria Print Bridge GitHub Releases."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Ed25519 keys or sign a release manifest.")
    parser.add_argument("--keygen", action="store_true", help="Generate a new Ed25519 keypair")
    parser.add_argument("--private-key", help="Base64 Ed25519 private key")
    parser.add_argument("--zip", help="Release zip file to hash")
    parser.add_argument("--version", help="Semantic version, e.g. 1.1.0")
    parser.add_argument("--channel", default="stable", choices=["stable", "beta"])
    parser.add_argument("--url", help="Download URL for the release zip")
    parser.add_argument("--out-dir", default="dist/release", help="Output directory for manifest.json & .sig")
    args = parser.parse_args()

    if args.keygen:
        priv = Ed25519PrivateKey.generate()
        pub_b64 = base64.b64encode(priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode("ascii")
        priv_b64 = base64.b64encode(priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())).decode("ascii")
        print(f"PUBLIC_KEY_B64={pub_b64}")
        print(f"PRIVATE_KEY_B64={priv_b64}")
        return

    if not (args.private_key and args.zip and args.version and args.url):
        parser.error("--private-key, --zip, --version, and --url are required to sign a release.")

    zip_path = Path(args.zip)
    sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    manifest = {
        "version": args.version,
        "channel": args.channel,
        "download_url": args.url,
        "sha256": sha256,
    }
    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")

    priv = Ed25519PrivateKey.from_private_bytes(base64.b64decode(args.private_key))
    sig_b64 = base64.b64encode(priv.sign(manifest_bytes)).decode("ascii")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_bytes(manifest_bytes)
    (out_dir / "manifest.json.sig.txt").write_text(sig_b64, encoding="utf-8")
    print(f"Signed manifest written to {out_dir}")


if __name__ == "__main__":
    main()
