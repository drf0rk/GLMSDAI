import os
from typing import Dict, List, Any, Optional
from data.webui_data import WebUIData
from config import ConfigManager

class WebUIManager:
    """WebUI information and management"""
    
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.webui_data = WebUIData()
    
    def get_available_webuis(self) -> List[Dict[str, Any]]:
        """Get list of available WebUIs"""
        return self.webui_data.WEBUI_LIST
    
    def get_webui_options(self) -> List[str]:
        """Get WebUI options for dropdown"""
        return self.webui_data.get_webui_names()
    
    def get_webui_ids(self) -> List[str]:
        """Get WebUI IDs for internal processing"""
        return self.webui_data.get_webui_ids()
    
    def get_webui_info(self, webui_name: str) -> Dict[str, Any]:
        """Get detailed information about a WebUI"""
        # Find WebUI by name
        for webui in self.webui_data.WEBUI_LIST:
            if webui['name'] == webui_name:
                return webui
        
        # Return default if not found
        return self.webui_data.WEBUI_LIST[0]
    
    def get_webui_by_id(self, webui_id: str) -> Dict[str, Any]:
        """Get WebUI information by ID"""
        return self.webui_data.get_webui_by_id(webui_id)
    
    def get_launch_args(self, webui_name: str) -> str:
        """Get launch arguments for a WebUI"""
        webui_info = self.get_webui_info(webui_name)
        
        # Get platform-specific optimizations
        platform = self.config_manager.get_config('environment.platform')
        platform_args = self._get_platform_args(platform)
        
        # Combine default args with platform optimizations
        default_args = webui_info.get('default_args', '')
        combined_args = f"{default_args} {platform_args}".strip()
        
        return combined_args
    
    def _get_platform_args(self, platform: str) -> str:
        """Get platform-specific launch arguments"""
        platform_args = {
            "Google Colab": "--medvram",
            "Vast.ai": "--cuda-stream",
            "Lightning.ai": "",
            "Unknown": ""
        }
        return platform_args.get(platform, "")
    
    def validate_webui_selection(self, webui_name: str) -> bool:
        """Validate WebUI selection"""
        available_names = self.webui_data.get_webui_names()
        return webui_name in available_names
    
    def get_webui_requirements(self, webui_name: str) -> List[str]:
        """Get requirements for a WebUI"""
        webui_info = self.get_webui_info(webui_name)
        return webui_info.get('requirements', [])
    
    def get_webui_features(self, webui_name: str) -> List[str]:
        """Get features for a WebUI"""
        webui_info = self.get_webui_info(webui_name)
        return webui_info.get('features', [])
    
    def get_model_types(self) -> Dict[str, Dict[str, Any]]:
        """Get available model types"""
        return self.webui_data.MODEL_TYPES
    
    def get_model_type_names(self) -> List[str]:
        """Get model type names"""
        return [info['name'] for info in self.webui_data.MODEL_TYPES.values()]
    
    def parse_model_input(self, model_text: str) -> List[Dict[str, Any]]:
        """Parse model input text and categorize by type"""
        models = []
        
        for line in model_text.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            
            # Check for model type prefix
            model_type = '$ckpt'  # Default
            url = line
            
            for prefix in self.webui_data.MODEL_TYPES.keys():
                if line.startswith(prefix):
                    model_type = prefix
                    url = line[len(prefix):].strip()
                    break
            
            # Extract model name from URL or use URL as fallback
            model_name = self._extract_model_name(url)
            
            models.append({
                'type': model_type,
                'url': url,
                'name': model_name,
                'full_line': line
            })
        
        return models
    
    def _extract_model_name(self, url: str) -> str:
        """Extract model name from URL"""
        try:
            # Remove protocol and get last part
            if '://' in url:
                url = url.split('://')[1]
            
            # Remove query parameters
            if '?' in url:
                url = url.split('?')[0]
            
            # Get filename from path
            filename = url.split('/')[-1]
            
            # Remove file extension
            if '.' in filename:
                filename = filename.rsplit('.', 1)[0]
            
            return filename or url
        except:
            return url