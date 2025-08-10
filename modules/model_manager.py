"""
Model Management Module for LSDAI
Handles model parsing, validation, and organization
"""

import os
import re
import json
from typing import Dict, List, Any, Optional, Tuple
from urllib.parse import urlparse
from pathlib import Path

import sys
sys.path.append('modules')
sys.path.append('data')

from config import ConfigManager
from environment import EnvironmentManager
from data.webui_data import WebUIData


class ModelManager:
    """Manages model parsing, validation, and organization"""
    
    def __init__(self):
        self.config = ConfigManager()
        self.env = EnvironmentManager()
        self.webui_data = WebUIData()
        
        # Model directories
        self.base_models_dir = Path("models")
        self.model_dirs = {
            '$ckpt': self.base_models_dir / "checkpoints",
            '$lora': self.base_models_dir / "loras", 
            '$vae': self.base_models_dir / "vae"
        }
        
        # Create model directories
        self._create_model_directories()
    
    def _create_model_directories(self):
        """Create necessary model directories"""
        try:
            self.base_models_dir.mkdir(exist_ok=True)
            for directory in self.model_dirs.values():
                directory.mkdir(exist_ok=True, parents=True)
            print(f"✅ Model directories created: {self.base_models_dir}")
        except Exception as e:
            print(f"❌ Error creating model directories: {e}")
    
    def parse_model_shopping_cart(self, text_input: str) -> List[Dict[str, Any]]:
        """
        Parse model shopping cart text into structured data.
        
        Supported format:
        $ckpt https://huggingface.co/model1.safetensors [Model Name 1]
        $lora https://huggingface.co/lora1.safetensors [LoRA Name 1]
        $vae https://huggingface.co/vae1.safetensors [VAE Name 1]
        
        Args:
            text_input: Raw text input from user
            
        Returns:
            List of parsed model dictionaries
        """
        if not text_input or not text_input.strip():
            return []
        
        parsed_models = []
        lines = text_input.strip().split('\n')
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            try:
                model_info = self._parse_single_line(line, line_num)
                if model_info:
                    parsed_models.append(model_info)
            except Exception as e:
                print(f"⚠️ Error parsing line {line_num}: {line}")
                print(f"   Error: {e}")
        
        print(f"📋 Parsed {len(parsed_models)} models from shopping cart")
        return parsed_models
    
    def _parse_single_line(self, line: str, line_num: int) -> Optional[Dict[str, Any]]:
        """Parse a single line from the shopping cart"""
        
        # Pattern: $type url [name]
        pattern = r'^(\$[a-zA-Z]+)\s+(https?://[^\s]+)(?:\s+\[([^\]]+)\])?'
        match = re.match(pattern, line)
        
        if not match:
            raise ValueError(f"Invalid format. Expected: $type url [name]")
        
        model_type = match.group(1)
        url = match.group(2)
        name = match.group(3)
        
        # Validate model type
        if model_type not in self.webui_data.MODEL_TYPES:
            raise ValueError(f"Unknown model type: {model_type}")
        
        # Validate URL
        if not self._validate_url(url):
            raise ValueError(f"Invalid URL: {url}")
        
        # Extract name from URL if not provided
        if not name:
            name = self._extract_name_from_url(url)
        
        # Get model type info
        type_info = self.webui_data.get_model_type_info(model_type)
        
        return {
            'type': model_type,
            'type_name': type_info['name'],
            'url': url,
            'name': name,
            'line_number': line_num,
            'target_directory': self.model_dirs[model_type],
            'expected_extensions': type_info['extensions'],
            'status': 'pending',
            'download_path': None,
            'file_size': None,
            'error': None
        }
    
    def _validate_url(self, url: str) -> bool:
        """Validate URL format"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def _extract_name_from_url(self, url: str) -> str:
        """Extract model name from URL"""
        try:
            # Get filename from URL
            parsed = urlparse(url)
            filename = os.path.basename(parsed.path)
            
            # Remove extension
            name = os.path.splitext(filename)[0]
            
            # Clean up common suffixes
            name = re.sub(r'(_main|-main|-latest|-final)$', '', name)
            
            # Fallback to URL path if filename extraction fails
            if not name or name == '':
                path_parts = [p for p in parsed.path.split('/') if p]
                name = path_parts[-1] if path_parts else 'unknown_model'
            
            return name[:50]  # Limit name length
        except:
            return 'unknown_model'
    
    def validate_model_entry(self, model_info: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate a single model entry
        
        Args:
            model_info: Model dictionary from parsing
            
        Returns:
            (is_valid, error_message)
        """
        try:
            # Check required fields
            required_fields = ['type', 'url', 'name', 'target_directory']
            for field in required_fields:
                if field not in model_info:
                    return False, f"Missing required field: {field}"
            
            # Validate model type
            if model_info['type'] not in self.webui_data.MODEL_TYPES:
                return False, f"Invalid model type: {model_info['type']}"
            
            # Validate URL again
            if not self._validate_url(model_info['url']):
                return False, f"Invalid URL: {model_info['url']}"
            
            # Check for duplicates
            if self._is_duplicate_model(model_info):
                return False, f"Duplicate model: {model_info['name']}"
            
            return True, "Valid"
            
        except Exception as e:
            return False, f"Validation error: {e}"
    
    def _is_duplicate_model(self, model_info: Dict[str, Any]) -> bool:
        """Check if model already exists"""
        target_path = model_info['target_directory'] / f"{model_info['name']}.safetensors"
        return target_path.exists()
    
    def get_model_statistics(self, models: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get statistics about the model list"""
        if not models:
            return {'total': 0, 'by_type': {}, 'total_size': 0}
        
        stats = {
            'total': len(models),
            'by_type': {},
            'total_size': 0,
            'pending': 0,
            'downloaded': 0,
            'failed': 0
        }
        
        for model in models:
            # Count by type
            model_type = model['type']
            stats['by_type'][model_type] = stats['by_type'].get(model_type, 0) + 1
            
            # Count by status
            status = model.get('status', 'pending')
            stats[status] = stats.get(status, 0) + 1
            
            # Add file size
            if model.get('file_size'):
                stats['total_size'] += model['file_size']
        
        return stats
    
    def organize_downloaded_models(self) -> Dict[str, Any]:
        """
        Organize downloaded models and return inventory
        
        Returns:
            Dictionary with model inventory
        """
        inventory = {
            'total_models': 0,
            'by_type': {},
            'models': []
        }
        
        try:
            for model_type, directory in self.model_dirs.items():
                type_info = self.webui_data.get_model_type_info(model_type)
                
                if directory.exists():
                    files = list(directory.glob("*"))
                    valid_files = [f for f in files if f.suffix in type_info['extensions']]
                    
                    inventory['by_type'][model_type] = {
                        'count': len(valid_files),
                        'type_name': type_info['name'],
                        'files': [str(f.name) for f in valid_files]
                    }
                    
                    inventory['total_models'] += len(valid_files)
                    
                    for file in valid_files:
                        inventory['models'].append({
                            'name': file.stem,
                            'type': model_type,
                            'type_name': type_info['name'],
                            'path': str(file),
                            'size': file.stat().st_size if file.exists() else 0
                        })
            
            print(f"📁 Model inventory: {inventory['total_models']} models found")
            return inventory
            
        except Exception as e:
            print(f"❌ Error organizing models: {e}")
            return inventory
    
    def get_model_download_path(self, model_info: Dict[str, Any]) -> Path:
        """Get the target download path for a model"""
        # Try different extensions based on model type
        type_info = self.webui_data.get_model_type_info(model_info['type'])
        
        for ext in type_info['extensions']:
            target_path = model_info['target_directory'] / f"{model_info['name']}{ext}"
            return target_path
        
        # Default to safetensors
        return model_info['target_directory'] / f"{model_info['name']}.safetensors"
    
    def update_model_status(self, models: List[Dict[str, Any]], updates: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Update status of models in the list"""
        for model in models:
            if model.get('url') == updates.get('url'):
                model.update(updates)
                break
        return models
    
    def save_model_list(self, models: List[Dict[str, Any]], filename: str = "model_list.json") -> bool:
        """Save model list to file for persistence"""
        try:
            model_file = self.base_models_dir / filename
            with open(model_file, 'w') as f:
                json.dump(models, f, indent=2, default=str)
            print(f"💾 Model list saved to {model_file}")
            return True
        except Exception as e:
            print(f"❌ Error saving model list: {e}")
            return False
    
    def load_model_list(self, filename: str = "model_list.json") -> List[Dict[str, Any]]:
        """Load model list from file"""
        try:
            model_file = self.base_models_dir / filename
            if model_file.exists():
                with open(model_file, 'r') as f:
                    models = json.load(f)
                print(f"📂 Model list loaded from {model_file}")
                return models
            return []
        except Exception as e:
            print(f"❌ Error loading model list: {e}")
            return []