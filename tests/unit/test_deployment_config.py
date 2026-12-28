"""Regression tests keeping deployment config in sync with the image CI publishes."""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
COMPOSE_FILE = REPO_ROOT / "docker-compose.prod.yml"
DEPLOY_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "deploy.yml"

# CI publishes ghcr.io/${{ github.repository }}, i.e. ghcr.io/woolnerd/cited-doc-qa
PUBLISHED_IMAGE = "cited-doc-qa"


def test_compose_pulls_the_image_ci_publishes():
    """Compose must pull the image CI pushes, or deploys silently keep the old one."""
    compose = COMPOSE_FILE.read_text()

    match = re.search(r"^\s*image:\s*\S+/([\w.-]+):", compose, re.MULTILINE)

    assert match is not None
    assert match.group(1) == PUBLISHED_IMAGE


def test_rollback_looks_up_the_published_image():
    """Rollback must search local images under the published name."""
    workflow = DEPLOY_WORKFLOW.read_text()

    assert f"grep {PUBLISHED_IMAGE}" in workflow
    assert "grep production-rag-system" not in workflow


def test_compose_mounts_gcs_credentials_read_only():
    """Signed source URLs need the GCS service-account key mounted into the container."""
    compose = COMPOSE_FILE.read_text()

    assert re.search(
        r"-\s*\$\{GCS_CREDENTIALS_FILE:-[^}]+\}:/run/secrets/[\w.-]+\.json:ro",
        compose,
    )


def test_rag_owns_database_and_network():
    """Retiring other stacks must not disconnect the document store."""
    app = COMPOSE_FILE.read_text()
    assert "n8n" not in app
    assert "POSTGRES_HOST=rag-postgres" in app
    database = (REPO_ROOT / "docker-compose.db.yml").read_text()
    for compose in (app, database):
        assert "name: production-rag-system_rag-network" in compose
    assert "name: cited-doc-qa-db" in database
    assert "rag-postgres:" in database
    assert "pgvector/pgvector:pg16-bookworm@sha256:" in database
    assert "rag-data:/var/lib/postgresql/data" in database
    assert "name: cited-doc-qa-pg16" in database
    assert "ports:" not in database
    assert ".env.production" not in database
    assert ".env.postgres" not in app


def test_deploy_waits_for_database_and_checks_documents():
    workflow = DEPLOY_WORKFLOW.read_text()
    ready = workflow.index("docker compose -f docker-compose.db.yml up -d --wait")
    start = workflow.index("docker compose -f docker-compose.prod.yml up")
    assert ready < start
    assert "/api/documents?session_id=" in workflow
    assert '.session_id == "global"' in workflow
    assert '.status == "ready"' in workflow
