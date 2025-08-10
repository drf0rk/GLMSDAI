// Enhanced LSDAI Widget Functionality

class LSDAIEnhancer {
    constructor() {
        this.initialized = false;
        this.config = {
            autoSave: true,
            autoSaveInterval: 30000,
            keyboardShortcuts: true,
            animations: true,
            tooltips: true,
            theme: 'light'
        };
        this.autoSaveTimer = null;
        this.expandedSections = new Set();
    }

    init() {
        if (this.initialized) return;
        
        console.log('🎨 Initializing LSDAI Enhanced Widgets...');
        
        // Initialize all enhancements
        this.setupTheme();
        this.setupTooltips();
        this.setupKeyboardShortcuts();
        this.setupAutoSave();
        this.setupAnimations();
        this.setupExpandableSections();
        this.setupProgressEnhancements();
        this.setupFormValidation();
        this.setupResponsiveDesign();
        
        this.initialized = true;
        console.log('✅ LSDAI Enhanced Widgets initialized successfully!');
    }

    setupTheme() {
        // Apply theme classes to body
        document.body.classList.add('lsdai-container');
        
        // Create theme toggle if not exists
        if (!document.querySelector('.lsdai-theme-toggle')) {
            const themeToggle = document.createElement('button');
            themeToggle.className = 'lsdai-theme-toggle';
            themeToggle.innerHTML = '🌙';
            themeToggle.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                background: var(--secondary-color);
                color: white;
                border: none;
                border-radius: 50%;
                width: 50px;
                height: 50px;
                font-size: 20px;
                cursor: pointer;
                box-shadow: 0 2px 10px rgba(0,0,0,0.2);
                z-index: 1000;
                transition: all 0.3s ease;
            `;
            
            themeToggle.addEventListener('click', () => this.toggleTheme());
            document.body.appendChild(themeToggle);
        }
    }

    toggleTheme() {
        const body = document.body;
        const themeToggle = document.querySelector('.lsdai-theme-toggle');
        
        if (this.config.theme === 'light') {
            this.config.theme = 'dark';
            body.style.filter = 'invert(1) hue-rotate(180deg)';
            themeToggle.innerHTML = '☀️';
        } else {
            this.config.theme = 'light';
            body.style.filter = 'none';
            themeToggle.innerHTML = '🌙';
        }
        
        // Save theme preference
        localStorage.setItem('lsdai-theme', this.config.theme);
    }

    setupTooltips() {
        if (!this.config.tooltips) return;

        // Add tooltips to all elements with data-tooltip attribute
        document.querySelectorAll('[data-tooltip]').forEach(element => {
            element.classList.add('lsdai-tooltip');
            
            // Ensure tooltip attribute exists
            if (!element.getAttribute('data-tooltip')) {
                const tooltipText = this.getTooltipFromElement(element);
                if (tooltipText) {
                    element.setAttribute('data-tooltip', tooltipText);
                }
            }
        });

        // Add tooltips to buttons
        document.querySelectorAll('button').forEach(button => {
            if (!button.getAttribute('data-tooltip') && button.title) {
                button.setAttribute('data-tooltip', button.title);
                button.removeAttribute('title');
                button.classList.add('lsdai-tooltip');
            }
        });
    }

    getTooltipFromElement(element) {
        // Generate tooltips based on element type and content
        if (element.tagName === 'BUTTON') {
            return element.textContent || 'Button';
        }
        if (element.tagName === 'INPUT') {
            return element.placeholder || 'Input field';
        }
        if (element.tagName === 'SELECT') {
            return 'Select option';
        }
        return null;
    }

    setupKeyboardShortcuts() {
        if (!this.config.keyboardShortcuts) return;

        document.addEventListener('keydown', (event) => {
            // Ctrl/Cmd + Enter: Launch WebUI
            if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
                event.preventDefault();
                this.simulateButtonClick('[data-testid="launch-button"]') || 
                this.simulateButtonClick('button:contains("Launch")');
            }

            // Ctrl/Cmd + Shift + V: Validate Input
            if ((event.ctrlKey || event.metaKey) && event.shiftKey && event.key === 'V') {
                event.preventDefault();
                this.simulateButtonClick('[data-testid="validate-button"]') || 
                this.simulateButtonClick('button:contains("Validate")');
            }

            // Ctrl/Cmd + Shift + S: Save Configuration
            if ((event.ctrlKey || event.metaKey) && event.shiftKey && event.key === 'S') {
                event.preventDefault();
                this.saveConfiguration();
            }

            // Ctrl/Cmd + Shift + C: Clear Models
            if ((event.ctrlKey || event.metaKey) && event.shiftKey && event.key === 'C') {
                event.preventDefault();
                this.simulateButtonClick('[data-testid="clear-button"]') || 
                this.simulateButtonClick('button:contains("Clear")');
            }

            // Escape: Close modals or reset focus
            if (event.key === 'Escape') {
                event.preventDefault();
                this.closeModals();
                this.resetFocus();
            }

            // F1: Show help
            if (event.key === 'F1') {
                event.preventDefault();
                this.showHelp();
            }
        });

        console.log('⌨️ Keyboard shortcuts enabled');
    }

    simulateButtonClick(selector) {
        const button = document.querySelector(selector);
        if (button) {
            button.click();
            return true;
        }
        
        // Fallback: try to find button by text content
        const buttons = document.querySelectorAll('button');
        for (let button of buttons) {
            if (selector.includes('contains("') && button.textContent.includes(selector.split('"')[1])) {
                button.click();
                return true;
            }
        }
        
        return false;
    }

    setupAutoSave() {
        if (!this.config.autoSave) return;

        // Clear existing timer
        if (this.autoSaveTimer) {
            clearInterval(this.autoSaveTimer);
        }

        // Setup auto-save interval
        this.autoSaveTimer = setInterval(() => {
            this.saveConfiguration();
        }, this.config.autoSaveInterval);

        // Save on input changes
        document.addEventListener('input', (event) => {
            if (event.target.matches('input, textarea, select')) {
                this.debounceSave();
            }
        });

        console.log('💾 Auto-save enabled');
    }

    debounceSave() {
        clearTimeout(this.debounceTimer);
        this.debounceTimer = setTimeout(() => {
            this.saveConfiguration();
        }, 1000);
    }

    saveConfiguration() {
        // Collect form data
        const config = {};
        
        // Get all input values
        document.querySelectorAll('input, textarea, select').forEach(element => {
            if (element.name || element.id) {
                const key = element.name || element.id;
                config[key] = element.value;
            }
        });

        // Save to localStorage
        try {
            localStorage.setItem('lsdai-config', JSON.stringify(config));
            console.log('💾 Configuration auto-saved');
        } catch (error) {
            console.warn('⚠️ Failed to auto-save configuration:', error);
        }
    }

    loadConfiguration() {
        try {
            const saved = localStorage.getItem('lsdai-config');
            if (saved) {
                const config = JSON.parse(saved);
                
                // Restore form values
                Object.keys(config).forEach(key => {
                    const element = document.querySelector(`[name="${key}"], [id="${key}"]`);
                    if (element) {
                        element.value = config[key];
                    }
                });
                
                console.log('📂 Configuration loaded');
            }
        } catch (error) {
            console.warn('⚠️ Failed to load configuration:', error);
        }
    }

    setupAnimations() {
        if (!this.config.animations) return;

        // Add entrance animations
        this.addEntranceAnimations();
        
        // Add hover effects
        this.addHoverEffects();
        
        // Add loading animations
        this.setupLoadingAnimations();
        
        console.log('🎬 Animations enabled');
    }

    addEntranceAnimations() {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        });

        // Observe all sections
        document.querySelectorAll('.lsdai-section').forEach(section => {
            section.style.opacity = '0';
            section.style.transform = 'translateY(20px)';
            section.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
            observer.observe(section);
        });
    }

    addHoverEffects() {
        // Add hover effects to buttons
        document.querySelectorAll('button').forEach(button => {
            button.addEventListener('mouseenter', () => {
                button.style.transform = 'translateY(-2px)';
            });
            
            button.addEventListener('mouseleave', () => {
                button.style.transform = 'translateY(0)';
            });
        });

        // Add hover effects to cards
        document.querySelectorAll('.webui-info, .model-info').forEach(card => {
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateX(5px)';
            });
            
            card.addEventListener('mouseleave', () => {
                card.style.transform = 'translateX(0)';
            });
        });
    }

    setupLoadingAnimations() {
        // Add loading states to buttons
        document.querySelectorAll('button').forEach(button => {
            button.addEventListener('click', () => {
                const originalText = button.innerHTML;
                button.innerHTML = '<span class="lsdai-loading"></span> Loading...';
                button.disabled = true;
                
                // Simulate loading completion
                setTimeout(() => {
                    button.innerHTML = originalText;
                    button.disabled = false;
                }, 2000);
            });
        });
    }

    setupExpandableSections() {
        document.querySelectorAll('.lsdai-expandable-header').forEach(header => {
            header.addEventListener('click', () => {
                const expandable = header.parentElement;
                expandable.classList.toggle('expanded');
                
                // Save state
                const sectionId = expandable.id || expandable.className;
                if (expandable.classList.contains('expanded')) {
                    this.expandedSections.add(sectionId);
                } else {
                    this.expandedSections.delete(sectionId);
                }
            });
        });

        // Restore expanded sections
        this.expandedSections.forEach(sectionId => {
            const section = document.querySelector(`#${sectionId}, .${sectionId}`);
            if (section) {
                section.classList.add('expanded');
            }
        });
    }

    setupProgressEnhancements() {
        // Enhance progress bars
        document.querySelectorAll('.lsdai-progress').forEach(progressBar => {
            const fill = progressBar.querySelector('.lsdai-progress-bar');
            if (fill) {
                // Animate progress
                const width = fill.style.width || '0%';
                fill.style.width = '0%';
                setTimeout(() => {
                    fill.style.width = width;
                }, 100);
            }
        });
    }

    setupFormValidation() {
        // Add real-time validation
        document.querySelectorAll('input, textarea').forEach(input => {
            input.addEventListener('blur', () => {
                this.validateField(input);
            });
            
            input.addEventListener('input', () => {
                this.clearValidation(input);
            });
        });
    }

    validateField(field) {
        const value = field.value.trim();
        let isValid = true;
        let message = '';

        // URL validation
        if (field.type === 'url' || field.placeholder.includes('http')) {
            try {
                new URL(value);
            } catch {
                isValid = false;
                message = 'Please enter a valid URL';
            }
        }

        // Required field validation
        if (field.hasAttribute('required') && !value) {
            isValid = false;
            message = 'This field is required';
        }

        // Show validation result
        this.showValidation(field, isValid, message);
    }

    showValidation(field, isValid, message) {
        // Remove existing validation
        this.clearValidation(field);

        if (!isValid) {
            field.style.borderColor = 'var(--danger-color)';
            field.style.boxShadow = '0 0 0 3px rgba(231, 76, 60, 0.1)';
            
            // Add error message
            const errorDiv = document.createElement('div');
            errorDiv.className = 'lsdai-validation-error';
            errorDiv.textContent = message;
            errorDiv.style.cssText = `
                color: var(--danger-color);
                font-size: 12px;
                margin-top: 5px;
            `;
            
            field.parentNode.appendChild(errorDiv);
        } else {
            field.style.borderColor = 'var(--success-color)';
            field.style.boxShadow = '0 0 0 3px rgba(39, 174, 96, 0.1)';
        }
    }

    clearValidation(field) {
        field.style.borderColor = '';
        field.style.boxShadow = '';
        
        const errorDiv = field.parentNode.querySelector('.lsdai-validation-error');
        if (errorDiv) {
            errorDiv.remove();
        }
    }

    setupResponsiveDesign() {
        // Handle window resize
        window.addEventListener('resize', () => {
            this.handleResize();
        });

        // Initial resize handling
        this.handleResize();
    }

    handleResize() {
        const width = window.innerWidth;
        
        // Adjust layout for mobile
        if (width < 768) {
            document.body.classList.add('mobile');
        } else {
            document.body.classList.remove('mobile');
        }
    }

    closeModals() {
        // Close any open modals or dialogs
        document.querySelectorAll('.modal, .dialog').forEach(modal => {
            modal.style.display = 'none';
        });
    }

    resetFocus() {
        // Reset focus to main content
        const mainContent = document.querySelector('.lsdai-main-panel');
        if (mainContent) {
            mainContent.focus();
        }
    }

    showHelp() {
        const helpText = `
🎯 LSDAI Keyboard Shortcuts:

• Ctrl/Cmd + Enter: Launch WebUI
• Ctrl/Cmd + Shift + V: Validate Input
• Ctrl/Cmd + Shift + S: Save Configuration
• Ctrl/Cmd + Shift + C: Clear Models
• Escape: Close modals / Reset focus
• F1: Show this help

💡 Tips:
• Auto-save is enabled every 30 seconds
• Hover over elements for tooltips
• Use dark mode with the theme toggle
• Form validation happens automatically
        `;

        // Create help modal
        const helpModal = document.createElement('div');
        helpModal.className = 'lsdai-help-modal';
        helpModal.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 10000;
        `;

        const helpContent = document.createElement('div');
        helpContent.style.cssText = `
            background: white;
            padding: 30px;
            border-radius: 10px;
            max-width: 500px;
            max-height: 80vh;
            overflow-y: auto;
        `;

        helpContent.innerHTML = `
            <h3>🎯 LSDAI Help</h3>
            <pre style="white-space: pre-wrap; font-family: monospace; font-size: 14px;">${helpText}</pre>
            <button onclick="this.closest('.lsdai-help-modal').remove()" 
                    style="margin-top: 20px; padding: 10px 20px; background: var(--secondary-color); 
                           color: white; border: none; border-radius: 5px; cursor: pointer;">
                Close
            </button>
        `;

        helpModal.appendChild(helpContent);
        document.body.appendChild(helpModal);

        // Close on background click
        helpModal.addEventListener('click', (e) => {
            if (e.target === helpModal) {
                helpModal.remove();
            }
        });
    }

    // Utility methods
    showStatus(message, type = 'info') {
        const statusOutput = document.querySelector('.lsdai-status');
        if (statusOutput) {
            const timestamp = new Date().toLocaleTimeString();
            const statusClass = `status-${type}`;
            statusOutput.innerHTML += `<div class="${statusClass}">[${timestamp}] ${message}</div>`;
            statusOutput.scrollTop = statusOutput.scrollHeight;
        }
    }

    setProgress(percent) {
        const progressBar = document.querySelector('.lsdai-progress-bar');
        if (progressBar) {
            progressBar.style.width = `${percent}%`;
        }
    }

    enableLoading(element) {
        element.disabled = true;
        element.innerHTML = '<span class="lsdai-loading"></span> Loading...';
    }

    disableLoading(element, originalText) {
        element.disabled = false;
        element.innerHTML = originalText;
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const enhancer = new LSDAIEnhancer();
    enhancer.init();
    
    // Make enhancer globally accessible
    window.LSDAIEnhancer = enhancer;
    
    // Load saved configuration
    enhancer.loadConfiguration();
    
    // Load saved theme
    const savedTheme = localStorage.getItem('lsdai-theme');
    if (savedTheme) {
        enhancer.config.theme = savedTheme;
        if (savedTheme === 'dark') {
            document.body.style.filter = 'invert(1) hue-rotate(180deg)';
            const themeToggle = document.querySelector('.lsdai-theme-toggle');
            if (themeToggle) {
                themeToggle.innerHTML = '☀️';
            }
        }
    }
});

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = LSDAIEnhancer;
}