# module: data

Creates the five DynamoDB tables described in `docs/03-data-model.md`.

- Provisioned capacity only: **11 RCU / 11 WCU per environment**.
- Dev and prod may run concurrently: combined project allocation is 22 RCU / 22 WCU, preserving 3 units of headroom against the 25/25 design ceiling.
- AWS-owned-key encryption; PITR disabled; no backups or secondary indexes.
- TTL is enabled only on `analytics.ttl`.
- Names and the `table_names` output preserve the WFA-003 interface contract.
- Common Project/Env/ManagedBy tags are applied from the environment root module.

Capacity is fixed in Terraform. No autoscaling or on-demand billing is permitted. Seed and aggregation writes must tolerate throttling and use bounded exponential backoff.

This module creates resources when included in a Terraform plan. Do not apply it until WFA-002 account readiness and the reviewed-plan gate are complete.
