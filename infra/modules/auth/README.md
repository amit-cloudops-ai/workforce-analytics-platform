# module: auth

Terraform interface for the Cognito user pool, HR_Admin/Leadership groups,
public PKCE app client and Hosted UI domain. Resource implementation is WFA-018.

Inputs: common project/environment/region/tags, callback and logout URLs.
Outputs: `user_pool_id`, `client_id`, and full Hosted UI `domain`.

These resource-derived outputs remain null until WFA-018. This WFA-003
interface module creates no AWS resources.
