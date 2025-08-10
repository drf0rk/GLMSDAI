"""
Model Validation Module for LSDAI
Handles URL validation, file validation, and model integrity checking
"""

import os
import re
import hashlib
from typing import Dict, List, Any, Tuple, Optional
from urllib.parse import urlparse
from pathlib import Path

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class ModelValidator:
    """Validates models, URLs, and file integrity"""
    
    def __init__(self):
        # Supported file extensions for different model types
        self.supported_extensions = {
            'checkpoint': ['.safetensors', '.ckpt'],
            'lora': ['.safetensors', '.ckpt'],
            'vae': ['.safetensors', '.ckpt', '.pt']
        }
        
        # URL patterns for common model repositories
        self.url_patterns = {
            'huggingface': r'^https?://huggingface\.co/[^/]+/[^/]+/',
            'civitai': r'^https?://civitai\.com/models/',
            'github': r'^https?://github\.com/[^/]+/[^/]+/',
            'direct': r'^https?://.+\.(safetensors|ckpt|pt)$'
        }
        
        # File size limits (in bytes)
        self.size_limits = {
            'checkpoint': 10 * 1024 * 1024 * 1024,  # 10GB
            'lora': 500 * 1024 * 1024,  # 500MB
            'vae': 100 * 1024 * 1024  # 100MB
        }
    
    def validate_model_url(self, url: str, model_type: str = 'checkpoint') -> Tuple[bool, str]:
        """
        Validate a model URL
        
        Args:
            url: URL to validate
            model_type: Type of model (checkpoint, lora, vae)
            
        Returns:
            (is_valid, error_message)
        """
        if not url or not url.strip():
            return False, "URL is empty"
        
        url = url.strip()
        
        # Basic URL validation
        try:
            parsed = urlparse(url)
            if not all([parsed.scheme, parsed.netloc]):
                return False, "Invalid URL format"
            
            if parsed.scheme not in ['http', 'https']:
                return False, "Only HTTP/HTTPS URLs are supported"
                
        except Exception as e:
            return False, f"URL parsing error: {e}"
        
        # Check against known patterns
        pattern_matched = False
        for repo_name, pattern in self.url_patterns.items():
            if re.match(pattern, url):
                pattern_matched = True
                break
        
        if not pattern_matched:
            return False, "URL does not match known repository patterns"
        
        # Check for file extension in URL
        if not self._has_valid_extension(url, model_type):
            return False, f"URL does not contain valid {model_type} file extension"
        
        # Test URL accessibility (HEAD request)
        if HAS_REQUESTS:
            try:
                response = requests.head(url, timeout=10, allow_redirects=True)
                if response.status_code != 200:
                    return False, f"URL returned status code: {response.status_code}"
                
                # Check content type if available
                content_type = response.headers.get('content-type', '').lower()
                if 'text/html' in content_type and not url.endswith(('.html', '.htm')):
                    return False, "URL appears to be a webpage, not a direct file link"
                
                # Check content length
                content_length = response.headers.get('content-length')
                if content_length:
                    size = int(content_length)
                    max_size = self.size_limits.get(model_type, self.size_limits['checkpoint'])
                    if size > max_size:
                        return False, f"File size ({size/1024/1024:.1f}MB) exceeds limit for {model_type}"
                
            except requests.RequestException as e:
                return False, f"URL accessibility check failed: {e}"
        else:
            # Skip accessibility check if requests not available
            print("⚠️ Requests module not available. Skipping URL accessibility check.")
        
        return True, "Valid URL"
    
    def _has_valid_extension(self, url: str, model_type: str) -> bool:
        """Check if URL has valid file extension for model type"""
        valid_extensions = self.supported_extensions.get(model_type, ['.safetensors'])
        
        for ext in valid_extensions:
            if url.lower().endswith(ext):
                return True
        
        return False
    
    def validate_model_name(self, name: str) -> Tuple[bool, str]:
        """
        Validate model name
        
        Args:
            name: Model name to validate
            
        Returns:
            (is_valid, error_message)
        """
        if not name or not name.strip():
            return False, "Model name is empty"
        
        name = name.strip()
        
        # Length check
        if len(name) > 100:
            return False, "Model name too long (max 100 characters)"
        
        if len(name) < 2:
            return False, "Model name too short (min 2 characters)"
        
        # Character check
        if not re.match(r'^[a-zA-Z0-9_\-\s\.]+$', name):
            return False, "Model name contains invalid characters"
        
        # Reserved names
        reserved_names = ['con', 'prn', 'aux', 'nul', 'com1', 'com2', 'lpt1', 'lpt2']
        if name.lower() in reserved_names:
            return False, f"Model name '{name}' is reserved"
        
        return True, "Valid name"
    
    def validate_model_file(self, file_path: Path, model_type: str = 'checkpoint') -> Tuple[bool, str]:
        """
        Validate a downloaded model file
        
        Args:
            file_path: Path to the model file
            model_type: Type of model
            
        Returns:
            (is_valid, error_message)
        """
        if not file_path.exists():
            return False, "File does not exist"
        
        if not file_path.is_file():
            return False, "Path is not a file"
        
        # Check file size
        try:
            file_size = file_path.stat().st_size
            if file_size == 0:
                return False, "File is empty"
            
            max_size = self.size_limits.get(model_type, self.size_limits['checkpoint'])
            if file_size > max_size:
                return False, f"File size ({file_size/1024/1024:.1f}MB) exceeds limit for {model_type}"
            
            min_size = 1024  # 1KB minimum
            if file_size < min_size:
                return False, f"File size ({file_size} bytes) is too small"
            
        except OSError as e:
            return False, f"Cannot read file size: {e}"
        
        # Check file extension
        valid_extensions = self.supported_extensions.get(model_type, ['.safetensors'])
        if file_path.suffix.lower() not in valid_extensions:
            return False, f"Invalid file extension for {model_type}"
        
        # Basic file integrity check
        try:
            with open(file_path, 'rb') as f:
                # Try to read first and last 1KB
                f.seek(0)
                first_kb = f.read(1024)
                
                f.seek(-1024, 2)  # Seek to last 1KB
                last_kb = f.read(1024)
                
                if not first_kb or not last_kb:
                    return False, "File appears to be corrupted"
                
                # For safetensors files, check header
                if file_path.suffix.lower() == '.safetensors':
                    if not first_kb.startswith(b'__metadata__'):
                        return False, "Invalid safetensors file header"
                
        except Exception as e:
            return False, f"File integrity check failed: {e}"
        
        return True, "Valid file"
    
    def validate_model_entry(self, model_info: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate a complete model entry
        
        Args:
            model_info: Model dictionary
            
        Returns:
            (is_valid, list_of_errors)
        """
        errors = []
        
        # Check required fields
        required_fields = ['type', 'url', 'name']
        for field in required_fields:
            if field not in model_info:
                errors.append(f"Missing required field: {field}")
        
        if errors:
            return False, errors
        
        # Validate model type
        if model_info['type'] not in ['$ckpt', '$lora', '$vae']:
            errors.append(f"Invalid model type: {model_info['type']}")
        
        # Convert type for validation
        type_mapping = {'$ckpt': 'checkpoint', '$lora': 'lora', '$vae': 'vae'}
        validation_type = type_mapping.get(model_info['type'], 'checkpoint')
        
        # Validate URL
        url_valid, url_error = self.validate_model_url(model_info['url'], validation_type)
        if not url_valid:
            errors.append(f"URL validation failed: {url_error}")
        
        # Validate name
        name_valid, name_error = self.validate_model_name(model_info['name'])
        if not name_valid:
            errors.append(f"Name validation failed: {name_error}")
        
        # Validate target directory if provided
        if 'target_directory' in model_info:
            target_dir = Path(model_info['target_directory'])
            if not target_dir.exists():
                try:
                    target_dir.mkdir(parents=True, exist_ok=True)
                except Exception as e:
                    errors.append(f"Cannot create target directory: {e}")
        
        return len(errors) == 0, errors
    
    def check_model_integrity(self, file_path: Path, expected_hash: Optional[str] = None) -> Tuple[bool, str]:
        """
        Check model file integrity with optional hash verification
        
        Args:
            file_path: Path to model file
            expected_hash: Optional SHA256 hash for verification
            
        Returns:
            (is_valid, status_message)
        """
        if not file_path.exists():
            return False, "File does not exist"
        
        try:
            # Calculate file hash
            sha256_hash = hashlib.sha256()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            
            actual_hash = sha256_hash.hexdigest()
            
            if expected_hash:
                if actual_hash.lower() == expected_hash.lower():
                    return True, f"Hash verification successful: {actual_hash[:16]}..."
                else:
                    return False, f"Hash mismatch: expected {expected_hash[:16]}..., got {actual_hash[:16]}..."
            else:
                return True, f"File integrity verified: {actual_hash[:16]}..."
                
        except Exception as e:
            return False, f"Integrity check failed: {e}"
    
    def get_file_info(self, file_path: Path) -> Dict[str, Any]:
        """
        Get detailed information about a model file
        
        Args:
            file_path: Path to model file
            
        Returns:
            Dictionary with file information
        """
        if not file_path.exists():
            return {'exists': False}
        
        try:
            stat = file_path.stat()
            
            info = {
                'exists': True,
                'size': stat.st_size,
                'size_mb': stat.st_size / (1024 * 1024),
                'modified': stat.st_mtime,
                'extension': file_path.suffix.lower(),
                'name': file_path.name,
                'stem': file_path.stem
            }
            
            # Try to determine model type from extension and path
            parent_name = file_path.parent.name.lower()
            if 'checkpoint' in parent_name or info['extension'] in ['.safetensors', '.ckpt']:
                info['type'] = 'checkpoint'
            elif 'lora' in parent_name:
                info['type'] = 'lora'
            elif 'vae' in parent_name or info['extension'] == '.pt':
                info['type'] = 'vae'
            else:
                info['type'] = 'unknown'
            
            return info
            
        except Exception as e:
            return {'exists': False, 'error': str(e)}
    
    def validate_download_prerequisites(self) -> Tuple[bool, List[str]]:
        """
        Validate that download prerequisites are met
        
        Returns:
            (is_ready, list_of_issues)
        """
        issues = []
        
        # Check internet connectivity
        if HAS_REQUESTS:
            try:
                response = requests.get('https://httpbin.org/get', timeout=5)
                if response.status_code != 200:
                    issues.append("Internet connectivity test failed")
            except:
                issues.append("No internet connection available")
        else:
            issues.append("Requests module not available for connectivity check")
        
        # Check disk space (at least 1GB free)
        try:
            import shutil
            total, used, free = shutil.disk_usage('.')
            free_gb = free / (1024**3)
            if free_gb < 1:
                issues.append(f"Insufficient disk space: {free_gb:.1f}GB free (need at least 1GB)")
        except:
            issues.append("Cannot check disk space")
        
        # Check write permissions in current directory
        try:
            test_file = Path('.download_test')
            test_file.touch()
            test_file.unlink()
        except:
            issues.append("No write permissions in current directory")
        
        return len(issues) == 0, issues
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe file system operations
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove or replace invalid characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        
        # Remove leading/trailing whitespace and dots
        sanitized = sanitized.strip('. ')
        
        # Limit length
        if len(sanitized) > 200:
            name, ext = os.path.splitext(sanitized)
            sanitized = name[:200-len(ext)] + ext
        
        # Ensure it's not empty
        if not sanitized:
            sanitized = "unnamed_model"
        
        return sanitized