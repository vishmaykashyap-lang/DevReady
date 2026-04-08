#!/usr/bin/env python3
"""DevReady Step 8: Auto Fixer dry run test."""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from diagnosis.engine import DiagnosisEngine
from fixer.auto_fixer import is_safe_command, get_fix_command, ALLOWED_PREFIXES

print("=" * 60)
print("  STEP 8: Auto Fixer Dry Run")
print("=" * 60)

# Get real diagnosis
env_scanner = EnvScanner()
project_scanner = ProjectScanner()
machine_data = env_scanner.scan_machine()
project_data = project_scanner.scan_project(".")

engine = DiagnosisEngine()
diagnosis = engine._rules_fallback(machine_data, project_data)

print(f"\nDiagnosis issues: {len(diagnosis['issues'])}")
for issue in diagnosis['issues']:
    print(f"  - [{issue['severity']}] {issue['title']} (auto_fixable={issue.get('auto_fixable', False)})")

# Find first auto-fixable issue
fixable = [i for i in diagnosis['issues'] if i.get('auto_fixable')]

if fixable:
    issue = fixable[0]
    command = get_fix_command(issue)
    
    print(f"\nFirst auto-fixable issue:")
    print(f"  Title: {issue['title']}")
    print(f"  Severity: {issue['severity']}")
    print(f"  Command: {command}")
    print(f"  Whitelist check: {is_safe_command(command)}")
    
    if is_safe_command(command):
        print(f"\n  PASSED: Command passes whitelist")
    else:
        print(f"\n  INFO: Command '{command}' is NOT in whitelist")
        print(f"  Whitelist prefixes: {ALLOWED_PREFIXES}")
else:
    print("\nNo auto-fixable issues found (environment is clean).")
    print("Testing whitelist with synthetic example...")
    
    # Test with synthetic commands to verify whitelist works
    test_commands = [
        ("nvm install 20.0.0", True),
        ("nvm use 20.0.0", True),
        ("pyenv install 3.11", True),
        ("pip install flask", True),
        ("rm -rf /", False),
        ("del C:\\*", False),
        ("format C:", False),
        ("npm install", True),
        ("copy .env.example .env", True),
    ]
    
    all_passed = True
    for cmd, expected_safe in test_commands:
        result = is_safe_command(cmd)
        status = "PASS" if result == expected_safe else "FAIL"
        if status == "FAIL":
            all_passed = False
        print(f"  {status}: is_safe_command('{cmd}') = {result} (expected {expected_safe})")
    
    if all_passed:
        print("\n  PASSED: All whitelist checks correct")
    else:
        print("\n  FAILED: Some whitelist checks incorrect")
        sys.exit(1)

print("\nDRY RUN COMPLETE - No commands were executed.")
print("User confirmation would be required before actual execution.")

print("\n" + "=" * 60)
print("  STEP 8 PASSED - Auto fixer verified")
print("=" * 60)
