from typing import Dict, List, Any, Optional, Callable
import json

try:
    import ipywidgets as widgets
    from IPython.display import display, HTML, Javascript
    HAS_WIDGETS = True
except ImportError:
    HAS_WIDGETS = False
    # Create dummy classes for testing
    class widgets:
        class Dropdown:
            def __init__(self, **kwargs):
                self.options = kwargs.get('options', [])
                self.value = kwargs.get('value')
                self.description = kwargs.get('description', '')
            def observe(self, handler, names):
                pass
        class Textarea:
            def __init__(self, **kwargs):
                self.value = kwargs.get('value', '')
                self.description = kwargs.get('description', '')
            def observe(self, handler, names):
                pass
        class Button:
            def __init__(self, **kwargs):
                self.description = kwargs.get('description', '')
                self.button_style = kwargs.get('button_style', '')
            def on_click(self, handler):
                pass
        class HBox:
            def __init__(self, children, **kwargs):
                self.children = children
        class VBox:
            def __init__(self, children, **kwargs):
                self.children = children
        class HTML:
            def __init__(self, value, **kwargs):
                self.value = value
        class Output:
            def __init__(self, **kwargs):
                pass
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
        class Layout:
            def __init__(self, **kwargs):
                pass
        class Accordion:
            def __init__(self, **kwargs):
                self.children = []
                self.selected_index = None
                self.set_title = lambda i, title: None
                def add_child(self, title, content):
                    self.children.append(content)
                    return len(self.children) - 1
    
    class display:
        @staticmethod
        def display(obj):
            pass
        @staticmethod
        def Javascript(code):
            pass

from webui_manager import WebUIManager
from config import ConfigManager

