#!/usr/bin/env python3
"""DevReady Step 7: Flask server verification."""

import sys
import os
import time
import json
import requests
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fixer.fix_server import start_background

print("=" * 60)
print("  STEP 7: Flask Server Test")
print("=" * 60)

# Start server in background
print("\nStarting Flask server in background...")
start_background()
time.sleep(3)

# Test /health
print("\n--- GET /health ---")
try:
    resp = requests.get("http://localhost:7337/health", timeout=5)
    print(f"Status: {resp.status_code}")
    health_data = resp.json()
    print(f"Response: {json.dumps(health_data, indent=2)}")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    assert health_data["status"] == "running", f"Expected 'running', got {health_data['status']}"
    print("PASSED: /health returns real status")
except Exception as e:
    print(f"FAILED: /health - {e}")
    sys.exit(1)

# Test /scan
print("\n--- GET /scan ---")
try:
    resp = requests.get("http://localhost:7337/scan", timeout=30)
    print(f"Status: {resp.status_code}")
    scan_data = resp.json()
    
    # Print key parts
    print(f"\nmachine_data.os.system: {scan_data.get('machine_data', {}).get('os', {}).get('system', 'MISSING')}")
    print(f"machine_data.python: {scan_data.get('machine_data', {}).get('python', 'MISSING')}")
    print(f"machine_data.node: {scan_data.get('machine_data', {}).get('node', 'MISSING')}")
    print(f"machine_data.system.ram_total_gb: {scan_data.get('machine_data', {}).get('system', {}).get('ram_total_gb', 'MISSING')}")
    print(f"project_data.project_type: {scan_data.get('project_data', {}).get('project_type', 'MISSING')}")
    print(f"health_score: {scan_data.get('health_score', 'MISSING')}")
    print(f"issues count: {len(scan_data.get('issues', []))}")
    print(f"summary: {scan_data.get('summary', 'MISSING')}")
    
    # Validate real data
    assert resp.status_code == 200
    assert "machine_data" in scan_data, "Response must have machine_data"
    assert "project_data" in scan_data, "Response must have project_data"
    assert "health_score" in scan_data, "Response must have health_score"
    assert "issues" in scan_data, "Response must have issues"
    assert scan_data["machine_data"]["os"]["system"] == "Windows", "Must show real OS"
    assert scan_data["machine_data"]["python"] != "", "Python version must not be empty"
    assert isinstance(scan_data["machine_data"]["system"]["ram_total_gb"], (int, float)), "RAM must be a number"
    
    print("\nPASSED: /scan returns real data")
except Exception as e:
    print(f"FAILED: /scan - {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("  STEP 7 PASSED - Flask server works with real data")
print("=" * 60)
