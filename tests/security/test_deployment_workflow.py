"""Deployment workflow regression tests for CloudFront-bound auth and CORS."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_deploy_binds_cognito_and_api_cors_to_cloudfront_origin() -> None:
    workflow = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(
        encoding="utf-8"
    )
    assert "Bind Cognito and API CORS to CloudFront" in workflow
    assert 'output -raw cloudfront_domain' in workflow
    assert "TF_VAR_auth_callback_urls" in workflow
    assert "TF_VAR_auth_logout_urls" in workflow
    assert "TF_VAR_api_cors_origins" in workflow
    assert 'plan -input=false -out=site-config.tfplan' in workflow
    assert 'apply -input=false site-config.tfplan' in workflow


def test_prod_does_not_allow_localhost_as_a_default_auth_origin() -> None:
    variables = (ROOT / "infra" / "envs" / "prod" / "variables.tf").read_text(
        encoding="utf-8"
    )
    assert 'default     = ["http://localhost:8080"]' not in variables
    assert 'variable "auth_callback_urls"' in variables
    assert 'variable "auth_logout_urls"' in variables
    assert 'variable "api_cors_origins"' in variables

def test_deploy_publishes_config_keys_consumed_by_the_spa() -> None:
    workflow = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(
        encoding="utf-8"
    )
    config = (ROOT / "frontend" / "js" / "config.js").read_text(
        encoding="utf-8"
    )
    for key in (
        "apiBaseUrl",
        "cognitoDomain",
        "clientId",
        "userPoolId",
        "region",
        "redirectUri",
        "logoutUri",
    ):
        assert f'"{key}"' in workflow
        assert key in config
    assert '"apiUrl":' not in workflow


def test_destroy_guard_matches_a_real_plan_summary() -> None:
    workflow = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
    patterns = re.findall(r"grep -Eq '(Plan:[^']+)'", workflow)
    assert len(patterns) == 2
    for pattern in patterns:
        assert re.search(pattern, "Plan: 48 to add, 1 to change, 3 to destroy.")
        assert not re.search(pattern, "Plan: 70 to add, 0 to change, 0 to destroy.")
