import argparse
import hashlib
import json
import os
import sys
from typing import Any, Dict, List, Optional

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_MANIFEST_PATH = os.path.join(REPO_ROOT, "data_manifests", "manifest.json")


def compute_file_sha256(file_path: str) -> str:
    """Compute SHA-256 hex digest of a file in streaming chunks."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def verify_manifest(
    manifest_path: str = DEFAULT_MANIFEST_PATH,
    repo_root: str = REPO_ROOT,
) -> Dict[str, Any]:
    """Validate every entry in manifest.json against disk size and SHA-256 hash."""
    abs_manifest = os.path.abspath(manifest_path)
    abs_root = os.path.abspath(repo_root)

    if not os.path.exists(abs_manifest):
        return {
            "status": "FAILED",
            "manifest_path": abs_manifest,
            "error": f"Manifest file not found: {abs_manifest}",
            "total_entries": 0,
            "verified_count": 0,
            "missing": [],
            "mismatched": [],
        }

    with open(abs_manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    entries: List[Dict[str, Any]] = manifest.get("entries", [])
    missing: List[str] = []
    mismatched: List[Dict[str, Any]] = []
    verified_count = 0

    for entry in entries:
        rel_path = entry["path"]
        expected_sha = entry["sha256"]
        expected_size = entry.get("size_bytes")
        abs_path = os.path.normpath(os.path.join(abs_root, rel_path))

        if not os.path.isfile(abs_path):
            missing.append(rel_path)
            continue

        actual_size = os.path.getsize(abs_path)
        actual_sha = compute_file_sha256(abs_path)
        size_ok = (expected_size is None) or (actual_size == expected_size)
        sha_ok = actual_sha.lower() == expected_sha.lower()

        if sha_ok and size_ok:
            verified_count += 1
        else:
            mismatched.append({
                "path": rel_path,
                "expected_sha256": expected_sha,
                "actual_sha256": actual_sha,
                "expected_size_bytes": expected_size,
                "actual_size_bytes": actual_size,
            })

    ok = len(missing) == 0 and len(mismatched) == 0 and len(entries) > 0
    return {
        "status": "VERIFIED" if ok else "FAILED",
        "manifest_version": manifest.get("manifest_version"),
        "manifest_path": abs_manifest,
        "total_entries": len(entries),
        "verified_count": verified_count,
        "missing": missing,
        "mismatched": mismatched,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Verify ForensiX dataset manifest SHA-256 integrity.")
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST_PATH, help="Path to manifest.json")
    parser.add_argument("--root", default=REPO_ROOT, help="Repository root directory")
    parser.add_argument("--json", action="store_true", help="Print full JSON report")
    args = parser.parse_args(argv)

    result = verify_manifest(manifest_path=args.manifest, repo_root=args.root)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"MANIFEST STATUS: {result['status']} "
            f"({result['verified_count']}/{result['total_entries']} verified)"
        )
        if result.get("error"):
            print(f"ERROR: {result['error']}")
        for m in result["missing"]:
            print(f"  MISSING: {m}")
        for mm in result["mismatched"]:
            print(
                f"  MISMATCH: {mm['path']} "
                f"(expected {mm['expected_sha256'][:12]}..., got {mm['actual_sha256'][:12]}...)"
            )

    return 0 if result["status"] == "VERIFIED" else 1


if __name__ == "__main__":
    sys.exit(main())
