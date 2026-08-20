import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatPanel from './components/ChatPanel';
import ErrorBoundary from './components/ErrorBoundary';
import Login from './components/Login';
import config, { getEndpointUrl, apiGet, apiPost, apiDelete, getSessionMessages } from './config';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(() => {
    try {
      return localStorage.getItem('isAuthenticated') === 'true';
    } catch (error) {
      console.warn('localStorage not available:', error);
      return false;
    }
  });
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(() => {
    try {
      return localStorage.getItem('sidebarOpen') !== 'false';
    } catch (error) {
      console.warn('localStorage not available:', error);
      return true;
    }
  });
  const [preferredLanguage, setPreferredLanguage] = useState(() => {
    try {
      return localStorage.getItem('preferredLanguage') || 'auto';
    } catch (error) {
      console.warn('localStorage not available:', error);
      return 'auto';
    }
  });
  const [showLanguageModal, setShowLanguageModal] = useState(() => {
    try {
      // Only show language modal if authenticated and no language preference is set
      const isAuth = localStorage.getItem('isAuthenticated') === 'true';
      const hasLanguagePref = !!localStorage.getItem('preferredLanguage');
      return isAuth && !hasLanguagePref;
    } catch (error) {
      console.warn('localStorage not available:', error);
      return false;
    }
  });
  const [useRag, setUseRag] = useState(() => {
    try {
      return localStorage.getItem('useRag') === 'true';
    } catch (error) {
      console.warn('localStorage not available:', error);
      return false;
    }
  });
  // null = follow backend default, true/false = explicit override.
  const [useReranker, setUseReranker] = useState(() => {
    try {
      const raw = localStorage.getItem('useReranker');
      if (raw === 'true') return true;
      if (raw === 'false') return false;
      return null;
    } catch (error) {
      return null;
    }
  });
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem('theme') || 'light';
    } catch (error) {
      console.warn('localStorage not available:', error);
      return 'light';
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem('theme', theme);
    } catch (error) {
      console.warn('Could not save theme to localStorage:', error);
    }
  }, [theme]);

  useEffect(() => {
    try {
      localStorage.setItem('useRag', useRag.toString());
    } catch (error) {
      console.warn('Could not save RAG preference:', error);
    }
  }, [useRag]);

  useEffect(() => {
    try {
      if (useReranker === null) {
        localStorage.removeItem('useReranker');
      } else {
        localStorage.setItem('useReranker', useReranker.toString());
      }
    } catch (error) {
      console.warn('Could not save reranker preference:', error);
    }
  }, [useReranker]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  // Load sessions on component mount (only if authenticated)
  useEffect(() => {
    if (isAuthenticated) {
      loadSessions();
    }
  }, [isAuthenticated]);

  // Load messages when session changes
  useEffect(() => {
    if (currentSessionId) {
      loadSessionMessages(currentSessionId);
    } else {
      setMessages([]);
    }
  }, [currentSessionId]);

  const loadSessions = async () => {
    try {
      const response = await apiGet('SESSIONS');
      const sessionsData = await response.json();
      console.log('Loaded sessions:', sessionsData);
      // Extract sessions array from the response object
      const sessionsArray = sessionsData.sessions || [];
      setSessions(Array.isArray(sessionsArray) ? sessionsArray : []);
    } catch (error) {
      console.error('Error loading sessions:', error.message);
      setSessions([]); // Set empty array on error
    }
  };

  const loadSessionMessages = async (sessionId) => {
    try {
      const response = await getSessionMessages(sessionId);
      const messagesData = await response.json();
      setMessages(messagesData.messages || []);
    } catch (error) {
      console.error('Error loading session messages:', error.message);
      setMessages([]);
    }
  };

  const createNewSession = async () => {
    try {
      console.log('Creating new session...');
      const response = await apiPost('NEW_SESSION', {
        preferred_language: preferredLanguage
      });
      const result = await response.json();
      console.log('New session created:', result.session_id);
      setCurrentSessionId(result.session_id);
      
      // Add the greeting message to the messages array
      const greetingMessage = {
        user: null,
        bot: result.reply,
        sql: result.sql,
        chart_data: result.chart_data,
        chart_title: result.chart_title,
        error: result.error,
        results: result.results,
        is_greeting: result.is_greeting,
        followup_questions: result.followup_questions,
        timestamp: new Date().toISOString()
      };
      
      setMessages([greetingMessage]);
      
      // Refresh sessions list (single call, no duplicate)
      await loadSessions();
    } catch (error) {
      console.error('Error creating new session:', error.message);
    }
  };

  const selectSession = (sessionId) => {
    setCurrentSessionId(sessionId);
  };

  const deleteSession = async (sessionId) => {
    try {
      await apiDelete('SESSIONS', {
        url: getEndpointUrl('SESSIONS') + `/${sessionId}`
      });
      if (currentSessionId === sessionId) {
        setCurrentSessionId(null);
        setMessages([]);
      }
      loadSessions(); // Refresh sessions list
    } catch (error) {
      console.error('Error deleting session:', error.message);
    }
  };

  const handleLanguageSelection = (language) => {
    setPreferredLanguage(language);
    try {
      localStorage.setItem('preferredLanguage', language);
    } catch (error) {
      console.warn('Could not save language preference to localStorage:', error);
    }
    setShowLanguageModal(false);
  };

  const changeLanguage = () => {
    setShowLanguageModal(true);
  };

  const toggleSidebar = () => {
    const newSidebarOpen = !sidebarOpen;
    setSidebarOpen(newSidebarOpen);
    try {
      localStorage.setItem('sidebarOpen', newSidebarOpen.toString());
    } catch (error) {
      console.warn('Could not save sidebar state to localStorage:', error);
    }
  };

  const handleLogin = () => {
    setIsAuthenticated(true);
    try {
      localStorage.setItem('isAuthenticated', 'true');
    } catch (error) {
      console.warn('Could not save authentication state to localStorage:', error);
    }
  };

  const handleLogout = () => {
    // Clear all application state
    setIsAuthenticated(false);
    setSessions([]);
    setCurrentSessionId(null);
    setMessages([]);
    setIsLoading(false);
    
    // Clear localStorage
    try {
      localStorage.removeItem('isAuthenticated');
      // Optionally clear other data as well
      // localStorage.removeItem('sidebarOpen');
      // localStorage.removeItem('preferredLanguage');
    } catch (error) {
      console.warn('Could not remove authentication state from localStorage:', error);
    }
  };

  const sendMessage = async (text) => {
    if (!text.trim()) return;

    // Create a new session if we don't have one
    let sessionId = currentSessionId;
    if (!sessionId) {
      try {
        const sessionResponse = await apiPost('NEW_SESSION', {
          preferred_language: preferredLanguage
        });
        const result = await sessionResponse.json();
        sessionId = result.session_id;
        setCurrentSessionId(sessionId);
          
        // Add the greeting message if it's a new session
        if (result.is_greeting) {
          const greetingMessage = {
            user: null,
            bot: result.reply,
            sql: result.sql,
            chart_data: result.chart_data,
            chart_title: result.chart_title,
            error: result.error,
            results: result.results,
            is_greeting: result.is_greeting,
            followup_questions: result.followup_questions,
            timestamp: new Date().toISOString()
          };
          setMessages([greetingMessage]);
        }
          
        // Refresh sessions list when a new session is created
        await loadSessions();
      } catch (error) {
        console.error('Error creating session:', error);
        return;
      }
    }

    // Add user message immediately
    const userMessage = {
      user: text,
      bot: null,
      sql: null,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...(Array.isArray(prev) ? prev : []), userMessage]);
    setIsLoading(true);

    try {
      const chatPayload = {
        session_id: sessionId,
        text: text,
        preferred_language: preferredLanguage,
        use_rag: useRag,
      };
      // Only send use_reranker when the user has made an explicit choice.
      if (useRag && useReranker !== null) {
        chatPayload.use_reranker = useReranker;
      }

      const response = await apiPost('CHAT', chatPayload);

      let result;
      try {
        result = await response.json();
      } catch (jsonError) {
        console.error('Error parsing JSON response:', jsonError);
        const errorMessage = {
          user: null,
          bot: 'Sorry, I received an invalid response from the server. Please try again.',
          sql: null,
          chart_data: null,
          chart_title: null,
          error: 'Invalid JSON response',
          results: null,
          followup_questions: [],
          timestamp: new Date().toISOString()
        };
        setMessages(prev => {
          const prevArray = Array.isArray(prev) ? prev : [];
          return [...prevArray.slice(0, -1), userMessage, errorMessage];
        });
        return;
      }
        
      // Update current session ID if it was created
      if (result.session_id && result.session_id !== sessionId) {
        setCurrentSessionId(result.session_id);
      }

      // Add bot response
      const botMessage = {
        user: null,
        bot: result.reply,
        sql: result.sql,
        chart_data: result.chart_data,
        chart_title: result.chart_title,
        error: result.error,
        results: result.results,
        followup_questions: result.followup_questions,
        answer_source: result.answer_source,
        rag_sources: result.rag_sources,
        timestamp: new Date().toISOString()
      };
      
      setMessages(prev => {
        const prevArray = Array.isArray(prev) ? prev : [];
        return [...prevArray.slice(0, -1), userMessage, botMessage];
      });
        
      // Refresh sessions to update last message
      loadSessions();
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        user: null,
        bot: 'Sorry, I encountered an error processing your request. Please try again.',
        sql: null,
        chart_data: null,
        chart_title: null,
        error: error.message,
        results: null,
        followup_questions: [],
        timestamp: new Date().toISOString()
      };
      setMessages(prev => {
        const prevArray = Array.isArray(prev) ? prev : [];
        return [...prevArray.slice(0, -1), userMessage, errorMessage];
      });
    } finally {
      setIsLoading(false);
    }
  };

  // Show login page if not authenticated
  if (!isAuthenticated) {
    return (
      <ErrorBoundary>
        <Login onLogin={handleLogin} theme={theme} onToggleTheme={toggleTheme} />
      </ErrorBoundary>
    );
  }

  return (
    <ErrorBoundary>
      <div className="app">
      {/* Language Selection Modal */}
      {showLanguageModal && (
        <div className="language-modal-overlay">
          <div className="language-modal">
            <div className="language-modal-header">
              <h2>Language preference</h2>
              <p>Choose how the assistant should respond to your questions.</p>
            </div>
            <div className="language-options">
              <button 
                className="language-option"
                onClick={() => handleLanguageSelection('auto')}
              >
                <span className="language-flag">AU</span>
                <span className="language-name">Auto-detect</span>
                <span className="language-desc">Match the language of your question</span>
              </button>
              <button 
                className="language-option"
                onClick={() => handleLanguageSelection('en')}
              >
                <span className="language-flag">EN</span>
                <span className="language-name">English</span>
                <span className="language-desc">Always respond in English</span>
              </button>
              <button 
                className="language-option"
                onClick={() => handleLanguageSelection('ar')}
              >
                <span className="language-flag">AR</span>
                <span className="language-name">العربية</span>
                <span className="language-desc">Always respond in Arabic</span>
              </button>
            </div>
            <div className="language-modal-footer">
              <p><strong>Note:</strong> Query results and table data will always remain in English (database requirement). Only explanations and chart titles will be translated.</p>
              <p>You can change this setting anytime using the language button in the header.</p>
            </div>
          </div>
        </div>
      )}

      <div className="app-header">
        <div className="header-left">
          <button 
            className="sidebar-toggle"
            onClick={toggleSidebar}
            title={sidebarOpen ? "Close Sidebar" : "Open Sidebar"}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <path d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
          <div className="header-brand">
            <img
              src={`${process.env.PUBLIC_URL}/tg-logo.png`}
              alt=""
              className="brand-logo"
              onError={(e) => {
                e.currentTarget.onerror = null;
                e.currentTarget.src = `${process.env.PUBLIC_URL}/tg-logo.svg`;
              }}
            />
            <div className="brand-text">
              <h1 className="app-title">{config.APP_NAME}</h1>
              <span className="app-subtitle">Natural language database queries</span>
            </div>
          </div>
        </div>
        <div className="header-controls">
          <button
            type="button"
            className="theme-toggle"
            onClick={toggleTheme}
            title={theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'}
            aria-label={theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'}
          >
            {theme === 'light' ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="5" />
                <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
              </svg>
            )}
          </button>
          <button 
            className="language-selector"
            onClick={changeLanguage}
            title="Change Language"
          >
            {preferredLanguage === 'auto' ? 'Auto' : 
             preferredLanguage === 'ar' ? 'العربية' : 'English'}
          </button>
          <button 
            className="logout-btn"
            onClick={handleLogout}
            title="Logout"
          >
            Logout
          </button>
        </div>
      </div>
      <div className={`app-content ${sidebarOpen ? 'sidebar-open' : 'sidebar-closed'}`}>
        {sidebarOpen && (
          <Sidebar
            sessions={sessions}
            currentSessionId={currentSessionId}
            onNewSession={createNewSession}
            onSelectSession={selectSession}
            onDeleteSession={deleteSession}
          />
        )}
        <ChatPanel
          messages={messages}
          isLoading={isLoading}
          onSendMessage={sendMessage}
          useRag={useRag}
          onUseRagChange={setUseRag}
          useReranker={useReranker}
          onUseRerankerChange={setUseReranker}
        />
      </div>
    </div>
    </ErrorBoundary>
  );
}

export default App;
