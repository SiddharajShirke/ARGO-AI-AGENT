/**
 * Hash-based SPA Router
 * Advanced navigation management with error handling, performance optimization, and lifecycle hooks
 */
const router = {
    routes: new Map(),
    currentRoute: null,
    currentComponent: null,
    defaultRoute: '/',
    beforeNavigateCallback: null,
    afterNavigateCallback: null,
    isInitialized: false,
    
    init() {
        if (this.isInitialized) {
            console.warn('⚠️ Router already initialized');
            return;
        }
        
        console.log('🛣️ Initializing Router');
        
        // Setup event listeners with error handling
        try {
            window.addEventListener('hashchange', () => this.handleRoute());
            window.addEventListener('load', () => this.handleRoute());
            window.addEventListener('popstate', () => this.handleRoute());
            
            this.isInitialized = true;
            
            // Handle initial route
            this.handleRoute();
            
            console.log('✅ Router initialized successfully');
        } catch (error) {
            console.error('❌ Router initialization failed:', error);
            this.showError('Router initialization failed. Please refresh the page.');
        }
    },
    
    addRoute(path, component) {
        if (!path || !component) {
            console.error('❌ Invalid route or component provided');
            return false;
        }
        
        // Validate component has required methods
        if (!component.render || typeof component.render !== 'function') {
            console.warn(`⚠️ Component for route '${path}' missing render() method`);
        }
        
        this.routes.set(path, component);
        console.log(`📍 Route registered: ${path} -> ${component.title || 'Component'}`);
        return true;
    },
    
    navigate(path, replace = false) {
        if (!path) {
            console.error('❌ No path provided for navigation');
            return;
        }
        
        // Run beforeNavigate callback if exists
        if (this.beforeNavigateCallback) {
            try {
                const shouldContinue = this.beforeNavigateCallback(path, this.getCurrentPath());
                if (shouldContinue === false) {
                    console.log('🚫 Navigation cancelled by beforeNavigate callback');
                    return;
                }
            } catch (error) {
                console.error('❌ beforeNavigate callback error:', error);
            }
        }
        
        console.log(`🧭 Navigating to: ${path}`);
        
        try {
            // Update URL
            if (replace) {
                window.location.replace(`#${path}`);
            } else {
                window.location.hash = path;
            }
        } catch (error) {
            console.error('❌ Navigation failed:', error);
            this.showError('Navigation failed. Please try again.');
        }
    },
    
    async handleRoute() {
        if (!this.isInitialized) {
            console.warn('⚠️ Router not initialized, skipping route handling');
            return;
        }
        
        const path = this.getCurrentPath();
        const component = this.routes.get(path) || this.routes.get(this.defaultRoute);
        
        if (!component) {
            console.error(`❌ No component found for route: ${path}`);
            this.show404();
            return;
        }
        
        console.log(`🎯 Loading route: ${path}`);
        
        try {
            // Show loading state
            this.showLoadingState();
            
            // Cleanup previous component
            await this.cleanupCurrentComponent();
            
            // Update navigation active state
            this.updateNavigation(path);
            
            // Load new component
            await this.loadComponent(component);
            
            // Update router state
            this.currentRoute = path;
            this.currentComponent = component;
            
            // Update page title and meta
            this.updatePageTitle(component.title || 'ARGO AI Agent');
            
            // Run afterNavigate callback if exists
            if (this.afterNavigateCallback) {
                try {
                    this.afterNavigateCallback(path, component);
                } catch (error) {
                    console.error('❌ afterNavigate callback error:', error);
                }
            }
            
        } catch (error) {
            console.error('❌ Route loading error:', error);
            this.showError('Failed to load page. Please try again.');
        }
    },
    
    async cleanupCurrentComponent() {
        if (this.currentComponent) {
            try {
                // Call destroy method if available
                if (this.currentComponent.destroy && typeof this.currentComponent.destroy === 'function') {
                    await this.currentComponent.destroy();
                }
                
                // Clear any component-specific intervals/timeouts
                if (this.currentComponent.cleanup && typeof this.currentComponent.cleanup === 'function') {
                    await this.currentComponent.cleanup();
                }
            } catch (error) {
                console.warn('⚠️ Error cleaning up component:', error);
            }
        }
    },
    
    getCurrentPath() {
        const hash = window.location.hash.replace('#', '');
        return hash || '/';
    },
    
    async loadComponent(component) {
        const appContainer = document.getElementById('app');
        
        if (!appContainer) {
            throw new Error('App container (#app) not found in DOM');
        }
        
        try {
            // Validate component
            if (!component.render || typeof component.render !== 'function') {
                throw new Error('Component missing render() method');
            }
            
            // Render component
            const html = component.render();
            
            if (typeof html !== 'string') {
                throw new Error('Component render() must return a string');
            }
            
            appContainer.innerHTML = html;
            
            // Initialize component if init method exists
            if (component.init && typeof component.init === 'function') {
                await component.init();
            }
            
            // Hide loading state
            this.hideLoadingState();
            
            // Add route-specific class to body
            const routeClass = `route-${this.getCurrentPath().replace('/', 'home').replace(/[^a-zA-Z0-9]/g, '-')}`;
            document.body.className = document.body.className.replace(/route-\S+/g, '').trim() + ' ' + routeClass;
            
            console.log(`✅ Component loaded successfully for route: ${this.getCurrentPath()}`);
            
        } catch (error) {
            console.error('❌ Component loading failed:', error);
            throw error;
        }
    },
    
    updateNavigation(currentPath) {
        try {
            // Update navigation active states
            const navLinks = document.querySelectorAll('nav a[href^="#"], a[data-route]');
            
            navLinks.forEach(link => {
                const href = link.getAttribute('href')?.replace('#', '') || link.getAttribute('data-route');
                const isActive = href === currentPath || 
                               (currentPath === '/' && (href === '' || href === '/')) ||
                               (currentPath === '/home' && href === '/');
                
                if (isActive) {
                    link.classList.add('active');
                    link.setAttribute('aria-current', 'page');
                } else {
                    link.classList.remove('active');
                    link.removeAttribute('aria-current');
                }
            });
            
            // Close mobile menu if open
            const mobileMenu = document.querySelector('.mobile-menu');
            if (mobileMenu && mobileMenu.classList.contains('open')) {
                mobileMenu.classList.remove('open');
                document.body.classList.remove('menu-open');
            }
            
            // Close any open dropdowns
            document.querySelectorAll('.dropdown.open').forEach(dropdown => {
                dropdown.classList.remove('open');
            });
            
        } catch (error) {
            console.warn('⚠️ Navigation update failed:', error);
        }
    },
    
    updatePageTitle(title) {
        try {
            document.title = `${title} - ARGO AI Agent`;
            
            // Update meta description based on route
            const metaDescription = document.querySelector('meta[name="description"]');
            if (metaDescription) {
                const descriptions = {
                    '/': 'Advanced Oceanographic Data Analysis & AI Assistant for Smart India Hackathon 2025',
                    '/home': 'Advanced Oceanographic Data Analysis & AI Assistant for Smart India Hackathon 2025',
                    '/chat': 'AI-powered chatbot for ocean data analysis and ARGO profile insights',
                    '/dashboard': 'Interactive dashboard for ARGO float data visualization and analytics',
                    '/auth': 'User authentication and account management',
                    '/account': 'User account settings and profile management'
                };
                
                metaDescription.setAttribute('content', 
                    descriptions[this.getCurrentPath()] || descriptions['/']
                );
            }
            
            // Update canonical URL if exists
            const canonicalLink = document.querySelector('link[rel="canonical"]');
            if (canonicalLink) {
                const baseUrl = window.location.origin + window.location.pathname;
                canonicalLink.setAttribute('href', `${baseUrl}#${this.getCurrentPath()}`);
            }
            
        } catch (error) {
            console.warn('⚠️ Page title update failed:', error);
        }
    },
    
    showLoadingState() {
        const appContainer = document.getElementById('app');
        if (appContainer) {
            appContainer.innerHTML = `
                <div class="loading-container">
                    <div class="loading-spinner"></div>
                    <p>Loading...</p>
                </div>
            `;
        }
        
        // Add loading class to body
        document.body.classList.add('loading');
    },
    
    hideLoadingState() {
        document.body.classList.remove('loading');
    },
    
    showError(message) {
        const appContainer = document.getElementById('app');
        if (appContainer) {
            appContainer.innerHTML = `
                <div class="error-container">
                    <div class="error-icon">❌</div>
                    <h2>Oops! Something went wrong</h2>
                    <p>${message}</p>
                    <div class="error-actions">
                        <button class="btn btn-primary" onclick="router.navigate('/')" type="button">
                            🏠 Go Home
                        </button>
                        <button class="btn btn-outline" onclick="window.location.reload()" type="button">
                            🔄 Reload Page
                        </button>
                    </div>
                </div>
            `;
        }
        
        // Update page title for error state
        document.title = 'Error - ARGO AI Agent';
        
        // Hide loading state
        this.hideLoadingState();
    },
    
    show404() {
        const appContainer = document.getElementById('app');
        if (appContainer) {
            appContainer.innerHTML = `
                <div class="error-container">
                    <div class="error-icon">🔍</div>
                    <h2>Page Not Found</h2>
                    <p>The page you're looking for doesn't exist.</p>
                    <div class="error-actions">
                        <button class="btn btn-primary" onclick="router.navigate('/')" type="button">
                            🏠 Go Home
                        </button>
                        <button class="btn btn-outline" onclick="history.back()" type="button">
                            ⬅️ Go Back
                        </button>
                    </div>
                </div>
            `;
        }
        
        this.updatePageTitle('Page Not Found');
        this.hideLoadingState();
    },
    
    // Enhanced utility methods
    getParam(name) {
        try {
            const urlParams = new URLSearchParams(window.location.search);
            return urlParams.get(name);
        } catch (error) {
            console.warn('⚠️ Error getting URL parameter:', error);
            return null;
        }
    },
    
    setParams(params) {
        try {
            const url = new URL(window.location);
            Object.entries(params).forEach(([key, value]) => {
                if (value !== null && value !== undefined) {
                    url.searchParams.set(key, value);
                } else {
                    url.searchParams.delete(key);
                }
            });
            window.history.replaceState({}, '', url);
        } catch (error) {
            console.warn('⚠️ Error setting URL parameters:', error);
        }
    },
    
    // Enhanced navigation helpers
    goBack() {
        try {
            if (window.history.length > 1) {
                window.history.back();
            } else {
                this.navigate('/');
            }
        } catch (error) {
            console.warn('⚠️ Error going back:', error);
            this.navigate('/');
        }
    },
    
    goForward() {
        try {
            window.history.forward();
        } catch (error) {
            console.warn('⚠️ Error going forward:', error);
        }
    },
    
    reload() {
        try {
            // Try to reload current route first
            this.handleRoute();
        } catch (error) {
            // Fallback to page reload
            window.location.reload();
        }
    },
    
    // Route guards and middleware
    beforeNavigate(callback) {
        if (typeof callback === 'function') {
            this.beforeNavigateCallback = callback;
        } else {
            console.warn('⚠️ beforeNavigate callback must be a function');
        }
    },
    
    afterNavigate(callback) {
        if (typeof callback === 'function') {
            this.afterNavigateCallback = callback;
        } else {
            console.warn('⚠️ afterNavigate callback must be a function');
        }
    },
    
    // Enhanced route information
    getCurrentRoute() {
        return {
            path: this.getCurrentPath(),
            component: this.currentComponent,
            title: this.currentComponent?.title || 'ARGO AI Agent',
            params: this.getRouteParams(),
            timestamp: new Date().toISOString()
        };
    },
    
    getRouteParams() {
        const params = {};
        const searchParams = new URLSearchParams(window.location.search);
        for (const [key, value] of searchParams) {
            params[key] = value;
        }
        return params;
    },
    
    isCurrentRoute(path) {
        return this.getCurrentPath() === path;
    },
    
    // Enhanced debug helpers
    listRoutes() {
        console.group('📍 Registered Routes:');
        this.routes.forEach((component, path) => {
            console.log(`  ${path} -> ${component.title || 'Component'}`);
        });
        console.groupEnd();
        return Array.from(this.routes.keys());
    },
    
    getRouteInfo() {
        return {
            totalRoutes: this.routes.size,
            currentRoute: this.getCurrentPath(),
            currentComponent: this.currentComponent?.title || 'None',
            isInitialized: this.isInitialized,
            routes: Array.from(this.routes.keys())
        };
    },
    
    // Performance monitoring
    getPerformanceMetrics() {
        return {
            routeChanges: this.routeChangeCount || 0,
            lastRouteChangeTime: this.lastRouteChangeTime || null,
            averageLoadTime: this.averageLoadTime || 0
        };
    }
};

// Make router available globally
window.router = router;

// Enhanced router initialization with error handling
document.addEventListener('DOMContentLoaded', () => {
    try {
        if (!window.router.isInitialized) {
            window.router.init();
        }
    } catch (error) {
        console.error('❌ Router auto-initialization failed:', error);
    }
});

// Export for module systems (if needed)
if (typeof module !== 'undefined' && module.exports) {
    module.exports = router;
}
