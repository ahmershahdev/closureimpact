from pathlib import Path


def data_file(root: Path, name: str, extension: str, *, exists: bool = True) -> Path:
    relative = Path(name)
    if relative.anchor or ".." in relative.parts or relative.suffix.lower() != extension:
        raise ValueError(f"Use a relative {extension} file inside the study directory")
    resolved = (root / relative).resolve(strict=exists)
    if not resolved.is_relative_to(root) or (exists and not resolved.is_file()):
        raise ValueError("Study files must stay inside the study directory")
    return resolved


def output_directory(path: Path) -> Path:
    parent = path.parent.resolve()
    destination = (parent / path.name).resolve()
    if destination == parent or not destination.is_relative_to(parent):
        raise ValueError("Choose a named output directory within its parent")
    destination.mkdir(parents=True, exist_ok=True)
    return destination
