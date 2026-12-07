"""scripts/smoke.sh must stay compatible with AWS CLI v2."""
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "scripts" / "smoke.sh").read_text(encoding="utf-8")


def test_request_json_is_not_piped_to_the_cli():
    # AWS CLI v2 rejects --cli-input-json read from a pipe.
    assert "/dev/stdin" not in SCRIPT
    assert '--cli-input-json "file://$request"' in SCRIPT
    assert 'rm -f "$request"' in SCRIPT
