#!/usr/bin/env python3
"""Test DNA generator and comparator."""

import json
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from dna.generator import DNAGenerator
from dna.comparator import DNAComparator

console = Console()


def test_generator():
    """Test DNA generator with real data."""
    console.print("\n[bold cyan]🧬 TEST 1: DNA Generator[/bold cyan]\n")
    
    # Real scan
    env_scanner = EnvScanner()
    project_scanner = ProjectScanner()
    
    machine_data = env_scanner.scan_machine()
    project_data = project_scanner.scan_project('.')
    
    # Generate DNA
    generator = DNAGenerator()
    dna = generator.generate_dna(machine_data, project_data)
    
    # Verify fields
    console.print("[bold]DNA Fields:[/bold]")
    console.print(f"  devready_version: {dna.get('devready_version')}")
    console.print(f"  created: {dna.get('created')}")
    console.print(f"  created_by: {dna.get('created_by')}")
    console.print(f"  stack.node: {dna.get('stack', {}).get('node')}")
    console.print(f"  stack.python: {dna.get('stack', {}).get('python')}")
    console.print(f"  stack.docker: {dna.get('stack', {}).get('docker')}")
    console.print(f"  project_type: {dna.get('project_type')}")
    console.print(f"  framework: {dna.get('framework')}")
    console.print(f"  dep_hash: {dna.get('dep_hash')}")
    console.print(f"  dna_hash: {dna.get('dna_hash', '')[:20]}...")
    
    # Verify dna_hash exists and is 64 chars (SHA-256 hex)
    assert 'dna_hash' in dna, "Missing dna_hash"
    assert len(dna['dna_hash']) == 64, f"dna_hash wrong length: {len(dna['dna_hash'])}"
    
    console.print("\n[bold green]✅ DNA Generator test passed![/bold green]")
    return dna


def test_comparator_match():
    """Test comparator when DNA matches machine."""
    console.print("\n[bold cyan]🧬 TEST 2: DNA Comparator (Match)[/bold cyan]\n")
    
    # Get real machine data
    env_scanner = EnvScanner()
    machine_data = env_scanner.scan_machine()
    
    # Use current DNA file
    with open('.devready/dna.json') as f:
        team_dna = json.load(f)
    
    # Compare
    comparator = DNAComparator()
    result = comparator.compare_dna(machine_data, team_dna)
    
    console.print(f"[bold]Match Percentage:[/] {result.get('match_percentage')}%")
    console.print(f"[bold]Needs Setup:[/] {result.get('needs_setup')}")
    console.print(f"[bold]Mismatches:[/] {len(result.get('mismatches', []))}")
    
    for m in result.get('mismatches', []):
        console.print(f"  - {m.get('field')}: expected={m.get('expected')}, actual={m.get('actual')}")
    
    if result.get('match_percentage') == 100:
        console.print("\n[bold green]✅ Environments match perfectly![/bold green]")
    else:
        console.print(f"\n[bold yellow]⚠️ {100 - result.get('match_percentage')}% mismatch[/bold yellow]")
    
    return result


def test_comparator_mismatch():
    """Test comparator with intentional mismatch."""
    console.print("\n[bold cyan]🧬 TEST 3: DNA Comparator (Intentional Mismatch)[/bold cyan]\n")
    
    # Get real machine data
    env_scanner = EnvScanner()
    machine_data = env_scanner.scan_machine()
    
    # Create fake team DNA with wrong versions
    fake_team_dna = {
        "devready_version": "1.0",
        "created": "2026-04-09",
        "created_by": "teammate",
        "stack": {
            "node": "99.99.99",  # WRONG!
            "python": "3.12.0",   # WRONG!
            "docker": "not_installed"  # WRONG!
        },
        "required_env_vars": ["DATABASE_URL", "API_KEY", "SECRET_KEY"],
        "project_type": "nodejs",
        "framework": "Next.js",
        "dep_hash": "fakehash123",
        "dna_hash": "fakednahash1234567890123456789012345678901234567890123456789012"
    }
    
    # Compare
    comparator = DNAComparator()
    result = comparator.compare_dna(machine_data, fake_team_dna)
    
    # Display in table
    table = Table(
        title="[bold red]Intentional Mismatch Test Results[/bold red]",
        box=box.ROUNDED,
        show_header=True
    )
    table.add_column("Field", style="dim")
    table.add_column("Expected (Team)", style="yellow")
    table.add_column("Actual (Your Machine)", style="green")
    table.add_column("Severity")
    
    for m in result.get('mismatches', []):
        table.add_row(
            m.get('field', ''),
            str(m.get('expected', '')),
            str(m.get('actual', '')),
            f"[red]{m.get('severity')}[/red]"
        )
    
    console.print(table)
    console.print(f"\n[bold]Match Percentage:[/] {result.get('match_percentage')}%")
    console.print(f"[bold]Needs Setup:[/] {result.get('needs_setup')}")
    
    # Verify mismatch detection worked
    assert result.get('needs_setup') == True, "Should need setup"
    assert result.get('match_percentage') < 100, "Should not be 100%"
    assert len(result.get('mismatches', [])) >= 3, "Should detect at least 3 mismatches"
    
    console.print("\n[bold green]✅ Comparator correctly detected mismatches![/bold green]")
    return result


def main():
    """Run all tests."""
    console.print("[bold white]╔════════════════════════════════════════════════╗[/bold white]")
    console.print("[bold white]║         DevReady DNA System Tests              ║[/bold white]")
    console.print("[bold white]╚════════════════════════════════════════════════╝[/bold white]")
    
    # Test 1: Generator
    dna = test_generator()
    
    # Test 2: Comparator (match)
    match_result = test_comparator_match()
    
    # Test 3: Comparator (mismatch)
    mismatch_result = test_comparator_mismatch()
    
    # Summary
    console.print("\n[bold cyan]═══════════════════════════════════════════════════[/bold cyan]")
    console.print("[bold green]✅ All DNA tests completed![/bold green]")
    console.print("[bold cyan]═══════════════════════════════════════════════════[/bold cyan]")
    
    # Verify dna.json content
    console.print("\n[bold]📄 Current .devready/dna.json content:[/bold]")
    with open('.devready/dna.json') as f:
        content = json.load(f)
        console.print(json.dumps(content, indent=2))


if __name__ == "__main__":
    main()
