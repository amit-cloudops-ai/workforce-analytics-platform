"""Static acceptance checks for the Phase 9 Mumbai Terraform implementation."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INFRA = ROOT / "infra"


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_both_environment_roots_wire_all_six_implemented_modules() -> None:
    expected = ('module "data"', 'module "compute"', 'module "auth"',
                'module "api"', 'module "frontend"', 'module "monitoring"')
    for env in ("dev", "prod"):
        source = read(f"infra/envs/{env}/main.tf")
        for block in expected:
            assert block in source, (env, block)
        assert "module.compute.scheduler_role_arn" in source
        assert "module.api.api_id" in source
        assert "module.auth.client_id" in source


def test_backend_and_provider_match_phase8_mumbai_bootstrap() -> None:
    for env in ("dev", "prod"):
        source = read(f"infra/envs/{env}/versions.tf")
        assert 'bucket       = "wfa-tfstate-workforce-analytics-ap-south-1"' in source
        assert f'key          = "{env}/terraform.tfstate"' in source
        assert 'region       = "ap-south-1"' in source
        assert 'version = "= 5.83.0"' in source


def test_compute_module_deploys_aggregator_and_shared_scheduler_role() -> None:
    source = read("infra/modules/compute/main.tf")
    assert 'resource "aws_lambda_function" "aggregator"' in source
    assert 'resource "aws_scheduler_schedule" "aggregator"' in source
    assert 'resource "aws_iam_role" "scheduler_execution"' in source
    assert 'name               = "wfa-${var.environment}-scheduler-execution-role"' in source
    assert 'cron(30 19 * * ? *)' in source
    assert 'maximum_retry_attempts       = 2' in source


def test_auth_module_uses_lowest_cognito_tier_and_admin_managed_users() -> None:
    source = read("infra/modules/auth/main.tf")
    assert 'user_pool_tier           = "LITE"' in source
    assert 'username_attributes      = ["email"]' in source
    assert 'allow_admin_create_user_only = true' in source
    assert 'generate_secret               = false' in source
    assert 'resource "aws_cognito_user_group" "hr_admin"' in source
    assert 'resource "aws_cognito_user_group" "leadership"' in source
    assert 'resource "aws_cognito_user_pool_domain" "this"' in source


def test_api_module_has_six_jwt_protected_routes_and_bounded_throttling() -> None:
    source = read("infra/modules/api/main.tf")
    routes = (
        "GET /metrics/headcount",
        "GET /metrics/leave",
        "GET /metrics/funnel",
        "GET /system/health",
        "GET /attrition/top10",
        "GET /org/tree",
    )
    for route in routes:
        assert route in source
    assert 'authorization_type = "JWT"' in source
    assert 'authorizer_type  = "JWT"' in source
    assert "throttling_burst_limit = 20" in source
    assert "throttling_rate_limit  = 10" in source
    assert 'resource "aws_lambda_permission" "api_gateway"' in source


def test_frontend_is_private_and_cloudfront_only() -> None:
    source = read("infra/modules/frontend/main.tf")
    for required in (
        'resource "aws_s3_bucket_public_access_block" "frontend"',
        'block_public_acls       = true',
        'restrict_public_buckets = true',
        'resource "aws_cloudfront_origin_access_control" "frontend"',
        'resource "aws_cloudfront_distribution" "frontend"',
        'resource "aws_s3_bucket_policy" "frontend"',
        'resource "aws_s3_bucket_versioning" "frontend"',
        'resource "aws_s3_bucket_lifecycle_configuration" "frontend"',
        'response_headers_policy_id = aws_cloudfront_response_headers_policy.security.id',
        "frame-ancestors 'none'",
        "default-src 'self'",
        "viewer_protocol_policy     = " + '"redirect-to-https"',
    ):
        assert required in source
    assert 'cloudfront.amazonaws.com' in source
    assert 'variable = "AWS:SourceArn"' in source


def test_monitoring_has_snapshot_schedule_sns_and_http_api_alarms() -> None:
    snapshot = read("infra/modules/monitoring/health_snapshot.tf")
    alarms = read("infra/modules/monitoring/alarms.tf")
    assert 'resource "aws_lambda_function" "health_snapshot"' in snapshot
    assert 'schedule_expression = "rate(15 minutes)"' in snapshot
    assert "role_arn = var.scheduler_role_arn" in snapshot
    assert 'resource "aws_sns_topic" "alerts"' in alarms
    assert "CKV_AWS_26" in alarms
    assert 'metric_name         = "AggregatorSuccess"' in alarms
    assert 'metric_name         = "5xx"' in alarms
    assert 'namespace           = "AWS/ApiGateway"' in alarms
    assert 'resource "aws_cloudwatch_metric_alarm" "lambda_errors"' in alarms


def test_lambda_execution_policy_account_and_table_names_match_terraform() -> None:
    policy_dir = INFRA / "policies"
    expected = {
        "lambda-aggregator.json": ("leave-records", "recruitment-events", "attrition-risk"),
        "lambda-api-attrition.json": ("attrition-risk",),
    }
    for filename, names in expected.items():
        raw = (policy_dir / filename).read_text(encoding="utf-8")
        parsed = json.loads(raw)
        assert "__ACCOUNT_ID__" in raw
        assert "${aws:PrincipalAccount}" not in raw
        for name in names:
            assert f"wfa-${{aws:PrincipalTag/Env}}-{name}" in raw
        assert parsed["Statement"]
    scheduler = json.loads((policy_dir / "scheduler-execution.json").read_text(encoding="utf-8"))
    assert "__ACCOUNT_ID__" in json.dumps(scheduler)


def test_all_five_lambda_packages_are_produced_by_packaging_contract() -> None:
    script = read("scripts/package.sh")
    assert 'zip -X -q "$ROOT/build/$name.zip" -@' in script
    for name in ("aggregator", "health_snapshot", "api_metrics", "api_attrition", "api_org"):
        assert (ROOT / "services" / name / "handler.py").is_file()


def test_no_lambda_reserves_concurrency() -> None:
    # The account limit is 10, so AWS rejects any reservation.
    for module in (INFRA / "modules").glob("*/*.tf"):
        assert "reserved_concurrent_executions" not in module.read_text(encoding="utf-8"), module


def test_scheduler_role_trusts_the_schedule_group_arn() -> None:
    # Scheduler rejects a role whose SourceArn condition names individual schedules.
    source = read("infra/modules/compute/main.tf")
    assert ":schedule-group/default" in source
    assert ":schedule/default/" not in source


def test_plan_is_stable_after_deploy() -> None:
    root = Path(__file__).resolve().parents[2] / "infra"
    # An absolute zip path would differ between CI and a maintainer's machine.
    for env in ("dev", "prod"):
        assert "abspath(" not in (root / "envs" / env / "main.tf").read_text(encoding="utf-8")
    # AWS forces TLSv1 on the default certificate, so any other value is permanent drift.
    frontend = (root / "modules" / "frontend" / "main.tf").read_text(encoding="utf-8")
    assert 'minimum_protocol_version = "TLSv1"' in frontend
