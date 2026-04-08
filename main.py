#!/usr/bin/env python3
"""DevReady - A CLI tool that solves the 'works on my machine' problem."""

from scanner.env_scanner import EnvScanner
from scanner.project_scanner import ProjectScanner
from diagnosis.engine import DiagnosisEngine
from dna.generator import DNAGenerator
from dna.comparator import DNAComparator
from fixer.auto_fixer import auto_fix
from fixer.fix_server import start_background
import click
import json
import os
import sys
import time
import webbrowser
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

DEVREADY_DIR = Path(".devready")
LAST_SCAN_FILE = DEVREADY_DIR / "last_scan.json"


@click.group()
def cli():
    console.print(Panel(
        "[bold cyan]DevReady[/bold cyan] — Environment as Code",
        border_style="cyan"
    ))


@cli.command()
@click.option('--ci', is_flag=True,
              help='Exit code 1 if health score below 80')
def scan(ci):
    """Scan environment and open dashboard."""
    start_time = time.time()
    
    console.print("\n[bold]Starting environment scan...[/bold]\n")
    
    # Run scans
    env_scanner = EnvScanner()
    project_scanner = ProjectScanner()
    
    machine_data = env_scanner.scan_machine()
    project_data = project_scanner.scan_project()
    
    # Run real terminal health checks
    console.print("[dim]Running terminal health checks...[/dim]")
    terminal_checks = env_scanner.run_health_checks()
    
    failed_checks = [c for c in terminal_checks if not c.get("passed")]
    if failed_checks:
        console.print(f"[yellow]  {len(failed_checks)} check(s) returned errors[/yellow]")
    else:
        console.print(f"[green]  All {len(terminal_checks)} checks passed[/green]")
    
    # Run diagnosis — LLM gets real terminal output + errors
    engine = DiagnosisEngine()
    diagnosis_result = engine.diagnose(machine_data, project_data, terminal_checks)
    
    full_result = {
        "machine_data": machine_data,
        "project_data": project_data,
        "terminal_checks": terminal_checks,
        "issues": diagnosis_result["issues"],
        "health_score": diagnosis_result["health_score"],
        "summary": diagnosis_result.get("summary", ""),
        "scan_time": round(time.time() - start_time, 2)
    }
    
    # Save scan result
    DEVREADY_DIR.mkdir(exist_ok=True)
    with open(LAST_SCAN_FILE, "w", encoding="utf-8") as f:
        json.dump(full_result, f, indent=2)
    
    # Print health score with color
    score = full_result["health_score"]
    if score >= 80:
        color = "green"
    elif score >= 50:
        color = "yellow"
    else:
        color = "red"
    
    console.print(f"\n[bold {color}]Health Score: {score}/100[/bold {color}]")
    console.print(f"[dim]Scan completed in {full_result['scan_time']}s[/dim]")
    
    # Print issues table
    if full_result["issues"]:
        table = Table(title="Issues Found")
        table.add_column("Severity", style="bold")
        table.add_column("Title")
        table.add_column("Auto-Fix")
        
        for issue in full_result["issues"]:
            sev = issue["severity"]
            sev_color = {"critical": "red", "warning": "yellow", "info": "blue"}.get(sev, "white")
            table.add_row(
                f"[{sev_color}]{sev.upper()}[/{sev_color}]",
                issue["title"],
                "✅" if issue.get("auto_fixable") else "❌"
            )
        console.print(table)
    else:
        console.print("[green]No issues found! ✅[/green]")
    
    # Start Flask server in background thread
    start_background()
    time.sleep(1.5)
    
    # Read the actual port the server chose
    try:
        port_data = json.loads(
            Path(".devready/server_port.json").read_text(encoding="utf-8")
        )
        actual_port = port_data["port"]
    except Exception:
        actual_port = 7337
    
    # Inject scan data into dashboard.html and open in browser
    dashboard_path = Path("ui/dashboard.html")
    if dashboard_path.exists():
        dashboard_html = dashboard_path.read_text(encoding="utf-8")
        
        # Inject real data and real port into the head
        injected_html = dashboard_html.replace(
            '</head>',
            f'<script>'
            f'window.DEVREADY_DATA = {json.dumps(full_result)};'
            f'window.DEVREADY_PORT = {actual_port};'
            f'</script></head>'
        )
        
        temp_path = DEVREADY_DIR / "dashboard_live.html"
        temp_path.write_text(injected_html, encoding="utf-8")
        webbrowser.open(f"file://{temp_path.absolute()}")
        
        console.print(f"\n[cyan]Dashboard opened in browser (server port {actual_port})[/cyan]")
    
    # CI check
    if ci and score < 80:
        console.print("[red]CI check failed: health score below 80[/red]")
        sys.exit(1)


