"""Package an existing Pages preview reproducibly; no deployment."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def pack(source, output, revision):
    files = {f.relative_to(source).as_posix(): f.read_bytes()
             for f in sorted(source.rglob("*")) if f.is_file()}
    for reserved in ("SHA256SUMS", "PROVENANCE.json"):
        if reserved in files:
            raise ValueError(f"Reserved generated file {reserved} exists in preview")
    files["PROVENANCE.json"] = (json.dumps({
        "sourceCommit": revision, "format": "kerallm-preview-v1",
        "build": "pnpm --filter @kerallm/web build:studio; node apps/web/github-pages/build.mjs",
        "signed": False, "deployment": False,
    }, sort_keys=True, indent=2) + "\n").encode()
    files["SHA256SUMS"] = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items())).encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo("KeraLLM/" + name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data, compresslevel=9)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for line in files["SHA256SUMS"].decode().splitlines():
            checksum, name = line.split("  ", 1)
            assert digest(z.read("KeraLLM/" + name)) == checksum
    output.with_suffix(".sha256").write_text(f"{digest(output.read_bytes())}  {output.name}\n")
    print(f"Verified {len(files)-1} internal files: {output}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    pack(args.source, args.output, args.revision)
