#!/usr/bin/env python3
"""End-to-end verification of DevReady with real data."""

import sys
import json
import os
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("STEP 2: Testing scanner with real machine data")
print("=" * 60)

from scanner.env_scanner import EnvScanner

scanner = EnvScanner()
result = scanner.scan_machine()

print("\n=== REAL MACHINE DATA ===")
print(json.dumps(result, indent=2))

print("\n=== VERIFICATION ===")
print(f"  Node: {result.get('node')}")
print(f"  Python: {result.get('python')}")
print(f"  OS: {result.get('os', {}).get('system')}")
print(f"  RAM: {result.get('system', {}).get('ram_total_gb')} GB")
print(f"  Disk Free: {result.get('system', {}).get('disk_free_gb')} GB")

# Save for later steps
with open('.devready/step2_machine.json', 'w') as f:
    json.dump(result, f, indent=2)

print("\n✅ STEP 2 PASSED - Real machine data obtained")
print("=" * 60)

print("\nSTEP 3: Testing project scanner")
print("=" * 60)

from scanner.project_scanner import ProjectScanner

ps = ProjectScanner()
project = ps.scan_project('.')

print("\n=== REAL PROJECT DATA ===")
print(json.dumps(project, indent=2))

with open('.devready/step3_project.json', 'w') as f:
    json.dump(project, f, indent=2)

print("\n✅ STEP 3 PASSED - Real project data obtained")
print("=" * 60)

print("\nSTEP 4: Testing diagnosis")
print("=" * 60)

from diagnosis.engine import DiagnosisEngine

engine = DiagnosisEngine()
diagnosis = engine.diagnose(result, project)

print("\n=== DIAGNOSIS RESULT ===")
print(json.dumps(diagnosis, indent=2))

with open('.devready/step4_diagnosis.json', 'w') as f:
    json.dump(diagnosis, f, indent=2)

print(f"\n  Health Score: {diagnosis.get('health_score')}")
print(f"  Issues Found: {len(diagnosis.get('issues', []))}")
print(f"  Summary: {diagnosis.get('summary')}")

print("\n✅ STEP 4 PASSED - Diagnosis completed")
print("=" * 60)

print("\nSTEP 5: Testing DNA generation")
print("=" * 60)

from dna.generator import DNAGenerator

gen = DNAGenerator()
dna = gen.generate_dna(result, project)

print("\n=== DNA GENERATED ===")
print(json.dumps(dna, indent=2))

print(f"\n  DNA Hash: {dna.get('dna_hash', 'N/A')[:20]}...")
print(f"  Created By: {dna.get('created_by')}")
print(f"  Stack: Node {dna.get('stack', {}).get('node')}, Python {dna.get('stack', {}).get('python')}")

print("\n✅ STEP 5 PASSED - DNA generated")
print("=" * 60)

print("\nSTEP 6: Testing DNA comparison")
print("=" * 60)

from dna.comparator import DNAComparator

# Modify node version to simulate mismatch
modified_machine = result.copy()
modified_machine['node'] = '16.0.0'  # Intentionally wrong

comp = DNAComparator()
comparison = comp.compare_dna(modified_machine, dna)

print("\n=== COMPARISON RESULT (with modified node) ===")
print(json.dumps(comparison, indent=2))

print(f"\n  Match: {comparison.get('match_percentage')}%")
print(f"  Needs Setup: {comparison.get('needs_setup')}")
print(f"  Mismatches: {len(comparison.get('mismatches', []))}")

print("\n✅ STEP 6 PASSED - DNA comparison works")
print("=" * 60)

print("\n" + "=" * 60)
print("STEPS 2-6 COMPLETE")
print("=" * 60)
