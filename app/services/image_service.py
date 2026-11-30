from pathlib import Path

from flask import current_app


def get_source_image_path() -> Path:
    project_root = Path(current_app.config["PROJECT_ROOT"]).resolve()
    image_path = (project_root / current_app.config["SOURCE_IMAGE_NAME"]).resolve()

    if image_path.parent != project_root:
        raise ValueError("Image path must remain inside the project root.")
    if not image_path.is_file():
        raise FileNotFoundError(image_path.name)
    return image_path

