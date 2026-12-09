import os
import time
import socket
import threading
import subprocess
import psutil
from typing import Dict, List, Any, Optional
from app.core.logger import logger


class ProcessManager:
    """Manages asynchronous background dev server processes, terminal log buffers,
    and process/port inspection.
    """

    def __init__(self):
        self._processes: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def start_server(self, name: str, command: str, cwd: str, port: Optional[int] = None) -> Dict[str, Any]:
        """Spawns a development server background process."""
        server_id = f"proc-{name.lower().replace(' ', '-')}"

        with self._lock:
            if server_id in self._processes:
                existing_proc = self._processes[server_id].get("popen")
                if existing_proc and existing_proc.poll() is None:
                    # Check if port is expected but closed
                    is_port_active = True
                    if port:
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(0.3)
                        is_port_active = (sock.connect_ex(('127.0.0.1', port)) == 0)
                        sock.close()

                    if is_port_active:
                        return {
                            "success": True,
                            "server_id": server_id,
                            "name": name,
                            "status": "running",
                            "pid": existing_proc.pid,
                            "message": f"Dev server '{name}' is already running (PID: {existing_proc.pid})."
                        }
                    else:
                        # Stale process: terminate it so fresh instance can be launched
                        try:
                            if os.name == 'nt':
                                subprocess.run(["taskkill", "/F", "/T", "/PID", str(existing_proc.pid)], shell=False, capture_output=True)
                            else:
                                existing_proc.terminate()
                        except Exception:
                            pass

        try:
            cwd_abs = os.path.abspath(cwd)
            exec_cmd = command
            if os.name == 'nt' and command.startswith('npm '):
                exec_cmd = command.replace('npm ', 'npm.cmd ', 1)

            logger.info("Starting dev server '%s' in '%s'", name, cwd_abs)

            # Spawn process non-blocking with piped output streams
            popen_proc = subprocess.Popen(
                exec_cmd,
                shell=True,
                cwd=cwd_abs,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
            )

            log_lines: List[str] = []
            
            proc_record = {
                "server_id": server_id,
                "name": name,
                "command": command,
                "cwd": cwd_abs,
                "port": port,
                "pid": popen_proc.pid,
                "popen": popen_proc,
                "start_time": time.time(),
                "logs": log_lines,
                "status": "running"
            }

            with self._lock:
                self._processes[server_id] = proc_record

            # Launch background thread to capture stdout/stderr non-blockingly
            def capture_output(stream, label):
                for line in iter(stream.readline, ''):
                    if not line:
                        break
                    formatted_line = f"[{label}] {line.rstrip()}"
                    with self._lock:
                        log_lines.append(formatted_line)
                        if len(log_lines) > 1000:
                            log_lines.pop(0)

            threading.Thread(target=capture_output, args=(popen_proc.stdout, "OUT"), daemon=True).start()
            threading.Thread(target=capture_output, args=(popen_proc.stderr, "ERR"), daemon=True).start()

            return {
                "success": True,
                "server_id": server_id,
                "name": name,
                "status": "running",
                "pid": popen_proc.pid,
                "command": command,
                "message": f"Successfully spawned dev server '{name}' (PID {popen_proc.pid})."
            }

        except Exception as e:
            logger.error("Failed to start dev server '%s' (%s)", name, type(e).__name__)
            return {
                "success": False,
                "server_id": server_id,
                "name": name,
                "status": "failed",
                "error": str(e),
                "message": f"Failed to start dev server '{name}': {str(e)}"
            }

    def stop_server(self, identifier: str) -> Dict[str, Any]:
        """Stops a running dev server process."""
        ident_lower = identifier.lower()
        target_id = None
        target_record = None

        with self._lock:
            for s_id, record in self._processes.items():
                if s_id.lower() == ident_lower or record["name"].lower() == ident_lower:
                    target_id = s_id
                    target_record = record
                    break

        if not target_record:
            return {
                "success": False,
                "message": f"No active dev server found matching '{identifier}'."
            }

        popen_proc: Optional[subprocess.Popen] = target_record.get("popen")
        if popen_proc:
            try:
                if os.name == 'nt':
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(popen_proc.pid)], shell=False, capture_output=True)
                else:
                    popen_proc.terminate()
            except Exception as e:
                logger.warning("Error terminating managed PID %s (%s)", popen_proc.pid, type(e).__name__)

        with self._lock:
            target_record["status"] = "stopped"

        return {
            "success": True,
            "server_id": target_id,
            "name": target_record["name"],
            "message": f"Dev server '{target_record['name']}' stopped successfully."
        }

    def get_server_logs(self, identifier: str, max_lines: int = 100) -> Dict[str, Any]:
        """Fetches output log lines for a specific dev server."""
        ident_lower = identifier.lower()
        target_record = None

        with self._lock:
            for s_id, record in self._processes.items():
                if s_id.lower() == ident_lower or record["name"].lower() == ident_lower:
                    target_record = record
                    break

        if not target_record:
            return {
                "success": False,
                "message": f"No process record found for '{identifier}'.",
                "logs": ""
            }

        with self._lock:
            logs_slice = target_record["logs"][-max_lines:]
            logs_text = "\n".join(logs_slice)

        popen_proc = target_record.get("popen")
        current_status = target_record.get("status", "unknown")
        if popen_proc and popen_proc.poll() is not None:
            current_status = f"exited (code {popen_proc.poll()})"

        return {
            "success": True,
            "server_id": target_record["server_id"],
            "name": target_record["name"],
            "status": current_status,
            "pid": target_record.get("pid"),
            "log_lines_count": len(logs_slice),
            "logs": logs_text
        }

    def list_running_servers(self) -> List[Dict[str, Any]]:
        """Lists managed dev server processes and their status."""
        result = []
        with self._lock:
            for s_id, record in self._processes.items():
                popen_proc = record.get("popen")
                status = record.get("status")
                if popen_proc:
                    exit_code = popen_proc.poll()
                    if exit_code is not None:
                        status = f"exited (code {exit_code})" if exit_code != 0 else "completed"

                result.append({
                    "server_id": s_id,
                    "name": record["name"],
                    "command": record["command"],
                    "cwd": record["cwd"],
                    "pid": record["pid"],
                    "port": record.get("port"),
                    "status": status,
                    "uptime_seconds": round(time.time() - record["start_time"], 1)
                })
        return result

    def inspect_processes(self, filter_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Inspects active system processes (Node, Python, Vite, Uvicorn, etc.)."""
        processes = []
        filter_lower = filter_name.lower() if filter_name else None

        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cpu_percent', 'memory_info']):
            try:
                p_info = proc.info
                p_name = p_info.get('name') or ''
                cmd_list = p_info.get('cmdline') or []
                cmd_str = " ".join(cmd_list)

                # Filter relevant dev processes
                is_dev = any(keyword in p_name.lower() or keyword in cmd_str.lower() for keyword in [
                    'node', 'python', 'vite', 'uvicorn', 'fastapi', 'npm', 'pytest', 'git'
                ])

                if is_dev or filter_lower:
                    if filter_lower and not (filter_lower in p_name.lower() or filter_lower in cmd_str.lower()):
                        continue

                    mem_mb = round(p_info['memory_info'].rss / (1024 * 1024), 1) if p_info.get('memory_info') else 0
                    processes.append({
                        "pid": p_info['pid'],
                        "name": p_name,
                        "command": cmd_str[:120],
                        "cpu_percent": p_info.get('cpu_percent', 0.0),
                        "memory_mb": mem_mb
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        return processes[:50]

    def inspect_ports(self, ports: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        """Checks if specified network ports (e.g. 3000, 5000, 8000, 5173) are listening."""
        check_ports = ports or [3000, 5000, 5173, 8000, 8080, 27017, 11434]
        results = []

        for port in check_ports:
            is_open = False
            listening_pid = None
            process_name = None

            # Test socket connection
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            conn_res = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            is_open = (conn_res == 0)

            if is_open:
                # Find associated process via psutil if possible
                try:
                    for conn in psutil.net_connections(kind='inet'):
                        if conn.laddr and conn.laddr.port == port and conn.status == 'LISTEN':
                            listening_pid = conn.pid
                            try:
                                proc = psutil.Process(conn.pid)
                                process_name = proc.name()
                            except Exception:
                                pass
                            break
                except Exception:
                    pass

            results.append({
                "port": port,
                "status": "listening" if is_open else "closed",
                "is_open": is_open,
                "pid": listening_pid,
                "process_name": process_name
            })

        return results


process_manager = ProcessManager()
