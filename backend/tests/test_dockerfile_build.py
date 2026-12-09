"""The image's build stage runs tools/build_static.py with only the files the Dockerfile copies. Every local module
that build, and the modules it imports, need must be copied, or the deploy fails after merge."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _build_stage_sources() -> set:
    """What the first (site build) stage copies in: each COPY line's sources, not its destination."""
    s = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    stage = s.split("FROM ", 2)[1]
    return {src.rstrip("/") for line in re.findall(r"^COPY (.+)$", stage, re.M) for src in line.split()[:-1]}


def _local_imports(path: pathlib.Path, seen: set) -> set:
    for name in re.findall(r"^\s*import ([a-z_]+)|^\s*from ([a-z_]+) import", path.read_text(encoding="utf-8"), re.M):
        mod = name[0] or name[1]
        for folder in ("tools", "backend/app"):
            f = ROOT / folder / f"{mod}.py"
            if f.exists() and f not in seen:
                seen.add(f)
                _local_imports(f, seen)
    return seen


def test_the_build_stage_copies_every_module_the_site_build_imports():
    sources = _build_stage_sources()
    for f in _local_imports(ROOT / "tools" / "build_static.py", set()):
        rel = f.relative_to(ROOT).as_posix()
        assert rel in sources or rel.rsplit("/", 1)[0] in sources, f"Dockerfile build stage does not copy {rel}"
