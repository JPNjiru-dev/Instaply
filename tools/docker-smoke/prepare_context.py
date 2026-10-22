"""Stage only current Dockerfile, API Python sources and declared requirements."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile


def prepare_context() -> Path:
    root = Path(__file__).resolve().parents[2]
    destination = Path(tempfile.mkdtemp(prefix="instaply-api-smoke-"))
    sources = [root / "Dockerfile", root / "api" / "requirements.txt"]
    sources.extend(sorted((root / "api" / "app").rglob("*.py")))
    manifest = {}
    for source in sources:
        if source.is_symlink():
            raise ValueError("Smoke context must not follow symlinks")
        relative = source.relative_to(root)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        manifest[relative.as_posix()] = hashlib.sha256(target.read_bytes()).hexdigest()
    (destination / ".dockerignore").write_text(".env\n.env.*\n__pycache__\n*.pyc\n", encoding="utf-8")
    (destination / "smoke-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return destination


if __name__ == "__main__":
    print(prepare_context())
