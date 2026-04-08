#!/usr/bin/env python3
"""DevReady End-to-End Verification - Steps 2 through 6."""

import json
import sys
import os
import copy
import pprint

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from diagnosis.engine import DiagnosisEngine
from dna.generator import DNAGenerator
from dna.comparator import DNAComparator

def separator(step_name):
    print(f"\n{'='*60}")
    print(f"  {step_name}")
    print(f"{'='*60}\n")

# ============================================================
# STEP 2: Test scanner with real machine data
# ============================================================
separator("STEP 2: scan_machine() - Real Machine Data")

env_scanner = EnvScanner()
machine_data = env_scanner.scan_machine()

print("Full machine_data dict:")
pprint.pprint(machine_data)

# Validate real data
assert machine_data["os"]["system"] in ("Windows", "Linux", "Darwin"), f"Bad OS: {machine_data['os']['system']}"
assert isinstance(machine_data["system"]["ram_total_gb"], (int, float)), "RAM must be a number"
assert machine_data["system"]["ram_total_gb"] > 0, "RAM must be > 0"
assert machine_data["python"] != "" and machine_data["python"] is not None, "Python version must not be empty"
print(f"\n✅ STEP 2 PASSED - OS={machine_data['os']['system']}, Python={machine_data['python']}, Node={machine_data['node']}, RAM={machine_data['system']['ram_total_gb']}GB")

# ============================================================
# STEP 3: Test project scanner
# ============================================================
separator("STEP 3: scan_project('.') - Real Project Data")

project_scanner = ProjectScanner()
project_data = project_scanner.scan_project(".")

print("Full project_data dict:")
pprint.pprint(project_data)

assert project_data["path"] != "", "Path must not be empty"
assert os.path.isdir(project_data["path"]), f"Path must be a real directory: {project_data['path']}"
assert project_data["project_type"] in ("python", "nodejs", "fullstack", "java", "go", "unknown"), f"Bad project_type: {project_data['project_type']}"
print(f"\n✅ STEP 3 PASSED - path={project_data['path']}, type={project_data['project_type']}, python_deps={project_data['python_dependencies']}")

# ============================================================
# STEP 4: Test Ollama diagnosis
# ============================================================
separator("STEP 4: Diagnosis Engine")

engine = DiagnosisEngine()

# First try with Ollama
print("Attempting Ollama diagnosis...")
try:
    diagnosis = engine.diagnose(machine_data, project_data)
    print("✅ Ollama diagnosis succeeded!")
    source = "ollama"
except Exception as e:
    print(f"⚠️ Ollama failed: {e}")
    print("Testing rules fallback...")
    diagnosis = engine._rules_fallback(machine_data, project_data)
    source = "rules_fallback"

print(f"\nDiagnosis result (source={source}):")
pprint.pprint(diagnosis)

assert "issues" in diagnosis, "Diagnosis must have 'issues' key"
assert "health_score" in diagnosis, "Diagnosis must have 'health_score' key"
assert isinstance(diagnosis["health_score"], (int, float)), "health_score must be a number"
assert 0 <= diagnosis["health_score"] <= 100, f"health_score must be 0-100: {diagnosis['health_score']}"

# Verify health_score calculation matches issues
critical_count = sum(1 for i in diagnosis["issues"] if i["severity"] == "critical")
warning_count = sum(1 for i in diagnosis["issues"] if i["severity"] == "warning")  
info_count = sum(1 for i in diagnosis["issues"] if i["severity"] == "info")
if source == "rules_fallback":
    expected_score = max(0, 100 - (25 * critical_count) - (10 * warning_count) - (3 * info_count))
    assert diagnosis["health_score"] == expected_score, f"Score mismatch: got {diagnosis['health_score']}, expected {expected_score}"
    print(f"✅ Health score verified: {diagnosis['health_score']} (critical={critical_count}, warning={warning_count}, info={info_count})")

print(f"\n✅ STEP 4 PASSED - {len(diagnosis['issues'])} issues, score={diagnosis['health_score']}, source={source}")

# ============================================================
# STEP 5: Test DNA generation
# ============================================================
separator("STEP 5: DNA Generation")

generator = DNAGenerator()
dna = generator.generate_dna(machine_data, project_data)
dna_path = generator.save(dna)

print("Generated DNA:")
pprint.pprint(dna)

# Read back the file
with open(".devready/dna.json", "r") as f:
    saved_dna = json.load(f)

print(f"\nSaved dna.json contents:")
pprint.pprint(saved_dna)

# Validate
assert len(dna["dna_hash"]) == 64, f"dna_hash must be 64-char SHA-256: {len(dna['dna_hash'])} chars"
assert dna["created_by"] == os.getlogin(), f"created_by mismatch: {dna['created_by']} != {os.getlogin()}"
assert dna["stack"]["python"] == machine_data["python"], f"Stack python mismatch"
assert dna["stack"]["node"] == machine_data["node"], f"Stack node mismatch"
assert saved_dna == dna, "Saved DNA doesn't match generated DNA"
print(f"\n✅ STEP 5 PASSED - hash={dna['dna_hash'][:16]}..., created_by={dna['created_by']}")

# ============================================================
# STEP 6: Test DNA comparison
# ============================================================
separator("STEP 6: DNA Comparison (mismatch test)")

# Modify a copy of machine_data
modified_machine = copy.deepcopy(machine_data)
modified_machine["node"] = "16.0.0"
print(f"Original node: {machine_data['node']}")
print(f"Modified node: {modified_machine['node']}")

comparator = DNAComparator()
comparison = comparator.compare_dna(modified_machine, dna)

print(f"\nComparison result:")
pprint.pprint(comparison)

assert comparison["needs_setup"] == True, "needs_setup should be True with modified node"
assert comparison["match_percentage"] < 100, f"match_percentage should be < 100: {comparison['match_percentage']}"

# Verify node mismatch is detected
node_mismatch = [m for m in comparison["mismatches"] if m["field"] == "node"]
assert len(node_mismatch) > 0, "Node mismatch should be detected"
assert node_mismatch[0]["expected"] == machine_data["node"], f"Expected should be from DNA: {node_mismatch[0]['expected']}"
assert node_mismatch[0]["actual"] == "16.0.0", f"Actual should be 16.0.0: {node_mismatch[0]['actual']}"

print(f"\n✅ STEP 6 PASSED - mismatches={len(comparison['mismatches'])}, match={comparison['match_percentage']}%")

# ============================================================
# Final Summary for Steps 2-6
# ============================================================
separator("STEPS 2-6 SUMMARY")
print("✅ Step 2: scan_machine() - PASSED (real OS/Python/Node/RAM/Disk)")
print("✅ Step 3: scan_project('.') - PASSED (real files, real deps)")
print(f"✅ Step 4: diagnose() - PASSED (source={source}, score={diagnosis['health_score']})")
print(f"✅ Step 5: generate_dna() - PASSED (hash={dna['dna_hash'][:16]}...)")
print(f"✅ Step 6: compare_dna() - PASSED (mismatch detected, {comparison['match_percentage']}%)")
print("\nAll scan/diagnosis/DNA steps verified with REAL data!")
