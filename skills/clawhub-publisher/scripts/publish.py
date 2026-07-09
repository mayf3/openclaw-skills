#!/usr/bin/env python3
"""Publish or update a skill on ClawHub.

Usage:
    python3 scripts/publish.py --skill smart-search --version 1.1.0 --changelog "New features"
    python3 scripts/publish.py --skill smart-search --version 1.1.0 --changelog "Fixes" --name "Smart Search"

Environment:
    CLAWHUB_SKILLS_DIR  - Path to openclaw-skills repo (default: cwd or ../..)
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def run(*args, **kwargs):
    result = subprocess.run(*args, capture_output=True, text=True, **kwargs)
    if result.returncode != 0:
        print(f"❌ Command failed: {' '.join(args[0])}")
        print(f"stderr: {result.stderr.strip()}")
        sys.exit(result.returncode)
    return result


def get_skill_name(skill_dir: Path) -> str:
    """Extract the display name from SKILL.md front matter."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        print(f"❌ SKILL.md not found in {skill_dir}")
        sys.exit(1)

    content = skill_md.read_text()
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip('"').strip("'")
    # Fall back to directory name
    return skill_dir.name.replace("-", " ").title()


def main():
    parser = argparse.ArgumentParser(description="Publish/update a skill on ClawHub")
    parser.add_argument("--skill", required=True, help="Skill directory name")
    parser.add_argument("--version", required=True, help="SemVer version (e.g. 1.0.0)")
    parser.add_argument("--changelog", required=True, help="Changelog text")
    parser.add_argument("--name", help="Display name (default: from SKILL.md front matter)")
    parser.add_argument("--tags", default="latest", help="Comma-separated tags")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    args = parser.parse_args()

    # Locate skill directory
    skills_dir = Path(os.environ.get("CLAWHUB_SKILLS_DIR", os.getcwd()))
    if not (skills_dir / "skills").exists():
        # Try parent
        skills_dir = skills_dir.parent
    if not (skills_dir / "skills").exists():
        print("❌ Cannot find openclaw-skills/skills/ directory")
        print("   Set CLAWHUB_SKILLS_DIR or run from within the repo")
        sys.exit(1)

    skill_dir = skills_dir / "skills" / args.skill
    if not skill_dir.exists():
        print(f"❌ Skill directory not found: {skill_dir}")
        sys.exit(1)

    name = args.name or get_skill_name(skill_dir)

    # Pre-flight: check clawhub CLI
    run(["clawhub", "whoami"], check=True)

    # Sensitive info scan
    print(f"🔍 Running sensitive info scan on {args.skill}...")
    scan_result = subprocess.run(
        ["clawhub", "scan", str(skill_dir), "--json"],
        capture_output=True, text=True, timeout=30
    )
    if scan_result.returncode == 0 and scan_result.stdout.strip():
        try:
            scan_data = json.loads(scan_result.stdout)
            if scan_data.get("issues"):
                print(f"⚠️  Scan found {len(scan_data['issues'])} issue(s):")
                for issue in scan_data["issues"]:
                    print(f"   - {issue.get('file', '?')}: {issue.get('message', '?')}")
        except json.JSONDecodeError:
            pass

    if args.dry_run:
        print(f"\n📋 DRY RUN: Would publish:")
        print(f"   Skill:  {args.skill}")
        print(f"   Name:   {name}")
        print(f"   Dir:    {skill_dir}")
        print(f"   Ver:    {args.version}")
        print(f"   Log:    {args.changelog}")
        return

    # Publish
    print(f"\n📦 Publishing {name} v{args.version}...")
    cmd = [
        "clawhub", "publish", str(skill_dir),
        "--slug", args.skill,
        "--name", name,
        "--version", args.version,
        "--changelog", args.changelog,
        "--tags", args.tags,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        print(f"❌ Publish failed: {result.stderr.strip()}")
        print(f"   stdout: {result.stdout.strip()}")
        sys.exit(1)

    print(f"✅ Published {name} v{args.version}")
    if result.stdout.strip():
        print(f"   {result.stdout.strip()}")

    # Verify
    verify = subprocess.run(
        ["clawhub", "inspect", args.skill],
        capture_output=True, text=True, timeout=15
    )
    if verify.returncode == 0:
        print(f"🔍 Verified: {args.skill} is live on ClawHub")


if __name__ == "__main__":
    main()
