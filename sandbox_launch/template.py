"""Build or rebuild the cc-sandbox Docker template image.

Checks whether the template is up-to-date by comparing the base image
digest baked into the template against the current base image digest.
Rebuilds only when needed.

Uses only Python 3 stdlib.
"""

import sys
from pathlib import Path

from sandbox_launch import docker_cmd

IMAGE_NAME = "cc-sandbox:latest"
BASE_IMAGE = "docker/sandbox-templates:claude-code"
LABEL_KEY = "cc-sandbox.base-digest"


def _get_assets_dir() -> Path:
    """Resolve the assets directory relative to this package."""
    return Path(__file__).resolve().parent / "assets"


def get_base_digest() -> str:
    """Get the current digest of the base image (pulls if needed)."""
    docker_cmd.docker_pull(BASE_IMAGE)

    digest = docker_cmd.docker_inspect(
        BASE_IMAGE, "{{index .RepoDigests 0}}"
    )
    if not digest:
        digest = docker_cmd.docker_inspect(BASE_IMAGE, "{{.Id}}")
    return digest


def get_template_base_digest() -> str:
    """Get the base digest label from the existing template image."""
    return docker_cmd.docker_inspect(
        IMAGE_NAME,
        f'{{{{index .Config.Labels "{LABEL_KEY}"}}}}',
    )


def ensure_template() -> dict:
    """Ensure the template image exists and is current.

    Returns dict with keys:
      action: "none" | "built" | "rebuilt"
      image: image name
      base_digest: base image digest
    """
    assets_dir = _get_assets_dir()
    dockerfile = assets_dir / "Dockerfile"
    if not dockerfile.is_file():
        print(f"Error: Dockerfile not found at {dockerfile}", file=sys.stderr)
        sys.exit(1)

    base_digest = get_base_digest()
    if not base_digest:
        print("Error: could not determine base image digest", file=sys.stderr)
        sys.exit(1)

    exists = docker_cmd.docker_image_exists(IMAGE_NAME)
    if exists:
        template_digest = get_template_base_digest()
        if template_digest == base_digest:
            return {"action": "none", "image": IMAGE_NAME, "base_digest": base_digest}
        action = "rebuilt"
    else:
        action = "built"

    print(f"Building {IMAGE_NAME}...")
    if not docker_cmd.docker_build(
        str(assets_dir), IMAGE_NAME, {"BASE_DIGEST": base_digest}
    ):
        sys.exit(1)

    return {"action": action, "image": IMAGE_NAME, "base_digest": base_digest}
