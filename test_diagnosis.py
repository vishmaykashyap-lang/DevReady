#!/usr/bin/env python3
"""Test script for DevReady diagnosis engine."""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
import json
import sys
sys.path.insert(0, '.')

from diagnosis.engine import DiagnosisEngine

console = Console()


def test_ollama_path():
    """Test diagnosis with Ollama (if available)."""
    console.print("\n[bold cyan]🤖 TEST 1: Ollama AI Path[/bold cyan]\n")
    
    # Mock data with a version mismatch to trigger an issue
    machine_data = {
        "os": {"system": "Windows", "platform": "win32", "release": "10", "machine": "AMD64"},
        "system": {"ram_total_gb": 16, "ram_available_gb": 8, "disk_total_gb": 512, "disk_free_gb": 200},
        "node": "18.17.0",
        "python": "3.10.11",
        "java": "not_installed",
        "docker": "not_installed",
        "git": "2.42.0",
        "go": "not_installed",
        "tools": {"npm": True, "yarn": False, "pnpm": False, "pip": True}
    }
    
    project_data = {
        "path": "C:\\test_project",
        "project_type": "nodejs",
        "framework": "Next.js",
        "required_node": "20.0.0",  # MISMATCH!
        "required_python": None,
        "node_dependencies": {"dependencies": ["next", "react"], "devDependencies": ["eslint"]},
        "python_dependencies": None,
        "has_docker": True,  # Docker required but not installed
        "env_example_vars": ["DATABASE_URL", "API_KEY", "SECRET"],
        "env_vars": ["DATABASE_URL"],  # Missing 2 vars
        "missing_env_vars": ["API_KEY", "SECRET"]
    }
    
    engine = DiagnosisEngine()
    result = engine.diagnose(machine_data, project_data)
    
    # Display result
    display_result(result, "Ollama AI")
    
    return result


def test_fallback_path():
    """Test diagnosis with fallback rules (simulate Ollama failure)."""
    console.print("\n[bold cyan]📋 TEST 2: Fallback Rules Path[/bold cyan]\n")
    
    # Same mock data
    machine_data = {
        "os": {"system": "Windows", "platform": "win32", "release": "10", "machine": "AMD64"},
        "system": {"ram_total_gb": 16, "ram_available_gb": 8, "disk_total_gb": 512, "disk_free_gb": 200},
        "node": "18.17.0",
        "python": "3.10.11",
        "java": "not_installed",
        "docker": "not_installed",
        "git": "2.42.0",
        "go": "not_installed",
        "tools": {"npm": True, "yarn": False, "pnpm": False, "pip": True}
    }
    
    project_data = {
        "path": "C:\\test_project",
        "project_type": "nodejs",
        "framework": "Next.js",
        "required_node": "20.0.0",  # MISMATCH!
        "required_python": None,
        "node_dependencies": {"dependencies": ["next", "react"], "devDependencies": ["eslint"]},
        "python_dependencies": None,
        "has_docker": True,  # Docker required but not installed
        "env_example_vars": ["DATABASE_URL", "API_KEY", "SECRET"],
        "env_vars": ["DATABASE_URL"],
        "missing_env_vars": ["API_KEY", "SECRET"]
    }
    
    # Force fallback by using invalid model
    engine = DiagnosisEngine(model="nonexistent_model_12345")
    result = engine.diagnose(machine_data, project_data)
    
    # Display result
    display_result(result, "Fallback Rules")
    
    return result


def test_perfect_environment():
    """Test with perfect environment (no issues)."""
    console.print("\n[bold cyan]✅ TEST 3: Perfect Environment[/bold cyan]\n")
    
    machine_data = {
        "os": {"system": "Windows", "platform": "win32", "release": "10", "machine": "AMD64"},
        "system": {"ram_total_gb": 16, "ram_available_gb": 8, "disk_total_gb": 512, "disk_free_gb": 200},
        "node": "20.0.0",
        "python": "3.10.11",
        "java": "not_installed",
        "docker": "24.0.0",
        "git": "2.42.0",
        "go": "not_installed",
        "tools": {"npm": True, "yarn": False, "pnpm": False, "pip": True}
    }
    
    project_data = {
        "path": "C:\\test_project",
        "project_type": "nodejs",
        "framework": "Next.js",
        "required_node": "20.0.0",  # MATCHES!
        "required_python": None,
        "node_dependencies": {"dependencies": ["next", "react"], "devDependencies": ["eslint"]},
        "python_dependencies": None,
        "has_docker": True,
        "env_example_vars": ["DATABASE_URL"],
        "env_vars": ["DATABASE_URL"],  # All set!
        "missing_env_vars": []  # No missing vars
    }
    
    engine = DiagnosisEngine(model="nonexistent_model_12345")  # Force fallback
    result = engine.diagnose(machine_data, project_data)
    
    display_result(result, "Perfect Env (Fallback)")
    
    return result


