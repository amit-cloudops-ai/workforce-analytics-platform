"""AWS X-Ray instrumentation (production-hardening sprint).

Patches boto3/botocore so every DynamoDB / CloudWatch call becomes an X-Ray
subsegment and appears on the service map. The SDK ships only in the Lambda
package (services/<fn>/requirements.txt); unit tests run without it, so the
import is optional and never changes handler behaviour.
"""

from __future__ import annotations

import os

ENABLED = False

if os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
    try:
        from aws_xray_sdk.core import patch

        patch(("boto3", "botocore"))
        ENABLED = True
    except ImportError:  # pragma: no cover - SDK not packaged
        ENABLED = False
