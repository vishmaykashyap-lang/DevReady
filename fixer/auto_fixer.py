"""Auto fixer - automatically fixes detected issues with strict whitelisting."""

import subprocess
import platform
from rich.live import Live
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# Strict whitelist of allowed commands
ALLOWED_PREFIXES = [
    "nvm install",
    "nvm use",
    "pyenv install",
    "pyenv local",
    "npm install",
    "pip install",
    "cp .env.example .env",
    "copy .env.example .env"
]


def is_safe_command(command):
    """Check if command is in the whitelist."""
    return any(command.strip().startswith(p) for p in ALLOWED_PREFIXES)


def get_fix_command(issue):
    """Get the appropriate fix command for the OS."""
    os_type = platform.system()
    if os_type == "Darwin":
        return issue.get("fix_mac", "")
    elif os_type == "Linux":
        return issue.get("fix_linux", "")
    else:
        return issue.get("fix_windows", "")


def run_fix(command):
    """Run a fix command with live streaming output."""
    output_lines = []
    success = False
    
    console = Console()
    
    # Create initial content for Live display
    initial_content = Text("Running fix...\n", style="dim")
    
    with Live(Panel(initial_content, title="[dim]Fix Output[/dim]", border_style="dim"), 
              refresh_per_second=4, console=console) as live:
        
        try:
            # Start the process
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                shell=True,
                bufsize=1,
                encoding='utf-8',
                errors='replace'
            )
            
            # Stream output line by line
            for line in process.stdout:
                line = line.rstrip()
                output_lines.append(line)
                
                # Update live display with all output so far
                content = Text("\n".join(output_lines[-20:]), style="dim")  # Show last 20 lines
                live.update(Panel(
                    content, 
                    title="[dim]Running fix...[/dim]", 
                    border_style="dim",
                    subtitle=f"[dim]{command[:50]}...[/dim]"
                ))
            
            # Wait for process to complete
            process.wait()
            
            # Check return code
            if process.returncode == 0:
                success = True
                live.update(Panel(
                    Text("\n".join(output_lines[-20:]), style="green"),
                    title="[green]✅ Fix completed[/green]",
                    border_style="green"
                ))
            else:
                live.update(Panel(
                    Text("\n".join(output_lines[-20:]), style="red"),
                    title=f"[red]❌ Fix failed (exit {process.returncode})[/red]",
                    border_style="red"
                ))
                
        except Exception as e:
            output_lines.append(f"Error: {str(e)}")
            live.update(Panel(
                Text("\n".join(output_lines), style="red"),
                title="[red]❌ Exception occurred[/red]",
                border_style="red"
            ))
    
    return {
        "success": success,
        "output": "\n".join(output_lines)
    }


def auto_fix(issues):
    """Auto-fix all fixable issues."""
    results = []
    console = Console()
    
    # Filter for auto-fixable issues only
    fixable = [i for i in issues if i.get("auto_fixable") == True]
    
    if not fixable:
        console.print("[yellow]No auto-fixable issues found[/yellow]")
        return []
    
    console.print(f"[cyan]Found {len(fixable)} auto-fixable issues[/cyan]")
    
    for issue in fixable:
        command = get_fix_command(issue)
        
        # Check if command is safe
        if not is_safe_command(command):
            console.print(f"\n[red]🚫 BLOCKED unsafe command: {command}[/red]")
            results.append({
                "issue_id": issue.get("id", "unknown"),
                "title": issue.get("title", "Unknown"),
                "success": False,
                "output": "Blocked: command not in whitelist"
            })
            continue
        
        console.print(f"\n[bold cyan]🔧 Fixing: {issue.get('title', 'Unknown')}[/bold cyan]")
        console.print(f"[dim]Command: {command}[/dim]\n")
        
        # Run the fix
        fix_result = run_fix(command)
        
        results.append({
            "issue_id": issue.get("id", "unknown"),
            "title": issue.get("title", "Unknown"),
            "success": fix_result["success"],
            "output": fix_result["output"]
        })
        
        if fix_result["success"]:
            console.print(f"\n[green]✅ Fixed: {issue.get('title', 'Unknown')}[/green]")
        else:
            console.print(f"\n[red]❌ Failed: {issue.get('title', 'Unknown')}[/red]")
    
    return results


class AutoFixer:
    """Legacy AutoFixer class - delegates to new functions."""
    
    def __init__(self, console=None):
        self.console = console or Console()
        self.fixed = []
        self.failed = []
    
    def fix(self, issue, project_path="."):
        """Fix a single issue (legacy method)."""
        if not issue.get("auto_fixable"):
            return {"fixed": False, "reason": "Not auto-fixable"}
        
        command = get_fix_command(issue)
        
        if not is_safe_command(command):
            return {"fixed": False, "reason": f"Command not in whitelist: {command}"}
        
        result = run_fix(command)
        return {"fixed": result["success"], "output": result["output"]}
    
    def fix_all(self, issues, project_path=".", dry_run=False):
        """Fix all issues (legacy method)."""
        if dry_run:
            return [{"issue": i, "would_fix": i.get("auto_fixable")} for i in issues]
        
        return auto_fix(issues)
