"""
Download Management Module for LSDAI
Handles model downloads with progress tracking and error handling
"""

import os
import time
from typing import Dict, List, Any, Optional, Callable
from pathlib import Path
from urllib.parse import urlparse

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    import ipywidgets as widgets
    from IPython.display import display
    HAS_WIDGETS = True
except ImportError:
    HAS_WIDGETS = False


class ModelDownloader:
    """Handles model downloads with progress tracking"""
    
    def __init__(self):
        if not HAS_REQUESTS:
            print("⚠️ Requests module not available. Download functionality will be limited.")
            return
            
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'LSDAI-Cloud-Native/1.0'
        })
        
        # Download settings
        self.chunk_size = 8192  # 8KB chunks
        self.max_retries = 3
        self.retry_delay = 2  # seconds
        self.timeout = 30  # seconds
        
        # Progress tracking
        self.active_downloads = {}
        self.progress_widgets = {}
    
    def download_model(self, model_info: Dict[str, Any], progress_callback: Optional[Callable] = None) -> bool:
        """
        Download a single model
        
        Args:
            model_info: Model dictionary from model manager
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if successful, False otherwise
        """
        if not HAS_REQUESTS:
            print("❌ Requests module not available. Cannot download models.")
            return False
            
        url = model_info['url']
        target_path = model_info['download_path']
        
        print(f"📥 Starting download: {model_info['name']}")
        print(f"   URL: {url}")
        print(f"   Target: {target_path}")
        
        # Create target directory if it doesn't exist
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Check if file already exists
        if target_path.exists():
            file_size = target_path.stat().st_size
            if file_size > 0:
                print(f"⚠️ File already exists: {target_path}")
                return True
        
        # Attempt download with retries
        for attempt in range(self.max_retries):
            try:
                success = self._download_with_progress(url, target_path, model_info, progress_callback)
                if success:
                    print(f"✅ Download completed: {model_info['name']}")
                    return True
                    
            except Exception as e:
                print(f"❌ Download attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay * (2 ** attempt)  # Exponential backoff
                    print(f"⏳ Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    print(f"💀 Max retries exceeded for {model_info['name']}")
        
        return False
    
    def _download_with_progress(self, url: str, target_path: Path, model_info: Dict[str, Any], 
                              progress_callback: Optional[Callable] = None) -> bool:
        """Download file with progress tracking"""
        
        try:
            # Start download
            response = self.session.get(url, stream=True, timeout=self.timeout)
            response.raise_for_status()
            
            # Get file size
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            start_time = time.time()
            
            # Create progress widget if available
            progress_widget = self._create_progress_widget(model_info['name'], total_size)
            
            # Download file
            with open(target_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=self.chunk_size):
                    if chunk:  # Filter out keep-alive chunks
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        # Update progress
                        progress_percent = (downloaded / total_size * 100) if total_size > 0 else 0
                        speed = downloaded / (time.time() - start_time) if time.time() > start_time else 0
                        
                        # Update widget
                        if progress_widget:
                            self._update_progress_widget(progress_widget, progress_percent, downloaded, total_size, speed)
                        
                        # Call callback if provided
                        if progress_callback:
                            progress_callback({
                                'model_name': model_info['name'],
                                'downloaded': downloaded,
                                'total_size': total_size,
                                'progress': progress_percent,
                                'speed': speed
                            })
            
            # Clean up widget
            if progress_widget:
                self._cleanup_progress_widget(progress_widget)
            
            # Verify download
            if target_path.exists() and target_path.stat().st_size > 0:
                model_info['file_size'] = target_path.stat().st_size
                model_info['download_path'] = str(target_path)
                return True
            else:
                target_path.unlink(missing_ok=True)
                return False
                
        except Exception as e:
            # Clean up partial download
            if target_path.exists():
                target_path.unlink(missing_ok=True)
            raise e
    
    def _create_progress_widget(self, model_name: str, total_size: int) -> Optional[Dict]:
        """Create progress tracking widget"""
        if not HAS_WIDGETS:
            return None
        
        try:
            # Create progress bar
            progress_bar = widgets.FloatProgress(
                value=0.0,
                min=0.0,
                max=100.0,
                description=model_name[:30] + '...' if len(model_name) > 30 else model_name,
                bar_style='info',
                layout=widgets.Layout(width='80%', margin='0 0 5px 0')
            )
            
            # Create status label
            status_label = widgets.Label(
                value="Preparing download...",
                layout=widgets.Layout(width='80%')
            )
            
            # Create container
            container = widgets.VBox([
                progress_bar,
                status_label
            ])
            
            # Display widget
            display(container)
            
            return {
                'progress_bar': progress_bar,
                'status_label': status_label,
                'container': container
            }
            
        except Exception as e:
            print(f"⚠️ Could not create progress widget: {e}")
            return None
    
    def _update_progress_widget(self, widget: Dict, progress: float, downloaded: int, 
                              total_size: int, speed: float):
        """Update progress widget"""
        if not widget:
            return
        
        try:
            # Update progress bar
            widget['progress_bar'].value = progress
            
            # Update status label
            if total_size > 0:
                downloaded_mb = downloaded / (1024 * 1024)
                total_mb = total_size / (1024 * 1024)
                speed_mb = speed / (1024 * 1024)
                
                status_text = f"{downloaded_mb:.1f}MB / {total_mb:.1f}MB ({progress:.1f}%) - {speed_mb:.1f}MB/s"
            else:
                downloaded_mb = downloaded / (1024 * 1024)
                speed_mb = speed / (1024 * 1024)
                status_text = f"{downloaded_mb:.1f}MB downloaded - {speed_mb:.1f}MB/s"
            
            widget['status_label'].value = status_text
            
        except Exception as e:
            print(f"⚠️ Error updating progress widget: {e}")
    
    def _cleanup_progress_widget(self, widget: Dict):
        """Clean up progress widget"""
        if not widget:
            return
        
        try:
            # Update to show completion
            widget['progress_bar'].bar_style = 'success'
            widget['progress_bar'].value = 100.0
            widget['status_label'].value = "✅ Download completed!"
            
        except Exception as e:
            print(f"⚠️ Error cleaning up progress widget: {e}")
    
    def download_multiple_models(self, models: List[Dict[str, Any]], 
                               progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """
        Download multiple models sequentially
        
        Args:
            models: List of model dictionaries
            progress_callback: Optional callback for progress updates
            
        Returns:
            Download results summary
        """
        if not models:
            return {'total': 0, 'successful': 0, 'failed': 0, 'results': []}
        
        print(f"🚀 Starting download of {len(models)} models")
        
        results = []
        successful = 0
        failed = 0
        
        for i, model in enumerate(models, 1):
            print(f"\n📥 [{i}/{len(models)}] Downloading: {model['name']}")
            
            # Set download path
            model['download_path'] = model.get('target_directory', Path('models')) / f"{model['name']}.safetensors"
            
            # Download model
            success = self.download_model(model, progress_callback)
            
            # Update model status
            if success:
                model['status'] = 'downloaded'
                successful += 1
                print(f"✅ Successfully downloaded: {model['name']}")
            else:
                model['status'] = 'failed'
                model['error'] = 'Download failed after retries'
                failed += 1
                print(f"❌ Failed to download: {model['name']}")
            
            results.append(model.copy())
            
            # Small delay between downloads
            if i < len(models):
                time.sleep(1)
        
        # Summary
        print(f"\n📊 Download Summary:")
        print(f"   Total: {len(models)}")
        print(f"   Successful: {successful}")
        print(f"   Failed: {failed}")
        print(f"   Success Rate: {successful/len(models)*100:.1f}%")
        
        return {
            'total': len(models),
            'successful': successful,
            'failed': failed,
            'results': results
        }
    
    def validate_download(self, model_info: Dict[str, Any]) -> bool:
        """
        Validate that a downloaded file is complete
        
        Args:
            model_info: Model dictionary with download information
            
        Returns:
            True if valid, False otherwise
        """
        try:
            download_path = Path(model_info['download_path'])
            
            if not download_path.exists():
                return False
            
            # Check file size
            file_size = download_path.stat().st_size
            if file_size == 0:
                return False
            
            # If we expected a size, check it
            expected_size = model_info.get('file_size')
            if expected_size and file_size != expected_size:
                return False
            
            # Basic file integrity check (try to read first few bytes)
            try:
                with open(download_path, 'rb') as f:
                    f.read(1024)  # Read first 1KB
                return True
            except:
                return False
                
        except Exception as e:
            print(f"❌ Error validating download: {e}")
            return False
    
    def get_download_statistics(self, models: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get download statistics"""
        if not models:
            return {}
        
        stats = {
            'total_models': len(models),
            'total_size': 0,
            'downloaded_size': 0,
            'by_status': {},
            'by_type': {}
        }
        
        for model in models:
            # Count by status
            status = model.get('status', 'unknown')
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
            
            # Count by type
            model_type = model.get('type', 'unknown')
            stats['by_type'][model_type] = stats['by_type'].get(model_type, 0) + 1
            
            # Add sizes
            file_size = model.get('file_size', 0)
            stats['total_size'] += file_size
            
            if status == 'downloaded':
                stats['downloaded_size'] += file_size
        
        return stats
    
    def cleanup_failed_downloads(self, models: List[Dict[str, Any]]) -> int:
        """Remove failed download files"""
        cleaned = 0
        
        for model in models:
            if model.get('status') == 'failed':
                download_path = Path(model.get('download_path', ''))
                if download_path.exists():
                    try:
                        download_path.unlink()
                        cleaned += 1
                        print(f"🧹 Cleaned up failed download: {download_path}")
                    except Exception as e:
                        print(f"⚠️ Could not clean up {download_path}: {e}")
        
        print(f"🧹 Cleaned up {cleaned} failed downloads")
        return cleaned