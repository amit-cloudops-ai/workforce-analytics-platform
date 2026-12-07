# prod environment

Root module for `prod`. Resource prefix: `wfa-prod-`. Remote state:
`s3://wfa-tfstate-workforce-analytics-ap-south-1/prod/terraform.tfstate`.

The root module wires all six implemented child modules: data, compute, auth, API, frontend and monitoring. Production OAuth and API CORS origins remain unset until the production CloudFront domain is known and explicitly approved. Cognito deletion protection is enabled.

Validation and reviewed-plan sequence:

```bash
bash scripts/package.sh
terraform -chdir=infra/envs/prod init -reconfigure
terraform -chdir=infra/envs/prod fmt -check
terraform -chdir=infra/envs/prod validate
terraform -chdir=infra/envs/prod plan -input=false -out=tfplan
terraform -chdir=infra/envs/prod show -no-color tfplan
```

Do not apply production until dev has passed end-to-end verification, the production callback/logout/CORS origins are configured, and the production plan has explicit approval.
