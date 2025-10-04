/**
 * Chatbot Component
 * Advanced AI-powered conversational interface for ocean data analysis
 * Includes comprehensive error handling, performance optimization, and enhanced UX
 */
const ChatbotComponent = {
    title: 'AI Assistant',
    messages: [],
    isTyping: false,
    websocket: null,
    maxMessages: 100,
    isInitialized: false,
    retryCount: 0,
    maxRetries: 3,

    render() {
        return `
            <div class="chatbot-page">
                <!-- Chat Header -->
                <div class="chat-header">
                    <div class="chat-title">
                        <h1>🤖 AI Assistant</h1>
                        <p>Ask questions about ARGO ocean data and get intelligent insights</p>
                    </div>
                    <div class="chat-controls">
                        <button class="btn btn-outline" onclick="chatbot.clearChat()" title="Clear chat history">
                            🗑️ Clear Chat
                        </button>
                        <button class="btn btn-outline" onclick="chatbot.exportChat()" title="Export chat as JSON">
                            📤 Export
                        </button>
                        <div class="chat-status" id="chat-status">
                            <span class="status-indicator" id="ai-status-indicator"></span>
                            <span id="ai-status-text">AI Online</span>
                        </div>
                    </div>
                </div>
                
                <!-- Chat Container -->
                <div class="chat-container" id="chat-container">
                    <div class="chat-messages" id="chat-messages">
                        <!-- Welcome Message -->
                        <div class="message bot-message">
                            <div class="message-avatar">🤖</div>
                            <div class="message-content">
                                <div class="message-text">
                                    <p>Hello! I'm your AI assistant for oceanographic data analysis. 
                                    I can help you explore ARGO float profiles, analyze trends, 
                                    and answer questions about the Indian Ocean data.</p>
                                    
                                    <div class="welcome-examples">
                                        <h4>Try asking me:</h4>
                                        <div class="example-queries">
                                            <button class="example-query" onclick="chatbot.sendExample('Show me temperature profiles in the Arabian Sea')">
                                                🌡️ "Temperature profiles in Arabian Sea"
                                            </button>
                                            <button class="example-query" onclick="chatbot.sendExample('What are the latest salinity trends in Bay of Bengal?')">
                                                🧂 "Salinity trends in Bay of Bengal"
                                            </button>
                                            <button class="example-query" onclick="chatbot.sendExample('Find ARGO profiles near 10°N, 80°E')">
                                                📍 "Find profiles near coordinates"
                                            </button>
                                            <button class="example-query" onclick="chatbot.sendExample('Analyze seasonal variations in the equatorial Indian Ocean')">
                                                📊 "Seasonal variations analysis"
                                            </button>
                                        </div>
                                    </div>
                                </div>
                                <div class="message-time">${this.formatTime(new Date())}</div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Typing Indicator -->
                    <div class="typing-indicator" id="typing-indicator" style="display: none;">
                        <div class="message bot-message">
                            <div class="message-avatar">🤖</div>
                            <div class="message-content">
                                <div class="typing-animation">
                                    <span></span>
                                    <span></span>
                                    <span></span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Chat Input -->
                <div class="chat-input-container">
                    <div class="chat-input-wrapper">
                        <textarea 
                            id="message-input" 
                            class="chat-input" 
                            placeholder="Ask me about ocean data, ARGO profiles, or oceanographic trends..."
                            rows="1"
                            maxlength="2000"
                        ></textarea>
                        <div class="input-actions">
                            <button class="btn btn-icon" onclick="chatbot.toggleVoiceInput()" title="Voice Input (Coming Soon)">
                                🎤
                            </button>
                            <button class="btn btn-icon" onclick="chatbot.attachFile()" title="Attach File (Coming Soon)">
                                📎
                            </button>
                            <button 
                                id="send-button" 
                                class="btn btn-primary" 
                                onclick="chatbot.sendMessage()"
                                disabled
                                title="Send message"
                            >
                                📤 Send
                            </button>
                        </div>
                    </div>
                    <div class="input-info">
                        <span class="char-count" id="char-count">0/2000</span>
                        <span class="input-hint">Press Ctrl+Enter to send</span>
                    </div>
                </div>
                
                <!-- Suggestions Panel -->
                <div class="suggestions-panel" id="suggestions-panel" style="display: none;">
                    <h4>💡 Quick Suggestions</h4>
                    <div class="suggestion-buttons" id="suggestion-buttons">
                        <!-- Dynamic suggestions will be added here -->
                    </div>
                </div>
            </div>
        `;
    },

    async init() {
        if (this.isInitialized) {
            console.warn('⚠️ Chatbot already initialized');
            return;
        }

        console.log('🤖 Initializing Chatbot Component');

        try {
            // Setup event listeners
            this.setupEventListeners();

            // Load previous messages
            await this.loadMessageHistory();

            // Check for pending query from navigation
            this.checkPendingQuery();

            // Update AI status
            this.updateAIStatus();

            // Initialize WebSocket connection (with fallback)
            this.initializeWebSocket();

            this.isInitialized = true;
            console.log('✅ Chatbot initialized successfully');

        } catch (error) {
            console.error('❌ Chatbot initialization failed:', error);
            this.showError('Failed to initialize chatbot. Some features may not work properly.');
        }
    },

    setupEventListeners() {
        try {
            const messageInput = document.getElementById('message-input');
            
            if (messageInput) {
                // Input change handling
                messageInput.addEventListener('input', (e) => {
                    this.handleInputChange(e);
                });

                // Keyboard shortcuts
                messageInput.addEventListener('keydown', (e) => {
                    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                        e.preventDefault();
                        this.sendMessage();
                    } else if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        this.sendMessage();
                    }
                });

                // Auto-resize textarea
                messageInput.addEventListener('input', () => {
                    messageInput.style.height = 'auto';
                    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
                });

                // Focus input when component loads
                setTimeout(() => {
                    messageInput.focus();
                }, 100);
            }

            console.log('✅ Event listeners setup completed');
        } catch (error) {
            console.error('❌ Event listener setup failed:', error);
        }
    },

    handleInputChange(e) {
        try {
            const input = e.target;
            const sendButton = document.getElementById('send-button');
            const charCount = document.getElementById('char-count');
            const length = input.value.length;

            // Update character count
            if (charCount) {
                charCount.textContent = `${length}/2000`;
                charCount.className = length > 1800 ? 'char-count warning' : 'char-count';
            }

            // Enable/disable send button
            if (sendButton) {
                sendButton.disabled = length === 0 || this.isTyping;
            }

            // Show/hide suggestions
            this.updateSuggestions(input.value);

        } catch (error) {
            console.error('❌ Input change handling failed:', error);
        }
    },

    updateSuggestions(inputText) {
        try {
            const suggestionsPanel = document.getElementById('suggestions-panel');
            const suggestionsContainer = document.getElementById('suggestion-buttons');

            if (!suggestionsPanel || !suggestionsContainer) return;

            if (inputText.length < 3) {
                suggestionsPanel.style.display = 'none';
                return;
            }

            const suggestions = this.generateSuggestions(inputText);

            if (suggestions.length > 0) {
                suggestionsContainer.innerHTML = suggestions
                    .map(suggestion => `
                        <button class="suggestion-btn" onclick="chatbot.applySuggestion('${this.escapeHtml(suggestion)}')">
                            ${this.escapeHtml(suggestion)}
                        </button>
                    `).join('');
                suggestionsPanel.style.display = 'block';
            } else {
                suggestionsPanel.style.display = 'none';
            }
        } catch (error) {
            console.error('❌ Suggestions update failed:', error);
        }
    },

    generateSuggestions(inputText) {
        try {
            const suggestions = [];
            const keywords = inputText.toLowerCase().split(/\s+/);

            const suggestionTemplates = [
                { keywords: ['temperature', 'temp'], suggestion: 'Show temperature profiles for the Arabian Sea' },
                { keywords: ['salinity', 'salt'], suggestion: 'Analyze salinity trends in the Bay of Bengal' },
                { keywords: ['profile', 'profiles'], suggestion: 'Find ARGO profiles from the last 30 days' },
                { keywords: ['depth', 'deep'], suggestion: 'Show deep water measurements below 1000m' },
                { keywords: ['trend', 'trends'], suggestion: 'What are the recent oceanographic trends?' },
                { keywords: ['arabian', 'sea'], suggestion: 'Analyze Arabian Sea upwelling patterns' },
                { keywords: ['bay', 'bengal'], suggestion: 'Explore Bay of Bengal freshwater influence' },
                { keywords: ['equatorial'], suggestion: 'Study equatorial Indian Ocean dynamics' },
                { keywords: ['lat', 'lon', 'coordinate'], suggestion: 'Find profiles near specific coordinates' },
                { keywords: ['seasonal'], suggestion: 'Analyze seasonal variations in temperature' }
            ];

            suggestionTemplates.forEach(template => {
                if (template.keywords.some(keyword =>
                    keywords.some(inputKeyword => inputKeyword.includes(keyword))
                )) {
                    suggestions.push(template.suggestion);
                }
            });

            return suggestions.slice(0, 3);
        } catch (error) {
            console.error('❌ Suggestion generation failed:', error);
            return [];
        }
    },

    applySuggestion(suggestion) {
        try {
            const messageInput = document.getElementById('message-input');
            const suggestionsPanel = document.getElementById('suggestions-panel');

            if (messageInput) {
                messageInput.value = suggestion;
                messageInput.focus();
                this.handleInputChange({ target: messageInput });
            }

            if (suggestionsPanel) {
                suggestionsPanel.style.display = 'none';
            }
        } catch (error) {
            console.error('❌ Apply suggestion failed:', error);
        }
    },

    async sendMessage() {
        const messageInput = document.getElementById('message-input');
        if (!messageInput || this.isTyping) return;

        const message = messageInput.value.trim();
        if (!message) return;

        try {
            // Clear input
            messageInput.value = '';
            messageInput.style.height = 'auto';
            this.handleInputChange({ target: messageInput });

            // Hide suggestions
            const suggestionsPanel = document.getElementById('suggestions-panel');
            if (suggestionsPanel) suggestionsPanel.style.display = 'none';

            // Add user message
            this.addMessage({
                type: 'user',
                content: message,
                timestamp: new Date()
            });

            // Show typing indicator
            this.showTypingIndicator();

            // Send to backend with retry logic
            const response = await this.sendChatWithRetry(message);

            // Hide typing indicator
            this.hideTypingIndicator();

            if (response && response.success !== false) {
                // Add bot response with data
                this.addMessage({
                    type: 'bot',
                    content: response.response || 'I received your message but couldn\'t generate a proper response.',
                    data: response.data_summary || response.data || [],
                    metadata: response.metadata || {},
                    profilesFound: response.profiles_found || 0,
                    queryTime: response.query_time || 0,
                    timestamp: new Date()
                });

                console.log(`✅ Chat response received (${response.profiles_found || 0} profiles found)`);
                this.retryCount = 0; // Reset retry count on success
            } else {
                throw new Error(response?.error || 'Unknown error occurred');
            }

        } catch (error) {
            console.error('❌ Chat error:', error);
            this.hideTypingIndicator();

            this.addMessage({
                type: 'bot',
                content: this.generateErrorMessage(error),
                error: true,
                timestamp: new Date()
            });

            if (window.appState && typeof window.appState.addNotification === 'function') {
                window.appState.addNotification({
                    type: 'error',
                    title: 'Chat Error',
                    message: 'Failed to get AI response'
                });
            }
        }
    },

    async sendChatWithRetry(message) {
        for (let attempt = 0; attempt <= this.maxRetries; attempt++) {
            try {
                if (window.api && typeof window.api.sendChat === 'function') {
                    const response = await window.api.sendChat(message, 'en', null);
                    return response;
                } else {
                    // Fallback direct API call
                    const response = await fetch('/api/v2/query', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ 
                            query: message, 
                            language: 'en',
                            limit: 10 
                        })
                    });
                    
                    if (!response.ok) {
                        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                    }
                    
                    return await response.json();
                }
            } catch (error) {
                console.warn(`❌ Chat attempt ${attempt + 1} failed:`, error);
                
                if (attempt < this.maxRetries) {
                    // Wait before retry (exponential backoff)
                    await new Promise(resolve => setTimeout(resolve, Math.pow(2, attempt) * 1000));
                } else {
                    throw error;
                }
            }
        }
    },

    generateErrorMessage(error) {
        const errorMessages = {
            'NetworkError': 'Network connection issue. Please check your internet connection.',
            'TypeError': 'Service temporarily unavailable. Please try again later.',
            'SyntaxError': 'Invalid response from server. Please try again.',
            'default': 'Sorry, I encountered an error processing your request. Please try again.'
        };

        const errorType = error.constructor.name;
        return errorMessages[errorType] || errorMessages.default;
    },

    sendExample(exampleText) {
        try {
            const messageInput = document.getElementById('message-input');
            if (messageInput) {
                messageInput.value = exampleText;
                this.sendMessage();
            }
        } catch (error) {
            console.error('❌ Send example failed:', error);
        }
    },

    addMessage(message) {
        try {
            this.messages.push(message);

            // Limit message history
            if (this.messages.length > this.maxMessages) {
                this.messages = this.messages.slice(-this.maxMessages);
            }

            // Render message
            this.renderMessage(message);

            // Save to storage
            this.saveMessageHistory();

            // Scroll to bottom
            this.scrollToBottom();
        } catch (error) {
            console.error('❌ Add message failed:', error);
        }
    },

    renderMessage(message) {
        try {
            const messagesContainer = document.getElementById('chat-messages');
            if (!messagesContainer) return;

            const messageElement = document.createElement('div');
            messageElement.className = `message ${message.type}-message${message.error ? ' error-message' : ''}`;

            const avatar = message.type === 'user' ? '👤' : '🤖';
            let contentHtml = `<p>${this.escapeHtml(message.content)}</p>`;

            // Add data visualization if present
            if (message.data && Array.isArray(message.data) && message.data.length > 0) {
                contentHtml += `
                    <div class="message-data">
                        <h4>📊 Related Data:</h4>
                        <div class="data-items">
                            ${message.data.slice(0, 3).map(item => `
                                <div class="data-item">
                                    <strong>Profile ${this.escapeHtml(item.profile_id || 'N/A')}:</strong>
                                    ${item.temperature ? `Temp: ${item.temperature}°C` : ''}
                                    ${item.salinity ? `Salinity: ${item.salinity}` : ''}
                                    ${item.location ? `Location: ${this.escapeHtml(item.location)}` : ''}
                                </div>
                            `).join('')}
                        </div>
                        ${message.data.length > 3 ? `<p><em>... and ${message.data.length - 3} more results</em></p>` : ''}
                    </div>
                `;
            }

            messageElement.innerHTML = `
                <div class="message-avatar">${avatar}</div>
                <div class="message-content">
                    <div class="message-text">${contentHtml}</div>
                    <div class="message-time">${this.formatTime(message.timestamp)}</div>
                </div>
            `;

            messagesContainer.appendChild(messageElement);
        } catch (error) {
            console.error('❌ Render message failed:', error);
        }
    },

    showTypingIndicator() {
        try {
            this.isTyping = true;
            const typingIndicator = document.getElementById('typing-indicator');
            const sendButton = document.getElementById('send-button');

            if (typingIndicator) {
                typingIndicator.style.display = 'block';
            }

            if (sendButton) {
                sendButton.disabled = true;
            }

            this.updateAIStatus();
            this.scrollToBottom();
        } catch (error) {
            console.error('❌ Show typing indicator failed:', error);
        }
    },

    hideTypingIndicator() {
        try {
            this.isTyping = false;
            const typingIndicator = document.getElementById('typing-indicator');
            const sendButton = document.getElementById('send-button');
            const messageInput = document.getElementById('message-input');

            if (typingIndicator) {
                typingIndicator.style.display = 'none';
            }

            if (sendButton && messageInput) {
                sendButton.disabled = messageInput.value.trim().length === 0;
            }

            this.updateAIStatus();
        } catch (error) {
            console.error('❌ Hide typing indicator failed:', error);
        }
    },

    scrollToBottom() {
        try {
            setTimeout(() => {
                const chatContainer = document.getElementById('chat-container');
                if (chatContainer) {
                    chatContainer.scrollTop = chatContainer.scrollHeight;
                }
            }, 50);
        } catch (error) {
            console.error('❌ Scroll to bottom failed:', error);
        }
    },

    clearChat() {
        try {
            if (confirm('Are you sure you want to clear the chat history?')) {
                this.messages = [];
                const messagesContainer = document.getElementById('chat-messages');
                if (messagesContainer) {
                    // Keep only the welcome message
                    const welcomeMessage = messagesContainer.querySelector('.bot-message');
                    messagesContainer.innerHTML = '';
                    if (welcomeMessage) {
                        messagesContainer.appendChild(welcomeMessage);
                    }
                }

                this.saveMessageHistory();

                if (window.appState && typeof window.appState.addNotification === 'function') {
                    window.appState.addNotification({
                        type: 'success',
                        title: 'Chat Cleared',
                        message: 'Chat history has been cleared'
                    });
                }
            }
        } catch (error) {
            console.error('❌ Clear chat failed:', error);
        }
    },

    exportChat() {
        try {
            if (this.messages.length === 0) {
                if (window.appState && typeof window.appState.addNotification === 'function') {
                    window.appState.addNotification({
                        type: 'warning',
                        title: 'No Messages',
                        message: 'No chat messages to export'
                    });
                }
                return;
            }

            const chatData = {
                timestamp: new Date().toISOString(),
                totalMessages: this.messages.length,
                messages: this.messages.map(msg => ({
                    type: msg.type,
                    content: msg.content,
                    timestamp: msg.timestamp.toISOString(),
                    hasData: msg.data ? msg.data.length > 0 : false,
                    profilesFound: msg.profilesFound || 0
                }))
            };

            const blob = new Blob([JSON.stringify(chatData, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `argo-chat-${new Date().toISOString().split('T')[0]}.json`;
            a.click();
            URL.revokeObjectURL(url);

            if (window.appState && typeof window.appState.addNotification === 'function') {
                window.appState.addNotification({
                    type: 'success',
                    title: 'Chat Exported',
                    message: 'Chat history has been exported successfully'
                });
            }
        } catch (error) {
            console.error('❌ Export chat failed:', error);
        }
    },

    saveMessageHistory() {
        try {
            const messageData = this.messages.map(msg => ({
                ...msg,
                timestamp: msg.timestamp.toISOString()
            }));
            localStorage.setItem('argo-chat-history', JSON.stringify(messageData));
        } catch (error) {
            console.warn('❌ Failed to save chat history:', error);
        }
    },

    async loadMessageHistory() {
        try {
            const saved = localStorage.getItem('argo-chat-history');
            if (saved) {
                const messages = JSON.parse(saved);
                this.messages = messages.map(msg => ({
                    ...msg,
                    timestamp: new Date(msg.timestamp)
                }));

                // Render saved messages (skip welcome message)
                this.messages.forEach(message => this.renderMessage(message));
                this.scrollToBottom();
            }
        } catch (error) {
            console.warn('❌ Failed to load chat history:', error);
        }
    },

    checkPendingQuery() {
        try {
            const pendingQuery = window.appState && window.appState.get ? window.appState.get('pendingQuery') : null;
            if (pendingQuery) {
                const messageInput = document.getElementById('message-input');
                if (messageInput) {
                    messageInput.value = pendingQuery;
                    this.handleInputChange({ target: messageInput });
                }
                if (window.appState && window.appState.delete) {
                    window.appState.delete('pendingQuery');
                }
            }
        } catch (error) {
            console.warn('❌ Check pending query failed:', error);
        }
    },

    updateAIStatus() {
        try {
            const indicator = document.getElementById('ai-status-indicator');
            const statusText = document.getElementById('ai-status-text');

            if (this.isTyping) {
                if (indicator) indicator.className = 'status-indicator processing';
                if (statusText) statusText.textContent = 'AI Processing...';
            } else {
                if (indicator) indicator.className = 'status-indicator online';
                if (statusText) statusText.textContent = 'AI Online';
            }
        } catch (error) {
            console.error('❌ Update AI status failed:', error);
        }
    },

    toggleVoiceInput() {
        if (window.appState && typeof window.appState.addNotification === 'function') {
            window.appState.addNotification({
                type: 'info',
                title: 'Voice Input',
                message: 'Voice input feature coming soon!'
            });
        }
    },

    attachFile() {
        if (window.appState && typeof window.appState.addNotification === 'function') {
            window.appState.addNotification({
                type: 'info',
                title: 'File Upload',
                message: 'File attachment feature coming soon!'
            });
        }
    },

    initializeWebSocket() {
        // WebSocket disabled for now - backend not ready
        console.log('🔧 WebSocket temporarily disabled - backend WebSocket endpoints not implemented yet');
        return;
    },

    // Utility methods
    formatTime(date) {
        try {
            if (window.utils && typeof window.utils.formatTime === 'function') {
                return window.utils.formatTime(date);
            }
            return new Date(date).toLocaleTimeString();
        } catch (error) {
            return new Date().toLocaleTimeString();
        }
    },

    escapeHtml(text) {
        try {
            if (window.utils && typeof window.utils.escapeHtml === 'function') {
                return window.utils.escapeHtml(text);
            }
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        } catch (error) {
            return String(text).replace(/[<>&"']/g, '');
        }
    },

    showError(message) {
        console.error('Chatbot error:', message);
        if (window.appState && typeof window.appState.addNotification === 'function') {
            window.appState.addNotification({
                type: 'error',
                title: 'Chatbot Error',
                message: message
            });
        }
    },

    destroy() {
        try {
            if (this.websocket) {
                this.websocket.close();
            }
            this.isInitialized = false;
            console.log('🤖 Chatbot component destroyed');
        } catch (error) {
            console.error('❌ Destroy chatbot failed:', error);
        }
    }
};

// Make component available globally
window.chatbot = ChatbotComponent;

// Register routes with router
if (window.router && typeof window.router.addRoute === 'function') {
    window.router.addRoute('/chat', ChatbotComponent);
    window.router.addRoute('/chatbot', ChatbotComponent);
    console.log('✅ Chatbot routes registered');
} else {
    console.warn('⚠️ Router not available - chatbot routes not registered');
}
