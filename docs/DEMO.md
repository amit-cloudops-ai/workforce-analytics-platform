# Demo script (about 5 minutes)

## Before the demo

- Open the dashboard once at least 20 minutes ahead, so the health widget has data (it covers the last 60 minutes and updates every 15).
- Check that you can sign in. Reset passwords with `bash scripts/create_users.sh dev` if needed.
- Do not run the aggregator repeatedly beforehand ([why](GAMEDAY.md)).

## Walkthrough

| Time | Do | Point out |
|---|---|---|
| 0:00 | Open the live URL and show the sign-in page | HTTPS through CloudFront; no self sign-up |
| 0:30 | Sign in as `hr.admin@example.com` | Cognito hosted UI, authorization code with PKCE, no client secret |
| 1:00 | Overview: headline numbers, headcount chart, change the department filter | Numbers are pre-computed by a daily job, so pages read fast and cheaply |
| 1:45 | Leave utilisation, recruitment funnel, risk doughnut | Four chart types; each has an accessible data table. The current month is partial, so "Joined" can be 0 |
| 2:30 | Attrition review: sort a column, open the contributing factors | Transparent weighted formula, not machine learning; decision support only |
| 3:15 | Organisation: search "Parker Nair", then Expand all | Tree built from `manager_id` |
| 3:45 | System health panel | The system reports on itself; alarms email the owner |
| 4:15 | Sign out, sign in as `nogroup@example.com` | "Access not available". The API itself returns 403, so this is not only hidden in the UI |
| 4:45 | Show the repository: README diagram, GitHub Actions runs, game day report | Terraform, OIDC deploys, tests, practised failure recovery |

## Talking points

- **Architecture:** serverless. S3 + CloudFront, HTTP API + Lambda, DynamoDB, EventBridge Scheduler, Cognito. No servers to patch.
- **Cost design:** provisioned DynamoDB within the free-tier ceiling; no NAT gateway, load balancer, RDS or WAF.
- **Security:** private bucket reachable only by CloudFront, strict content security policy, one least-privilege role per function, no AWS keys in GitHub.
- **Reliability:** idempotent aggregation, seven alarms, a game day with measured detection times.
- **AI-assisted delivery:** built with AI assistants under written rules (`AGENTS.md`): one issue per pull request, contracts first, tests before and after.

## Likely questions

| Question | Answer |
|---|---|
| Is this real employee data? | No, it is generated from a fixed random seed. |
| Is the risk score a prediction? | No. It is a weighted heuristic that shows its factors. See `04-scoring.md`. |
| What would you improve? | Detect out-of-band Lambda changes, alarm on DynamoDB throttling, a custom domain for a stricter TLS policy, integration with a real HR system. |
| What broke on the way? | The first live deploys failed on missing IAM permissions and on account Lambda concurrency limits; the game day showed that redeploying does not repair hand-edited code. |
| What does it cost? | Designed to stay within free-tier allowances and account credit; a budget alert watches spend. |

## Who did what

Single-maintainer project: Amit PM (project lead: requirements, AWS account, approvals, review), working with AI assistants for implementation.

## Short write-up (portfolio or LinkedIn)

> I built and deployed a serverless workforce analytics dashboard on AWS. A daily job turns HR records into headcount, leave and recruitment metrics and a transparent attrition-risk score, shown in a Cognito-protected web app with an interactive org chart and live system health. Everything is Terraform, deployed from GitHub Actions without stored AWS keys, with alarms I tested by breaking things on purpose. All data is synthetic.
