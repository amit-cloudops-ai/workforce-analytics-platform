import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICIES = ROOT / "infra" / "policies"
ALLOWED_SERVICES = {
    "sts",
    "s3",
    "dynamodb",
    "lambda",
    "scheduler",
    "apigateway",
    "cognito-idp",
    "cloudfront",
    "logs",
    "cloudwatch",
    "sns",
    "iam",
    "xray",
}
ALLOWED_STAR_SIDS = {
    "CallerIdentity",
    "CloudWatchReadMetadata",
    "CognitoCreatePool",
    "CloudFrontCreateDistribution",
    "CloudFrontCreateOriginAccessControl",
    "CloudFrontCreateResponseHeadersPolicy",
    "ReadCloudWatchMetrics",
    "LogGroupDescribe",
    "ApiAccessLogDelivery",
    "CognitoDomainRead",
    # X-Ray PutTraceSegments/PutTelemetryRecords do not support resource-level ARNs.
    "WriteXRayTraces",
}
EXPECTED_LAMBDA_ROLES = {
    (
        "arn:aws:iam::__ACCOUNT_ID__:role/"
        f"wfa-{env}-{name}-execution-role"
    )
    for env in ("dev", "prod")
    for name in (
        "aggregator",
        "health-snapshot",
        "api-metrics",
        "api-attrition",
        "api-org",
    )
}


def load(name):
    return json.loads((POLICIES / name).read_text(encoding="utf-8"))


def statements(document):
    return document["Statement"]


def as_list(value):
    return value if isinstance(value, list) else [value]


