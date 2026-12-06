# prod environment

Root module for `prod`. Resource prefix: `wfa-prod-`. State key:
`s3://wfa-tfstate-amit-cloudops-ap-south-1/prod/terraform.tfstate`.

Root outputs are a stable contract defined in `docs/02-architecture.md`.
The root module calls interface-only child modules; their outputs intentionally
remain `null` until the corresponding resource work items implement them.

Safe local validation (does not initialize the remote backend or call AWS APIs):

```bash
terraform -chdir=infra/envs/prod init -backend=false -input=false
terraform -chdir=infra/envs/prod validate
terraform fmt -check -recursive infra
```

Do not run remote-backend init, plan or apply until WFA-002 is approved and the
state bucket/OIDC role have been provisioned through the approved bootstrap.
