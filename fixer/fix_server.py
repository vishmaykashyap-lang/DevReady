"""Fix server - web server for fix operations."""

from flask import Flask, Response, request, jsonify
from flask_cors import CORS
import threading
import json
import socket
import subprocess
import sys
import os

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = Flask(__name__)
CORS(app, origins=["http://localhost", "http://127.0.0.1", "null", "file://"])

# Store latest scan result in memory
scan_cache = {"result": None}


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({"status": "running", "version": "1.0"})


@app.route('/scan', methods=['GET'])
def run_scan():
    """Run full scan and return results."""
    from scanner.env_scanner import EnvScanner
    from scanner.project_scanner import ProjectScanner
    from diagnosis.engine import DiagnosisEngine
    
    try:
        # Run scans
        env_scanner = EnvScanner()
        project_scanner = ProjectScanner()
        
        machine_data = env_scanner.scan_machine()
        project_data = project_scanner.scan_project('.')
        
        # Run real terminal health checks
        terminal_checks = env_scanner.run_health_checks()
        
        # Run diagnosis with real terminal output
        engine = DiagnosisEngine()
        diagnosis = engine.diagnose(machine_data, project_data, terminal_checks)
        
        # Build result
        result = {
            "machine_data": machine_data,
            "project_data": project_data,
            "terminal_checks": terminal_checks,
            "issues": diagnosis.get("issues", []),
            "health_score": diagnosis.get("health_score", 100),
            "summary": diagnosis.get("summary", "No issues detected")
        }
        
        # Cache result
        scan_cache["result"] = result
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/fix', methods=['POST'])
def fix_issue():
    """Fix an issue with streaming output via SSE."""
    from fixer.auto_fixer import is_safe_command, get_fix_command
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    # Build issue dict from request
    issue = {
        "id": data.get("issue_id", "unknown"),
        "title": data.get("title", "Unknown Issue"),
        "auto_fixable": True,
        "fix_mac": data.get("fix_mac", ""),
        "fix_linux": data.get("fix_linux", ""),
        "fix_windows": data.get("fix_windows", "")
    }
    
    # Get command for current OS
    command = get_fix_command(issue)
    
    # Validate command is safe
    if not is_safe_command(command):
        return jsonify({"error": f"Command not in whitelist: {command}"}), 403
    
    # Stream output as SSE
    def generate():
        try:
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
            
            # Stream each line
            for line in process.stdout:
                yield f"data: {line.rstrip()}\n\n"
            
            process.wait()
            
            # Send completion marker
            if process.returncode == 0:
                yield "data: __DONE_SUCCESS__\n\n"
            else:
                yield f"data: __DONE_FAILED__ (exit {process.returncode})\n\n"
                
        except Exception as e:
            yield f"data: ERROR: {str(e)}\n\n"
            yield "data: __DONE_FAILED__\n\n"
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


@app.route('/shutdown', methods=['POST'])
def shutdown():
    """Shutdown the server."""
    func = request.environ.get('werkzeug.server.shutdown')
    if func:
        func()
    return jsonify({"status": "shutting down"})


def find_free_port(start=7337):
    """Find a free port starting from start."""
    for port in range(start, start + 10):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(('localhost', port)) != 0:
                return port
    return start


def start_server():
    """Start the Flask server."""
    from pathlib import Path
    port = find_free_port(7337)
    # Save actual port so dashboard can find us
    Path(".devready").mkdir(exist_ok=True)
    Path(".devready/server_port.json").write_text(
        json.dumps({"port": port}), encoding="utf-8"
    )
    print(f"Starting DevReady Fix Server on port {port}")
    app.run(port=port, debug=False, threaded=True)
    return port


def start_background():
    """Start server in background thread."""
    thread = threading.Thread(target=start_server, daemon=True)
    thread.start()
    return thread


if __name__ == '__main__':
    start_server()