class IamPolicyTests(unittest.TestCase):
    def test_all_documents_are_valid_policy_json(self):
        files = sorted(POLICIES.glob("*.json"))
        self.assertEqual(len(files), 9)
        for path in files:
            with self.subTest(path=path.name):
                document = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(document["Version"], "2012-10-17")
                self.assertTrue(document["Statement"])

    def test_only_documented_aws_services_are_used(self):
        for path in POLICIES.glob("*.json"):
            for statement in statements(load(path.name)):
                for action in as_list(statement["Action"]):
                    service = action.split(":", 1)[0]
                    self.assertIn(service, ALLOWED_SERVICES, (path.name, action))

    def test_no_wildcard_actions_or_managed_broad_policies(self):
        for path in POLICIES.glob("*.json"):
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn('"Action": "*"', raw)
            self.assertNotIn("AdministratorAccess", raw)
            self.assertNotIn("ReadOnlyAccess", raw)
            for statement in statements(json.loads(raw)):
                self.assertNotIn("NotAction", statement)

    def test_resource_star_is_action_specific_and_documented(self):
        for path in POLICIES.glob("*.json"):
            for statement in statements(load(path.name)):
                if "*" not in as_list(statement["Resource"]):
                    continue
                sid = statement["Sid"]
                self.assertIn(sid, ALLOWED_STAR_SIDS, (path.name, sid))
                self.assertTrue(as_list(statement["Action"]))
                if sid not in {
                    "CallerIdentity",
                    "CloudFrontCreateOriginAccessControl",
                    "CloudFrontCreateResponseHeadersPolicy",
                }:
                    self.assertIn("Condition", statement, (path.name, sid))
                elif sid.startswith("CloudFrontCreate"):
                    self.assertNotIn("Condition", statement, (path.name, sid))
                    self.assertEqual(as_list(statement["Action"]), [
                        "cloudfront:CreateOriginAccessControl"
                    ] if sid == "CloudFrontCreateOriginAccessControl" else [
                        "cloudfront:CreateResponseHeadersPolicy"
                    ])

    def test_dynamodb_provider_refresh_permissions_are_read_only(self):
        for filename, sid in (
            ("github-oidc-plan.json", "DynamoDBReadMetadata"),
            ("github-oidc-dev.json", "DynamoDBTableLifecycle"),
            ("github-oidc-prod.json", "DynamoDBTableLifecycle"),
        ):
            document = load(filename)
            statement = next(
                item for item in statements(document) if item["Sid"] == sid
            )
            actions = set(as_list(statement["Action"]))
            self.assertIn("dynamodb:DescribeContinuousBackups", actions)
            self.assertIn("dynamodb:DescribeTimeToLive", actions)

    def test_plan_role_cannot_write_application_resources(self):
        document = load("github-oidc-plan.json")
        for statement in statements(document):
            actions = as_list(statement["Action"])
            if statement["Sid"] == "StateLockfileWrite":
                self.assertEqual(
                    set(actions),
                    {"s3:PutObject", "s3:DeleteObject"},
                )
                self.assertIn(".tflock", statement["Resource"])
                continue
            for action in actions:
                verb = action.split(":", 1)[1].split("*", 1)[0]
                forbidden = (
                    "Create",
                    "Update",
                    "Delete",
                    "Put",
                    "Post",
                    "Patch",
                    "Tag",
                    "Untag",
                    "Add",
                    "Remove",
                    "Subscribe",
                    "Unsubscribe",
                )
                self.assertFalse(
                    verb.startswith(forbidden),
                    (statement["Sid"], action),
                )
        self.assertFalse(
            any(
                action == "iam:PassRole"
                for statement in statements(document)
                for action in as_list(statement["Action"])
            )
        )

    def test_github_oidc_account_placeholder_is_bootstrap_substituted(self):
        bootstrap = (ROOT / "infra" / "bootstrap" / "phase8-bootstrap.sh").read_text(encoding="utf-8")
        self.assertIn('replace("__ACCOUNT_ID__", account)', bootstrap)
        for filename in ("github-oidc-dev.json", "github-oidc-prod.json", "github-oidc-plan.json"):
            raw = (POLICIES / filename).read_text(encoding="utf-8")
            self.assertIn("__ACCOUNT_ID__", raw)
            self.assertNotIn("${aws:PrincipalAccount}", raw)

    def test_state_access_is_exactly_environment_scoped(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            state = (
                "arn:aws:s3:::wfa-tfstate-workforce-analytics-ap-south-1/"
                f"{env}/terraform.tfstate"
            )
            lock = state + ".tflock"
            resources = [
                statement["Resource"] for statement in statements(document)
            ]
            self.assertIn(state, resources)
            self.assertIn(lock, resources)
            list_statement = next(
                item for item in statements(document)
                if item["Sid"] == "StateBucketList"
            )
            prefixes = list_statement["Condition"]["StringLike"]["s3:prefix"]
            self.assertEqual(
                set(prefixes),
                {f"{env}/terraform.tfstate", f"{env}/terraform.tfstate.tflock"},
            )
            other = "prod" if env == "dev" else "dev"
            other_state = (
                "arn:aws:s3:::wfa-tfstate-workforce-analytics-ap-south-1/"
                f"{other}/terraform.tfstate"
            )
            self.assertNotIn(other_state, resources)

    def test_plan_role_is_dev_only_and_state_read_only(self):
        document = load("github-oidc-plan.json")
        resources = [
            statement["Resource"] for statement in statements(document)
        ]
        dev_state = (
            "arn:aws:s3:::wfa-tfstate-workforce-analytics-ap-south-1/"
            "dev/terraform.tfstate"
        )
        prod_state = (
            "arn:aws:s3:::wfa-tfstate-workforce-analytics-ap-south-1/"
            "prod/terraform.tfstate"
        )
        self.assertIn(dev_state, resources)
        self.assertNotIn(prod_state, resources)
        state_read = next(
            item for item in statements(document)
            if item["Sid"] == "StateObjectRead"
        )
        self.assertNotIn("s3:PutObject", as_list(state_read["Action"]))

    def test_s3_bucket_creation_is_region_scoped(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            statement = next(
                item for item in statements(document)
                if item["Sid"] == "S3CreateBucket"
            )
            self.assertEqual(statement["Condition"]["StringEquals"]["s3:LocationConstraint"], "ap-south-1")
            self.assertIn(f"wfa-{env}-", statement["Resource"])

    def test_supported_resource_creation_requires_project_environment_tags(self):
        create_sids = {
            "DynamoDBCreateTable",
            "LambdaCreateFunction",
            "SchedulerCreateGroup",
            "SnsCreateTopic",
            "LogGroupCreate",
            "ApiGatewayCreate",
            "CognitoCreatePool",
            "CloudFrontCreateDistribution",
            "ExecutionRoleCreate",
        }
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            by_sid = {item["Sid"]: item for item in statements(document)}
            for sid in create_sids:
                condition = by_sid[sid]["Condition"]["StringEquals"]
                self.assertEqual(
                    condition["aws:RequestTag/Project"],
                    "workforce-analytics-platform",
                )
                self.assertEqual(condition["aws:RequestTag/Env"], env)

    def test_cloudfront_create_and_lifecycle_permissions_match_supported_scope(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            by_sid = {item["Sid"]: item for item in statements(document)}
            expected_creates = {
                "CloudFrontCreateOriginAccessControl": "cloudfront:CreateOriginAccessControl",
                "CloudFrontCreateResponseHeadersPolicy": "cloudfront:CreateResponseHeadersPolicy",
            }
            for sid, action in expected_creates.items():
                self.assertEqual(by_sid[sid]["Action"], action)
                self.assertEqual(by_sid[sid]["Resource"], "*")
                self.assertNotIn("Condition", by_sid[sid])
            self.assertEqual(
                set(as_list(by_sid["CloudFrontOacLifecycle"]["Action"])),
                {
                    "cloudfront:GetOriginAccessControl",
                    "cloudfront:UpdateOriginAccessControl",
                    "cloudfront:DeleteOriginAccessControl",
                },
            )
            self.assertEqual(
                by_sid["CloudFrontOacLifecycle"]["Resource"],
                "arn:aws:cloudfront::__ACCOUNT_ID__:origin-access-control/*",
            )
            self.assertNotIn("Condition", by_sid["CloudFrontOacLifecycle"])
            self.assertEqual(
                set(as_list(by_sid["CloudFrontHeadersPolicyLifecycle"]["Action"])),
                {
                    "cloudfront:GetResponseHeadersPolicy",
                    "cloudfront:UpdateResponseHeadersPolicy",
                    "cloudfront:DeleteResponseHeadersPolicy",
                },
            )
            self.assertEqual(
                by_sid["CloudFrontHeadersPolicyLifecycle"]["Resource"],
                "arn:aws:cloudfront::__ACCOUNT_ID__:response-headers-policy/*",
            )
            self.assertNotIn("Condition", by_sid["CloudFrontHeadersPolicyLifecycle"])

    def test_deploy_and_plan_roles_cover_api_gateway_access_logs(self):
        expected_paths = {
            "arn:aws:logs:ap-south-1:__ACCOUNT_ID__:log-group:/aws/lambda/wfa-{env}-*",
            "arn:aws:logs:ap-south-1:__ACCOUNT_ID__:log-group:/aws/apigateway/wfa-{env}-*",
        }
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            by_sid = {item["Sid"]: item for item in statements(document)}
            for sid in ("LogGroupCreate", "LogGroupLifecycle"):
                self.assertEqual(set(as_list(by_sid[sid]["Resource"])), {
                    value.format(env=env) for value in expected_paths
                })
            log_read = by_sid["LogGroupDescribe"]
            self.assertEqual(log_read["Resource"], "*")
            self.assertEqual(
                log_read["Condition"]["StringEquals"]["aws:RequestedRegion"],
                "ap-south-1",
            )
        plan = load("github-oidc-plan.json")
        log_read = next(item for item in statements(plan) if item["Sid"] == "LogGroupDescribe")
        self.assertEqual(log_read["Resource"], "*")
        self.assertEqual(
            log_read["Condition"]["StringEquals"]["aws:RequestedRegion"],
            "ap-south-1",
        )


    def test_terraform_provider_refresh_and_apply_permissions_are_scoped(self):
        expected = {
            "dev": {
                "DynamoDBTableLifecycle": {"dynamodb:UpdateTimeToLive"},
                "CognitoPoolLifecycle": {"cognito-idp:GetUserPoolMfaConfig"},
                "S3BucketLifecycle": {"s3:GetBucketAcl"},
                "ExecutionRoleLifecycle": {"iam:ListAttachedRolePolicies"},
                "HealthSnapshotSchedulerRoleLifecycle": {"iam:ListAttachedRolePolicies"},
            },
            "prod": {
                "DynamoDBTableLifecycle": {"dynamodb:UpdateTimeToLive"},
                "CognitoPoolLifecycle": {"cognito-idp:GetUserPoolMfaConfig"},
                "S3BucketLifecycle": {"s3:GetBucketAcl"},
                "ExecutionRoleLifecycle": {"iam:ListAttachedRolePolicies"},
                "HealthSnapshotSchedulerRoleLifecycle": {"iam:ListAttachedRolePolicies"},
            },
        }
        for env, required_by_sid in expected.items():
            by_sid = {
                item["Sid"]: item
                for item in statements(load(f"github-oidc-{env}.json"))
            }
            for sid, required in required_by_sid.items():
                self.assertTrue(required.issubset(set(as_list(by_sid[sid]["Action"]))))
        api_tag = next(
            item for item in statements(load("github-oidc-dev.json"))
            if item["Sid"] == "ApiGatewayTagging"
        )
        self.assertEqual(api_tag["Action"], "apigateway:POST")
        self.assertEqual(
            api_tag["Resource"],
            "arn:aws:apigateway:ap-south-1::/tags/*",
        )
        plan = {
            item["Sid"]: item
            for item in statements(load("github-oidc-plan.json"))
        }
        self.assertIn(
            "cognito-idp:GetUserPoolMfaConfig",
            as_list(plan["CognitoReadMetadata"]["Action"]),
        )
        self.assertIn(
            "iam:ListAttachedRolePolicies",
            as_list(plan["ExecutionRoleReadMetadata"]["Action"]),
        )
        self.assertIn(
            "s3:GetBucketAcl",
            as_list(plan["FrontendBucketReadMetadata"]["Action"]),
        )

    def test_plan_role_can_read_log_group_tags_and_bucket_cors(self):
        document = load("github-oidc-plan.json")
        by_sid = {item["Sid"]: item for item in statements(document)}
        log_tags = by_sid["LogGroupTagReadMetadata"]
        self.assertEqual(log_tags["Action"], "logs:ListTagsForResource")
        self.assertEqual(
            set(log_tags["Resource"]),
            {
                "arn:aws:logs:ap-south-1:__ACCOUNT_ID__:log-group:/aws/lambda/wfa-dev-*",
                "arn:aws:logs:ap-south-1:__ACCOUNT_ID__:log-group:/aws/apigateway/wfa-dev-*",
            },
        )
        bucket = by_sid["FrontendBucketReadMetadata"]
        self.assertIn("s3:GetBucketCORS", as_list(bucket["Action"]))
        self.assertIn("s3:GetBucketOwnershipControls", as_list(bucket["Action"]))

    def test_plan_cloudfront_reads_do_not_require_unsupported_resource_tags(self):
        document = load("github-oidc-plan.json")
        by_sid = {item["Sid"]: item for item in statements(document)}
        expected = {
            "CloudFrontOacReadMetadata": (
                "cloudfront:GetOriginAccessControl",
                "arn:aws:cloudfront::__ACCOUNT_ID__:origin-access-control/*",
            ),
            "CloudFrontHeadersPolicyReadMetadata": (
                "cloudfront:GetResponseHeadersPolicy",
                "arn:aws:cloudfront::__ACCOUNT_ID__:response-headers-policy/*",
            ),
            "CloudFrontManagedCachePolicyReadMetadata": (
                "cloudfront:GetCachePolicy",
                "arn:aws:cloudfront::aws:cache-policy/658327ea-f89d-4fab-a63d-7e88639e58f6",
            ),
        }
        for sid, (action, resource) in expected.items():
            self.assertEqual(by_sid[sid]["Action"], action)
            self.assertEqual(by_sid[sid]["Resource"], resource)
            self.assertNotIn("Condition", by_sid[sid])
        self.assertIn(
            "aws:ResourceTag/Project",
            by_sid["CloudFrontDistributionReadMetadata"]["Condition"]["StringEquals"],
        )

    def test_frontend_bucket_lifecycle_permissions_are_environment_scoped(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            statement = next(
                item for item in statements(document)
                if item["Sid"] == "S3BucketLifecycle"
            )
            actions = set(as_list(statement["Action"]))
            self.assertIn("s3:GetLifecycleConfiguration", actions)
            self.assertIn("s3:PutLifecycleConfiguration", actions)
            self.assertEqual(statement["Resource"], f"arn:aws:s3:::wfa-{env}-*")
        plan = load("github-oidc-plan.json")
        statement = next(
            item for item in statements(plan)
            if item["Sid"] == "FrontendBucketReadMetadata"
        )
        self.assertIn("s3:GetLifecycleConfiguration", as_list(statement["Action"]))

    def test_plan_role_can_read_only_wfa_alarm_tags(self):
        document = load("github-oidc-plan.json")
        statement = next(
            item for item in statements(document)
            if item["Sid"] == "CloudWatchAlarmTagReadMetadata"
        )
        self.assertEqual(statement["Action"], "cloudwatch:ListTagsForResource")
        self.assertEqual(
            statement["Resource"],
            "arn:aws:cloudwatch:ap-south-1:__ACCOUNT_ID__:alarm:wfa-dev-*",
        )
        self.assertEqual(
            statement["Condition"]["StringEquals"],
            {
                "aws:ResourceTag/Project": "workforce-analytics-platform",
                "aws:ResourceTag/Env": "dev",
            },
        )

    def test_bootstrap_uses_github_immutable_subject_claims(self):
        bootstrap = (ROOT / "infra" / "bootstrap" / "phase8-bootstrap.sh").read_text(encoding="utf-8")
        for token in ("owner.login", "owner.id", "repository['name']", "repository['id']"):
            self.assertIn(token, bootstrap)
        self.assertIn('"token.actions.githubusercontent.com:sub": "$subject"', bootstrap)
        self.assertIn('"${GITHUB_SUBJECT_PREFIX}:environment:dev"', bootstrap)
        self.assertIn('"${GITHUB_SUBJECT_PREFIX}:environment:prod"', bootstrap)
        self.assertIn('"${GITHUB_SUBJECT_PREFIX}:pull_request"', bootstrap)
        self.assertNotIn('"repo:$REPO:environment:dev"', bootstrap)
        self.assertNotIn('"repo:$REPO:environment:prod"', bootstrap)
        self.assertNotIn('"repo:$REPO:pull_request"', bootstrap)
    def test_schedule_permissions_do_not_depend_on_tags(self):
        # Schedules cannot be tagged, so a tag condition would always deny.
        for env in ("dev", "prod"):
            by_sid = {s["Sid"]: s for s in statements(load(f"github-oidc-{env}.json"))}
            for sid in ("SchedulerCreateSchedule", "SchedulerLifecycle"):
                self.assertNotIn("Condition", by_sid[sid])
                self.assertIn(f"schedule/*/wfa-{env}-*", by_sid[sid]["Resource"])

    def test_roles_cover_terraform_provider_reads(self):
        required = {
            "s3:GetBucketWebsite",
            "s3:GetBucketObjectLockConfiguration",
            "lambda:ListVersionsByFunction",
            "lambda:GetFunctionCodeSigningConfig",
            "cognito-idp:DescribeUserPoolDomain",
        }
        for name in ("dev", "prod", "plan"):
            actions = {
                action
                for s in statements(load(f"github-oidc-{name}.json"))
                for action in as_list(s["Action"])
            }
            self.assertEqual(required - actions, set(), name)

    def test_passrole_is_exact_and_lambda_only(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            pass_role = next(
                item for item in statements(document)
                if item["Sid"] == "PassNamedLambdaExecutionRoles"
            )
            resources = set(pass_role["Resource"])
            self.assertEqual(resources, EXPECTED_LAMBDA_ROLES.intersection(resources))
            self.assertEqual(len(resources), 5)
            self.assertEqual(
                pass_role["Condition"]["StringEquals"]["iam:PassedToService"],
                "lambda.amazonaws.com",
            )

    def test_scheduler_role_is_limited_to_the_two_scheduled_lambdas(self):
        statement = statements(load("scheduler-execution.json"))[0]
        self.assertEqual(statement["Action"], "lambda:InvokeFunction")
        self.assertEqual(len(statement["Resource"]), 2)
        joined_resources = " ".join(statement["Resource"])
        self.assertIn("aggregator", joined_resources)
        self.assertIn("health-snapshot", joined_resources)
        condition = statement["Condition"]["StringEquals"]
        self.assertEqual(
            condition["aws:PrincipalTag/Project"],
            "workforce-analytics-platform",
        )
        self.assertEqual(condition["aws:PrincipalTag/Env"], ["dev", "prod"])

    def test_scheduler_passrole_is_separate_and_service_scoped(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            statement = next(
                item for item in statements(document)
                if item["Sid"] == "PassNamedSchedulerExecutionRole"
            )
            expected = (
                "arn:aws:iam::__ACCOUNT_ID__:role/"
                f"wfa-{env}-scheduler-execution-role"
            )
            self.assertEqual(statement["Resource"], expected)
            self.assertEqual(
                statement["Condition"]["StringEquals"]["iam:PassedToService"],
                "scheduler.amazonaws.com",
            )

    def test_lambda_policies_are_environment_tag_scoped(self):
        for path in POLICIES.glob("lambda-*.json"):
            for statement in statements(load(path.name)):
                condition = statement["Condition"]["StringEquals"]
                self.assertEqual(
                    condition["aws:PrincipalTag/Project"],
                    "workforce-analytics-platform",
                )
                self.assertEqual(
                    condition["aws:PrincipalTag/Env"],
                    ["dev", "prod"],
                )

    def test_lambda_service_permissions_match_architecture(self):
        expected = {
            "lambda-aggregator.json": {
                "dynamodb:Scan",
                "dynamodb:Query",
                "dynamodb:GetItem",
                "dynamodb:PutItem",
                "dynamodb:BatchWriteItem",
            },
            "lambda-health-snapshot.json": {
                "dynamodb:PutItem",
                "cloudwatch:GetMetricData",
            },
            "lambda-api-metrics.json": {"dynamodb:Query"},
            "lambda-api-attrition.json": {"dynamodb:Query"},
            "lambda-api-org.json": {"dynamodb:Scan"},
        }
        for filename, required in expected.items():
            actions = {
                action
                for statement in statements(load(filename))
                for action in as_list(statement["Action"])
            }
            self.assertTrue(required.issubset(actions), filename)
            forbidden_services = ("s3:", "kms:", "secretsmanager:", "ec2:")
            self.assertFalse(
                any(action.startswith(forbidden_services) for action in actions),
                filename,
            )


if __name__ == "__main__":
    unittest.main()
