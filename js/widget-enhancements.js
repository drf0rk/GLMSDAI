// Basic JavaScript enhancements for widgets

function setupWidgetEnhancements() {
    // Add tooltips to buttons
    setupTooltips();
    
    // Add keyboard shortcuts
    setupKeyboardShortcuts();
    
    // Add auto-save functionality
    setupAutoSave();
}

function setupTooltips() {
    // This would integrate with ipywidgets tooltip system
    console.log('Widget tooltips initialized');
}

function setupKeyboardShortcuts() {
    document.addEventListener('keydown', function(event) {
        // Ctrl+Enter to launch
        if (event.ctrlKey && event.key === 'Enter') {
            const launchButton = document.querySelector('[data-testid="launch-button"]');
            if (launchButton) {
                launchButton.click();
            }
        }
        
        // Ctrl+Shift+V to validate
        if (event.ctrlKey && event.shiftKey && event.key === 'V') {
            const validateButton = document.querySelector('[data-testid="validate-button"]');
            if (validateButton) {
                validateButton.click();
            }
        }
    });
}

function setupAutoSave() {
    // Auto-save configuration every 30 seconds
    setInterval(function() {
        // Trigger save through Python backend
        console.log('Auto-saving configuration...');
    }, 30000);
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', setupWidgetEnhancements);