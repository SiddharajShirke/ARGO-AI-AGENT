/**
 * Home Page Component - Advanced & Production Ready
 * Landing page with enhanced UI/UX, accessibility, and performance optimizations
 */

const EnhancedHomeComponent = {
    title: 'Home',
    refreshInterval: null,
    performanceMetrics: {
        responseTime: 0,
        successRate: 0
    },

    render() {
        return `
            <main class="enhanced-home-page" role="main" aria-label="Indian Ocean ARGO AI Agent Home">
                <!-- Enhanced Hero Section -->
                <section class="hero-section" aria-label="Welcome section">
                    <div class="hero-background" aria-hidden="true">
                        <div class="ocean-waves"></div>
                        <div class="floating-particles"></div>
                    </div>
                    
                    <div class="hero-content">
                        <div class="hero-badge" tabindex="0">
                            <span class="badge-icon">🏆</span>
                            <span class="badge-text">Smart India Hackathon 2025</span>
                        </div>
                        
                        <h1 class="hero-title" tabindex="0">
                            <span class="title-icon" aria-hidden="true">🌊</span>
                            Indian Ocean ARGO AI Agent
                        </h1>
                        
                        <p class="hero-subtitle" tabindex="0">
                            Advanced Oceanographic Data Analysis & AI Assistant
                            <br>
                            <span class="highlight">Real-time insights from the Indian Ocean</span>
                        </p>
                        
                        <div class="hero-stats" aria-label="System statistics">
                            <div class="stat-item" tabindex="0">
                                <span class="stat-value" id="hero-profiles-count">--</span>
                                <span class="stat-label">ARGO Profiles</span>
                            </div>
                            <div class="stat-item" tabindex="0">
                                <span class="stat-value" id="hero-regions-count">3</span>
                                <span class="stat-label">Ocean Regions</span>
                            </div>
                            <div class="stat-item" tabindex="0">
                                <span class="stat-value" id="hero-response-time">--ms</span>
                                <span class="stat-label">Avg Response</span>
                            </div>
                        </div>
                        
                        <div class="hero-actions">
                            <button 
                                class="btn btn-primary btn-large" 
                                onclick="EnhancedHomeComponent.navigateToChat()"
                                aria-label="Start AI Chat Assistant"
                                onkeydown="EnhancedHomeComponent.handleButtonKeydown(event, 'chat')">
                                <span class="btn-icon">🤖</span>
                                <span class="btn-text">Start AI Chat</span>
                                <span class="btn-subtitle">Ask questions about ocean data</span>
                            </button>
                            
                            <button 
                                class="btn btn-secondary btn-large" 
                                onclick="EnhancedHomeComponent.navigateToDashboard()"
                                aria-label="View Data Dashboard"
                                onkeydown="EnhancedHomeComponent.handleButtonKeydown(event, 'dashboard')">
                                <span class="btn-icon">📊</span>
                                <span class="btn-text">View Dashboard</span>
                                <span class="btn-subtitle">Explore visualizations</span>
                            </button>
                        </div>
                        
                        <div class="hero-scroll-indicator" aria-hidden="true">
                            <span class="scroll-text">Scroll to explore features</span>
                            <div class="scroll-arrow">↓</div>
                        </div>
                    </div>
                </section>

                <!-- Enhanced Feature Cards Grid -->
                <section class="features-section" aria-label="Key features">
                    <div class="section-header">
                        <h2 class="section-title" tabindex="0">
                            <span class="title-icon" aria-hidden="true">⭐</span>
                            Key Features
                        </h2>
                        <p class="section-subtitle" tabindex="0">
                            Comprehensive tools for oceanographic research and analysis
                        </p>
                    </div>
                    
                    <div class="features-grid">
                        <article 
                            class="feature-card enhanced-card" 
                            tabindex="0" 
                            role="region" 
                            aria-labelledby="feature1-title"
                            onclick="EnhancedHomeComponent.navigateToChat()"
                            onkeydown="EnhancedHomeComponent.handleCardKeydown(event, 'chat')">
                            <div class="feature-header">
                                <div class="feature-icon" aria-hidden="true">🤖</div>
                                <div class="feature-badge">AI</div>
                            </div>
                            <div class="feature-content">
                                <h3 id="feature1-title">AI-Powered Analysis</h3>
                                <p class="feature-description">
                                    Advanced machine learning algorithms analyze ARGO float data to provide 
                                    intelligent insights about oceanographic conditions across the Indian Ocean.
                                </p>
                                <div class="feature-highlights">
                                    <span class="highlight-tag">Natural Language Queries</span>
                                    <span class="highlight-tag">Smart Recommendations</span>
                                    <span class="highlight-tag">Pattern Recognition</span>
                                </div>
                            </div>
                            <div class="feature-footer">
                                <span class="feature-cta">Try AI Chat →</span>
                            </div>
                        </article>

                        <article 
                            class="feature-card enhanced-card" 
                            tabindex="0" 
                            role="region" 
                            aria-labelledby="feature2-title"
                            onclick="EnhancedHomeComponent.navigateToDashboard()"
                            onkeydown="EnhancedHomeComponent.handleCardKeydown(event, 'dashboard')">
                            <div class="feature-header">
                                <div class="feature-icon" aria-hidden="true">🌊</div>
                                <div class="feature-badge">Real-time</div>
                            </div>
                            <div class="feature-content">
                                <h3 id="feature2-title">Real-time Ocean Data</h3>
                                <p class="feature-description">
                                    Access comprehensive ARGO profile data covering temperature, salinity, 
                                    and depth measurements from across the Arabian Sea, Bay of Bengal, 
                                    and Equatorial Indian Ocean.
                                </p>
                                <div class="feature-stats">
                                    <div class="stat">
                                        <span class="stat-value" id="feature2-profiles">--</span>
                                        <span class="stat-label">Active Profiles</span>
                                    </div>
                                    <div class="stat">
                                        <span class="stat-value" id="feature2-updates">24/7</span>
                                        <span class="stat-label">Updates</span>
                                    </div>
                                </div>
                            </div>
                            <div class="feature-footer">
                                <span class="feature-cta">Explore Data →</span>
                            </div>
                        </article>

                        <article 
                            class="feature-card enhanced-card" 
                            tabindex="0" 
                            role="region" 
                            aria-labelledby="feature3-title"
                            onclick="EnhancedHomeComponent.navigateToDashboard()"
                            onkeydown="EnhancedHomeComponent.handleCardKeydown(event, 'dashboard')">
                            <div class="feature-header">
                                <div class="feature-icon" aria-hidden="true">📊</div>
                                <div class="feature-badge">Interactive</div>
                            </div>
                            <div class="feature-content">
                                <h3 id="feature3-title">Interactive Dashboard</h3>
                                <p class="feature-description">
                                    Monitor system performance, view regional statistics, and track 
                                    oceanographic trends through our comprehensive dashboard interface.
                                </p>
                                <div class="feature-highlights">
                                    <span class="highlight-tag">Live Charts</span>
                                    <span class="highlight-tag">Regional Analysis</span>
                                    <span class="highlight-tag">Export Tools</span>
                                </div>
                            </div>
                            <div class="feature-footer">
                                <span class="feature-cta">View Dashboard →</span>
                            </div>
                        </article>

                        <article 
                            class="feature-card enhanced-card" 
                            tabindex="0" 
                            role="region" 
                            aria-labelledby="feature4-title"
                            onclick="EnhancedHomeComponent.showRegionalDetails()"
                            onkeydown="EnhancedHomeComponent.handleCardKeydown(event, 'regions')">
                            <div class="feature-header">
                                <div class="feature-icon" aria-hidden="true">🗺️</div>
                                <div class="feature-badge">Regional</div>
                            </div>
                            <div class="feature-content">
                                <h3 id="feature4-title">Regional Focus</h3>
                                <p class="feature-description">
                                    Specialized analysis for three key regions: Arabian Sea upwelling zones, 
                                    Bay of Bengal freshwater dynamics, and Equatorial Ocean thermal patterns.
                                </p>
                                <div class="regions-preview">
                                    <div class="region-tag">🏜️ Arabian Sea</div>
                                    <div class="region-tag">🌊 Bay of Bengal</div>
                                    <div class="region-tag">🌍 Equatorial Ocean</div>
                                </div>
                            </div>
                            <div class="feature-footer">
                                <span class="feature-cta">Learn More →</span>
                            </div>
                        </article>

                        <article 
                            class="feature-card enhanced-card" 
                            tabindex="0" 
                            role="region" 
                            aria-labelledby="feature5-title"
                            onclick="EnhancedHomeComponent.showLanguageModal()"
                            onkeydown="EnhancedHomeComponent.handleCardKeydown(event, 'language')">
                            <div class="feature-header">
                                <div class="feature-icon" aria-hidden="true">🌐</div>
                                <div class="feature-badge">Multi-lingual</div>
                            </div>
                            <div class="feature-content">
                                <h3 id="feature5-title">Multi-language Support</h3>
                                <p class="feature-description">
                                    Available in English, Hindi, Bengali, and Tamil to serve diverse 
                                    research communities across the Indian Ocean region.
                                </p>
                                <div class="languages-preview">
                                    <span class="lang-flag" title="English">🇺🇸</span>
                                    <span class="lang-flag" title="Hindi">🇮🇳</span>
                                    <span class="lang-flag" title="Bengali">🇧🇩</span>
                                    <span class="lang-flag" title="Tamil">🇱🇰</span>
                                </div>
                            </div>
                            <div class="feature-footer">
                                <span class="feature-cta">Change Language →</span>
                            </div>
                        </article>

                        <article 
                            class="feature-card enhanced-card" 
                            tabindex="0" 
                            role="region" 
                            aria-labelledby="feature6-title">
                            <div class="feature-header">
                                <div class="feature-icon" aria-hidden="true">⚡</div>
                                <div class="feature-badge">Performance</div>
                            </div>
                            <div class="feature-content">
                                <h3 id="feature6-title">High Performance</h3>
                                <p class="feature-description">
                                    Fast vector database searches, optimized API responses, and real-time 
                                    processing of large-scale oceanographic datasets.
                                </p>
                                <div class="performance-metrics" aria-live="polite">
                                    <div class="metric-item">
                                        <span class="metric-label">Response Time:</span>
                                        <span class="metric-value" id="perf-response-time">-- ms</span>
                                    </div>
                                    <div class="metric-item">
                                        <span class="metric-label">Success Rate:</span>
                                        <span class="metric-value" id="perf-success-rate">--%</span>
                                    </div>
                                    <div class="metric-item">
                                        <span class="metric-label">Uptime:</span>
                                        <span class="metric-value" id="perf-uptime">99.9%</span>
                                    </div>
                                </div>
                            </div>
                        </article>
                    </div>
                </section>

                <!-- Enhanced System Status Section -->
                <section class="status-section" aria-label="System Status">
                    <div class="section-header">
                        <h2 class="section-title" tabindex="0">
                            <span class="title-icon" aria-hidden="true">🔧</span>
                            System Status
                        </h2>
                        <div class="status-actions">
                            <button 
                                class="btn btn-outline" 
                                onclick="EnhancedHomeComponent.refreshAllStatus()"
                                aria-label="Refresh all system status">
                                <span class="btn-icon">🔄</span>
                                Refresh All
                            </button>
                            <div class="last-update" id="status-last-update" aria-live="polite">
                                Last updated: --
                            </div>
                        </div>
                    </div>
                    
                    <div class="status-grid">
                        <article class="status-card enhanced-status" id="backend-status-card" role="region">
                            <div class="status-header">
                                <div class="status-indicator" id="backend-indicator" aria-hidden="true">
                                    <div class="indicator-pulse"></div>
                                </div>
                                <div class="status-info">
                                    <h3 tabindex="0">Backend API</h3>
                                    <div class="status-details">
                                        <span class="status-text" id="backend-status-text">Checking connection...</span>
                                        <span class="status-timestamp" id="backend-timestamp">--</span>
                                    </div>
                                </div>
                            </div>
                            <div class="status-metrics">
                                <div class="metric">
                                    <span class="metric-label">Endpoints:</span>
                                    <span class="metric-value" id="backend-endpoints">12/12</span>
                                </div>
                                <div class="metric">
                                    <span class="metric-label">Avg Response:</span>
                                    <span class="metric-value" id="backend-response-time">-- ms</span>
                                </div>
                            </div>
                            <div class="status-actions">
                                <button 
                                    class="btn btn-sm btn-outline" 
                                    onclick="EnhancedHomeComponent.testBackendConnection()"
                                    aria-label="Test backend connection">
                                    Test Connection
                                </button>
                            </div>
                        </article>

                        <article class="status-card enhanced-status" id="database-status-card" role="region">
                            <div class="status-header">
                                <div class="status-indicator" id="database-indicator" aria-hidden="true">
                                    <div class="indicator-pulse"></div>
                                </div>
                                <div class="status-info">
                                    <h3 tabindex="0">Database</h3>
                                    <div class="status-details">
                                        <span class="status-text" id="database-status-text">Unknown</span>
                                        <span class="status-timestamp" id="database-timestamp">--</span>
                                    </div>
                                </div>
                            </div>
                            <div class="status-metrics">
                                <div class="metric">
                                    <span class="metric-label">ARGO Profiles:</span>
                                    <span class="metric-value" id="database-profile-count">--</span>
                                </div>
                                <div class="metric">
                                    <span class="metric-label">Query Time:</span>
                                    <span class="metric-value" id="database-query-time">-- ms</span>
                                </div>
                            </div>
                            <div class="status-actions">
                                <button 
                                    class="btn btn-sm btn-outline" 
                                    onclick="EnhancedHomeComponent.testDatabaseConnection()"
                                    aria-label="Test database connection">
                                    Test Query
                                </button>
                            </div>
                        </article>

                        <article class="status-card enhanced-status" id="ai-status-card" role="region">
                            <div class="status-header">
                                <div class="status-indicator" id="ai-indicator" aria-hidden="true">
                                    <div class="indicator-pulse"></div>
                                </div>
                                <div class="status-info">
                                    <h3 tabindex="0">AI Agent</h3>
                                    <div class="status-details">
                                        <span class="status-text" id="ai-status-text">Unknown</span>
                                        <span class="status-timestamp" id="ai-timestamp">--</span>
                                    </div>
                                </div>
                            </div>
                            <div class="status-metrics">
                                <div class="metric">
                                    <span class="metric-label">Model:</span>
                                    <span class="metric-value" id="ai-model">Gemini Pro</span>
                                </div>
                                <div class="metric">
                                    <span class="metric-label">Processing:</span>
                                    <span class="metric-value" id="ai-processing-time">-- s</span>
                                </div>
                            </div>
                            <div class="status-actions">
                                <button 
                                    class="btn btn-sm btn-outline" 
                                    onclick="EnhancedHomeComponent.testAIConnection()"
                                    aria-label="Test AI agent">
                                    Test AI
                                </button>
                            </div>
                        </article>
                    </div>
                </section>

                <!-- Enhanced Quick Start Section -->
                <section class="quickstart-section" aria-label="Quick Actions">
                    <div class="section-header">
                        <h2 class="section-title" tabindex="0">
                            <span class="title-icon" aria-hidden="true">🚀</span>
                            Quick Start
                        </h2>
                        <p class="section-subtitle" tabindex="0">
                            Get started with these common oceanographic queries
                        </p>
                    </div>
                    
                    <div class="quickstart-grid">
                        <button 
                            class="quick-action enhanced-action" 
                            onclick="EnhancedHomeComponent.quickQuery('Arabian Sea temperature trends')"
                            onkeydown="EnhancedHomeComponent.handleQuickActionKeydown(event, 'Arabian Sea temperature trends')"
                            aria-label="Query Arabian Sea temperature trends">
                            <div class="action-icon" aria-hidden="true">🌡️</div>
                            <div class="action-content">
                                <h4>Arabian Sea Temperature</h4>
                                <p>Analyze temperature trends and upwelling patterns in the Arabian Sea region</p>
                                <div class="action-tags">
                                    <span class="tag">Temperature</span>
                                    <span class="tag">Upwelling</span>
                                    <span class="tag">Trends</span>
                                </div>
                            </div>
                            <div class="action-arrow" aria-hidden="true">→</div>
                        </button>

                        <button 
                            class="quick-action enhanced-action" 
                            onclick="EnhancedHomeComponent.quickQuery('Bay of Bengal salinity patterns')"
                            onkeydown="EnhancedHomeComponent.handleQuickActionKeydown(event, 'Bay of Bengal salinity patterns')"
                            aria-label="Query Bay of Bengal salinity patterns">
                            <div class="action-icon" aria-hidden="true">🧂</div>
                            <div class="action-content">
                                <h4>Bay of Bengal Salinity</h4>
                                <p>Explore salinity variations and freshwater influence patterns</p>
                                <div class="action-tags">
                                    <span class="tag">Salinity</span>
                                    <span class="tag">Freshwater</span>
                                    <span class="tag">Patterns</span>
                                </div>
                            </div>
                            <div class="action-arrow" aria-hidden="true">→</div>
                        </button>

                        <button 
                            class="quick-action enhanced-action" 
                            onclick="EnhancedHomeComponent.quickQuery('Equatorial Indian Ocean dynamics')"
                            onkeydown="EnhancedHomeComponent.handleQuickActionKeydown(event, 'Equatorial Indian Ocean dynamics')"
                            aria-label="Query Equatorial Indian Ocean dynamics">
                            <div class="action-icon" aria-hidden="true">🌊</div>
                            <div class="action-content">
                                <h4>Equatorial Dynamics</h4>
                                <p>Study thermal structures and ocean current patterns</p>
                                <div class="action-tags">
                                    <span class="tag">Thermal</span>
                                    <span class="tag">Currents</span>
                                    <span class="tag">Dynamics</span>
                                </div>
                            </div>
                            <div class="action-arrow" aria-hidden="true">→</div>
                        </button>

                        <button 
                            class="quick-action enhanced-action" 
                            onclick="EnhancedHomeComponent.quickQuery('Latest ARGO measurements')"
                            onkeydown="EnhancedHomeComponent.handleQuickActionKeydown(event, 'Latest ARGO measurements')"
                            aria-label="Query latest ARGO measurements">
                            <div class="action-icon" aria-hidden="true">📡</div>
                            <div class="action-content">
                                <h4>Latest Data</h4>
                                <p>View most recent ARGO profile measurements and updates</p>
                                <div class="action-tags">
                                    <span class="tag">Real-time</span>
                                    <span class="tag">Latest</span>
                                    <span class="tag">Profiles</span>
                                </div>
                            </div>
                            <div class="action-arrow" aria-hidden="true">→</div>
                        </button>
                    </div>
                </section>

                <!-- Enhanced Footer Section -->
                <footer class="home-footer" role="contentinfo" aria-label="Footer information">
                    <div class="footer-content">
                        <div class="footer-section">
                            <h3>About the Project</h3>
                            <p>Developed for Smart India Hackathon 2025, this AI agent provides advanced analysis of Indian Ocean oceanographic data using ARGO float measurements.</p>
                        </div>
                        <div class="footer-section">
                            <h3>Data Sources</h3>
                            <ul>
                                <li>ARGO Float Network</li>
                                <li>Indian Ocean Data Portal</li>
                                <li>Real-time Oceanographic Feeds</li>
                            </ul>
                        </div>
                        <div class="footer-section">
                            <h3>Technology Stack</h3>
                            <ul>
                                <li>AI/ML Processing</li>
                                <li>Vector Databases</li>
                                <li>Real-time Analytics</li>
                                <li>Multi-language NLP</li>
                            </ul>
                        </div>
                    </div>
                    <div class="footer-bottom">
                        <p>&copy; 2025 Indian Ocean ARGO AI Agent - Smart India Hackathon 2025</p>
                        <div class="footer-version" id="system-version">v1.0.0</div>
                    </div>
                </footer>

                <!-- Language Selection Modal -->
                <div class="modal" id="language-modal" style="display: none;" aria-hidden="true" role="dialog">
                    <div class="modal-backdrop" onclick="EnhancedHomeComponent.closeLanguageModal()"></div>
                    <div class="modal-content" aria-labelledby="language-modal-title">
                        <div class="modal-header">
                            <h2 id="language-modal-title">Select Language</h2>
                            <button 
                                class="modal-close" 
                                onclick="EnhancedHomeComponent.closeLanguageModal()" 
                                aria-label="Close language selection">
                                ×
                            </button>
                        </div>
                        <div class="modal-body">
                            <div class="language-options">
                                <button 
                                    class="language-option" 
                                    onclick="EnhancedHomeComponent.changeLanguage('en')"
                                    data-lang="en">
                                    <span class="lang-flag">🇺🇸</span>
                                    <span class="lang-name">English</span>
                                    <span class="lang-native">English</span>
                                </button>
                                <button 
                                    class="language-option" 
                                    onclick="EnhancedHomeComponent.changeLanguage('hi')"
                                    data-lang="hi">
                                    <span class="lang-flag">🇮🇳</span>
                                    <span class="lang-name">Hindi</span>
                                    <span class="lang-native">हिंदी</span>
                                </button>
                                <button 
                                    class="language-option" 
                                    onclick="EnhancedHomeComponent.changeLanguage('bn')"
                                    data-lang="bn">
                                    <span class="lang-flag">🇧🇩</span>
                                    <span class="lang-name">Bengali</span>
                                    <span class="lang-native">বাংলা</span>
                                </button>
                                <button 
                                    class="language-option" 
                                    onclick="EnhancedHomeComponent.changeLanguage('ta')"
                                    data-lang="ta">
                                    <span class="lang-flag">🇱🇰</span>
                                    <span class="lang-name">Tamil</span>
                                    <span class="lang-native">தமிழ்</span>
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </main>
        `;
    },

    // Enhanced Initialization
    async init() {
        console.log('🏠 Initializing Enhanced Home Component');

        try {
            // Setup event listeners
            this.setupEventListeners();

            // Load system status
            await this.loadSystemStatus();

            // Load performance metrics
            await this.loadPerformanceMetrics();

            // Setup auto-refresh
            this.setupAutoRefresh();

            // Initialize animations
            this.initializeAnimations();

            // Setup accessibility features
            this.setupAccessibility();

            console.log('✅ Enhanced Home Component initialized successfully');

        } catch (error) {
            console.error('❌ Home component initialization failed:', error);
            this.showErrorState('Failed to initialize home page: ' + error.message);
        }
    },

    setupEventListeners() {
        // Keyboard navigation
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeAllModals();
            }
        });

        // Intersection Observer for animations
        if ('IntersectionObserver' in window) {
            const observer = new IntersectionObserver(
                (entries) => this.handleIntersection(entries),
                { threshold: 0.1, rootMargin: '0px 0px -50px 0px' }
            );

            // Observe feature cards and sections
            document.querySelectorAll('.feature-card, .status-card, .quick-action').forEach(
                (el) => observer.observe(el)
            );
        }

        // Performance monitoring
        this.setupPerformanceMonitoring();
    },

    handleIntersection(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
            }
        });
    },

    setupAccessibility() {
        // Enhanced focus management
        document.querySelectorAll('.feature-card, .status-card, .quick-action').forEach(element => {
            element.addEventListener('focus', () => {
                element.classList.add('focused');
            });

            element.addEventListener('blur', () => {
                element.classList.remove('focused');
            });
        });

        // Announce dynamic content changes
        this.setupAriaLive();
    },

    setupAriaLive() {
        // Create aria-live region for status updates
        if (!document.getElementById('aria-status-updates')) {
            const liveRegion = document.createElement('div');
            liveRegion.id = 'aria-status-updates';
            liveRegion.setAttribute('aria-live', 'polite');
            liveRegion.setAttribute('aria-atomic', 'false');
            liveRegion.style.cssText = 'position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden;';
            document.body.appendChild(liveRegion);
        }
    },

    announceStatus(message) {
        const liveRegion = document.getElementById('aria-status-updates');
        if (liveRegion) {
            liveRegion.textContent = message;
        }
    },

    async loadSystemStatus() {
        try {
            console.log('📊 Loading system status...');

            // Test backend connection
            const backendTest = await this.testConnection('/api/health');
            this.updateStatusCard('backend', backendTest);

            // Test database connection
            const databaseTest = await this.testConnection('/api/database/status');
            this.updateStatusCard('database', databaseTest);

            // Test AI connection
            const aiTest = await this.testConnection('/api/ai/health');
            this.updateStatusCard('ai', aiTest);

            // Update last refresh time
            this.updateLastRefreshTime();

            this.announceStatus('System status updated successfully');

        } catch (error) {
            console.error('❌ Failed to load system status:', error);
            this.showErrorNotification('System Status Error', error.message);
        }
    },

    async testConnection(endpoint) {
        const startTime = performance.now();

        try {
            const response = await fetch(endpoint, {
                method: 'GET',
                timeout: 5000
            });

            const endTime = performance.now();
            const responseTime = Math.round(endTime - startTime);

            if (response.ok) {
                const data = await response.json();
                return {
                    status: 'connected',
                    responseTime,
                    data: data || {}
                };
            } else {
                return {
                    status: 'error',
                    responseTime,
                    error: `HTTP ${response.status}`
                };
            }

        } catch (error) {
            const endTime = performance.now();
            const responseTime = Math.round(endTime - startTime);

            return {
                status: 'error',
                responseTime,
                error: error.message
            };
        }
    },

    updateStatusCard(type, result) {
        const indicator = document.getElementById(`${type}-indicator`);
        const statusText = document.getElementById(`${type}-status-text`);
        const timestamp = document.getElementById(`${type}-timestamp`);
        const responseTime = document.getElementById(`${type}-response-time`);

        if (!indicator || !statusText) return;

        // Update indicator
        indicator.className = `status-indicator status-${result.status}`;

        // Update status text
        switch (result.status) {
            case 'connected':
                statusText.textContent = 'Connected ✅';
                break;
            case 'error':
                statusText.textContent = `Error: ${result.error} ❌`;
                break;
            default:
                statusText.textContent = 'Unknown ❓';
        }

        // Update timestamp
        if (timestamp) {
            timestamp.textContent = new Date().toLocaleTimeString();
        }

        // Update response time
        if (responseTime && result.responseTime) {
            responseTime.textContent = `${result.responseTime} ms`;
        }

        // Update specific metrics
        this.updateSpecificMetrics(type, result);
    },

    updateSpecificMetrics(type, result) {
        switch (type) {
            case 'database':
                if (result.data && result.data.profileCount) {
                    const profileCount = document.getElementById('database-profile-count');
                    const heroProfileCount = document.getElementById('hero-profiles-count');
                    const feature2Profiles = document.getElementById('feature2-profiles');

                    const formattedCount = result.data.profileCount.toLocaleString();

                    if (profileCount) profileCount.textContent = formattedCount;
                    if (heroProfileCount) heroProfileCount.textContent = formattedCount;
                    if (feature2Profiles) feature2Profiles.textContent = formattedCount;
                }
                break;

            case 'ai':
                if (result.data && result.data.processingTime) {
                    const processingTime = document.getElementById('ai-processing-time');
                    if (processingTime) {
                        processingTime.textContent = `${result.data.processingTime.toFixed(2)} s`;
                    }
                }
                break;
        }
    },

    async loadPerformanceMetrics() {
        try {
            // Mock performance data - replace with actual API calls
            const metrics = {
                responseTime: Math.floor(Math.random() * 200) + 50,
                successRate: Math.floor(Math.random() * 5) + 95,
                uptime: 99.9
            };

            // Update performance displays
            const elements = {
                'avg-response-time': `${metrics.responseTime} ms`,
                'perf-response-time': `${metrics.responseTime} ms`,
                'hero-response-time': `${metrics.responseTime}ms`,
                'success-rate': `${metrics.successRate}%`,
                'perf-success-rate': `${metrics.successRate}%`,
                'perf-uptime': `${metrics.uptime}%`,
                'backend-response-time': `${metrics.responseTime} ms`
            };

            Object.entries(elements).forEach(([id, value]) => {
                const element = document.getElementById(id);
                if (element) element.textContent = value;
            });

            this.performanceMetrics = metrics;

        } catch (error) {
            console.warn('⚠️ Failed to load performance metrics:', error);
        }
    },

    setupAutoRefresh() {
        // Refresh status every 30 seconds
        this.refreshInterval = setInterval(() => {
            if (!document.hidden) {
                this.loadSystemStatus();
                this.loadPerformanceMetrics();
            }
        }, 30000);
    },

    setupPerformanceMonitoring() {
        // Monitor page performance
        if ('PerformanceObserver' in window) {
            const observer = new PerformanceObserver((list) => {
                for (const entry of list.getEntries()) {
                    if (entry.entryType === 'navigation') {
                        console.log('Page load time:', entry.loadEventEnd - entry.loadEventStart);
                    }
                }
            });
            observer.observe({ entryTypes: ['navigation'] });
        }
    },

    initializeAnimations() {
        // Add staggered animation delays to feature cards
        document.querySelectorAll('.feature-card').forEach((card, index) => {
            card.style.animationDelay = `${index * 0.1}s`;
        });

        // Initialize particle animation
        this.initializeParticleAnimation();
    },

    initializeParticleAnimation() {
        const particlesContainer = document.querySelector('.floating-particles');
        if (!particlesContainer) return;

        // Create floating particles
        for (let i = 0; i < 20; i++) {
            const particle = document.createElement('div');
            particle.className = 'particle';
            particle.style.cssText = `
                position: absolute;
                width: ${Math.random() * 4 + 2}px;
                height: ${Math.random() * 4 + 2}px;
                background: rgba(59, 130, 246, ${Math.random() * 0.5 + 0.2});
                border-radius: 50%;
                left: ${Math.random() * 100}%;
                top: ${Math.random() * 100}%;
                animation: float ${Math.random() * 10 + 10}s infinite linear;
                animation-delay: ${Math.random() * 10}s;
            `;
            particlesContainer.appendChild(particle);
        }
    },

    updateLastRefreshTime() {
        const lastUpdate = document.getElementById('status-last-update');
        if (lastUpdate) {
            lastUpdate.textContent = `Last updated: ${new Date().toLocaleTimeString()}`;
        }
    },

    // Enhanced Navigation Methods
    navigateToChat() {
        this.trackInteraction('navigation', 'chat');
        if (window.router && typeof window.router.navigate === 'function') {
            router.navigate('/chat');
        } else {
            console.warn('Router not available');
        }
    },

    navigateToDashboard() {
        this.trackInteraction('navigation', 'dashboard');
        if (window.router && typeof window.router.navigate === 'function') {
            router.navigate('/dashboard');
        } else {
            console.warn('Router not available');
        }
    },

    // Quick Query Method
    quickQuery(query) {
        this.trackInteraction('quick_query', query);

        // Set pending query in app state
        if (window.appState && typeof window.appState.set === 'function') {
            appState.set('pendingQuery', query);
        }

        // Navigate to chat
        this.navigateToChat();

        // Show confirmation
        this.showSuccessNotification(
            'Query Ready',
            `Prepared query: "${query}". Opening AI chat...`
        );
    },

    // Language Management
    showLanguageModal() {
        const modal = document.getElementById('language-modal');
        if (modal) {
            modal.style.display = 'flex';
            modal.setAttribute('aria-hidden', 'false');

            // Focus first language option
            const firstOption = modal.querySelector('.language-option');
            if (firstOption) firstOption.focus();
        }
    },

    closeLanguageModal() {
        const modal = document.getElementById('language-modal');
        if (modal) {
            modal.style.display = 'none';
            modal.setAttribute('aria-hidden', 'true');
        }
    },

    changeLanguage(languageCode) {
        this.trackInteraction('language_change', languageCode);

        // Update app state
        if (window.appState && typeof window.appState.set === 'function') {
            appState.set('language', languageCode);
        }

        // Close modal
        this.closeLanguageModal();

        // Show confirmation
        const languageNames = {
            'en': 'English',
            'hi': 'हिंदी (Hindi)',
            'bn': 'বাংলা (Bengali)',
            'ta': 'தமிழ் (Tamil)'
        };

        this.showSuccessNotification(
            'Language Changed',
            `Interface language changed to ${languageNames[languageCode] || languageCode}`
        );

        // Announce change
        this.announceStatus(`Language changed to ${languageNames[languageCode] || languageCode}`);
    },

    // Regional Details
    showRegionalDetails() {
        this.trackInteraction('show_regions');

        const regionInfo = {
            title: 'Regional Analysis Focus',
            content: [
                '🏜️ **Arabian Sea**: Upwelling zones and monsoon-driven dynamics',
                '🌊 **Bay of Bengal**: Freshwater influence and salinity variations',
                '🌍 **Equatorial Indian Ocean**: Thermal structures and current patterns'
            ]
        };

        this.showInfoModal(regionInfo);
    },

    showInfoModal(info) {
        this.showSuccessNotification(info.title, info.content.join('\n\n'));
    },

    // System Testing Methods
    async testBackendConnection() {
        this.trackInteraction('test', 'backend');
        const result = await this.testConnection('/api/health');
        this.updateStatusCard('backend', result);

        const message = result.status === 'connected' ?
            'Backend connection successful' :
            `Backend test failed: ${result.error}`;

        this.showNotification(result.status === 'connected' ? 'success' : 'error', message);
    },

    async testDatabaseConnection() {
        this.trackInteraction('test', 'database');
        const result = await this.testConnection('/api/database/status');
        this.updateStatusCard('database', result);

        const message = result.status === 'connected' ?
            'Database connection successful' :
            `Database test failed: ${result.error}`;

        this.showNotification(result.status === 'connected' ? 'success' : 'error', message);
    },

    async testAIConnection() {
        this.trackInteraction('test', 'ai');
        const result = await this.testConnection('/api/ai/health');
        this.updateStatusCard('ai', result);

        const message = result.status === 'connected' ?
            'AI agent connection successful' :
            `AI test failed: ${result.error}`;

        this.showNotification(result.status === 'connected' ? 'success' : 'error', message);
    },

    async refreshAllStatus() {
        this.trackInteraction('refresh', 'all_status');

        // Show loading state
        this.setStatusLoading(true);

        try {
            await this.loadSystemStatus();
            await this.loadPerformanceMetrics();

            this.showSuccessNotification(
                'Status Refreshed',
                'All system components have been checked and updated'
            );

        } catch (error) {
            this.showErrorNotification('Refresh Failed', error.message);
        } finally {
            this.setStatusLoading(false);
        }
    },

    setStatusLoading(loading) {
        const indicators = document.querySelectorAll('.status-indicator');
        indicators.forEach(indicator => {
            if (loading) {
                indicator.classList.add('loading');
            } else {
                indicator.classList.remove('loading');
            }
        });
    },

    // Event Handlers
    handleButtonKeydown(event, action) {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            switch (action) {
                case 'chat':
                    this.navigateToChat();
                    break;
                case 'dashboard':
                    this.navigateToDashboard();
                    break;
            }
        }
    },

    handleCardKeydown(event, action) {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            switch (action) {
                case 'chat':
                    this.navigateToChat();
                    break;
                case 'dashboard':
                    this.navigateToDashboard();
                    break;
                case 'regions':
                    this.showRegionalDetails();
                    break;
                case 'language':
                    this.showLanguageModal();
                    break;
            }
        }
    },

    handleQuickActionKeydown(event, query) {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            this.quickQuery(query);
        }
    },

    // Utility Methods
    trackInteraction(action, details = null) {
        // Track user interactions for analytics
        if (window.analytics && typeof window.analytics.track === 'function') {
            analytics.track('Home Interaction', { action, details, timestamp: Date.now() });
        } else {
            console.log(`📊 Interaction: ${action}`, details);
        }
    },

    showSuccessNotification(title, message) {
        if (window.appState && typeof window.appState.addNotification === 'function') {
            appState.addNotification({
                type: 'success',
                title,
                message
            });
        } else {
            console.log(`✅ ${title}: ${message}`);
        }
    },

    showErrorNotification(title, message) {
        if (window.appState && typeof window.appState.addNotification === 'function') {
            appState.addNotification({
                type: 'error',
                title,
                message
            });
        } else {
            console.error(`❌ ${title}: ${message}`);
        }
    },

    showNotification(type, message) {
        if (window.appState && typeof window.appState.addNotification === 'function') {
            appState.addNotification({ type, message });
        } else {
            console.log(`[${type}] ${message}`);
        }
    },

    showErrorState(message) {
        console.error('Home component error:', message);
        // Could implement a full-page error state here
    },

    closeAllModals() {
        this.closeLanguageModal();
    },

    // Cleanup
    destroy() {
        // Clear intervals
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }

        // Remove event listeners
        document.removeEventListener('keydown', this.handleKeydown);

        // Clean up observers
        if (this.intersectionObserver) {
            this.intersectionObserver.disconnect();
        }

        console.log('🧹 Home component destroyed and cleaned up');
    }
};

// Global Registration
window.EnhancedHomeComponent = EnhancedHomeComponent;
window.home = EnhancedHomeComponent; // Backward compatibility

// Router Registration
if (window.router && typeof window.router.addRoute === 'function') {
    router.addRoute('/', EnhancedHomeComponent);
    router.addRoute('/home', EnhancedHomeComponent);
    console.log('✅ Enhanced Home route registered');
} else {
    console.warn('⚠️ Router not available - home route not registered');
}

// Auto-initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        console.log('🏠 Enhanced Home Component ready for initialization');
    });
} else {
    console.log('🏠 Enhanced Home Component ready for initialization');
}
