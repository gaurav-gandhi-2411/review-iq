"""/version reports the git SHA the running image was built from (S38 freshness check)."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.api.ops import build_sha
from httpx import AsyncClient

SHA = "b2302edaf6dbde8454a034dd6e412a9739ca3b7c"
REPO = "asia-south1-docker.pkg.dev/reviewiq-prod-260813/review-iq/review-iq"
ROOT = Path(__file__).resolve().parents[2]


def test_build_sha_reads_the_deploy_tag() -> None:
    assert build_sha(f"{REPO}:sha-{SHA}") == SHA


@pytest.mark.parametrize(
    "tag",
    [
        None,
        "",
        f"{REPO}:latest",
        f"{REPO}:sha-{SHA[:8]}",
        f"{REPO}:sha-{SHA.upper()}",
        f"{REPO}:sha-{SHA}-dirty",
        f"{REPO}:v0-19-0",
    ],
)
def test_anything_but_a_full_sha_tag_is_unknown(tag: str | None) -> None:
    assert build_sha(tag) == "unknown"


@pytest.mark.asyncio
async def test_version_endpoint_reports_the_image_sha(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_IMAGE_TAG", f"{REPO}:sha-{SHA}")
    response = await client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"sha": SHA}


@pytest.mark.asyncio
async def test_version_endpoint_unknown_without_a_tag(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("APP_IMAGE_TAG", raising=False)
    response = await client.get("/version")
    assert response.json() == {"sha": "unknown"}


def test_build_plumbing_passes_the_tag_into_the_image() -> None:
    """The endpoint is only useful if cloudbuild.yaml and the Dockerfile carry the tag in."""
    cloudbuild = (ROOT / "cloudbuild.yaml").read_text(encoding="utf-8")
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "'IMAGE_TAG=${_IMAGE_TAG}'" in cloudbuild
    assert "ARG IMAGE_TAG" in dockerfile
    assert "ENV APP_IMAGE_TAG=${IMAGE_TAG}" in dockerfile
