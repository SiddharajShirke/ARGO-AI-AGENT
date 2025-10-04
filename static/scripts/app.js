/**
 * Main Application Controller
 * Advanced, error-resilient SPA initialization and management
 */
class ArgoApp {
    constructor() {
        this.initialized = false;
        this.version = '1.0.0';
        this.buildInfo = {
            name: 'Indian Ocean ARGO AI Agent',
            description: 'Advanced Oceanographic Data Analysis & AI Assistant',
            author: 'Smart India Hackathon 2025',
            build: new Date().toISOString()
        };
    }

    async init() {
        if (this.initialized) {
            console.warn('App already initialized');
            return;
        }

        console.log('Initializing ARGO AI Agent...');
        console.log('Version:', this.version);

        try {
            this.showGlobalLoading();
            await this.initializeCore();
            await this.initializeComponents();
            this.initializeRouter();
            this.setupGlobalEventListeners();
            await this.loadInitialData();
            this.finalizeInitialization();
            console.log('Application initialized successfully');
        } catch (error) {
            console.error('Application initialization failed:', error);
            this.showInitializationError(error);
        }
    }

    async initializeCore() {
        console.log('Initializing core systems...');

        this.initializeTheme();
        this.initializeLanguage();

        // Initialize all core systems with fallbacks
        await this.safeInitialize(window.appState, 'appState', this.createFallbackState);
        await this.safeInitialize(window.api, 'api', this.createFallbackAPI);
        await this.safeInitialize(window.utils, 'utils', this.createFallbackUtils);
        await this.safeInitialize(window.domHelpers, 'domHelpers', this.createFallbackDOMHelpers);
    }

    async safeInitialize(obj, name, fallbackCreator) {
        try {
            if (obj && typeof obj.init === 'function') {
                await obj.init();
                console.log(name + ' initialized successfully');
            } else {
                throw new Error(name + ' not available');
            }
        } catch (error) {
            console.warn(name + ' initialization failed, using fallback:', error.message);
            window[name] = fallbackCreator.call(this);
            if (window[name] && typeof window[name].init === 'function') {
                await window[name].init();
            }
        }
    }

    async initializeComponents() {
        console.log('Initializing components...');

        const requiredComponents = ['home', 'chatbot', 'dashboard'];
        const missingComponents = [];
        const availableComponents = [];

        requiredComponents.forEach(componentName => {
            if (window[componentName]) {
                availableComponents.push(componentName);
                console.log('Component loaded: ' + componentName);
            } else {
                missingComponents.push(componentName);
                console.warn('Component missing: ' + componentName);
            }
        });

        if (missingComponents.length > 0) {
            console.warn('Missing components: ' + missingComponents.join(', '));
            
            if (window.appState && typeof window.appState.addNotification === 'function') {
                window.appState.addNotification({
                    type: 'warning',
                    title: 'Components Warning',
                    message: 'Some components could not load: ' + missingComponents.join(', '),
                    duration: 5000
                });
            }
        } else {
            console.log('All components loaded successfully');
        }
    }

    initializeRouter() {
        console.log('Initializing router...');

        try {
            if (window.router && typeof window.router.init === 'function') {
                window.router.init();
                console.log('Router initialized successfully');
            } else {
                console.warn('Router not available, creating fallback');
                window.router = this.createFallbackRouter();
                window.router.init();
            }
        } catch (error) {
            console.error('Router initialization failed:', error);
            window.router = this.createFallbackRouter();
            window.router.init();
        }
    }

