"""The deployed CSP permits no inline styles and no third-party images."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_frontend_assets_are_allowed_by_the_content_security_policy() -> None:
    scripts = "".join(
        path.read_text(encoding="utf-8") for path in (ROOT / "frontend" / "js").rglob("*.js")
    )
    assert 'createElement("style")' not in scripts
    assert 'style="' not in scripts
    assert "useanimations.com" not in scripts
