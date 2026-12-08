"""Build a byte-reproducible ZIP from the reviewed synthetic Chromium study."""
from argparse import ArgumentParser
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DATASET_ID = "agentspeed-verified-chromium-2026-12-08"
STUDY = Path("benchmarks/verified-chromium-2026-12-08")
SCHEMA = STUDY / "verified-browser-v1.schema.json"
REVISION = "763832e90762e332f46dadb17cc4bdb74841b097"
TRACE_SHA256 = "54f10a4591ba15c842e5496507301e36b095d9863a269bb7d3deea63c1030620"
SCHEMA_SHA256 = "ec545ddecea202952921ae0b305adea260c29b9f76932bdd31d85320cddf3e8c"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def canonical_json(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def reviewed_trace(data, expected=TRACE_SHA256):
    if sha256(data) != expected:
        raise ValueError("Trace is not the reviewed synthetic archive; no bundle was written")
    return data


def canonical_text(path):
    return path.read_text(encoding="utf-8").encode("utf-8")


def build_bundle(study="chromium"):
    # Explicit allowlist and checksums: never package arbitrary logs or paths.
    if study == "chromium":
        source, dataset_id, trace_hash, schema_hash = STUDY, DATASET_ID, TRACE_SHA256, SCHEMA_SHA256
        provenance_revision = {"source_commit":REVISION}
    elif study == "local-model":
        source = Path("benchmarks/verified-local-model-2026-12-08")
        dataset_id = "agentspeed-verified-local-model-2026-12-08"
        trace_hash = "62af8214f657bc574025e0bdcb010af550d2884bb5617a7dc64031d90e9cdee4"
        schema_hash = "23c5a93c47bb0727e752948cf6b617362d13fa8ca8724bd3085ad89df6e46a3d"
        provenance_revision = {"source_commit":None}
    else:
        raise ValueError("Unknown reviewed study")
    trace = reviewed_trace(canonical_text(ROOT / source / "attempts.jsonl"),trace_hash)
    schema = canonical_text(ROOT / source / "verified-browser-v1.schema.json")
    if sha256(schema) != schema_hash:
        raise ValueError("Schema does not match the reviewed archive")
    # The browser module's replay path uses only the standard library; no Chromium
    # or network access is needed for packaging.
    sys.path.insert(0, str(ROOT))
    try:
        from verified_browser import browser_summary
    finally:
        sys.path.pop(0)
    lines = trace.decode("utf-8").splitlines()
    manifest = json.loads(lines[0])["manifest"]
    attempts = [json.loads(line) for line in lines[1:]]
    summary = browser_summary(manifest, attempts)
    provenance = {
        "attempt_count": len(attempts),
        "capture_date": "2026-12-08",
        "dataset_id": dataset_id,
        "fixture_hash": manifest["fixtureHash"],
        **provenance_revision,
        "source_repository": "https://github.com/manishklach/agentspeed-insights",
        "trace_sha256": trace_hash,
        "trace_source_path": (source / "attempts.jsonl").as_posix(),
        "uses_live_model": study == "local-model",
        "uses_public_web_pages": False,
    }
    # Normalize Markdown newlines so Windows checkouts do not change the ZIP.
    files = {
        "DATASET_CARD.md": canonical_text(ROOT / source / "DATASET_CARD.md"),
        "attempts.jsonl": trace,
        "provenance.json": canonical_json(provenance),
        "summary.json": canonical_json(summary),
        "verified-browser-v1.schema.json": schema,
    }
    files["SHA256SUMS"] = "".join(f"{sha256(data)}  {name}\n" for name, data in sorted(files.items())).encode()
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED) as bundle:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, data)
    return output.getvalue()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new ZIP file, never overwritten")
    parser.add_argument("--study",choices=("chromium","local-model"),default="chromium")
    args = parser.parse_args()
    try:
        data = build_bundle(args.study)
        with args.output.open("xb") as stream:
            stream.write(data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"{sha256(data)}  {args.output}")


if __name__ == "__main__":
    main()
