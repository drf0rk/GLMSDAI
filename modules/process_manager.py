"""
Process Manager Module for LSDAI
Handles process lifecycle management and monitoring
"""

import os
import sys
import time
import signal
import threading
from typing import Dict, List, Any, Optional, Callable
from pathlib import Path
import subprocess

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class ProcessManager:
    """Manages WebUI processes with monitoring and control"""
    
    def __init__(self):
        self.processes = {}
        self.monitors = {}
        self.callbacks = {}
        self.lock = threading.Lock()
        
        # Monitoring settings
        self.monitoring_config = {
            'check_interval': 5,  # seconds
            'max_cpu_percent': 90,  # percent
            'max_memory_percent': 80,  # percent
            'max_restart_attempts': 3,
            'restart_delay': 10,  # seconds
            'enable_auto_restart': False
        }
        
        # Start monitoring thread
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
    
    def register_process(self, process_id: str, process: subprocess.Popen, 
                        process_info: Dict[str, Any]) -> bool:
        """
        Register a new process for management
        
        Args:
            process_id: Unique identifier for the process
            process: Subprocess object
            process_info: Process information dictionary
            
        Returns:
            True if registered successfully
        """
        with self.lock:
            if process_id in self.processes:
                return False
            
            self.processes[process_id] = {
                'process': process,
                'info': process_info,
                'status': 'running',
                'start_time': time.time(),
                'restart_count': 0,
                'last_check': time.time(),
                'resource_usage': {},
                'output_buffer': []
            }
            
            print(f"✅ Process {process_id} registered")
            return True
    
    def unregister_process(self, process_id: str) -> bool:
        """Unregister a process"""
        with self.lock:
            if process_id not in self.processes:
                return False
            
            # Stop monitoring if active
            if process_id in self.monitors:
                self.monitors[process_id]['active'] = False
            
            # Terminate process if running
            process_info = self.processes[process_id]
            if process_info['status'] == 'running':
                self._terminate_process(process_id)
            
            # Remove from registry
            del self.processes[process_id]
            
            print(f"✅ Process {process_id} unregistered")
            return True
    
    def get_process_status(self, process_id: str) -> Dict[str, Any]:
        """Get detailed status of a process"""
        with self.lock:
            if process_id not in self.processes:
                return {'error': 'Process not found'}
            
            process_info = self.processes[process_id].copy()
            process = process_info['process']
            
            # Check if process is still running
            if process.poll() is None:
                process_info['status'] = 'running'
                
                # Get resource usage
                if HAS_PSUTIL:
                    try:
                        psutil_process = psutil.Process(process.pid)
                        cpu_percent = psutil_process.cpu_percent()
                        memory_info = psutil_process.memory_info()
                        
                        process_info['resource_usage'] = {
                            'cpu_percent': cpu_percent,
                            'memory_rss': memory_info.rss,
                            'memory_vms': memory_info.vms,
                            'memory_percent': psutil_process.memory_percent(),
                            'num_threads': psutil_process.num_threads(),
                            'status': psutil_process.status()
                        }
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        process_info['status'] = 'stopped'
            else:
                process_info['status'] = 'stopped'
                if 'end_time' not in process_info:
                    process_info['end_time'] = time.time()
            
            # Calculate uptime
            if 'start_time' in process_info:
                if process_info['status'] == 'running':
                    process_info['uptime'] = time.time() - process_info['start_time']
                elif 'end_time' in process_info:
                    process_info['uptime'] = process_info['end_time'] - process_info['start_time']
            
            return process_info
    
    def get_all_processes(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all managed processes"""
        with self.lock:
            return {pid: self.get_process_status(pid) for pid in self.processes.keys()}
    
    def get_running_processes(self) -> List[Dict[str, Any]]:
        """Get list of currently running processes"""
        with self.lock:
            running = []
            for process_id in self.processes:
                status = self.get_process_status(process_id)
                if status['status'] == 'running':
                    running.append(status)
            return running
    
    def terminate_process(self, process_id: str, force: bool = False) -> bool:
        """
        Terminate a process
        
        Args:
            process_id: Process identifier
            force: Force kill instead of graceful termination
            
        Returns:
            True if termination was successful
        """
        with self.lock:
            if process_id not in self.processes:
                return False
            
            process_info = self.processes[process_id]
            process = process_info['process']
            
            print(f"🛑 Terminating process {process_id} (PID {process.pid})...")
            
            try:
                if force:
                    process.kill()
                else:
                    process.terminate()
                
                # Wait for termination
                try:
                    process.wait(timeout=10)
                    print(f"✅ Process {process_id} terminated")
                    process_info['status'] = 'stopped'
                    process_info['end_time'] = time.time()
                    return True
                except subprocess.TimeoutExpired:
                    print(f"⚠️ Process {process_id} did not terminate gracefully")
                    if not force:
                        return self.terminate_process(process_id, force=True)
                    return False
                    
            except Exception as e:
                print(f"❌ Error terminating process {process_id}: {e}")
                return False
    
    def _terminate_process(self, process_id: str) -> bool:
        """Internal process termination"""
        return self.terminate_process(process_id, False)
    
    def restart_process(self, process_id: str) -> bool:
        """Restart a process"""
        with self.lock:
            if process_id not in self.processes:
                return False
            
            process_info = self.processes[process_id]
            
            # Check restart count
            if process_info['restart_count'] >= self.monitoring_config['max_restart_attempts']:
                print(f"❌ Process {process_id} exceeded maximum restart attempts")
                return False
            
            # Get original process info
            original_info = process_info['info']
            
            # Terminate current process
            if not self.terminate_process(process_id):
                return False
            
            # Wait before restart
            time.sleep(self.monitoring_config['restart_delay'])
            
            # Start new process
            try:
                command = original_info.get('command', '').split()
                working_dir = original_info.get('working_dir', os.getcwd())
                env = original_info.get('environment', os.environ.copy())
                
                new_process = subprocess.Popen(
                    command,
                    cwd=working_dir,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
                
                # Update process registry
                process_info['process'] = new_process
                process_info['status'] = 'running'
                process_info['start_time'] = time.time()
                process_info['restart_count'] += 1
                process_info['end_time'] = None
                
                print(f"✅ Process {process_id} restarted (attempt {process_info['restart_count']})")
                return True
                
            except Exception as e:
                print(f"❌ Error restarting process {process_id}: {e}")
                return False
    
    def register_callback(self, process_id: str, event_type: str, callback: Callable):
        """Register a callback for process events"""
        if process_id not in self.callbacks:
            self.callbacks[process_id] = {}
        
        if event_type not in self.callbacks[process_id]:
            self.callbacks[process_id][event_type] = []
        
        self.callbacks[process_id][event_type].append(callback)
        print(f"✅ Callback registered for {process_id} {event_type}")
    
    def _trigger_callback(self, process_id: str, event_type: str, data: Dict[str, Any]):
        """Trigger registered callbacks"""
        if process_id in self.callbacks:
            if event_type in self.callbacks[process_id]:
                for callback in self.callbacks[process_id][event_type]:
                    try:
                        callback(process_id, event_type, data)
                    except Exception as e:
                        print(f"⚠️ Callback error for {process_id}: {e}")
    
    def start_monitoring(self, process_id: str, monitor_config: Dict[str, Any] = None) -> bool:
        """Start monitoring a specific process"""
        with self.lock:
            if process_id not in self.processes:
                return False
            
            config = monitor_config or self.monitoring_config.copy()
            
            self.monitors[process_id] = {
                'active': True,
                'config': config,
                'last_check': time.time(),
                'check_count': 0,
                'alerts': []
            }
            
            print(f"✅ Started monitoring process {process_id}")
            return True
    
    def stop_monitoring(self, process_id: str) -> bool:
        """Stop monitoring a specific process"""
        with self.lock:
            if process_id not in self.monitors:
                return False
            
            self.monitors[process_id]['active'] = False
            print(f"✅ Stopped monitoring process {process_id}")
            return True
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                time.sleep(self.monitoring_config['check_interval'])
                self._check_all_processes()
            except Exception as e:
                print(f"⚠️ Monitoring loop error: {e}")
    
    def _check_all_processes(self):
        """Check all monitored processes"""
        with self.lock:
            current_time = time.time()
            
            for process_id, monitor_info in self.monitors.items():
                if not monitor_info['active']:
                    continue
                
                if process_id not in self.processes:
                    continue
                
                # Update check count
                monitor_info['check_count'] += 1
                monitor_info['last_check'] = current_time
                
                # Get process status
                process_info = self.processes[process_id]
                status = self.get_process_status(process_id)
                
                # Check for issues
                self._check_process_health(process_id, status, monitor_info)
    
    def _check_process_health(self, process_id: str, status: Dict[str, Any], monitor_info: Dict[str, Any]):
        """Check process health and trigger alerts"""
        config = monitor_info['config']
        alerts = []
        
        # Check if process is still running
        if status['status'] != 'running':
            alert = {
                'type': 'process_stopped',
                'message': f'Process {process_id} has stopped',
                'timestamp': time.time(),
                'severity': 'high'
            }
            alerts.append(alert)
            
            # Trigger auto-restart if enabled
            if config.get('enable_auto_restart', False):
                if self.restart_process(process_id):
                    alert['action'] = 'auto_restarted'
                else:
                    alert['action'] = 'restart_failed'
        
        # Check resource usage
        resource_usage = status.get('resource_usage', {})
        
        # CPU usage check
        cpu_percent = resource_usage.get('cpu_percent', 0)
        if cpu_percent > config.get('max_cpu_percent', 90):
            alert = {
                'type': 'high_cpu',
                'message': f'Process {process_id} CPU usage: {cpu_percent:.1f}%',
                'timestamp': time.time(),
                'severity': 'medium'
            }
            alerts.append(alert)
        
        # Memory usage check
        memory_percent = resource_usage.get('memory_percent', 0)
        if memory_percent > config.get('max_memory_percent', 80):
            alert = {
                'type': 'high_memory',
                'message': f'Process {process_id} memory usage: {memory_percent:.1f}%',
                'timestamp': time.time(),
                'severity': 'medium'
            }
            alerts.append(alert)
        
        # Process alerts
        for alert in alerts:
            monitor_info['alerts'].append(alert)
            
            # Keep only recent alerts
            if len(monitor_info['alerts']) > 100:
                monitor_info['alerts'] = monitor_info['alerts'][-50:]
            
            # Trigger callbacks
            self._trigger_callback(process_id, 'alert', alert)
            
            # Log alert
            print(f"🚨 Alert: {alert['message']}")
    
    def get_process_alerts(self, process_id: str = None) -> Dict[str, List[Dict[str, Any]]]:
        """Get alerts for processes"""
        if process_id:
            if process_id in self.monitors:
                return {process_id: self.monitors[process_id]['alerts']}
            else:
                return {'error': 'Process not found'}
        else:
            return {pid: info['alerts'] for pid, info in self.monitors.items()}
    
    def clear_alerts(self, process_id: str = None) -> bool:
        """Clear alerts for processes"""
        if process_id:
            if process_id in self.monitors:
                self.monitors[process_id]['alerts'] = []
                return True
            else:
                return False
        else:
            for monitor_info in self.monitors.values():
                monitor_info['alerts'] = []
            return True
    
    def cleanup_all(self) -> int:
        """Clean up all processes and monitoring"""
        stopped_count = 0
        
        # Stop all processes
        process_ids = list(self.processes.keys())
        for process_id in process_ids:
            if self.unregister_process(process_id):
                stopped_count += 1
        
        # Stop monitoring
        self.monitoring_active = False
        
        print(f"🧹 Cleaned up {stopped_count} processes")
        return stopped_count
    
    def __del__(self):
        """Cleanup on destruction"""
        self.cleanup_all()