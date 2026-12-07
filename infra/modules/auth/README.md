# module: auth

Creates the Cognito user pool, `HR_Admin` and `Leadership` groups, public SPA app client and Hosted UI domain.

The pool uses the LITE tier, email usernames, admin-created users only, email verification, a 12-character password policy and no paid MFA configuration. The public app client uses the authorization-code flow when callback URLs are configured; no client secret is generated. Production deletion protection is enabled.

Inputs: common project/environment/region/tags, callback and logout URL lists.
Outputs: `user_pool_id`, `client_id` and full Hosted UI `domain`.

Dev defaults to localhost callback/logout URLs. Prod OAuth remains disabled until the production CloudFront callback/logout URLs are supplied.
