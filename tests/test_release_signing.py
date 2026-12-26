"""Android release signing in the release workflow (.github/workflows/release.yml).

1.2.0 shipped debug-signed, so its installs can't be updated in place. These checks keep a
tagged release from ever falling back to a debug key again.
"""

from __future__ import annotations

from pathlib import Path

WORKFLOW = (Path(__file__).resolve().parent.parent / ".github/workflows/release.yml").read_text(
    encoding="utf-8"
)
STEP = WORKFLOW[WORKFLOW.index("- name: Build the APK") :]
STEP = STEP[: STEP.index("- uses:")]


def test_apk_is_signed_from_the_repository_secrets() -> None:
    assert "secrets.ANDROID_KEYSTORE_BASE64" in STEP
    assert "secrets.ANDROID_KEYSTORE_PASSWORD" in STEP
    assert "--ks-key-alias release" in STEP
    assert 'rm -f "$RUNNER_TEMP/release.jks"' in STEP  # the decoded key never outlives the step


def test_tagged_release_refuses_to_debug_sign() -> None:
    signed = STEP.index('if [ -n "$KEYSTORE_BASE64" ]')
    refuse = STEP.index('elif [[ "$GITHUB_REF" == refs/tags/v* ]]')
    debug = STEP.index("assembleDebug")
    assert signed < refuse < debug
    assert "exit 1" in STEP[refuse:debug]
