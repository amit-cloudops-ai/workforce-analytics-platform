import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICIES = ROOT / "infra" / "policies"
ALLOWED_SERVICES = {
    "sts", "s3", "dynamodb", "lambda", "scheduler", "apigateway",
    "cognito-idp", "cloudfront", "logs", "cloudwatch", "sns", "iam",
}
ALLOWED_STAR_SIDS = {
    "CallerIdentity", "CloudWatchReadMetadata",
    "CognitoCreatePool", "CloudFrontCreateDistribution",
    "ReadCloudWatchMetrics",
}
EXPECTED_LAMBDA_ROLES = {
    f"arn:aws:iam::${{aws:PrincipalAccount}}:role/wfa-{env}-{name}-execution-role"
    for env in ("dev", "prod")
    for name in ("aggregator", "health-snapshot", "api-metrics", "api-attrition", "api-org")
}


def load(name):
    return json.loads((POLICIES / name).read_text(encoding="utf-8"))


def statements(document):
    return document["Statement"]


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
            document = json.loads(path.read_text(encoding="utf-8"))
            for statement in statements(document):
                actions = statement["Action"]
                actions = [actions] if isinstance(actions, str) else actions
                for action in actions:
                    service = action.split(":", 1)[0]
                    self.assertIn(service, ALLOWED_SERVICES, (path.name, action))

    def test_no_wildcard_actions_or_managed_broad_policies(self):
        for path in POLICIES.glob("*.json"):
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn('"Action": "*"', raw)
            self.assertNotIn("AdministratorAccess", raw)
            self.assertNotIn("ReadOnlyAccess", raw)
            document = json.loads(raw)
            for statement in statements(document):
                self.assertNotIn("NotAction", statement)

    def test_resource_star_is_action_specific_and_documented(self):
        for path in POLICIES.glob("*.json"):
            document = load(path.name)
            for statement in statements(document):
                resources = statement["Resource"]
                resources = [resources] if isinstance(resources, str) else resources
                if "*" not in resources:
                    continue
                self.assertIn(statement["Sid"], ALLOWED_STAR_SIDS, (path.name, statement["Sid"]))
                actions = statement["Action"]
                actions = [actions] if isinstance(actions, str) else actions
                self.assertTrue(actions)
                if statement["Sid"] != "CallerIdentity":
                    self.assertIn("Condition", statement, (path.name, statement["Sid"]))

    def test_plan_role_cannot_write_application_resources(self):
        document = load("github-oidc-plan.json")
        for statement in statements(document):
            actions = statement["Action"]
            actions = [actions] if isinstance(actions, str) else actions
            if statement["Sid"] == "StateLockfileWrite":
                self.assertEqual(set(actions), {"s3:PutObject", "s3:DeleteObject"})
                self.assertIn(".tflock", statement["Resource"])
                continue
            for action in actions:
                verb = action.split(":", 1)[1].split("*", 1)[0]
                self.assertFalse(
                    verb.startswith(("Create", "Update", "Delete", "Put", "Post", "Patch", "Tag", "Untag", "Add", "Remove", "Subscribe", "Unsubscribe")),
                    (statement["Sid"], action),
                )

    def test_state_access_is_exactly_environment_scoped(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            state = f"arn:aws:s3:::wfa-tfstate-amit-cloudops-ap-south-1/{env}/terraform.tfstate"
            lock = state + ".tflock"
            resources = [statement["Resource"] for statement in statements(document)]
            self.assertIn(state, resources)
            self.assertIn(lock, resources)
            list_statement = next(item for item in statements(document) if item["Sid"] == "StateBucketList")
            prefixes = list_statement["Condition"]["StringLike"]["s3:prefix"]
            self.assertEqual(set(prefixes), {f"{env}/terraform.tfstate", f"{env}/terraform.tfstate.tflock"})
            other = "prod" if env == "dev" else "dev"
            self.assertNotIn(f"arn:aws:s3:::wfa-tfstate-amit-cloudops-ap-south-1/{other}/terraform.tfstate", resources)

    def test_plan_role_is_dev_only_and_state_read_only(self):
        document = load("github-oidc-plan.json")
        resources = [statement["Resource"] for statement in statements(document)]
        self.assertIn("arn:aws:s3:::wfa-tfstate-amit-cloudops-ap-south-1/dev/terraform.tfstate", resources)
        self.assertNotIn("arn:aws:s3:::wfa-tfstate-amit-cloudops-ap-south-1/prod/terraform.tfstate", resources)
        self.assertNotIn("s3:PutObject", next(item for item in statements(document) if item["Sid"] == "StateObjectRead")["Action"])

    def test_passrole_is_exact_and_lambda_only(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            pass_role = next(item for item in statements(document) if item["Sid"] == "PassNamedLambdaExecutionRoles")
            self.assertEqual(set(pass_role["Resource"]), EXPECTED_LAMBDA_ROLES.intersection(set(pass_role["Resource"])))
            self.assertEqual(len(pass_role["Resource"]), 5)
            self.assertEqual(pass_role["Condition"]["StringEquals"]["iam:PassedToService"], "lambda.amazonaws.com")

    def test_scheduler_role_is_limited_to_the_two_scheduled_lambdas(self):
        document = load("scheduler-execution.json")
        statement = statements(document)[0]
        self.assertEqual(statement["Action"], "lambda:InvokeFunction")
        self.assertEqual(len(statement["Resource"]), 2)
        self.assertTrue(all(name in " ".join(statement["Resource"]) for name in ("aggregator", "health-snapshot")))
        self.assertEqual(statement["Condition"]["StringEquals"]["aws:PrincipalTag/Project"], "workforce-analytics-platform")
        self.assertEqual(statement["Condition"]["StringEquals"]["aws:PrincipalTag/Env"], ["dev", "prod"])

    def test_scheduler_passrole_is_separate_and_service_scoped(self):
        for env in ("dev", "prod"):
            document = load(f"github-oidc-{env}.json")
            statement = next(item for item in statements(document) if item["Sid"] == "PassNamedSchedulerExecutionRole")
            self.assertEqual(statement["Resource"], f"arn:aws:iam::${{aws:PrincipalAccount}}:role/wfa-{env}-scheduler-execution-role")
            self.assertEqual(statement["Condition"]["StringEquals"]["iam:PassedToService"], "scheduler.amazonaws.com")

    def test_lambda_policies_are_environment_tag_scoped(self):
        for path in POLICIES.glob("lambda-*.json"):
            document = load(path.name)
            for statement in statements(document):
                condition = statement["Condition"]["StringEquals"]
                self.assertEqual(condition["aws:PrincipalTag/Project"], "workforce-analytics-platform")
                self.assertEqual(condition["aws:PrincipalTag/Env"], ["dev", "prod"])

    def test_lambda_service_permissions_match_architecture(self):
        expected = {
            "lambda-aggregator.json": {"dynamodb:Scan", "dynamodb:Query", "dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:BatchWriteItem"},
            "lambda-health-snapshot.json": {"dynamodb:PutItem", "cloudwatch:GetMetricData"},
            "lambda-api-metrics.json": {"dynamodb:Query"},
            "lambda-api-attrition.json": {"dynamodb:Query"},
            "lambda-api-org.json": {"dynamodb:Scan"},
        }
        for filename, required in expected.items():
            document = load(filename)
            actions = {
                action
                for statement in statements(document)
                for action in (statement["Action"] if isinstance(statement["Action"], list) else [statement["Action"]])
            }
            self.assertTrue(required.issubset(actions), filename)
            self.assertFalse(any(action.startswith(("s3:", "kms:", "secretsmanager:", "ec2:")) for action in actions), filename)


if __name__ == "__main__":
    unittest.main()
