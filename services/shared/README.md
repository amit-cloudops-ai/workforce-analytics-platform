# shared (Workstream C)

Helpers for all API Lambdas. Do not re-implement these elsewhere. Issue WFA-019.

```python
from services.shared import error, ok, require_group  # in the Lambda zip: from shared import ...


def lambda_handler(event, context):
    denied = require_group(event)  # None if allowed, else a ready 401/403 response
    if denied:
        return denied
    return ok({"hello": "world"})  # 200 + JSON + CORS; error("bad_request", "msg", 400) for failures
```

| Helper | Behaviour |
|---|---|
| `require_group(event)` | Reads `requestContext.authorizer.jwt.claims`. No claims → 401 `unauthorized`. Not in `HR_Admin` or `Leadership` → 403 `forbidden`. |
| `ok(body, status=200)` | HTTP API v2 response; body is compact JSON; DynamoDB `Decimal` → `int` (whole) or `float`. |
| `error(code, message, status)` | Body `{"error": {"code", "message"}}` (OpenAPI `Error`); status must be 4xx/5xx. |

CORS: set the `ALLOWED_ORIGIN` environment variable to the CloudFront origin (`https://<domain>`). If it is
missing or `*`, no `Access-Control-Allow-Origin` header is sent (fails closed). Responses also send
`Cache-Control: no-store`. Use only the standard library here; keep imports relative (packaging contract).
