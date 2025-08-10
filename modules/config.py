import json
import os
from typing import Dict, Any, Optional

class ConfigManager:
    """Simple configuration management using JSON"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config = self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """Get default cloud-optimized configuration"""
        return {
            "environment": {
                "platform": "auto-detect",
                "base_path": "/content/LSDAI-Cloud-Native",
                "log_level": "normal"
            },
            "webui": {
                "selected": "forge",
                "launch_args": "--xformers",
                "auto_shutdown": True,
                "timeout": 3600
            },
            "models": {
                "selected_sd15": [],
                "selected_sdxl": [],
                "text_input": "",
                "auto_download": True,
                "validate_integrity": True
            },
            "downloads": {
                "max_concurrent": 3,
                "retry_attempts": 3,
                "timeout": 300
            },
            "ui": {
                "theme": "light",
                "show_progress": True,
                "auto_save": True
            }
        }
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    loaded_config = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    self.config = self._merge_configs(self.get_default_config(), loaded_config)
            except (json.JSONDecodeError, IOError) as e:
                print(f"⚠️ Error loading config: {e}")
                self.config = self.get_default_config()
        else:
            self.config = self.get_default_config()
            self.save_config()
        
        return self.config
    
    def save_config(self) -> bool:
        """Save configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            return True
        except IOError as e:
            print(f"⚠️ Error saving config: {e}")
            return False
    
    def update_config(self, key_path: str, value: Any) -> bool:
        """Update configuration value using dot notation"""
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
        return self.save_config()
    
    def get_config(self, key_path: str = None) -> Any:
        """Get configuration value using dot notation"""
        if key_path is None:
            return self.config
        
        keys = key_path.split('.')
        config = self.config
        
        try:
            for key in keys:
                config = config[key]
            return config
        except KeyError:
            return None
    
    def _merge_configs(self, default: Dict[str, Any], loaded: Dict[str, Any]) -> Dict[str, Any]:
        """Merge loaded config with defaults to ensure all keys exist"""
        result = default.copy()
        
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        
        return result