def display_result(result, test_name):
    """Display diagnosis result in Rich format."""
    
    # Health score panel
    score = result.get("health_score", 0)
    if score == 100:
        color = "green"
        emoji = "✅"
    elif score >= 75:
        color = "yellow"
        emoji = "⚠️"
    elif score >= 50:
        color = "orange"
        emoji = "⚠️"
    else:
        color = "red"
        emoji = "❌"
    
    console.print(Panel(
        f"[bold {color}]{emoji} Health Score: {score}/100[/bold {color}]\n"
        f"[dim]{result.get('summary', 'No summary available')}[/dim]",
        title=f"[bold]{test_name} Result[/bold]",
        border_style=color
    ))
    
    # Issues table
    issues = result.get("issues", [])
    if issues:
        table = Table(
            title=f"[bold]Found {len(issues)} Issues[/bold]",
            box=box.ROUNDED,
            show_header=True
        )
        table.add_column("Severity", style="bold")
        table.add_column("Title")
        table.add_column("Auto-Fixable")
        
        for issue in issues:
            sev_color = {"critical": "red", "warning": "yellow", "info": "blue"}.get(
                issue.get("severity"), "white"
            )
            auto_fix = "✅ Yes" if issue.get("auto_fixable") else "❌ No"
            table.add_row(
                f"[{sev_color}]{issue.get('severity', 'unknown').upper()}[/{sev_color}]",
                issue.get("title", "Untitled"),
                auto_fix
            )
        
        console.print(table)
        
        # Detailed issues
        for issue in issues:
            console.print(Panel(
                issue.get("description", "No description"),
                title=f"[bold]{issue.get('title')}[/bold]",
                subtitle=f"Fix (Windows): [dim]{issue.get('fix_windows', 'N/A')}[/dim]"
            ))
    else:
        console.print("[bold green]No issues found![/bold green]")
    
    # Raw JSON (collapsed)
    console.print("\n[dim]Raw result:[/dim]")
    console.print(json.dumps(result, indent=2))


def verify_health_score():
    """Verify health score calculation logic."""
    console.print("\n[bold cyan]🧮 TEST 4: Health Score Verification[/bold cyan]\n")
    
    test_cases = [
        {"issues": [], "expected": 100, "name": "No issues"},
        {"issues": [{"severity": "critical"}], "expected": 75, "name": "1 critical"},
        {"issues": [{"severity": "warning"}], "expected": 90, "name": "1 warning"},
        {"issues": [{"severity": "info"}], "expected": 97, "name": "1 info"},
        {"issues": [{"severity": "critical"}, {"severity": "warning"}], "expected": 65, "name": "1 critical + 1 warning"},
        {"issues": [{"severity": "critical"}] * 4, "expected": 0, "name": "4 criticals (min 0)"},
    ]
    
    for case in test_cases:
        critical = sum(1 for i in case["issues"] if i["severity"] == "critical")
        warning = sum(1 for i in case["issues"] if i["severity"] == "warning")
        info = sum(1 for i in case["issues"] if i["severity"] == "info")
        
        calculated = max(0, 100 - (25 * critical) - (10 * warning) - (3 * info))
        status = "✅" if calculated == case["expected"] else "❌"
        
        console.print(f"{status} {case['name']}: calculated={calculated}, expected={case['expected']}")


def main():
    """Run all tests."""
    console.print("[bold white]╔════════════════════════════════════════════════╗[/bold white]")
    console.print("[bold white]║     DevReady Diagnosis Engine Tests           ║[/bold white]")
    console.print("[bold white]╚════════════════════════════════════════════════╝[/bold white]")
    
    try:
        # Test 1: Ollama path (may fall back if Ollama not running)
        result1 = test_ollama_path()
        
        # Test 2: Fallback path (forced)
        result2 = test_fallback_path()
        
        # Test 3: Perfect environment
        result3 = test_perfect_environment()
        
        # Test 4: Verify health score math
        verify_health_score()
        
        # Summary
        console.print("\n[bold cyan]═══════════════════════════════════════════════════[/bold cyan]")
        console.print("[bold green]✅ All tests completed![/bold green]")
        console.print("[bold cyan]═══════════════════════════════════════════════════[/bold cyan]")
        
        # Final verification checklist
        console.print("\n[bold]Verification Checklist:[/bold]")
        checks = [
            ("Ollama path returned dict", isinstance(result1, dict)),
            ("Fallback path returned dict", isinstance(result2, dict)),
            ("Health score is integer", isinstance(result1.get("health_score"), int)),
            ("Issues is a list", isinstance(result1.get("issues"), list)),
            ("Summary is string", isinstance(result1.get("summary"), str)),
            ("Fallback has issues", len(result2.get("issues", [])) > 0),
            ("Perfect env has 100 score", result3.get("health_score") == 100),
        ]
        
        for name, passed in checks:
            status = "✅" if passed else "❌"
            console.print(f"  {status} {name}")
        
        all_passed = all(c[1] for c in checks)
        if all_passed:
            console.print("\n[bold green]🎉 All verifications passed![/bold green]")
        else:
            console.print("\n[bold red]⚠️ Some verifications failed[/bold red]")
        
    except Exception as e:
        console.print(f"\n[bold red]❌ Test failed with error: {e}[/bold red]")
        import traceback
        console.print(traceback.format_exc())


if __name__ == "__main__":
    main()