@cli.command()
def fix():
    """Fix issues from last scan."""
    if not LAST_SCAN_FILE.exists():
        console.print("[red]No scan found. Run: python main.py scan first[/red]")
        return
    
    with open(LAST_SCAN_FILE, encoding="utf-8") as f:
        last_scan = json.load(f)
    
    issues = last_scan["issues"]
    old_score = last_scan["health_score"]
    
    fixable = [i for i in issues if i.get("auto_fixable")]
    if not fixable:
        console.print("[yellow]No auto-fixable issues found[/yellow]")
        return
    
    console.print(f"\n[bold]{len(fixable)} issues can be auto-fixed[/bold]")
    
    # Show fixable issues in table
    table = Table(title="Fixable Issues")
    table.add_column("Issue")
    table.add_column("Command")
    for issue in fixable:
        cmd = issue.get("fix_windows", issue.get("fix_mac", issue.get("fix_linux", "N/A")))
        table.add_row(issue["title"], cmd)
    console.print(table)
    
    confirm = click.confirm("\nFix all issues?", default=False)
    if not confirm:
        return
    
    # Run fixes
    auto_fix(fixable)
    
    # Re-scan after fixes
    console.print("\n[bold]Re-scanning after fixes...[/bold]")
    env_scanner = EnvScanner()
    project_scanner = ProjectScanner()
    machine_data = env_scanner.scan_machine()
    project_data = project_scanner.scan_project()
    
    engine = DiagnosisEngine()
    new_diagnosis = engine._rules_fallback(machine_data, project_data)
    new_score = new_diagnosis["health_score"]
    
    score_color = "green" if new_score >= old_score else "red"
    console.print(f"\n[bold]Score: {old_score} → [{score_color}]{new_score}[/{score_color}] ✅[/bold]")


@cli.command()
def export():
    """Export environment DNA."""
    console.print("\n[bold]Capturing environment DNA...[/bold]")
    
    env_scanner = EnvScanner()
    project_scanner = ProjectScanner()
    machine_data = env_scanner.scan_machine()
    project_data = project_scanner.scan_project()
    
    generator = DNAGenerator()
    dna = generator.generate_dna(machine_data, project_data)
    
    console.print(f"\n[green]DNA Hash: {dna['dna_hash'][:16]}...[/green]")
    console.print("[dim]Commit .devready/dna.json to share with your team[/dim]")


@cli.command()
def setup():
    """Setup environment from team DNA."""
    dna_file = DEVREADY_DIR / "dna.json"
    if not dna_file.exists():
        console.print("[red]No team DNA found.[/red]")
        console.print("[dim]Ask your team lead to run: python main.py export[/dim]")
        return
    
    start_time = time.time()
    
    with open(dna_file, encoding="utf-8") as f:
        team_dna = json.load(f)
    
    console.print(f"\n[bold]Team DNA found — created by {team_dna.get('created_by', 'unknown')}[/bold]")
    
    # Compare environments
    env_scanner = EnvScanner()
    machine_data = env_scanner.scan_machine()
    
    comparator = DNAComparator()
    comparison = comparator.compare_dna(machine_data, team_dna)
    
    if not comparison["needs_setup"]:
        console.print("[green]Your environment matches team DNA perfectly ✅[/green]")
        return
    
    console.print(f"\n[yellow]Match: {comparison['match_percentage']}%[/yellow]")
    
    # Show mismatches in table
    table = Table(title="Environment Mismatches")
    table.add_column("Field")
    table.add_column("Expected")
    table.add_column("Actual")
    for m in comparison["mismatches"]:
        table.add_row(m["field"], str(m["expected"]), str(m["actual"]))
    console.print(table)
    
    # Build fix issues from mismatches
    fix_issues = []
    for mismatch in comparison["mismatches"]:
        field = mismatch["field"]
        expected = mismatch["expected"]
        actual = mismatch["actual"]
        
        # Determine fix command based on field
        if field == "node":
            fix_cmd = f"nvm install {expected} && nvm use {expected}"
        elif field == "python":
            fix_cmd = f"pyenv install {expected} && pyenv local {expected}"
        elif field == "docker":
            fix_cmd = "winget install Docker.DockerDesktop"
        else:
            fix_cmd = f"echo 'Please set {field} to {expected}'"
        
        fix_issues.append({
            "id": f"setup_{field}",
            "title": f"Fix {field} version",
            "severity": "critical",
            "auto_fixable": True,
            "fix_mac": fix_cmd,
            "fix_linux": fix_cmd,
            "fix_windows": fix_cmd
        })
    
    # Run fixes
    auto_fix(fix_issues)
    
    elapsed = round(time.time() - start_time, 1)
    console.print(f"\n[bold green]Environment ready in {elapsed}s ✅[/bold green]")


if __name__ == '__main__':
    cli()
