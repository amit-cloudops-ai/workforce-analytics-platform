# dev environment

Root module for `dev`. Resource prefix: `wfa-dev-`. Remote state:
`s3://wfa-tfstate-workforce-analytics-ap-south-1/dev/terraform.tfstate`.

The root module wires all six implemented child modules: data, compute, auth, API, frontend and monitoring. No application resources have been applied by this infrastructure implementation yet.

Validation and reviewed-plan sequence:

```bash
bash scripts/package.sh
terraform -chdir=infra/envs/dev init -reconfigure
terraform -chdir=infra/envs/dev fmt -check
terraform -chdir=infra/envs/dev validate
terraform -chdir=infra/envs/dev plan -input=false -out=tfplan
terraform -chdir=infra/envs/dev show -no-color tfplan
```

Do not apply until the complete plan has been reviewed for resource scope, IAM actions, DynamoDB capacity (11 RCU/WCU), expected cost and unexpected replacement/destruction. After the first plan, add the CloudFront domain to Cognito callback/logout URLs and API CORS origins before enabling browser sign-in from the deployed site.
