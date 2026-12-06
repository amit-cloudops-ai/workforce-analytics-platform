# module: data

Terraform input/output interface for the five DynamoDB tables described in
`docs/03-data-model.md`. Resource implementation is WFA-008.

Inputs: `project`, `environment`, `region`, `tags`.
Output: `table_names`, a stable map of the five `wfa-<env>-<thing>` names.

This WFA-003 interface module creates no AWS resources. The output map is a
naming contract only; table resources, encryption, TTL and billing settings are
implemented in WFA-008.
