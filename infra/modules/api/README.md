# module: api

Terraform interface for API Gateway HTTP API, JWT authorizer, six GET routes,
CORS, throttling and access logs. Resource implementation is WFA-023.

Inputs: common project/environment/region/tags, `table_names`,
`compute_function_names`, `user_pool_id`.
Outputs: `url` and the three API Lambda function names.

The URL remains null until WFA-023 creates the API. This WFA-003 interface
module creates no AWS resources.
