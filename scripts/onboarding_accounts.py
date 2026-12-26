"""Story 7.5: small jobs for the Onboarding page's accounts.

    python scripts/onboarding_accounts.py --waiting
        List finished days that aren't published yet (clock out runs this).

    python scripts/onboarding_accounts.py --forgot name@example.com
        Clear a forgotten password. Then use "Create account" with the same
        email to set a new one. Saved answers are kept.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import onboarding  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Onboarding page accounts")
    job = parser.add_mutually_exclusive_group(required=True)
    job.add_argument("--waiting", action="store_true", help="list finished days not published yet")
    job.add_argument("--forgot", metavar="EMAIL", help="clear a forgotten password")
    args = parser.parse_args()
    try:
        if args.forgot:
            onboarding.forget_password(args.forgot)
            print("Password cleared. Open the Onboarding page, choose Create account, and use "
                  "the same email to set a new one. Your answers are kept.")
            return
        lines = onboarding.waiting_to_publish()
    except onboarding.OnboardingError as exc:
        sys.exit(str(exc))
    if lines:
        print("ONBOARDING DAYS TO PUBLISH (saved on this computer only):")
        print("\n".join(f"  {line}" for line in lines))


if __name__ == "__main__":
    main()
