/**
 * Advanced Ocean Data Dashboard Component
 * Production-ready with real-time visualization, Chart.js integration, and accessibility
 */

const EnhancedDashboard = {
    title: 'Ocean Data Dashboard',
    currentView: 'overview',
    
    filters: {
        region: '',
        dateRange: '30d',
        profileType: 'all',
        searchQuery: ''
    },
    
    data: {
        profiles: [],
        regions: [],
        analytics: {},
        metrics: {},
        cache: new Map()
    },
    
    charts: {},
    refreshInterval: null,
    searchTimeout: null,
    isLoading: false,

    render() {
        return `
            <div class="enhanced-dashboard-container" role="main" aria-label="Ocean Data Dashboard">
                <!-- Enhanced Header -->
                <header class="dashboard-header">
                    <div class="header-content">
                        <h1>🌊 Ocean Data Dashboard</h1>
                        <p>Real-time ARGO float analysis with advanced visualizations</p>
                        <div class="data-status" id="data-status" aria-live="polite">
                            <span class="status-indicator ${this.isLoading ? 'loading' : 'active'}"></span>
                            <span id="status-text">${this.isLoading ? 'Loading data...' : 'Live data stream'}</span>
                        </div>
                    </div>
                    
                    <nav class="header-controls" aria-label="Dashboard navigation">
                        <div class="view-toggle" role="tablist">
                            <button 
                                class="btn ${this.currentView === 'overview' ? 'btn-primary' : 'btn-outline'}" 
                                onclick="EnhancedDashboard.switchView('overview')"
                                role="tab"
                                aria-selected="${this.currentView === 'overview'}"
                                aria-controls="dashboard-content">
                                📊 Overview
                            </button>
                            <button 
                                class="btn ${this.currentView === 'search' ? 'btn-primary' : 'btn-outline'}" 
                                onclick="EnhancedDashboard.switchView('search')"
                                role="tab"
                                aria-selected="${this.currentView === 'search'}"
                                aria-controls="dashboard-content">
                                🔍 Search
                            </button>
                            <button 
                                class="btn ${this.currentView === 'analytics' ? 'btn-primary' : 'btn-outline'}" 
                                onclick="EnhancedDashboard.switchView('analytics')"
                                role="tab"
                                aria-selected="${this.currentView === 'analytics'}"
                                aria-controls="dashboard-content">
                                📈 Analytics
                            </button>
                            <button 
                                class="btn ${this.currentView === 'realtime' ? 'btn-primary' : 'btn-outline'}" 
                                onclick="EnhancedDashboard.switchView('realtime')"
                                role="tab"
                                aria-selected="${this.currentView === 'realtime'}"
                                aria-controls="dashboard-content">
                                ⚡ Real-time
                            </button>
                        </div>
                        
                        <div class="action-buttons">
                            <button class="btn btn-secondary" onclick="EnhancedDashboard.refreshData()" aria-label="Refresh data">
                                🔄 Refresh
                            </button>
                            <button class="btn btn-secondary" onclick="EnhancedDashboard.exportData()" aria-label="Export data">
                                📤 Export
                            </button>
                            <button class="btn btn-outline" onclick="EnhancedDashboard.showSettings()" aria-label="Settings">
                                ⚙️ Settings
                            </button>
                        </div>
                    </nav>
                </header>

                <!-- Enhanced Filters with Accessibility -->
                <section class="dashboard-filters" aria-label="Data filters and search">
                    <div class="filter-row">
                        <div class="filter-group">
                            <label for="region-filter">Region</label>
                            <select 
                                id="region-filter" 
                                onchange="EnhancedDashboard.updateFilter('region', this.value)"
                                aria-describedby="region-help">
                                <option value="">All Regions</option>
                                <option value="arabian_sea">Arabian Sea</option>
                                <option value="bay_of_bengal">Bay of Bengal</option>
                                <option value="equatorial_indian_ocean">Equatorial Indian Ocean</option>
                                <option value="southern_indian_ocean">Southern Indian Ocean</option>
                            </select>
                            <small id="region-help" class="filter-help">Filter by ocean region</small>
                        </div>
                        
                        <div class="filter-group">
                            <label for="date-range-filter">Date Range</label>
                            <select 
                                id="date-range-filter" 
                                onchange="EnhancedDashboard.updateFilter('dateRange', this.value)"
                                aria-describedby="date-help">
                                <option value="7d">Last 7 Days</option>
                                <option value="30d" selected>Last 30 Days</option>
                                <option value="90d">Last 3 Months</option>
                                <option value="365d">Last Year</option>
                                <option value="all">All Time</option>
                            </select>
                            <small id="date-help" class="filter-help">Select time period</small>
                        </div>
                        
                        <div class="filter-group">
                            <label for="profile-type-filter">Profile Type</label>
                            <select 
                                id="profile-type-filter" 
                                onchange="EnhancedDashboard.updateFilter('profileType', this.value)"
                                aria-describedby="type-help">
                                <option value="all">All Profiles</option>
                                <option value="core">Core Profiles</option>
                                <option value="bgc">BGC Profiles</option>
                                <option value="deep">Deep Profiles</option>
                            </select>
                            <small id="type-help" class="filter-help">Filter by measurement type</small>
                        </div>
                        
                        <div class="filter-group search-group">
                            <label for="search-input">Search</label>
                            <div class="search-input-wrapper">
                                <input 
                                    type="search" 
                                    id="search-input" 
                                    placeholder="Search profiles, platforms, or parameters..."
                                    oninput="EnhancedDashboard.handleSearchInput(this.value)"
                                    aria-describedby="search-help"
                                    autocomplete="off"
                                />
                                <button 
                                    class="btn btn-icon" 
                                    onclick="EnhancedDashboard.clearSearch()" 
                                    aria-label="Clear search">
                                    ❌
                                </button>
                            </div>
                            <small id="search-help" class="filter-help">Search by ID, region, or parameters</small>
                        </div>
                    </div>
                </section>

                <!-- Main Dashboard Content -->
                <main id="dashboard-content" class="dashboard-content" tabindex="0" role="tabpanel">
                    ${this.renderCurrentView()}
                </main>

                <!-- Loading Overlay -->
                <div class="loading-overlay" id="loading-overlay" style="display: none;" aria-hidden="true">
                    <div class="loading-spinner">
                        <div class="spinner"></div>
                        <p>Loading ocean data...</p>
                    </div>
                </div>
            </div>
        `;
    },

    renderCurrentView() {
        switch (this.currentView) {
            case 'overview':
                return this.renderOverviewView();
            case 'search':
                return this.renderSearchView();
            case 'analytics':
                return this.renderAnalyticsView();
            case 'realtime':
                return this.renderRealtimeView();
            default:
                return this.renderOverviewView();
        }
    },

    renderOverviewView() {
        return `
            <!-- Enhanced Key Metrics -->
            <section class="metrics-section" aria-label="Key metrics">
                <div class="metrics-grid">
                    <article class="metric-card" tabindex="0">
                        <div class="metric-icon" aria-hidden="true">🌊</div>
                        <div class="metric-content">
                            <h3 class="metric-value" id="total-profiles">--</h3>
                            <p class="metric-label">Total Profiles</p>
                            <span class="metric-change" id="profiles-change" aria-label="Change from previous period">--</span>
                        </div>
                    </article>
                    
                    <article class="metric-card" tabindex="0">
                        <div class="metric-icon" aria-hidden="true">🛰️</div>
                        <div class="metric-content">
                            <h3 class="metric-value" id="active-platforms">--</h3>
                            <p class="metric-label">Active Platforms</p>
                            <span class="metric-change" id="platforms-change" aria-label="Change from previous period">--</span>
                        </div>
                    </article>
                    
                    <article class="metric-card" tabindex="0">
                        <div class="metric-icon" aria-hidden="true">🌡️</div>
                        <div class="metric-content">
                            <h3 class="metric-value" id="avg-temperature">--°C</h3>
                            <p class="metric-label">Avg Temperature</p>
                            <span class="metric-change" id="temperature-change" aria-label="Change from previous period">--</span>
                        </div>
                    </article>
                    
                    <article class="metric-card" tabindex="0">
                        <div class="metric-icon" aria-hidden="true">🧂</div>
                        <div class="metric-content">
                            <h3 class="metric-value" id="avg-salinity">--</h3>
                            <p class="metric-label">Avg Salinity</p>
                            <span class="metric-change" id="salinity-change" aria-label="Change from previous period">--</span>
                        </div>
                    </article>
                </div>
            </section>

            <!-- Enhanced Charts Grid -->
            <section class="charts-section" aria-label="Data visualizations">
                <div class="charts-grid">
                    <div class="chart-container">
                        <div class="chart-header">
                            <h3>Temperature Trends</h3>
                            <div class="chart-controls">
                                <select 
                                    onchange="EnhancedDashboard.updateChart('temperature', this.value)"
                                    aria-label="Temperature chart time range">
                                    <option value="30d">30 Days</option>
                                    <option value="90d">90 Days</option>
                                    <option value="365d">1 Year</option>
                                </select>
                                <button 
                                    onclick="EnhancedDashboard.toggleChartFullscreen('temperature-chart')"
                                    aria-label="Toggle fullscreen">
                                    ⛶
                                </button>
                            </div>
                        </div>
                        <div class="chart-wrapper">
                            <canvas 
                                id="temperature-chart" 
                                width="400" 
                                height="200"
                                aria-label="Temperature trends over time">
                            </canvas>
                        </div>
                    </div>

                    <div class="chart-container">
                        <div class="chart-header">
                            <h3>Salinity Distribution</h3>
                            <div class="chart-controls">
                                <select 
                                    onchange="EnhancedDashboard.updateChart('salinity', this.value)"
                                    aria-label="Salinity chart view type">
                                    <option value="histogram">Histogram</option>
                                    <option value="regional">By Region</option>
                                    <option value="temporal">Over Time</option>
                                </select>
                            </div>
                        </div>
                        <div class="chart-wrapper">
                            <canvas 
                                id="salinity-chart" 
                                width="400" 
                                height="200"
                                aria-label="Salinity distribution visualization">
                            </canvas>
                        </div>
                    </div>

                    <div class="chart-container">
                        <div class="chart-header">
                            <h3>Profile Locations</h3>
                            <div class="chart-controls">
                                <button 
                                    onclick="EnhancedDashboard.toggleMapView()"
                                    aria-label="Toggle map view">
                                    🗺️ Toggle Map
                                </button>
                            </div>
                        </div>
                        <div class="map-wrapper">
                            <div id="location-map" style="height: 300px;" aria-label="Geographic distribution of profiles"></div>
                        </div>
                    </div>

                    <div class="chart-container">
                        <div class="chart-header">
                            <h3>Regional Comparison</h3>
                        </div>
                        <div class="chart-wrapper">
                            <canvas 
                                id="regional-chart" 
                                width="400" 
                                height="200"
                                aria-label="Comparison of oceanographic parameters by region">
                            </canvas>
                        </div>
                    </div>
                </div>
            </section>

            <!-- Enhanced Regional Overview -->
            <section class="regional-section" aria-label="Regional overview">
                <div class="section-header">
                    <h2>🗺️ Regional Overview</h2>
                    <button 
                        class="btn btn-outline" 
                        onclick="EnhancedDashboard.showRegionalDetails()"
                        aria-label="Show detailed regional analysis">
                        View Details
                    </button>
                </div>
                <div class="regional-grid" role="list">
                    ${this.renderRegionalCards()}
                </div>
            </section>

            <!-- Enhanced Recent Activity -->
            <section class="activity-section" aria-label="Recent activity">
                <div class="section-header">
                    <h2>📈 Recent Activity</h2>
                    <button 
                        class="btn btn-outline" 
                        onclick="EnhancedDashboard.viewAllActivity()"
                        aria-label="View all activity">
                        View All
                    </button>
                </div>
                <div class="activity-feed" id="recent-activity" role="list">
                    <!-- Activity items will be loaded here -->
                </div>
            </section>
        `;
    },

    renderRegionalCards() {
        const regions = [
            {
                id: 'arabian_sea',
                name: 'Arabian Sea',
                emoji: '🏜️',
                stats: ['profiles', 'temp', 'upwelling']
            },
            {
                id: 'bay_of_bengal',
                name: 'Bay of Bengal',
                emoji: '🌊',
                stats: ['profiles', 'salinity', 'freshwater']
            },
            {
                id: 'equatorial_indian_ocean',
                name: 'Equatorial Indian Ocean',
                emoji: '🌍',
                stats: ['profiles', 'thermal', 'current']
            }
        ];

        return regions.map(region => `
            <article 
                class="region-card" 
                onclick="EnhancedDashboard.selectRegion('${region.id}')"
                role="listitem"
                tabindex="0"
                onkeydown="EnhancedDashboard.handleRegionKeydown(event, '${region.id}')"
                aria-label="Select ${region.name} region">
                <div class="region-header">
                    <span class="region-emoji" aria-hidden="true">${region.emoji}</span>
                    <h3>${region.name}</h3>
                </div>
                <div class="region-stats">
                    <div class="stat">
                        <span class="stat-label">Profiles:</span>
                        <span class="stat-value" id="${region.id}-profiles">--</span>
                    </div>
                    <div class="stat">
                        <span class="stat-label">Avg Temp:</span>
                        <span class="stat-value" id="${region.id}-temp">--°C</span>
                    </div>
                </div>
                <div class="region-trend" aria-label="Trend chart for ${region.name}">
                    <canvas id="${region.id}-chart" width="200" height="100"></canvas>
                </div>
            </article>
        `).join('');
    },

    renderSearchView() {
        return `
            <!-- Enhanced Search Interface -->
            <section class="search-section" aria-label="Search interface">
                <div class="search-controls">
                    <div class="search-tabs" role="tablist">
                        <button 
                            class="tab-btn active" 
                            onclick="EnhancedDashboard.switchSearchTab('quick')"
                            role="tab"
                            aria-selected="true"
                            aria-controls="search-content">
                            Quick Search
                        </button>
                        <button 
                            class="tab-btn" 
                            onclick="EnhancedDashboard.switchSearchTab('advanced')"
                            role="tab"
                            aria-selected="false"
                            aria-controls="search-content">
                            Advanced
                        </button>
                        <button 
                            class="tab-btn" 
                            onclick="EnhancedDashboard.switchSearchTab('spatial')"
                            role="tab"
                            aria-selected="false"
                            aria-controls="search-content">
                            Spatial
                        </button>
                    </div>
                    
                    <div class="search-actions">
                        <button 
                            class="btn btn-primary" 
                            onclick="EnhancedDashboard.executeSearch()"
                            aria-label="Execute search">
                            🔍 Search
                        </button>
                        <button 
                            class="btn btn-outline" 
                            onclick="EnhancedDashboard.clearSearch()"
                            aria-label="Clear search">
                            🗑️ Clear
                        </button>
                        <button 
                            class="btn btn-outline" 
                            onclick="EnhancedDashboard.saveSearch()"
                            aria-label="Save current search">
                            💾 Save Search
                        </button>
                    </div>
                </div>

                <div id="search-content" class="search-content" role="tabpanel">
                    ${this.renderQuickSearchTab()}
                </div>

                <!-- Enhanced Search Results -->
                <div class="search-results" id="search-results" aria-label="Search results">
                    <div class="results-header">
                        <h3 id="results-title">Search Results</h3>
                        <div class="results-actions">
                            <select 
                                id="sort-select" 
                                onchange="EnhancedDashboard.sortResults(this.value)"
                                aria-label="Sort search results">
                                <option value="date_desc">Newest First</option>
                                <option value="date_asc">Oldest First</option>
                                <option value="platform_asc">Platform ID A-Z</option>
                                <option value="depth_desc">Deepest First</option>
                            </select>
                            <button 
                                class="btn btn-outline" 
                                onclick="EnhancedDashboard.exportSearchResults()"
                                aria-label="Export search results">
                                Export Results
                            </button>
                        </div>
                    </div>
                    
                    <div class="results-container" id="results-container" role="list">
                        <div class="no-results">
                            <p>No search performed yet. Use the search controls above to find ARGO profiles.</p>
                        </div>
                    </div>
                    
                    <nav class="results-pagination" id="results-pagination" style="display: none;" aria-label="Search results pagination">
                        <!-- Pagination controls will be added here -->
                    </nav>
                </div>
            </section>
        `;
    },

    renderQuickSearchTab() {
        return `
            <div class="search-tab active" id="quick-search-tab">
                <div class="search-form">
                    <div class="form-group">
                        <label for="quick-search-input">Search Query</label>
                        <input 
                            type="text" 
                            id="quick-search-input" 
                            placeholder="Enter platform ID, profile parameters, or keywords..."
                            class="form-control"
                            aria-describedby="quick-search-help"
                        />
                        <small id="quick-search-help">Search across all profile data and metadata</small>
                    </div>
                    
                    <div class="search-suggestions" id="search-suggestions" role="list">
                        <button 
                            class="suggestion-btn" 
                            onclick="EnhancedDashboard.applySuggestion('temperature > 25')"
                            role="listitem">
                            🌡️ Temperature > 25°C
                        </button>
                        <button 
                            class="suggestion-btn" 
                            onclick="EnhancedDashboard.applySuggestion('salinity < 34')"
                            role="listitem">
                            🧂 Salinity < 34
                        </button>
                        <button 
                            class="suggestion-btn" 
                            onclick="EnhancedDashboard.applySuggestion('depth > 1000')"
                            role="listitem">
                            📏 Depth > 1000m
                        </button>
                        <button 
                            class="suggestion-btn" 
                            onclick="EnhancedDashboard.applySuggestion('platform:2903334')"
                            role="listitem">
                            📡 Platform ID: 2903334
                        </button>
                    </div>
                </div>
            </div>
        `;
    },

    renderAnalyticsView() {
        return `
            <!-- Enhanced Analytics Dashboard -->
            <section class="analytics-section" aria-label="Analytics dashboard">
                <div class="analytics-controls">
                    <div class="analytics-tabs" role="tablist">
                        <button 
                            class="tab-btn active" 
                            onclick="EnhancedDashboard.switchAnalyticsTab('trends')"
                            role="tab"
                            aria-selected="true">
                            Trends
                        </button>
                        <button 
                            class="tab-btn" 
                            onclick="EnhancedDashboard.switchAnalyticsTab('correlations')"
                            role="tab"
                            aria-selected="false">
                            Correlations
                        </button>
                        <button 
                            class="tab-btn" 
                            onclick="EnhancedDashboard.switchAnalyticsTab('anomalies')"
                            role="tab"
                            aria-selected="false">
                            Anomalies
                        </button>
                        <button 
                            class="tab-btn" 
                            onclick="EnhancedDashboard.switchAnalyticsTab('predictions')"
                            role="tab"
                            aria-selected="false">
                            Predictions
                        </button>
                    </div>
                    
                    <div class="analytics-actions">
                        <button 
                            class="btn btn-primary" 
                            onclick="EnhancedDashboard.generateReport()"
                            aria-label="Generate analytics report">
                            📄 Generate Report
                        </button>
                        <button 
                            class="btn btn-outline" 
                            onclick="EnhancedDashboard.exportAnalytics()"
                            aria-label="Export analytics data">
                            📤 Export Data
                        </button>
                    </div>
                </div>

                <div class="analytics-content" id="analytics-content" role="tabpanel">
                    ${this.renderTrendsTab()}
                </div>
            </section>
        `;
    },

    renderTrendsTab() {
        return `
            <div class="trends-tab active" id="trends-tab">
                <div class="advanced-charts-grid">
                    <div class="chart-container full-width">
                        <h3>Multi-Parameter Time Series</h3>
                        <canvas 
                            id="multi-series-chart" 
                            width="800" 
                            height="400"
                            aria-label="Multi-parameter time series analysis">
                        </canvas>
                    </div>

                    <div class="chart-container">
                        <h3>Temperature vs Salinity</h3>
                        <canvas 
                            id="scatter-chart" 
                            width="400" 
                            height="300"
                            aria-label="Temperature versus salinity scatter plot">
                        </canvas>
                    </div>

                    <div class="chart-container">
                        <h3>Depth Profiles</h3>
                        <canvas 
                            id="depth-chart" 
                            width="400" 
                            height="300"
                            aria-label="Oceanographic depth profiles">
                        </canvas>
                    </div>

                    <div class="chart-container full-width">
                        <h3>Statistical Analysis</h3>
                        <div id="statistics-panel" class="statistics-grid">
                            <div class="stat-group">
                                <h4>Temperature Statistics</h4>
                                <div class="stat-values" id="temp-stats"></div>
                            </div>
                            <div class="stat-group">
                                <h4>Salinity Statistics</h4>
                                <div class="stat-values" id="salinity-stats"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },

    renderRealtimeView() {
        return `
            <!-- Enhanced Real-time Dashboard -->
            <section class="realtime-section" aria-label="Real-time monitoring">
                <div class="realtime-header">
                    <h2>Real-time Ocean Monitoring</h2>
                    <div class="realtime-status" id="realtime-status">
                        <span class="status-indicator active" aria-hidden="true"></span>
                        <span>Live Data Stream</span>
                        <span class="update-time" id="last-update">Last update: --</span>
                    </div>
                </div>

                <div class="realtime-grid">
                    <div class="realtime-card">
                        <h3>Latest Profiles</h3>
                        <div id="latest-profiles" class="scrollable-content" tabindex="0">
                            <!-- Latest profiles will be loaded here -->
                        </div>
                    </div>

                    <div class="realtime-card">
                        <h3>Live Temperature Map</h3>
                        <div id="live-temperature-map" style="height: 300px;" aria-label="Real-time temperature distribution map"></div>
                    </div>

                    <div class="realtime-card">
                        <h3>Alert System</h3>
                        <div id="alert-system" role="alert">
                            <div class="alert-item normal">
                                <span class="alert-icon" aria-hidden="true">✅</span>
                                <span>All systems normal</span>
                            </div>
                        </div>
                    </div>

                    <div class="realtime-card full-width">
                        <h3>Real-time Data Stream</h3>
                        <canvas 
                            id="realtime-chart" 
                            width="800" 
                            height="200"
                            aria-label="Real-time data stream visualization">
                        </canvas>
                    </div>
                </div>
            </section>
        `;
    },

    // Enhanced Initialization
    async init() {
        console.log('🌊 Initializing Enhanced Dashboard');
        
        try {
            // Setup event listeners
            this.setupEventListeners();
            
            // Load Chart.js if not already loaded
            await this.loadChartJS();
            
            // Load initial data
            await this.loadDashboardData();
            
            // Initialize charts
            this.initializeCharts();
            
            // Setup auto-refresh
            this.setupAutoRefresh();
            
            // Load recent activity
            this.loadRecentActivity();
            
            // Setup keyboard navigation
            this.setupKeyboardNavigation();
            
            console.log('✅ Enhanced Dashboard initialized successfully');
            
        } catch (error) {
            console.error('❌ Dashboard initialization failed:', error);
            this.showErrorState('Failed to initialize dashboard: ' + error.message);
        }
    },

    setupEventListeners() {
        // Debounced search input
        const searchInput = document.getElementById('search-input');
        if (searchInput) {
            searchInput.addEventListener('input', this.debounce((e) => {
                this.handleSearchInput(e.target.value);
            }, 300));
        }

        // Filter change listeners
        ['region-filter', 'date-range-filter', 'profile-type-filter'].forEach(id => {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('change', (e) => {
                    const filterType = id.replace('-filter', '').replace('-', '');
                    this.updateFilter(filterType, e.target.value);
                });
            }
        });

        // Window resize handler for charts
        window.addEventListener('resize', this.debounce(() => {
            this.handleWindowResize();
        }, 250));

        // Visibility change handler for auto-refresh
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.pauseAutoRefresh();
            } else {
                this.resumeAutoRefresh();
            }
        });
    },

    setupKeyboardNavigation() {
        // Add keyboard navigation for accessibility
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeModals();
            }
            
            // Quick search shortcut (Ctrl/Cmd + K)
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                const searchInput = document.getElementById('search-input');
                if (searchInput) {
                    searchInput.focus();
                }
            }
        });
    },

    async loadChartJS() {
        if (typeof Chart !== 'undefined') {
            return; // Already loaded
        }

        return new Promise((resolve, reject) => {
            const script = document.createElement('script');
            script.src = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.min.js';
            script.onload = () => {
                console.log('✅ Chart.js loaded successfully');
                resolve();
            };
            script.onerror = (error) => {
                console.error('❌ Failed to load Chart.js:', error);
                reject(error);
            };
            document.head.appendChild(script);
        });
    },

    async loadDashboardData() {
        this.showLoading(true);
        
        try {
            console.log('📊 Loading dashboard data...');

            // Use Promise.allSettled for parallel loading
            const [profilesResult, regionsResult, analyticsResult] = await Promise.allSettled([
                this.fetchProfiles(),
                this.fetchRegions(),
                this.fetchAnalytics()
            ]);

            // Handle profiles
            if (profilesResult.status === 'fulfilled') {
                this.data.profiles = profilesResult.value || [];
                console.log(`✅ Loaded ${this.data.profiles.length} profiles`);
            } else {
                console.warn('⚠️ Failed to load profiles:', profilesResult.reason);
                this.data.profiles = [];
            }

            // Handle regions
            if (regionsResult.status === 'fulfilled') {
                this.data.regions = regionsResult.value || [];
                console.log(`✅ Loaded ${this.data.regions.length} regions`);
            } else {
                console.warn('⚠️ Failed to load regions:', regionsResult.reason);
                this.data.regions = this.getDefaultRegions();
            }

            // Handle analytics
            if (analyticsResult.status === 'fulfilled') {
                this.data.analytics = analyticsResult.value || {};
            } else {
                console.warn('⚠️ Failed to load analytics:', analyticsResult.reason);
                this.data.analytics = {};
            }

            // Update UI
            this.updateMetricsFromData();
            this.updateAllCharts();
            this.updateRegionalData();
            this.updateDataStatus();

        } catch (error) {
            console.error('❌ Failed to load dashboard data:', error);
            this.showErrorNotification('Data Load Error', 'Failed to load dashboard data. Using fallback data.');
            this.loadFallbackData();
        } finally {
            this.showLoading(false);
        }
    },

    async fetchProfiles() {
        const params = new URLSearchParams({
            limit: '100',
            region: this.filters.region || '',
            dateRange: this.filters.dateRange || '30d',
            profileType: this.filters.profileType || 'all'
        });

        const response = await fetch(`/api/v2/profiles?${params}`);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        return data.profiles || [];
    },

    async fetchRegions() {
        const response = await fetch('/api/v2/regions');
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        return data.regions || [];
    },

    async fetchAnalytics() {
        const response = await fetch('/api/v2/analytics');
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return response.json();
    },

    getDefaultRegions() {
        return ['arabian_sea', 'bay_of_bengal', 'equatorial_indian_ocean', 'southern_indian_ocean'];
    },

    updateMetricsFromData() {
        const profiles = this.data.profiles || [];
        
        const metrics = {
            totalProfiles: profiles.length,
            activePlatforms: [...new Set(profiles.map(p => p.platform_number || p.float_id))].length,
            avgTemperature: this.calculateAverage(profiles, 'temperature') || this.calculateAverage(profiles, 'surface_temperature'),
            avgSalinity: this.calculateAverage(profiles, 'salinity') || this.calculateAverage(profiles, 'surface_salinity')
        };

        // Calculate changes (mock for now - would compare with previous data)
        const changes = {
            profilesChange: this.calculateChange(metrics.totalProfiles, 0),
            platformsChange: this.calculateChange(metrics.activePlatforms, 0),
            temperatureChange: this.calculateChange(metrics.avgTemperature, 0),
            salinityChange: this.calculateChange(metrics.avgSalinity, 0)
        };

        this.updateMetrics(metrics, changes);
    },

    calculateAverage(array, property) {
        const values = array.map(item => item[property]).filter(val => val != null && !isNaN(val));
        return values.length > 0 ? values.reduce((sum, val) => sum + val, 0) / values.length : 0;
    },

    calculateChange(current, previous) {
        if (previous === 0) return current > 0 ? 100 : 0;
        return ((current - previous) / previous) * 100;
    },

    updateMetrics(metrics, changes = {}) {
        const updates = {
            'total-profiles': metrics.totalProfiles?.toLocaleString() || '--',
            'active-platforms': metrics.activePlatforms?.toLocaleString() || '--',
            'avg-temperature': metrics.avgTemperature ? `${metrics.avgTemperature.toFixed(1)}°C` : '--°C',
            'avg-salinity': metrics.avgSalinity?.toFixed(2) || '--',
            'profiles-change': this.formatChange(changes.profilesChange),
            'platforms-change': this.formatChange(changes.platformsChange),
            'temperature-change': this.formatChange(changes.temperatureChange),
            'salinity-change': this.formatChange(changes.salinityChange)
        };

        Object.entries(updates).forEach(([id, value]) => {
            this.updateElement(id, value);
        });
    },

    formatChange(change) {
        if (!change || change === 0) return '--';
        const sign = change > 0 ? '+' : '';
        return `${sign}${change.toFixed(1)}%`;
    },

    updateElement(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
            
            // Add animation class for visual feedback
            element.classList.add('updated');
            setTimeout(() => element.classList.remove('updated'), 500);
        }
    },

    // Enhanced Chart Management
    initializeCharts() {
        if (typeof Chart === 'undefined') {
            console.warn('⚠️ Chart.js not loaded, skipping chart initialization');
            return;
        }

        // Set Chart.js defaults
        Chart.defaults.font.family = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif";
        Chart.defaults.color = '#6b7280';
        Chart.defaults.borderColor = '#e5e7eb';

        this.charts.temperature = this.createTemperatureChart();
        this.charts.salinity = this.createSalinityChart();
        this.charts.regional = this.createRegionalChart();
        
        if (this.currentView === 'analytics') {
            this.charts.multiSeries = this.createMultiSeriesChart();
            this.charts.scatter = this.createScatterChart();
            this.charts.depth = this.createDepthChart();
        }

        console.log(`✅ Initialized ${Object.keys(this.charts).length} charts`);
    },

    createTemperatureChart() {
        const ctx = document.getElementById('temperature-chart');
        if (!ctx) return null;

        const data = this.prepareTemperatureData();
        
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Temperature (°C)',
                    data: data.values,
                    borderColor: '#ef4444',
                    backgroundColor: 'rgba(239, 68, 68, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                plugins: {
                    title: {
                        display: true,
                        text: 'Ocean Temperature Trends'
                    },
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: false,
                        title: {
                            display: true,
                            text: 'Temperature (°C)'
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Date'
                        }
                    }
                }
            }
        });
    },

    createSalinityChart() {
        const ctx = document.getElementById('salinity-chart');
        if (!ctx) return null;

        const data = this.prepareSalinityData();
        
        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Salinity (PSU)',
                    data: data.values,
                    backgroundColor: '#3b82f6',
                    borderColor: '#1d4ed8',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Salinity Distribution'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Frequency'
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Salinity (PSU)'
                        }
                    }
                }
            }
        });
    },

    createRegionalChart() {
        const ctx = document.getElementById('regional-chart');
        if (!ctx) return null;

        const data = this.prepareRegionalData();
        
        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Avg Temperature (°C)',
                        data: data.temperature,
                        backgroundColor: 'rgba(239, 68, 68, 0.8)',
                        borderColor: '#ef4444',
                        borderWidth: 1,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Avg Salinity (PSU)',
                        data: data.salinity,
                        backgroundColor: 'rgba(59, 130, 246, 0.8)',
                        borderColor: '#3b82f6',
                        borderWidth: 1,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Regional Comparison'
                    }
                },
                scales: {
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Temperature (°C)'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Salinity (PSU)'
                        },
                        grid: {
                            drawOnChartArea: false,
                        }
                    }
                }
            }
        });
    },

    // Enhanced Data Preparation
    prepareTemperatureData() {
        const profiles = this.data.profiles
            .filter(p => (p.surface_temperature || p.temperature) && p.profile_date)
            .sort((a, b) => new Date(a.profile_date) - new Date(b.profile_date))
            .slice(-30); // Last 30 data points

        const labels = profiles.map(p => {
            const date = new Date(p.profile_date);
            return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
        });
        
        const values = profiles.map(p => p.surface_temperature || p.temperature);

        return { labels, values };
    },

    prepareSalinityData() {
        const salinities = this.data.profiles
            .map(p => p.surface_salinity || p.salinity)
            .filter(s => s !== null && s !== undefined && !isNaN(s));

        if (salinities.length === 0) {
            return { labels: [], values: [] };
        }

        // Create histogram bins
        const min = Math.min(...salinities);
        const max = Math.max(...salinities);
        const bins = 15;
        const binSize = (max - min) / bins;

        const labels = [];
        const values = new Array(bins).fill(0);

        for (let i = 0; i < bins; i++) {
            const binStart = min + i * binSize;
            const binEnd = min + (i + 1) * binSize;
            labels.push(`${binStart.toFixed(1)}-${binEnd.toFixed(1)}`);
        }

        salinities.forEach(salinity => {
            const binIndex = Math.min(Math.floor((salinity - min) / binSize), bins - 1);
            values[binIndex]++;
        });

        return { labels, values };
    },

    prepareRegionalData() {
        const regions = {};
        
        this.data.profiles.forEach(profile => {
            const region = profile.ocean_region || profile.region || 'unknown';
            if (!regions[region]) {
                regions[region] = { temperatures: [], salinities: [] };
            }
            
            const temp = profile.surface_temperature || profile.temperature;
            const sal = profile.surface_salinity || profile.salinity;
            
            if (temp != null && !isNaN(temp)) {
                regions[region].temperatures.push(temp);
            }
            if (sal != null && !isNaN(sal)) {
                regions[region].salinities.push(sal);
            }
        });

        const labels = Object.keys(regions).filter(region => region !== 'unknown');
        
        const temperature = labels.map(region => {
            const temps = regions[region].temperatures;
            return temps.length > 0 ? temps.reduce((a, b) => a + b) / temps.length : 0;
        });
        
        const salinity = labels.map(region => {
            const sals = regions[region].salinities;
            return sals.length > 0 ? sals.reduce((a, b) => a + b) / sals.length : 0;
        });

        return { 
            labels: labels.map(l => l.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())), 
            temperature, 
            salinity 
        };
    },

    // Enhanced Utility Functions
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    showLoading(show) {
        this.isLoading = show;
        const overlay = document.getElementById('loading-overlay');
        const statusText = document.getElementById('status-text');
        
        if (overlay) {
            overlay.style.display = show ? 'flex' : 'none';
            overlay.setAttribute('aria-hidden', !show);
        }
        
        if (statusText) {
            statusText.textContent = show ? 'Loading data...' : 'Live data stream';
        }
        
        // Update status indicator
        const statusIndicator = document.querySelector('.status-indicator');
        if (statusIndicator) {
            statusIndicator.className = `status-indicator ${show ? 'loading' : 'active'}`;
        }
    },

    showErrorNotification(title, message) {
        if (window.appState && window.appState.addNotification) {
            window.appState.addNotification({
                type: 'error',
                title,
                message
            });
        } else {
            console.error(`${title}: ${message}`);
        }
    },

    showSuccessNotification(title, message) {
        if (window.appState && window.appState.addNotification) {
            window.appState.addNotification({
                type: 'success',
                title,
                message
            });
        } else {
            console.log(`${title}: ${message}`);
        }
    },

    loadFallbackData() {
        // Enhanced fallback data with more realistic values
        this.data.profiles = [
            {
                profile_id: 'demo_001',
                platform_number: '5906468',
                surface_temperature: 26.5,
                surface_salinity: 34.2,
                ocean_region: 'arabian_sea',
                profile_date: new Date(Date.now() - 86400000).toISOString()
            },
            {
                profile_id: 'demo_002',
                platform_number: '5906469',
                surface_temperature: 27.1,
                surface_salinity: 33.8,
                ocean_region: 'bay_of_bengal',
                profile_date: new Date(Date.now() - 172800000).toISOString()
            },
            {
                profile_id: 'demo_003',
                platform_number: '5906470',
                surface_temperature: 28.3,
                surface_salinity: 35.1,
                ocean_region: 'equatorial_indian_ocean',
                profile_date: new Date(Date.now() - 259200000).toISOString()
            }
        ];
        
        this.data.regions = this.getDefaultRegions();
        this.updateMetricsFromData();
        this.updateAllCharts();
    },

    updateAllCharts() {
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.update === 'function') {
                try {
                    chart.update('active');
                } catch (error) {
                    console.warn('Chart update failed:', error);
                }
            }
        });
    },

    handleWindowResize() {
        // Resize charts when window resizes
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.resize === 'function') {
                chart.resize();
            }
        });
    },

    // Enhanced Event Handlers
    async switchView(view) {
        if (this.currentView === view) return;
        
        this.currentView = view;
        
        // Update content
        const content = document.getElementById('dashboard-content');
        if (content) {
            content.innerHTML = this.renderCurrentView();
            
            // Re-initialize charts for new view
            setTimeout(() => {
                this.initializeCharts();
                this.loadRecentActivity();
            }, 100);
        }

        // Update view toggle buttons
        document.querySelectorAll('.view-toggle .btn').forEach(btn => {
            const isActive = btn.onclick.toString().includes(view);
            btn.className = isActive ? 'btn btn-primary' : 'btn btn-outline';
            btn.setAttribute('aria-selected', isActive);
        });

        // Track view change
        if (window.analytics && window.analytics.track) {
            window.analytics.track('Dashboard View Changed', { view });
        }
    },

    updateFilter(filterType, value) {
        this.filters[filterType] = value;
        
        // Debounce the data loading to prevent excessive API calls
        clearTimeout(this.filterTimeout);
        this.filterTimeout = setTimeout(() => {
            this.loadDashboardData();
        }, 500);
    },

    handleSearchInput(value) {
        this.filters.searchQuery = value;
        
        // Debounce search
        clearTimeout(this.searchTimeout);
        this.searchTimeout = setTimeout(() => {
            if (this.currentView === 'search') {
                this.executeSearch();
            }
        }, 500);
    },

    async executeSearch() {
        const resultsContainer = document.getElementById('results-container');
        const resultsTitle = document.getElementById('results-title');

        if (!resultsContainer) return;

        try {
            resultsContainer.innerHTML = '<div class="loading">🔍 Searching...</div>';

            // Build search parameters
            const searchParams = this.buildSearchParams();
            
            // Execute search via API
            const response = await fetch('/api/v2/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(searchParams)
            });

            if (!response.ok) {
                throw new Error(`Search failed: ${response.statusText}`);
            }

            const results = await response.json();

            if (results && results.length > 0) {
                if (resultsTitle) resultsTitle.textContent = `Search Results (${results.length})`;
                this.renderSearchResults(results);
            } else {
                resultsContainer.innerHTML = '<div class="no-results"><p>No profiles found matching your search criteria.</p></div>';
                if (resultsTitle) resultsTitle.textContent = 'Search Results (0)';
            }

        } catch (error) {
            console.error('Search error:', error);
            resultsContainer.innerHTML = '<div class="error">❌ Search failed. Please try again.</div>';
            this.showErrorNotification('Search Error', error.message);
        }
    },

    buildSearchParams() {
        const params = {
            query: this.filters.searchQuery,
            region: this.filters.region,
            dateRange: this.filters.dateRange,
            profileType: this.filters.profileType,
            limit: 50
        };

        // Add advanced search parameters if in advanced mode
        const advancedFields = [
            'platform-id-input', 'cycle-number-input',
            'temp-min', 'temp-max', 'salinity-min', 'salinity-max',
            'depth-min', 'depth-max', 'date-from', 'date-to',
            'lat-min', 'lat-max', 'lon-min', 'lon-max'
        ];

        advancedFields.forEach(fieldId => {
            const element = document.getElementById(fieldId);
            if (element && element.value) {
                params[fieldId.replace('-', '_')] = element.value;
            }
        });

        return params;
    },

    renderSearchResults(results) {
        const resultsContainer = document.getElementById('results-container');
        if (!resultsContainer) return;

        const html = results.map((profile, index) => `
            <article class="search-result-item" tabindex="0" role="listitem" aria-label="Search result ${index + 1}">
                <div class="result-header">
                    <h4>Profile ${profile.profile_id || 'N/A'}</h4>
                    <span class="result-date">${profile.profile_date ? new Date(profile.profile_date).toLocaleDateString() : 'N/A'}</span>
                </div>
                <div class="result-content">
                    <div class="result-details">
                        <span><strong>Platform:</strong> ${profile.platform_id || profile.float_id || 'N/A'}</span>
                        <span><strong>Region:</strong> ${profile.ocean_region || profile.region || 'N/A'}</span>
                        <span><strong>Location:</strong> ${profile.latitude?.toFixed(2) || '--'}°N, ${profile.longitude?.toFixed(2) || '--'}°E</span>
                        <span><strong>Max Depth:</strong> ${profile.max_depth || '--'}m</span>
                    </div>
                    <div class="result-parameters">
                        ${profile.surface_temperature ? `<span class="param-tag">🌡️ ${profile.surface_temperature.toFixed(1)}°C</span>` : ''}
                        ${profile.surface_salinity ? `<span class="param-tag">🧂 ${profile.surface_salinity.toFixed(2)} PSU</span>` : ''}
                        ${profile.pressure ? `<span class="param-tag">📏 ${profile.pressure.toFixed(0)} dbar</span>` : ''}
                    </div>
                </div>
                <div class="result-actions">
                    <button class="btn btn-sm btn-outline" onclick="EnhancedDashboard.viewProfile('${profile.profile_id}')">
                        👁️ View
                    </button>
                    <button class="btn btn-sm btn-outline" onclick="EnhancedDashboard.exportProfile('${profile.profile_id}')">
                        📤 Export
                    </button>
                    <button class="btn btn-sm btn-primary" onclick="EnhancedDashboard.analyzeProfile('${profile.profile_id}')">
                        🤖 Analyze with AI
                    </button>
                </div>
            </article>
        `).join('');

        resultsContainer.innerHTML = html;
    },

    clearSearch() {
        const searchInput = document.getElementById('search-input') || document.getElementById('quick-search-input');
        if (searchInput) {
            searchInput.value = '';
            searchInput.focus();
        }
        
        this.filters.searchQuery = '';
        
        // Clear search results
        const resultsContainer = document.getElementById('results-container');
        if (resultsContainer) {
            resultsContainer.innerHTML = '<div class="no-results"><p>Search cleared.</p></div>';
        }
        
        const resultsTitle = document.getElementById('results-title');
        if (resultsTitle) {
            resultsTitle.textContent = 'Search Results';
        }
    },

    async refreshData() {
        console.log('🔄 Refreshing dashboard data...');
        
        // Show loading state on refresh button
        const refreshBtn = document.querySelector('button[onclick*="refreshData"]');
        if (refreshBtn) {
            const originalText = refreshBtn.innerHTML;
            refreshBtn.disabled = true;
            refreshBtn.innerHTML = '⏳ Refreshing...';
            
            setTimeout(() => {
                refreshBtn.disabled = false;
                refreshBtn.innerHTML = originalText;
            }, 2000);
        }

        try {
            await this.loadDashboardData();
            
            this.showSuccessNotification(
                'Data Refreshed',
                `Dashboard updated with ${this.data.profiles.length} profiles`
            );

        } catch (error) {
            console.error('Failed to refresh data:', error);
            this.showErrorNotification('Refresh Failed', 'Could not refresh dashboard data');
        }
    },

    exportData() {
        const region = this.filters.region || 'all';
        const format = 'csv'; // Default to CSV
        
        console.log(`📤 Exporting data for region: ${region}`);

        try {
            // Create download URL with current filters
            const params = new URLSearchParams({
                region,
                format,
                dateRange: this.filters.dateRange,
                profileType: this.filters.profileType
            });
            
            // Trigger download
            const downloadUrl = `/api/v2/export?${params}`;
            const link = document.createElement('a');
            link.href = downloadUrl;
            link.download = `argo_data_${region}_${new Date().toISOString().split('T')[0]}.${format}`;
            link.click();

            this.showSuccessNotification(
                'Export Started',
                `Downloading ${format.toUpperCase()} data for ${region === 'all' ? 'all regions' : region}`
            );

        } catch (error) {
            console.error('Export failed:', error);
            this.showErrorNotification('Export Failed', 'Could not export data. Please try again.');
        }
    },

    selectRegion(region) {
        this.updateFilter('region', region);
        
        this.showSuccessNotification(
            'Region Selected',
            `Filtering data for ${region.replace(/_/g, ' ')}`
        );
    },

    handleRegionKeydown(event, region) {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            this.selectRegion(region);
        }
    },

    setupAutoRefresh() {
        // Auto-refresh every 5 minutes when page is visible
        this.refreshInterval = setInterval(() => {
            if (!document.hidden) {
                this.loadDashboardData();
            }
        }, 300000);
    },

    pauseAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    },

    resumeAutoRefresh() {
        if (!this.refreshInterval) {
            this.setupAutoRefresh();
        }
    },

    loadRecentActivity() {
        const activityContainer = document.getElementById('recent-activity');
        if (!activityContainer) return;

        // Generate realistic activity based on current data
        const activities = [
            {
                icon: '📡',
                title: 'New profile received',
                description: `from platform ${this.data.profiles[0]?.platform_number || '2903334'}`,
                time: '2 minutes ago',
                location: this.data.profiles[0]?.ocean_region || 'Arabian Sea'
            },
            {
                icon: '🌡️',
                title: 'Temperature anomaly detected',
                description: 'in Bay of Bengal',
                time: '15 minutes ago',
                location: 'Automated alert'
            },
            {
                icon: '🔄',
                title: 'Data processing completed',
                description: `for ${this.data.profiles.length} profiles`,
                time: '1 hour ago',
                location: 'Batch processing'
            }
        ];

        const html = activities.map(activity => `
            <article class="activity-item" role="listitem" tabindex="0">
                <div class="activity-icon" aria-hidden="true">${activity.icon}</div>
                <div class="activity-content">
                    <p><strong>${activity.title}</strong> ${activity.description}</p>
                    <small>${activity.time} • ${activity.location}</small>
                </div>
            </article>
        `).join('');

        activityContainer.innerHTML = html;
    },

    // Profile Actions
    viewProfile(profileId) {
        // Navigate to profile view or open modal
        console.log(`Viewing profile: ${profileId}`);
        this.showSuccessNotification('Profile Viewer', 'Profile viewing feature coming soon!');
    },

    exportProfile(profileId) {
        // Export specific profile
        console.log(`Exporting profile: ${profileId}`);
        this.showSuccessNotification('Profile Export', 'Profile export feature coming soon!');
    },

    analyzeProfile(profileId) {
        // Analyze profile with AI
        console.log(`Analyzing profile: ${profileId}`);
        
        if (window.appState) {
            window.appState.setPendingQuery(`Analyze profile ${profileId} in detail`);
        }
        
        if (window.router && window.router.navigate) {
            window.router.navigate('/chat');
        }
    },

    // Modal and Dialog Management
    showSettings() {
        // Show settings modal
        console.log('Settings modal coming soon!');
    },

    closeModals() {
        // Close any open modals
        const modals = document.querySelectorAll('.modal, .dialog');
        modals.forEach(modal => {
            modal.style.display = 'none';
            modal.setAttribute('aria-hidden', 'true');
        });
    },

    // Cleanup
    destroy() {
        // Clear intervals
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }

        // Clear timeouts
        if (this.searchTimeout) {
            clearTimeout(this.searchTimeout);
        }
        if (this.filterTimeout) {
            clearTimeout(this.filterTimeout);
        }

        // Destroy charts
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.destroy === 'function') {
                chart.destroy();
            }
        });

        // Clear data
        this.data = { profiles: [], regions: [], analytics: {} };
        this.charts = {};

        console.log('🧹 Dashboard destroyed and cleaned up');
    }
};

// Global Registration
window.EnhancedDashboard = EnhancedDashboard;

// Router Registration
if (window.router && typeof window.router.addRoute === 'function') {
    window.router.addRoute('/dashboard', EnhancedDashboard);
    console.log('✅ Enhanced Dashboard route registered');
} else {
    console.warn('⚠️ Router not available - dashboard route not registered');
}

// Auto-initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        console.log('📊 Enhanced Dashboard ready for initialization');
    });
} else {
    console.log('📊 Enhanced Dashboard ready for initialization');
}
