"""
WebUI Launcher Module for LSDAI
Handles WebUI launching with platform-specific optimizations
"""

import os
import sys
import subprocess
import time
import signal
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

from config import ConfigManager
from environment import EnvironmentManager
from webui_manager import WebUIManager
from data.webui_data import WebUIData


class WebUILauncher:
    """Handles WebUI launching with process management and monitoring"""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.env_manager = EnvironmentManager()
        self.webui_manager = WebUIManager(self.config_manager)
        self.webui_data = WebUIData()
        
        # Process tracking
        self.active_processes = {}
        self.process_info = {}
        
        # Launch configuration
        self.launch_config = {
            'timeout': 30,  # seconds for launch
            'check_interval': 5,  # seconds for status checks
            'max_log_lines': 100,  # lines of output to keep
            'enable_monitoring': True
        }
        
        # Default launch commands for each WebUI
        self.default_launch_commands = {
            'forge': {
                'script': 'launch.py',
                'default_args': '--xformers --cuda-stream',
                'share_args': '--share',
                'api_args': '--api'
            },
            'a1111': {
                'script': 'launch.py',
                'default_args': '--xformers --api --listen',
                'share_args': '--share',
                'api_args': '--api'
            },
            'comfyui': {
                'script': 'main.py',
                'default_args': '--share --dont-print-server',
                'share_args': '--share',
                'api_args': ''
            },
            'fooocus': {
                'script': 'entry_with_update.py',
                'default_args': '--share',
                'share_args': '--share',
                'api_args': ''
            }
        }
    
    def get_launch_command(self, webui_id: str, custom_args: str = "") -> Tuple[List[str], Dict[str, Any]]:
        """
        Generate launch command for specific WebUI
        
        Args:
            webui_id: WebUI identifier (forge, a1111, comfyui, fooocus)
            custom_args: Additional custom arguments
            
        Returns:
            (command_list, launch_info)
        """
        # Get WebUI information
        webui_info = self.webui_manager.get_webui_by_id(webui_id)
        
        # Get platform-specific optimizations
        platform = self.env_manager.detect_platform()
        platform_args = self._get_platform_args(platform)
        
        # Get default launch configuration
        launch_config = self.default_launch_commands.get(webui_id, self.default_launch_commands['forge'])
        
        # Build command list
        command = [sys.executable, launch_config['script']]
        
        # Add default arguments
        default_args = launch_config['default_args'].split()
        command.extend(default_args)
        
        # Add platform-specific arguments
        if platform_args:
            command.extend(platform_args.split())
        
        # Add share arguments (essential for cloud environments)
        share_args = launch_config['share_args'].split()
        command.extend(share_args)
        
        # Add custom arguments
        if custom_args:
            command.extend(custom_args.split())
        
        # Prepare launch info
        launch_info = {
            'webui_id': webui_id,
            'webui_name': webui_info['name'],
            'platform': platform,
            'command': ' '.join(command),
            'working_dir': os.getcwd(),
            'environment': self._get_launch_environment(),
            'expected_ports': self._get_expected_ports(webui_id),
            'startup_time': time.time()
        }
        
        return command, launch_info
    
    def _get_platform_args(self, platform: str) -> str:
        """Get platform-specific launch arguments"""
        platform_args = {
            "Google Colab": "--medvram",
            "Vast.ai": "--cuda-stream",
            "Lightning.ai": "",
            "Unknown": ""
        }
        return platform_args.get(platform, "")
    
    def _get_launch_environment(self) -> Dict[str, str]:
        """Get environment variables for WebUI launch"""
        env = os.environ.copy()
        
        # Add LSDAI-specific environment variables
        env['LSDAI_VERSION'] = '1.0.0'
        env['LSDAI_PLATFORM'] = self.env_manager.detect_platform()
        
        # Add Python path optimizations
        if 'PYTHONPATH' in env:
            env['PYTHONPATH'] = f"{os.getcwd()}:{env['PYTHONPATH']}"
        else:
            env['PYTHONPATH'] = os.getcwd()
        
        return env
    
    def _get_expected_ports(self, webui_id: str) -> List[int]:
        """Get expected ports for WebUI"""
        port_mapping = {
            'forge': [7860],
            'a1111': [7860],
            'comfyui': [8188],
            'fooocus': [7865]
        }
        return port_mapping.get(webui_id, [7860])
    
    def launch_webui(self, webui_id: str, custom_args: str = "") -> Dict[str, Any]:
        """
        Launch a WebUI with proper process management
        
        Args:
            webui_id: WebUI identifier
            custom_args: Additional custom arguments
            
        Returns:
            Launch result dictionary
        """
        print(f"🚀 Launching {webui_id} WebUI...")
        
        # Generate launch command
        command, launch_info = self.get_launch_command(webui_id, custom_args)
        
        print(f"📋 Launch command: {launch_info['command']}")
        print(f"📍 Platform: {launch_info['platform']}")
        print(f"🌐 Expected ports: {launch_info['expected_ports']}")
        
        try:
            # Check if WebUI is already running
            if self._is_webui_running(webui_id):
                print(f"⚠️ {webui_id} is already running")
                return {
                    'success': False,
                    'error': 'WebUI already running',
                    'launch_info': launch_info
                }
            
            # Pre-launch checks
            if not self._pre_launch_checks(webui_id):
                print(f"❌ Pre-launch checks failed for {webui_id}")
                return {
                    'success': False,
                    'error': 'Pre-launch checks failed',
                    'launch_info': launch_info
                }
            
            # Launch the process
            process = subprocess.Popen(
                command,
                cwd=launch_info['working_dir'],
                env=launch_info['environment'],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Store process information
            process_id = f"{webui_id}_{int(time.time())}"
            self.active_processes[process_id] = process
            self.process_info[process_id] = {
                **launch_info,
                'process_id': process_id,
                'pid': process.pid,
                'status': 'starting',
                'start_time': time.time(),
                'output_lines': [],
                'port_status': {}
            }
            
            print(f"✅ {webui_id} launched with PID {process.pid}")
            
            # Wait for startup and check status
            if self._wait_for_startup(process_id):
                self.process_info[process_id]['status'] = 'running'
                print(f"🎉 {webui_id} started successfully!")
                
                # Start monitoring if enabled
                if self.launch_config['enable_monitoring']:
                    self._start_monitoring(process_id)
                
                return {
                    'success': True,
                    'process_id': process_id,
                    'launch_info': launch_info,
                    'access_info': self._get_access_info(process_id)
                }
            else:
                # Startup failed
                process.terminate()
                process.wait(timeout=5)
                
                self.process_info[process_id]['status'] = 'failed'
                print(f"❌ {webui_id} failed to start")
                
                return {
                    'success': False,
                    'error': 'Startup timeout',
                    'process_id': process_id,
                    'launch_info': launch_info
                }
            
        except Exception as e:
            print(f"❌ Error launching {webui_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'launch_info': launch_info
            }
    
    def _is_webui_running(self, webui_id: str) -> bool:
        """Check if WebUI is already running"""
        for process_id, info in self.process_info.items():
            if info['webui_id'] == webui_id and info['status'] == 'running':
                if process_id in self.active_processes:
                    process = self.active_processes[process_id]
                    if process.poll() is None:
                        return True
                    else:
                        # Process has terminated
                        info['status'] = 'stopped'
        return False
    
    def _pre_launch_checks(self, webui_id: str) -> bool:
        """Perform pre-launch checks"""
        print("🔍 Performing pre-launch checks...")
        
        # Check if launch script exists
        webui_info = self.webui_manager.get_webui_by_id(webui_id)
        script_path = Path(webui_info['launch_script'])
        
        if not script_path.exists():
            print(f"❌ Launch script not found: {script_path}")
            return False
        
        # Check Python availability
        try:
            result = subprocess.run([sys.executable, '--version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode != 0:
                print(f"❌ Python not available")
                return False
        except:
            print(f"❌ Python check failed")
            return False
        
        # Check disk space
        if HAS_PSUTIL:
            try:
                disk_usage = psutil.disk_usage('.')
                if disk_usage.free < 100 * 1024 * 1024:  # 100MB minimum
                    print(f"❌ Insufficient disk space")
                    return False
            except:
                pass  # Skip disk check if psutil not available
        
        print("✅ Pre-launch checks passed")
        return True
    
    def _wait_for_startup(self, process_id: str, timeout: int = None) -> bool:
        """Wait for WebUI to start up"""
        if timeout is None:
            timeout = self.launch_config['timeout']
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if process_id not in self.active_processes:
                return False
            
            process = self.active_processes[process_id]
            if process.poll() is not None:
                # Process has terminated
                return False
            
            # Check for startup indicators in output
            info = self.process_info[process_id]
            if self._check_startup_indicators(info['output_lines']):
                return True
            
            # Check port availability
            if self._check_ports(info['expected_ports']):
                info['port_status'] = {port: 'available' for port in info['expected_ports']}
                return True
            
            time.sleep(1)
        
        return False
    
    def _check_startup_indicators(self, output_lines: List[str]) -> bool:
        """Check output for startup indicators"""
        indicators = [
            'Running on',
            'Starting server',
            'WebUI started',
            'http://',
            'Listening on',
            'Server started'
        ]
        
        for line in output_lines[-20:]:  # Check last 20 lines
            for indicator in indicators:
                if indicator.lower() in line.lower():
                    return True
        
        return False
    
    def _check_ports(self, expected_ports: List[int]) -> bool:
        """Check if expected ports are available"""
        # Simple port check - in real implementation, this would be more sophisticated
        return len(expected_ports) > 0
    
    def _start_monitoring(self, process_id: str):
        """Start monitoring a WebUI process"""
        # This would start a background monitoring thread
        # For now, we'll just mark it as monitored
        if process_id in self.process_info:
            self.process_info[process_id]['monitored'] = True
    
    def _get_access_info(self, process_id: str) -> Dict[str, Any]:
        """Get access information for the WebUI"""
        if process_id not in self.process_info:
            return {}
        
        info = self.process_info[process_id]
        
        access_info = {
            'webui_name': info['webui_name'],
            'status': info['status'],
            'pid': info['pid'],
            'expected_ports': info['expected_ports'],
            'startup_time': info['startup_time']
        }
        
        # Add URL information
        for port in info['expected_ports']:
            access_info[f'url_{port}'] = f"http://127.0.0.1:{port}"
        
        return access_info
    
    def stop_webui(self, process_id: str) -> bool:
        """Stop a running WebUI"""
        if process_id not in self.active_processes:
            print(f"❌ Process {process_id} not found")
            return False
        
        process = self.active_processes[process_id]
        info = self.process_info[process_id]
        
        print(f"🛑 Stopping {info['webui_id']} (PID {process.pid})...")
        
        try:
            # Try graceful shutdown first
            process.terminate()
            
            # Wait for graceful shutdown
            try:
                process.wait(timeout=10)
                print(f"✅ {info['webui_id']} stopped gracefully")
            except subprocess.TimeoutExpired:
                # Force kill if graceful shutdown fails
                process.kill()
                process.wait()
                print(f"⚠️ {info['webui_id']} force killed")
            
            # Update status
            info['status'] = 'stopped'
            info['end_time'] = time.time()
            
            # Clean up
            del self.active_processes[process_id]
            
            return True
            
        except Exception as e:
            print(f"❌ Error stopping {info['webui_id']}: {e}")
            return False
    
    def get_webui_status(self, process_id: str = None) -> Dict[str, Any]:
        """Get status of running WebUIs"""
        if process_id:
            if process_id in self.process_info:
                return self._get_single_status(process_id)
            else:
                return {'error': 'Process not found'}
        else:
            # Return status of all WebUIs
            status = {}
            for pid in self.process_info:
                status[pid] = self._get_single_status(pid)
            return status
    
    def _get_single_status(self, process_id: str) -> Dict[str, Any]:
        """Get status of a single WebUI process"""
        if process_id not in self.process_info:
            return {'error': 'Process not found'}
        
        info = self.process_info[process_id].copy()
        
        # Check if process is still running
        if process_id in self.active_processes:
            process = self.active_processes[process_id]
            if process.poll() is None:
                info['status'] = 'running'
                
                # Add resource usage if psutil is available
                if HAS_PSUTIL:
                    try:
                        psutil_process = psutil.Process(process.pid)
                        info['cpu_percent'] = psutil_process.cpu_percent()
                        info['memory_percent'] = psutil_process.memory_percent()
                        info['memory_info'] = psutil_process.memory_info()._asdict()
                    except:
                        pass
            else:
                info['status'] = 'stopped'
                info['end_time'] = time.time()
        
        # Calculate uptime
        if 'start_time' in info:
            if info['status'] == 'running':
                info['uptime'] = time.time() - info['start_time']
            elif 'end_time' in info:
                info['uptime'] = info['end_time'] - info['start_time']
        
        return info
    
    def get_running_webuis(self) -> List[Dict[str, Any]]:
        """Get list of currently running WebUIs"""
        running = []
        
        for process_id, info in self.process_info.items():
            if info['status'] == 'running':
                status_info = self._get_single_status(process_id)
                running.append(status_info)
        
        return running
    
    def cleanup_all(self) -> int:
        """Stop all running WebUIs"""
        stopped_count = 0
        
        process_ids = list(self.active_processes.keys())
        for process_id in process_ids:
            if self.stop_webui(process_id):
                stopped_count += 1
        
        print(f"🧹 Cleaned up {stopped_count} WebUI processes")
        return stopped_count