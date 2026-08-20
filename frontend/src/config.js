// Frontend Configuration
const config = {
  // API Base URL - will be set based on environment
  API_BASE_URL: (() => {
    // Priority order: explicit env var > production default > development default
    if (process.env.REACT_APP_API_URL) {
      return process.env.REACT_APP_API_URL;
    }
    
    if (process.env.NODE_ENV === 'production') {
      // Production defaults - can be overridden by environment variables
      return process.env.REACT_APP_API_BASE_URL || '/api';
    }
    
    // Development default
    return 'http://localhost:8001';
  })(),
  
  // Application Configuration
  APP_NAME: process.env.REACT_APP_APP_NAME || 'TG Data Chatbot',
  VERSION: process.env.REACT_APP_VERSION || '1.0.0',
  ENVIRONMENT: process.env.NODE_ENV || 'development',
  
  // Feature Flags
  ENABLE_ANALYTICS: process.env.REACT_APP_ENABLE_ANALYTICS === 'true',
  ENABLE_ERROR_REPORTING: process.env.REACT_APP_ENABLE_ERROR_REPORTING === 'true',
  
  // API Configuration
  API_TIMEOUT: parseInt(process.env.REACT_APP_API_TIMEOUT) || 120000, // 120 seconds (LLM + DB pipeline)
  API_RETRY_ATTEMPTS: parseInt(process.env.REACT_APP_API_RETRY_ATTEMPTS) || 3,
  
  // API Endpoints
  ENDPOINTS: {
    SESSIONS: '/api/sessions',
    SESSION_MESSAGES: '/api/sessions', // Base for session messages
    NEW_SESSION: '/api/new_session',
    CHAT: '/api/chat',
    TRANSCRIBE: '/api/transcribe',
    DOWNLOAD: '/api/download',
    HEALTH: '/api/health',
    RAG_DOCUMENTS: '/api/rag/documents',
    RAG_UPLOAD: '/api/rag/upload',
  }
};

// Helper function to get full API URL
export const getApiUrl = (endpoint) => {
  return `${config.API_BASE_URL}${endpoint}`;
};

// Helper function to get full endpoint URL
export const getEndpointUrl = (endpointKey) => {
  const endpoint = config.ENDPOINTS[endpointKey];
  if (!endpoint) {
    throw new Error(`Unknown endpoint: ${endpointKey}`);
  }
  return getApiUrl(endpoint);
};

// Enhanced API call function with retry logic and error handling
export const apiCall = async (endpointKey, options = {}, retryCount = 0) => {
  const url = options.url || getEndpointUrl(endpointKey);
  const defaultOptions = {
    headers: {
      'Content-Type': 'application/json',
    },
    timeout: config.API_TIMEOUT,
  };

  const requestOptions = {
    ...defaultOptions,
    ...options,
    headers: {
      ...defaultOptions.headers,
      ...options.headers,
    },
  };

  try {
    // Create AbortController for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), config.API_TIMEOUT);
    
    const response = await fetch(url, {
      ...requestOptions,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    // Handle HTTP errors
    if (!response.ok) {
      const errorText = await response.text();
      let errorMessage = `HTTP ${response.status}: ${response.statusText}`;
      
      try {
        const errorData = JSON.parse(errorText);
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch {
        // If not JSON, use the text as is
        errorMessage = errorText || errorMessage;
      }

      // Retry on server errors (5xx) or specific client errors (429, 408)
      if ((response.status >= 500 || response.status === 429 || response.status === 408) && 
          retryCount < config.API_RETRY_ATTEMPTS) {
        console.warn(`API call failed, retrying... (${retryCount + 1}/${config.API_RETRY_ATTEMPTS})`);
        await new Promise(resolve => setTimeout(resolve, Math.pow(2, retryCount) * 1000)); // Exponential backoff
        return apiCall(endpointKey, options, retryCount + 1);
      }

      throw new Error(errorMessage);
    }

    return response;
  } catch (error) {
    // Handle network errors and timeouts
    if (error.name === 'AbortError') {
      throw new Error('Request timeout - please check your connection and try again');
    }

    // Retry on network errors
    if (error.name === 'TypeError' && retryCount < config.API_RETRY_ATTEMPTS) {
      console.warn(`Network error, retrying... (${retryCount + 1}/${config.API_RETRY_ATTEMPTS})`);
      await new Promise(resolve => setTimeout(resolve, Math.pow(2, retryCount) * 1000));
      return apiCall(endpointKey, options, retryCount + 1);
    }

    throw error;
  }
};

// Convenience functions for common API calls
export const apiGet = (endpointKey, options = {}) => 
  apiCall(endpointKey, { ...options, method: 'GET' });

export const apiPost = (endpointKey, data, options = {}) => 
  apiCall(endpointKey, {
    ...options,
    method: 'POST',
    body: JSON.stringify(data),
  });

export const apiDelete = (endpointKey, options = {}) => 
  apiCall(endpointKey, { ...options, method: 'DELETE' });

// Health check function
export const checkApiHealth = async () => {
  try {
    const response = await apiGet('HEALTH');
    return response.ok;
  } catch (error) {
    console.error('API health check failed:', error);
    return false;
  }
};

// Helper function for session messages
export const getSessionMessages = async (sessionId) => {
  const url = getEndpointUrl('SESSION_MESSAGES') + `/${sessionId}/messages`;
  return apiCall('SESSION_MESSAGES', { 
    method: 'GET',
    url: url // Override the URL for this specific call
  });
};

export default config;
