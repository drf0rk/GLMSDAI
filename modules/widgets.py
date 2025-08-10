from typing import Dict, List, Any, Optional, Callable

try:
    import ipywidgets as widgets
    from IPython.display import display, HTML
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
    
    class display:
        @staticmethod
        def display(obj):
            pass

from webui_manager import WebUIManager
from config import ConfigManager

class WidgetManager:
    """Widget creation and management"""
    
    def __init__(self, config_manager: ConfigManager, webui_manager: WebUIManager):
        self.config_manager = config_manager
        self.webui_manager = webui_manager
        self.widgets = {}
        self.callbacks = {}
    
    def create_webui_selector(self) -> widgets.Dropdown:
        """Create WebUI selection dropdown"""
        # Get current selection from config
        current_webui = self.config_manager.get_config('webui.selected') or 'Forge'
        
        # Get available options
        options = self.webui_manager.get_webui_options()
        
        # Ensure current selection is valid
        if current_webui not in options:
            current_webui = options[0]
        
        # Create dropdown
        selector = widgets.Dropdown(
            options=options,
            value=current_webui,
            description='WebUI:',
            style={'description_width': 'initial'},
            layout=widgets.Layout(width='300px')
        )
        
        # Add change handler
        def on_webui_change(change):
            if change['type'] == 'change' and change['name'] == 'value':
                self.config_manager.update_config('webui.selected', change['new'])
                self._update_webui_info(change['new'])
        
        selector.observe(on_webui_change, names='value')
        
        self.widgets['webui_selector'] = selector
        return selector
    
    def create_model_input(self) -> widgets.Textarea:
        """Create model input textarea"""
        # Get current input from config
        current_input = self.config_manager.get_config('models.text_input') or ''
        
        # Create textarea with helpful placeholder
        input_widget = widgets.Textarea(
            value=current_input,
            placeholder='Enter model URLs (one per line):\n'
                       '$ckpt https://huggingface.co/model1/model.safetensors\n'
                       '$lora https://huggingface.co/lora1/lora.safetensors\n'
                       '$vae https://huggingface.co/vae1/vae.safetensors',
            description='Models:',
            layout=widgets.Layout(width='600px', height='150px'),
            style={'description_width': 'initial'}
        )
        
        # Add change handler to save to config
        def on_model_change(change):
            if change['type'] == 'change' and change['name'] == 'value':
                self.config_manager.update_config('models.text_input', change['new'])
                self._update_model_info(change['new'])
        
        input_widget.observe(on_model_change, names='value')
        
        self.widgets['model_input'] = input_widget
        return input_widget
    
    def create_action_buttons(self) -> widgets.HBox:
        """Create action buttons"""
        # Launch button
        launch_button = widgets.Button(
            description='Launch WebUI',
            button_style='success',
            layout=widgets.Layout(width='150px'),
            tooltip='Launch the selected WebUI with configured models'
        )
        
        # Validate button
        validate_button = widgets.Button(
            description='Validate Input',
            button_style='info',
            layout=widgets.Layout(width='150px'),
            tooltip='Validate model URLs and configuration'
        )
        
        # Clear button
        clear_button = widgets.Button(
            description='Clear Models',
            button_style='warning',
            layout=widgets.Layout(width='150px'),
            tooltip='Clear all model URLs'
        )
        
        # Create button container
        button_box = widgets.HBox([
            launch_button, validate_button, clear_button
        ], layout=widgets.Layout(
            justify_content='flex-start',
            gap='10px',
            margin='10px 0'
        ))
        
        self.widgets['launch_button'] = launch_button
        self.widgets['validate_button'] = validate_button
        self.widgets['clear_button'] = clear_button
        self.widgets['button_box'] = button_box
        
        return button_box
    
    def create_status_display(self) -> widgets.Output:
        """Create status display output"""
        status_output = widgets.Output(
            layout=widgets.Layout(
                width='100%',
                max_height='300px',
                overflow_y='auto',
                border='1px solid #ddd',
                padding='10px',
                margin='10px 0'
            )
        )
        
        self.widgets['status_output'] = status_output
        return status_output
    
    def create_info_display(self) -> widgets.VBox:
        """Create information display panels"""
        # WebUI info panel
        webui_info = widgets.HTML(
            value=self._get_webui_info_html(),
            layout=widgets.Layout(
                width='100%',
                padding='10px',
                border='1px solid #e0e0e0',
                border_radius='5px',
                margin='10px 0'
            )
        )
        
        # Model info panel
        model_info = widgets.HTML(
            value=self._get_model_info_html(),
            layout=widgets.Layout(
                width='100%',
                padding='10px',
                border='1px solid #e0e0e0',
                border_radius='5px',
                margin='10px 0'
            )
        )
        
        info_box = widgets.VBox([
            webui_info, model_info
        ])
        
        self.widgets['webui_info'] = webui_info
        self.widgets['model_info'] = model_info
        self.widgets['info_box'] = info_box
        
        return info_box
    
    def setup_widget_layout(self) -> widgets.VBox:
        """Setup complete widget layout"""
        # Create all widgets
        webui_selector = self.create_webui_selector()
        model_input = self.create_model_input()
        action_buttons = self.create_action_buttons()
        status_display = self.create_status_display()
        info_display = self.create_info_display()
        
        # Create main layout
        main_layout = widgets.VBox([
            widgets.HTML("<h3>🎯 LSDAI Configuration</h3>"),
            webui_selector,
            model_input,
            action_buttons,
            info_display,
            status_display
        ])
        
        self.widgets['main_layout'] = main_layout
        
        # Initialize info displays
        self._update_webui_info(webui_selector.value)
        self._update_model_info(model_input.value)
        
        return main_layout
    
    def register_callback(self, widget_name: str, callback: Callable):
        """Register a callback for a widget"""
        if widget_name in self.widgets:
            self.callbacks[widget_name] = callback
            self.widgets[widget_name].on_click(callback)
    
    def get_widget(self, widget_name: str) -> Optional[Any]:
        """Get a widget by name"""
        return self.widgets.get(widget_name)
    
    def update_status(self, message: str, level: str = 'info'):
        """Update status display"""
        status_output = self.widgets.get('status_output')
        if status_output:
            with status_output:
                print(f"[{level.upper()}] {message}")
    
    def _update_webui_info(self, webui_name: str):
        """Update WebUI information display"""
        webui_info = self.widgets.get('webui_info')
        if webui_info:
            webui_info.value = self._get_webui_info_html(webui_name)
    
    def _update_model_info(self, model_text: str):
        """Update model information display"""
        model_info = self.widgets.get('model_info')
        if model_info:
            model_info.value = self._get_model_info_html(model_text)
    
    def _get_webui_info_html(self, webui_name: str = None) -> str:
        """Get WebUI information HTML"""
        if webui_name is None:
            webui_name = self.config_manager.get_config('webui.selected') or 'Forge'
        
        webui_info = self.webui_manager.get_webui_info(webui_name)
        launch_args = self.webui_manager.get_launch_args(webui_name)
        features = self.webui_manager.get_webui_features(webui_name)
        
        features_html = ', '.join([f"<span class='feature'>{feature}</span>" for feature in features])
        
        return f"""
        <div class="webui-info">
            <h4>🎮 {webui_info['name']}</h4>
            <p><strong>Description:</strong> {webui_info['description']}</p>
            <p><strong>Launch Args:</strong> <code>{launch_args}</code></p>
            <p><strong>Features:</strong> {features_html}</p>
        </div>
        """
    
    def _get_model_info_html(self, model_text: str = None) -> str:
        """Get model information HTML"""
        if model_text is None:
            model_text = self.config_manager.get_config('models.text_input') or ''
        
        parsed_models = self.webui_manager.parse_model_input(model_text)
        
        if not parsed_models:
            return """
            <div class="model-info">
                <h4>📦 Model Information</h4>
                <p>No models specified. Add model URLs above.</p>
            </div>
            """
        
        # Count by type
        type_counts = {}
        for model in parsed_models:
            model_type = model['type']
            type_counts[model_type] = type_counts.get(model_type, 0) + 1
        
        # Generate HTML
        model_items = []
        for model_type, count in type_counts.items():
            type_info = self.webui_manager.webui_data.MODEL_TYPES.get(model_type, {})
            type_name = type_info.get('name', model_type)
            model_items.append(f"<li><strong>{type_name}:</strong> {count}</li>")
        
        return f"""
        <div class="model-info">
            <h4>📦 Model Information</h4>
            <p><strong>Total Models:</strong> {len(parsed_models)}</p>
            <ul>
                {''.join(model_items)}
            </ul>
        </div>
        """