class EnhancedWidgetManager:
    """Enhanced widget creation and management with advanced UI features"""
    
    def __init__(self, config_manager: ConfigManager, webui_manager: WebUIManager):
        self.config_manager = config_manager
        self.webui_manager = webui_manager
        self.widgets = {}
        self.callbacks = {}
        self.enhancement_features = {
            'animations': True,
            'tooltips': True,
            'keyboard_shortcuts': True,
            'auto_save': True,
            'theme_toggle': True,
            'expandable_sections': True,
            'progress_bars': True,
            'form_validation': True
        }
    
    def create_enhanced_webui_selector(self) -> widgets.Dropdown:
        """Create enhanced WebUI selection dropdown with tooltips and styling"""
        current_webui = self.config_manager.get_config('webui.selected') or 'Forge'
        options = self.webui_manager.get_webui_options()
        
        if current_webui not in options:
            current_webui = options[0]
        
        # Enhanced dropdown with styling
        selector = widgets.Dropdown(
            options=options,
            value=current_webui,
            description='🎮 WebUI:',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='350px', margin='10px 0'),
            tooltip='Select the Stable Diffusion WebUI to launch'
        )
        
        # Add enhanced change handler
        def on_webui_change(change):
            if change['type'] == 'change' and change['name'] == 'value':
                self.config_manager.update_config('webui.selected', change['new'])
                self._update_webui_info(change['new'])
                self._show_status_message(f"WebUI changed to {change['new']}", 'info')
        
        selector.observe(on_webui_change, names='value')
        
        self.widgets['webui_selector'] = selector
        return selector
    
    def create_enhanced_model_input(self) -> widgets.Textarea:
        """Create enhanced model input with validation and auto-save"""
        current_input = self.config_manager.get_config('models.text_input') or ''
        
        # Enhanced textarea with better styling
        input_widget = widgets.Textarea(
            value=current_input,
            placeholder='Enter model URLs (one per line):\n'
                       '$ckpt https://huggingface.co/model1/model.safetensors [Model Name 1]\n'
                       '$lora https://huggingface.co/lora1/lora.safetensors [LoRA Name 1]\n'
                       '$vae https://huggingface.co/vae1/vae.safetensors [VAE Name 1]',
            description='📦 Models:',
            layout=widgets.Layout(width='100%', height='180px', margin='10px 0'),
            style={'description_width': 'initial'},
            tooltip='Enter model URLs with optional names in brackets. Use $ckpt, $lora, or $vae prefixes.'
        )
        
        # Enhanced change handler with validation
        def on_model_change(change):
            if change['type'] == 'change' and change['name'] == 'value':
                self.config_manager.update_config('models.text_input', change['new'])
                self._update_model_info(change['new'])
                
                # Validate input in real-time
                validation_result = self._validate_model_input(change['new'])
                if validation_result['valid']:
                    self._show_status_message(f"Valid input: {validation_result['count']} models", 'success')
                else:
                    self._show_status_message(f"Invalid input: {validation_result['error']}", 'warning')
        
        input_widget.observe(on_model_change, names='value')
        
        self.widgets['model_input'] = input_widget
        return input_widget
    
    def create_enhanced_action_buttons(self) -> widgets.HBox:
        """Create enhanced action buttons with improved styling and functionality"""
        # Launch button with enhanced styling
        launch_button = widgets.Button(
            description='🚀 Launch WebUI',
            button_style='success',
            layout=widgets.Layout(width='180px', height='45px', margin='5px'),
            tooltip='Launch the selected WebUI with configured models\n(Ctrl+Enter)',
            icon='rocket'
        )
        
        # Validate button
        validate_button = widgets.Button(
            description='✅ Validate Input',
            button_style='info',
            layout=widgets.Layout(width='180px', height='45px', margin='5px'),
            tooltip='Validate model URLs and configuration\n(Ctrl+Shift+V)',
            icon='check'
        )
        
        # Clear button
        clear_button = widgets.Button(
            description='🧹 Clear Models',
            button_style='warning',
            layout=widgets.Layout(width='180px', height='45px', margin='5px'),
            tooltip='Clear all model URLs\n(Ctrl+Shift+C)',
            icon='trash'
        )
        
        # Save button (new)
        save_button = widgets.Button(
            description='💾 Save Config',
            button_style='primary',
            layout=widgets.Layout(width='180px', height='45px', margin='5px'),
            tooltip='Save current configuration\n(Ctrl+Shift+S)',
            icon='save'
        )
        
        # Create enhanced button container
        button_box = widgets.HBox([
            launch_button, validate_button, clear_button, save_button
        ], layout=widgets.Layout(
            justify_content='space-between',
            gap='15px',
            margin='20px 0',
            padding='15px',
            background_color='#f8f9fa',
            border_radius='10px'
        ))
        
        self.widgets['launch_button'] = launch_button
        self.widgets['validate_button'] = validate_button
        self.widgets['clear_button'] = clear_button
        self.widgets['save_button'] = save_button
        self.widgets['button_box'] = button_box
        
        return button_box
    
    def create_enhanced_status_display(self) -> widgets.Output:
        """Create enhanced status display with improved styling and features"""
        status_output = widgets.Output(
            layout=widgets.Layout(
                width='100%',
                max_height='400px',
                overflow_y='auto',
                border='2px solid #dee2e6',
                padding='15px',
                margin='15px 0',
                border_radius='10px',
                background_color='#f8f9fa',
                font_family='monospace'
            )
        )
        
        self.widgets['status_output'] = status_output
        return status_output
    
    def create_enhanced_info_display(self) -> widgets.Accordion:
        """Create enhanced information display with accordion functionality"""
        # WebUI info panel
        webui_info = widgets.HTML(
            value=self._get_enhanced_webui_info_html(),
            layout=widgets.Layout(
                width='100%',
                padding='20px',
                border='2px solid #e9ecef',
                border_radius='10px',
                margin='10px 0',
                background_color='white'
            )
        )
        
        # Model info panel
        model_info = widgets.HTML(
            value=self._get_enhanced_model_info_html(),
            layout=widgets.Layout(
                width='100%',
                padding='20px',
                border='2px solid #e9ecef',
                border_radius='10px',
                margin='10px 0',
                background_color='white'
            )
        )
        
        # System info panel (new)
        system_info = widgets.HTML(
            value=self._get_system_info_html(),
            layout=widgets.Layout(
                width='100%',
                padding='20px',
                border='2px solid #e9ecef',
                border_radius='10px',
                margin='10px 0',
                background_color='white'
            )
        )
        
        # Create accordion
        accordion = widgets.Accordion(
            children=[webui_info, model_info, system_info],
            layout=widgets.Layout(width='100%', margin='15px 0')
        )
        
        accordion.set_title(0, '🎮 WebUI Information')
        accordion.set_title(1, '📦 Model Information')
        accordion.set_title(2, '💻 System Information')
        
        # Set default open tab
        accordion.selected_index = 0
        
        self.widgets['webui_info'] = webui_info
        self.widgets['model_info'] = model_info
        self.widgets['system_info'] = system_info
        self.widgets['info_accordion'] = accordion
        
        return accordion
    
    def create_progress_display(self) -> widgets.VBox:
        """Create enhanced progress display with animated progress bars"""
        # Progress bar container
        progress_container = widgets.HTML(
            value="""
            <div class="lsdai-progress-container" style="display: none;">
                <h4>⬇️ Download Progress</h4>
                <div class="lsdai-progress">
                    <div class="lsdai-progress-bar" style="width: 0%"></div>
                </div>
                <div class="lsdai-progress-text">0%</div>
            </div>
            """,
            layout=widgets.Layout(width='100%', margin='15px 0')
        )
        
        # Progress details
        progress_details = widgets.Output(
            layout=widgets.Layout(
                width='100%',
                max_height='200px',
                overflow_y='auto',
                border='1px solid #dee2e6',
                padding='10px',
                margin='10px 0',
                border_radius='5px',
                background_color='#f8f9fa'
            )
        )
        
        progress_box = widgets.VBox([
            progress_container,
            progress_details
        ])
        
        self.widgets['progress_container'] = progress_container
        self.widgets['progress_details'] = progress_details
        self.widgets['progress_box'] = progress_box
        
        return progress_box
    
    def setup_enhanced_widget_layout(self) -> widgets.VBox:
        """Setup complete enhanced widget layout"""
        # Create all enhanced widgets
        webui_selector = self.create_enhanced_webui_selector()
        model_input = self.create_enhanced_model_input()
        action_buttons = self.create_enhanced_action_buttons()
        status_display = self.create_enhanced_status_display()
        info_display = self.create_enhanced_info_display()
        progress_display = self.create_progress_display()
        
        # Create enhanced header
        header_html = widgets.HTML(
            value="""
            <div class="lsdai-header">
                <h1>🎯 LSDAI Cloud-Native Launcher</h1>
                <p>Advanced Multi-WebUI Management for Cloud Environments</p>
            </div>
            """,
            layout=widgets.Layout(width='100%', margin='0 0 30px 0')
        )
        
        # Create main layout with sections
        main_layout = widgets.VBox([
            header_html,
            widgets.HTML("<div class='lsdai-section'><h3 class='lsdai-section-title'>⚙️ Configuration</h3></div>"),
            webui_selector,
            model_input,
            action_buttons,
            widgets.HTML("<div class='lsdai-section'><h3 class='lsdai-section-title'>📊 Information</h3></div>"),
            info_display,
            widgets.HTML("<div class='lsdai-section'><h3 class='lsdai-section-title'>📈 Status & Progress</h3></div>"),
            status_display,
            progress_display
        ])
        
        self.widgets['main_layout'] = main_layout
        self.widgets['header_html'] = header_html
        
        # Initialize displays
        self._update_webui_info(webui_selector.value)
        self._update_model_info(model_input.value)
        
        # Load enhanced CSS and JavaScript
        self._load_enhanced_assets()
        
        return main_layout
    
    def _load_enhanced_assets(self):
        """Load enhanced CSS and JavaScript files"""
        # Load enhanced CSS
        css_file = "css/enhanced-widgets.css"
        try:
            with open(css_file, 'r') as f:
                css_content = f.read()
                display(HTML(f"<style>{css_content}</style>"))
        except FileNotFoundError:
            print(f"⚠️ Enhanced CSS file not found: {css_file}")
        
        # Load enhanced JavaScript
        js_file = "js/enhanced-widgets.js"
        try:
            with open(js_file, 'r') as f:
                js_content = f.read()
                display(Javascript(js_content))
        except FileNotFoundError:
            print(f"⚠️ Enhanced JavaScript file not found: {js_file}")
    
    def _validate_model_input(self, model_text: str) -> Dict[str, Any]:
        """Validate model input and return validation result"""
        if not model_text.strip():
            return {'valid': True, 'count': 0, 'error': None}
        
        lines = model_text.strip().split('\n')
        valid_lines = 0
        errors = []
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            # Check if line starts with valid prefix
            if not any(line.startswith(prefix) for prefix in ['$ckpt', '$lora', '$vae']):
                errors.append(f"Line {line_num}: Missing prefix ($ckpt, $lora, or $vae)")
                continue
            
            # Check if URL is present
            if 'http' not in line:
                errors.append(f"Line {line_num}: Missing URL")
                continue
            
            valid_lines += 1
        
        return {
            'valid': len(errors) == 0,
            'count': valid_lines,
            'error': '; '.join(errors) if errors else None
        }
    
    def _show_status_message(self, message: str, level: str = 'info'):
        """Show status message with enhanced formatting"""
        status_output = self.widgets.get('status_output')
        if status_output:
            with status_output:
                timestamp = self._get_timestamp()
                status_class = f"status-{level}"
                print(f"[{timestamp}] {message}")
    
    def _get_timestamp(self) -> str:
        """Get formatted timestamp"""
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")
    
    def _update_webui_info(self, webui_name: str):
        """Update WebUI information display with enhanced formatting"""
        webui_info = self.widgets.get('webui_info')
        if webui_info:
            webui_info.value = self._get_enhanced_webui_info_html(webui_name)
    
    def _update_model_info(self, model_text: str):
        """Update model information display with enhanced formatting"""
        model_info = self.widgets.get('model_info')
        if model_info:
            model_info.value = self._get_enhanced_model_info_html(model_text)
    
    def _get_enhanced_webui_info_html(self, webui_name: str = None) -> str:
        """Get enhanced WebUI information HTML"""
        if webui_name is None:
            webui_name = self.config_manager.get_config('webui.selected') or 'Forge'
        
        webui_info = self.webui_manager.get_webui_info(webui_name)
        launch_args = self.webui_manager.get_launch_args(webui_name)
        features = self.webui_manager.get_webui_features(webui_name)
        
        features_html = ', '.join([f"<span class='feature'>{feature}</span>" for feature in features])
        
        # Add performance indicators
        performance_score = self._calculate_webui_performance(webui_name)
        performance_color = self._get_performance_color(performance_score)
        
        return f"""
        <div class="webui-info">
            <h4>🎮 {webui_info['name']}</h4>
            <p><strong>Description:</strong> {webui_info['description']}</p>
            <p><strong>Launch Args:</strong> <code>{launch_args}</code></p>
            <p><strong>Features:</strong> {features_html}</p>
            <p><strong>Performance Score:</strong> <span style="color: {performance_color}; font-weight: bold;">{performance_score}/100</span></p>
            <p><strong>Recommended for:</strong> {self._get_webui_recommendation(webui_name)}</p>
        </div>
        """
    
    def _get_enhanced_model_info_html(self, model_text: str = None) -> str:
        """Get enhanced model information HTML"""
        if model_text is None:
            model_text = self.config_manager.get_config('models.text_input') or ''
        
        parsed_models = self.webui_manager.parse_model_input(model_text)
        
        if not parsed_models:
            return """
            <div class="model-info">
                <h4>📦 Model Information</h4>
                <p>No models specified. Add model URLs above.</p>
                <p><strong>Tips:</strong></p>
                <ul>
                    <li>Use $ckpt for checkpoint models</li>
                    <li>Use $lora for LoRA models</li>
                    <li>Use $vae for VAE models</li>
                    <li>Add model names in brackets for better organization</li>
                </ul>
            </div>
            """
        
        # Enhanced statistics
        type_counts = {}
        total_size = 0
        for model in parsed_models:
            model_type = model['type']
            type_counts[model_type] = type_counts.get(model_type, 0) + 1
            # Estimate size (rough calculation)
            total_size += self._estimate_model_size(model['url'])
        
        # Generate enhanced HTML
        model_items = []
        for model_type, count in type_counts.items():
            type_info = self.webui_manager.webui_data.MODEL_TYPES.get(model_type, {})
            type_name = type_info.get('name', model_type)
            type_icon = type_info.get('icon', '📦')
            model_items.append(f"<li><strong>{type_icon} {type_name}:</strong> {count}</li>")
        
        size_str = self._format_size(total_size)
        
        return f"""
        <div class="model-info">
            <h4>📦 Model Information</h4>
            <p><strong>Total Models:</strong> {len(parsed_models)}</p>
            <p><strong>Estimated Size:</strong> {size_str}</p>
            <p><strong>Model Types:</strong></p>
            <ul>
                {''.join(model_items)}
            </ul>
            <div class="lsdai-progress" style="margin: 15px 0;">
                <div class="lsdai-progress-bar" style="width: {min(len(parsed_models) * 10, 100)}%"></div>
            </div>
        </div>
        """
    
    def _get_system_info_html(self) -> str:
        """Get system information HTML"""
        try:
            import psutil
            import platform
            
            # Get system information
            cpu_percent = psutil.cpu_percent()
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return f"""
            <div class="system-info">
                <h4>💻 System Information</h4>
                <p><strong>Platform:</strong> {platform.system()} {platform.release()}</p>
                <p><strong>Architecture:</strong> {platform.machine()}</p>
                <p><strong>Python:</strong> {platform.python_version()}</p>
                <p><strong>CPU Usage:</strong> {cpu_percent}%</p>
                <p><strong>Memory:</strong> {memory.percent}% used ({self._format_size(memory.available)} available)</p>
                <p><strong>Disk Space:</strong> {self._format_size(disk.free)} free</p>
            </div>
            """
        except ImportError:
            return """
            <div class="system-info">
                <h4>💻 System Information</h4>
                <p>System information monitoring requires psutil package.</p>
                <p>Install with: pip install psutil</p>
            </div>
            """
    
    def _calculate_webui_performance(self, webui_name: str) -> int:
        """Calculate performance score for WebUI (0-100)"""
        # Simple scoring based on features and optimization
        base_scores = {
            'Forge': 85,
            'A1111': 75,
            'ComfyUI': 90,
            'Fooocus': 80
        }
        return base_scores.get(webui_name, 70)
    
    def _get_performance_color(self, score: int) -> str:
        """Get color for performance score"""
        if score >= 80:
            return '#27ae60'  # Green
        elif score >= 60:
            return '#f39c12'  # Orange
        else:
            return '#e74c3c'  # Red
    
    def _get_webui_recommendation(self, webui_name: str) -> str:
        """Get recommendation for WebUI usage"""
        recommendations = {
            'Forge': 'Best performance and features balance',
            'A1111': 'Most stable and feature-rich',
            'ComfyUI': 'Advanced workflows and node-based',
            'Fooocus': 'Simplest user experience'
        }
        return recommendations.get(webui_name, 'General use')
    
    def _estimate_model_size(self, url: str) -> int:
        """Estimate model size based on URL patterns"""
        # Rough estimation based on common model sizes
        if 'safetensors' in url:
            if 'xl' in url.lower():
                return 6_000_000_000  # 6GB for SDXL
            else:
                return 2_000_000_000  # 2GB for SD 1.5
        elif '.ckpt' in url:
            return 4_000_000_000  # 4GB average
        elif 'lora' in url.lower():
            return 200_000_000  # 200MB average
        elif 'vae' in url.lower():
            return 300_000_000  # 300MB average
        return 1_000_000_000  # 1GB default
    
    def _format_size(self, size_bytes: int) -> str:
        """Format size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"
    
    def update_progress(self, percent: int, message: str = ""):
        """Update progress display"""
        progress_container = self.widgets.get('progress_container')
        progress_details = self.widgets.get('progress_details')
        
        if progress_container and progress_details:
            # Update progress bar
            progress_bar_html = f"""
            <div class="lsdai-progress-container" style="display: block;">
                <h4>⬇️ Download Progress</h4>
                <div class="lsdai-progress">
                    <div class="lsdai-progress-bar" style="width: {percent}%"></div>
                </div>
                <div class="lsdai-progress-text">{percent}%</div>
                {f'<p>{message}</p>' if message else ''}
            </div>
            """
            progress_container.value = progress_bar_html
            
            # Update progress details
            if message:
                with progress_details:
                    print(f"[{self._get_timestamp()}] {message}")
    
    def show_loading(self, widget_name: str, loading: bool = True):
        """Show/hide loading state for widget"""
        widget = self.widgets.get(widget_name)
        if widget and hasattr(widget, 'disabled'):
            widget.disabled = loading
            if loading:
                original_text = getattr(widget, 'description', '')
                widget.description = "⏳ Loading..."
                setattr(widget, '_original_text', original_text)
            else:
                original_text = getattr(widget, '_original_text', widget.description)
                widget.description = original_text
    
    # Override existing methods to add enhanced features
    def register_callback(self, widget_name: str, callback: Callable):
        """Register a callback for a widget with enhanced error handling"""
        if widget_name in self.widgets:
            self.callbacks[widget_name] = callback
            try:
                self.widgets[widget_name].on_click(callback)
            except Exception as e:
                print(f"⚠️ Failed to register callback for {widget_name}: {e}")
    
    def get_widget(self, widget_name: str) -> Optional[Any]:
        """Get a widget by name"""
        return self.widgets.get(widget_name)
    
    def update_status(self, message: str, level: str = 'info'):
        """Update status display with enhanced formatting"""
        self._show_status_message(message, level)
    
    def enable_enhancement(self, feature: str, enabled: bool = True):
        """Enable or disable enhancement features"""
        if feature in self.enhancement_features:
            self.enhancement_features[feature] = enabled
            print(f"✅ Enhancement '{feature}' {'enabled' if enabled else 'disabled'}")
        else:
            print(f"⚠️ Unknown enhancement feature: {feature}")
    
    def get_enabled_features(self) -> Dict[str, bool]:
        """Get all enabled enhancement features"""
        return self.enhancement_features.copy()