    setupGlobalEventListeners() {
        console.log('Setting up global event listeners...');

        // Global error handling
        window.addEventListener('error', (event) => {
            console.error('Global error:', event.error);
            this.handleGlobalError(event.error);
        });

        window.addEventListener('unhandledrejection', (event) => {
            console.error('Unhandled promise rejection:', event.reason);
            this.handleGlobalError(event.reason);
        });

        // Online/offline status
        window.addEventListener('online', () => {
            if (window.appState && typeof window.appState.set === 'function') {
                window.appState.set('isOnline', true);
                if (typeof window.appState.addNotification === 'function') {
                    window.appState.addNotification({
                        type: 'success',
                        title: 'Connection Restored',
                        message: 'You are back online'
                    });
                }
            }
        });

        window.addEventListener('offline', () => {
            if (window.appState && typeof window.appState.set === 'function') {
                window.appState.set('isOnline', false);
                if (typeof window.appState.addNotification === 'function') {
                    window.appState.addNotification({
                        type: 'warning',
                        title: 'Connection Lost',
                        message: 'You are now offline'
                    });
                }
            }
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (event) => {
            this.handleGlobalKeyboard(event);
        });

        console.log('Global event listeners set up');
    }

    async loadInitialData() {
        console.log('Loading initial data...');

        try {
            if (window.api && typeof window.api.testConnection === 'function') {
                const connectionTest = await window.api.testConnection();

                if (connectionTest && connectionTest.connected) {
                    console.log('API connection successful');
                    if (window.appState && typeof window.appState.set === 'function') {
                        window.appState.set('apiConnected', true);
                    }

                    try {
                        const systemStatus = await window.api.getSystemStatus();
                        if (window.appState && typeof window.appState.set === 'function') {
                            window.appState.set('systemStatus', systemStatus);
                        }
                        console.log('System status loaded');
                    } catch (statusError) {
                        console.warn('Failed to load system status:', statusError);
                        if (window.appState && typeof window.appState.set === 'function') {
                            window.appState.set('systemStatus', { status: 'unknown' });
                        }
                    }
                } else {
                    console.warn('API connection failed');
                    if (window.appState && typeof window.appState.set === 'function') {
                        window.appState.set('apiConnected', false);
                    }

                    if (window.appState && typeof window.appState.addNotification === 'function') {
                        window.appState.addNotification({
                            type: 'warning',
                            title: 'API Connection',
                            message: 'Unable to connect to backend API. Some features may be limited.'
                        });
                    }
                }
            } else {
                console.warn('API testConnection method not available');
                if (window.appState && typeof window.appState.set === 'function') {
                    window.appState.set('apiConnected', false);
                }
            }
        } catch (error) {
            console.error('Failed to load initial data:', error);
            if (window.appState && typeof window.appState.set === 'function') {
                window.appState.set('apiConnected', false);
            }

            if (window.appState && typeof window.appState.addNotification === 'function') {
                window.appState.addNotification({
                    type: 'warning',
                    title: 'Data Loading',
                    message: 'Failed to load initial application data. Using offline mode.'
                });
            }
        }
    }

    finalizeInitialization() {
        this.hideGlobalLoading();
        this.initialized = true;

        if (window.appState && typeof window.appState.set === 'function') {
            window.appState.set('isOnline', navigator.onLine);

            if (typeof window.appState.addNotification === 'function') {
                window.appState.addNotification({
                    type: 'success',
                    title: 'Welcome to ARGO AI Agent',
                    message: 'Application loaded successfully. Explore ocean data with AI assistance!',
                    duration: 5000
                });
            }
        }

        console.log('Application ready for use');
        console.log('Use router.listRoutes() to see available routes');
        console.log('Use app.debug() to inspect application state');

        // Navigate to initial route
        if (window.router && typeof window.router.navigate === 'function') {
            const currentHash = window.location.hash;
            if (!currentHash || currentHash === '#') {
                window.router.navigate('/');
            }
        }
    }

    initializeTheme() {
        const savedTheme = localStorage.getItem('argo-theme') || 'ocean';
        document.documentElement.setAttribute('data-theme', savedTheme);
        
        if (window.appState && typeof window.appState.set === 'function') {
            window.appState.set('theme', savedTheme);
        }

        console.log('Theme initialized: ' + savedTheme);
    }

    initializeLanguage() {
        const savedLanguage = localStorage.getItem('argo-language') || 'en';
        const supportedLanguages = ['en', 'hi', 'bn', 'ta'];

        const language = supportedLanguages.includes(savedLanguage) ? savedLanguage : 'en';
        document.documentElement.setAttribute('lang', language);
        
        if (window.appState && typeof window.appState.set === 'function') {
            window.appState.set('language', language);
        }

        console.log('Language initialized: ' + language);
    }

    handleGlobalKeyboard(event) {
        if (event.ctrlKey || event.metaKey) {
            switch (event.key) {
                case 'k':
                    event.preventDefault();
                    const searchInput = document.querySelector('#search-input, #message-input');
                    if (searchInput) searchInput.focus();
                    break;

                case '/':
                    event.preventDefault();
                    if (window.router && typeof window.router.navigate === 'function') {
                        window.router.navigate('/chat');
                    }
                    break;

                case 'd':
                    event.preventDefault();
                    if (window.router && typeof window.router.navigate === 'function') {
                        window.router.navigate('/dashboard');
                    }
                    break;

                case 'h':
                    event.preventDefault();
                    if (window.router && typeof window.router.navigate === 'function') {
                        window.router.navigate('/');
                    }
                    break;
            }
        }

        if (event.key === 'Escape') {
            const mobileMenu = document.querySelector('.mobile-menu.open');
            if (mobileMenu) {
                mobileMenu.classList.remove('open');
                document.body.classList.remove('menu-open');
                return;
            }

            const openDropdowns = document.querySelectorAll('.dropdown.open');
            openDropdowns.forEach(dropdown => {
                dropdown.classList.remove('open');
            });
        }
    }

    handleGlobalError(error) {
        console.error('Handling global error:', error);

        const errorNotifications = document.querySelectorAll('.notification.error');
        if (errorNotifications.length >= 3) {
            return;
        }

        if (window.appState && typeof window.appState.addNotification === 'function') {
            window.appState.addNotification({
                type: 'error',
                title: 'Application Error',
                message: 'An unexpected error occurred. Please refresh if problems persist.',
                duration: 10000
            });
        } else {
            console.error('Unable to show error notification - appState not available');
        }
    }

    showGlobalLoading() {
        if (!document.getElementById('global-loading')) {
            const loadingHtml = `
                <div id="global-loading" class="global-loading">
                    <div class="loading-content">
                        <div class="loading-logo">🌊</div>
                        <h2>ARGO AI Agent</h2>
                        <div class="loading-spinner"></div>
                        <p>Initializing ocean data analysis platform...</p>
                    </div>
                </div>
            `;

            document.body.insertAdjacentHTML('afterbegin', loadingHtml);
        }
    }

    hideGlobalLoading() {
        const globalLoading = document.getElementById('global-loading');
        if (globalLoading) {
            globalLoading.style.opacity = '0';
            setTimeout(() => {
                globalLoading.remove();
            }, 300);
        }
    }

    showInitializationError(error) {
        this.hideGlobalLoading();

        const errorHtml = `
            <div id="init-error" class="initialization-error">
                <div class="error-content">
                    <div class="error-icon">❌</div>
                    <h2>Initialization Failed</h2>
                    <p>The application failed to start properly.</p>
                    <details>
                        <summary>Error Details</summary>
                        <pre>${error.message || 'Unknown error'}</pre>
                    </details>
                    <div class="error-actions">
                        <button class="btn btn-primary" onclick="window.location.reload()">
                            🔄 Reload Application
                        </button>
                        <button class="btn btn-outline" onclick="console.log('Error:', error)">
                            🐛 Log to Console
                        </button>
                    </div>
                </div>
            </div>
        `;

        document.body.innerHTML = errorHtml;
    }

    // Fallback implementations for missing dependencies
    createFallbackState() {
        return {
            state: new Map(),
            init() { console.log('Fallback state initialized'); },
            get(key) { return this.state.get(key); },
            set(key, value) { this.state.set(key, value); },
            getAll() { return Object.fromEntries(this.state); },
            addNotification(notification) {
                console.log('Notification:', notification);
                this.showNotification(notification);
            },
            showNotification(notification) {
                const notificationEl = document.createElement('div');
                notificationEl.className = `notification ${notification.type}`;
                notificationEl.innerHTML = `
                    <h4>${notification.title}</h4>
                    <p>${notification.message}</p>
                    <button onclick="this.parentElement.remove()">×</button>
                `;
                document.body.appendChild(notificationEl);

                setTimeout(() => {
                    if (notificationEl.parentElement) {
                        notificationEl.remove();
                    }
                }, notification.duration || 5000);
            }
        };
    }

    createFallbackAPI() {
        return {
            baseURL: 'http://localhost:8002',
            init() { console.log('Fallback API initialized'); },
            async testConnection() {
                try {
                    const response = await fetch(`${this.baseURL}/health`);
                    return { connected: response.ok };
                } catch (error) {
                    return { connected: false, error: error.message };
                }
            },
            async getSystemStatus() {
                try {
                    const response = await fetch(`${this.baseURL}/api/v2/system-status`);
                    if (response.ok) {
                        return await response.json();
                    }
                    return {
                        database_connected: false,
                        ai_agent_operational: true,
                        total_profiles: 0
                    };
                } catch (error) {
                    return {
                        database_connected: false,
                        ai_agent_operational: true,
                        total_profiles: 0
                    };
                }
            },
            getStatus() {
                return 'Fallback API active';
            }
        };
    }

    createFallbackUtils() {
        return {
            init() { console.log('Fallback utils initialized'); },
            formatTime(date) {
                return new Date(date).toLocaleTimeString();
            },
            formatDate(date) {
                return new Date(date).toLocaleDateString();
            },
            escapeHtml(text) {
                const div = document.createElement('div');
                div.textContent = text;
                return div.innerHTML;
            }
        };
    }

    createFallbackDOMHelpers() {
        return {
            init() { console.log('Fallback DOM helpers initialized'); }
        };
    }

    createFallbackRouter() {
        return {
            routes: new Map(),
            init() { console.log('Fallback router initialized'); },
            navigate(path) {
                console.log('Navigating to:', path);
                window.location.hash = path;
            },
            getCurrentRoute() { 
                return window.location.hash || '#/'; 
            },
            listRoutes() { 
                return ['#/', '#/chat', '#/dashboard']; 
            }
        };
    }

    // Public API for debugging and external use
    getInfo() {
        return {
            ...this.buildInfo,
            version: this.version,
            initialized: this.initialized,
            currentRoute: window.router ? window.router.getCurrentRoute() : 'unknown',
            state: window.appState ? window.appState.getAll() : {}
        };
    }

    debug() {
        console.group('ARGO AI Agent Debug Info');
        console.log('Build Info:', this.buildInfo);
        console.log('Version:', this.version);
        console.log('Initialized:', this.initialized);
        console.log('Current Route:', window.router ? window.router.getCurrentRoute() : 'unknown');
        console.log('App State:', window.appState ? window.appState.getAll() : {});
        console.log('API Status:', window.api ? window.api.getStatus() : 'unknown');
        console.groupEnd();
    }
}

// Initialize application when DOM is ready
document.addEventListener('DOMContentLoaded', async () => {
    console.log('DOM loaded, starting application...');

    // Create global app instance
    window.app = new ArgoApp();

    // Initialize the application
    await window.app.init();
});
