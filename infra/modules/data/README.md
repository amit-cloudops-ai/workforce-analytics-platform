# module: data

Creates the five DynamoDB tables described in `docs/03-data-model.md`.

- Provisioned capacity only: 23 RCU / 23 WCU total across all five tables.
- AWS-owned-key encryption; PITR disabled; no backups or secondary indexes.
- TTL is enabled only on `analytics.ttl`.
- Names and the `table_names` output preserve the WFA-003 interface contract.
- Common Project/Env/ManagedBy tags are applied from the environment root module.

This module creates resources when included in a Terraform plan. Do not apply it until WFA-002 account readiness is complete and the reviewed-plan gate is approved.
