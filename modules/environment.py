import os
import json
import subprocess
import sys
from typing import Dict, Any, Optional

class EnvironmentManager:
    """Simple environment detection and setup for cloud platforms"""
    
    def __init__(self):
        self.platform = None
        self.hardware_info = {}
        self.directories = {}
    
    def detect_platform(self) -> str:
        """Detect the cloud platform environment"""
        if 'COLAB_GPU' in os.environ:
            self.platform = "Google Colab"
        elif 'VAST_CONTAINER' in os.environ:
            self.platform = "Vast.ai"
        elif 'LIGHTNING' in os.environ:
            self.platform = "Lightning.ai"
        else:
            self.platform = "Unknown"
        return self.platform
    
    def detect_hardware(self) -> Dict[str, Any]:
        """Detect available hardware (GPU/CPU)"""
        self.hardware_info = {
            'gpu_available': False,
            'gpu_name': None,
            'gpu_memory': None,
            'cpu_info': None
        }
        
        # Check for GPU
        try:
            result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                gpu_info = result.stdout.strip().split(',')
                self.hardware_info['gpu_available'] = True
                self.hardware_info['gpu_name'] = gpu_info[0].strip()
                self.hardware_info['gpu_memory'] = gpu_info[1].strip()
        except FileNotFoundError:
            pass
        
        return self.hardware_info
    
    def setup_directories(self) -> Dict[str, str]:
        """Create required directory structure"""
        base_dirs = [
            'models',
            'models/sd15',
            'models/sd15/checkpoints',
            'models/sd15/loras',
            'models/sd15/vae',
            'models/sdxl',
            'models/sdxl/checkpoints',
            'models/sdxl/loras',
            'models/sdxl/vae',
            'webui',
            'webui/forge',
            'webui/a1111',
            'webui/comfyui',
            'webui/fooocus',
            'logs',
            'temp'
        ]
        
        for directory in base_dirs:
            os.makedirs(directory, exist_ok=True)
            self.directories[directory] = os.path.abspath(directory)
        
        return self.directories
    
    def get_platform_optimizations(self) -> Dict[str, str]:
        """Get platform-specific optimization parameters"""
        optimizations = {
            "Google Colab": {
                "launch_args": "--xformers --medvram",
                "python_path": "python3",
                "install_command": "pip install"
            },
            "Vast.ai": {
                "launch_args": "--xformers --cuda-stream",
                "python_path": "python3",
                "install_command": "pip install"
            },
            "Lightning.ai": {
                "launch_args": "--xformers",
                "python_path": "python3",
                "install_command": "pip install"
            },
            "Unknown": {
                "launch_args": "--xformers",
                "python_path": "python3",
                "install_command": "pip install"
            }
        }
        return optimizations.get(self.platform, optimizations["Unknown"])