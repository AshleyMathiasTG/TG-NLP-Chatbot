import React, { useState, useRef, useEffect } from 'react';
import Message from './Message';
import { apiPost } from '../config';
import { MAX_SUGGESTED_QUESTIONS, WELCOME_EXAMPLE_QUESTIONS } from '../constants';

function ChatPanel({
  messages,
  isLoading,
  onSendMessage,
  useRag,
  onUseRagChange,
  useReranker,
  onUseRerankerChange,
}) {
  const [inputText, setInputText] = useState('');
  const [showSql, setShowSql] = useState({});
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [modeMenuOpen, setModeMenuOpen] = useState(false);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const modeMenuRef = useRef(null);

  useEffect(() => {
    if (!modeMenuOpen) return undefined;
    const handleClickOutside = (e) => {
      if (modeMenuRef.current && !modeMenuRef.current.contains(e.target)) {
        setModeMenuOpen(false);
      }
    };
    const handleEsc = (e) => {
      if (e.key === 'Escape') setModeMenuOpen(false);
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleEsc);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEsc);
    };
  }, [modeMenuOpen]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  // Cleanup media recorder on component unmount
  useEffect(() => {
    return () => {
      // Clean up media recorder if it's still active
      if (mediaRecorderRef.current && isRecording) {
        try {
          mediaRecorderRef.current.stop();
          // Stop all tracks from the stream
          if (mediaRecorderRef.current.stream) {
            mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop());
          }
        } catch (error) {
          console.error('Error cleaning up media recorder:', error);
        }
      }
    };
  }, [isRecording]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (inputText.trim() && !isLoading) {
      onSendMessage(inputText.trim());
      setInputText('');
      // Reset textarea height
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleInputChange = (e) => {
    setInputText(e.target.value);
    
    // Auto-resize textarea
    const textarea = e.target;
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
  };

  const toggleSql = (messageIndex) => {
    setShowSql(prev => ({
      ...prev,
      [messageIndex]: !prev[messageIndex]
    }));
  };

  const startRecording = async () => {
    try {
      // Check if browser supports MediaRecorder
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        alert('Your browser does not support audio recording. Please use a modern browser like Chrome, Firefox, or Edge.');
        return;
      }

      console.log('Requesting microphone access...');
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 44100
        } 
      });
      
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      });
      
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        console.log('Audio data available:', event.data.size, 'bytes');
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        console.log('Recording stopped, chunks:', audioChunksRef.current.length);
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        console.log('Audio blob created:', audioBlob.size, 'bytes, type:', audioBlob.type);
        await transcribeAudio(audioBlob);
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorder.onerror = (event) => {
        console.error('MediaRecorder error:', event.error);
        alert('Recording error occurred. Please try again.');
        setIsRecording(false);
      };

      mediaRecorder.start(100); // Collect data every 100ms
      setIsRecording(true);
      console.log('Recording started');
    } catch (error) {
      console.error('Error accessing microphone:', error);
      if (error.name === 'NotAllowedError') {
        alert('Microphone access denied. Please allow microphone access and try again.');
      } else if (error.name === 'NotFoundError') {
        alert('No microphone found. Please connect a microphone and try again.');
      } else {
        alert('Could not access microphone. Please check permissions and try again.');
      }
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      try {
        mediaRecorderRef.current.stop();
        setIsRecording(false);
      } catch (error) {
        console.error('Error stopping recording:', error);
        setIsRecording(false);
      }
    }
  };

  const transcribeAudio = async (audioBlob) => {
    try {
      setIsTranscribing(true);
      console.log('Starting audio transcription...', { size: audioBlob.size, type: audioBlob.type });

      // Convert blob to base64
      const reader = new FileReader();
      reader.readAsDataURL(audioBlob);
      
      reader.onloadend = async () => {
        try {
          const base64Audio = reader.result.split(',')[1];
          console.log('Audio converted to base64, length:', base64Audio.length);

          const response = await apiPost('TRANSCRIBE', {
            audio: base64Audio,
          });

          console.log('Transcription response status:', response.status);

          const result = await response.json();
          console.log('Transcription successful:', result);
          setInputText(result.text);
          // Auto-resize textarea after setting text
          setTimeout(() => {
            if (textareaRef.current) {
              textareaRef.current.style.height = 'auto';
              textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 120) + 'px';
            }
          }, 0);
        } catch (error) {
          console.error('Error in transcription request:', error);
          alert('Error transcribing audio. Please try again.');
        } finally {
          setIsTranscribing(false);
        }
      };

      reader.onerror = () => {
        console.error('Error reading audio file');
        alert('Error reading audio file. Please try again.');
        setIsTranscribing(false);
      };
    } catch (error) {
      console.error('Error transcribing audio:', error);
      alert('Error transcribing audio. Please try again.');
      setIsTranscribing(false);
    }
  };

  const toggleRecording = () => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  };

  return (
    <div className="chat-container">
      <div className="messages-container">
        {!Array.isArray(messages) || messages.length === 0 ? (
          <div className="welcome-state">
            <div className="welcome-icon" aria-hidden="true">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
            </div>
            <h2 className="welcome-title">Welcome to TG Data Chatbot</h2>
            <p className="welcome-desc">
              Ask questions about your data in plain language. Responses include SQL, tables, and charts where relevant.
            </p>
            <div className="welcome-suggestions">
              <p className="welcome-suggestions-label">Example questions</p>
              <ul className="welcome-suggestions-list">
                {WELCOME_EXAMPLE_QUESTIONS.map((question) => (
                  <li key={question}>{question}</li>
                ))}
              </ul>
            </div>
          </div>
        ) : (
          messages.map((message, index) => (
            <div key={index}>
              <Message
                message={message}
                showSql={showSql[index]}
                onToggleSql={() => toggleSql(index)}
              />
              {message.followup_questions && message.followup_questions.length > 0 && (
                <div className="followup-questions">
                  <div className="followup-header">Suggested follow-ups</div>
                  <div className="followup-list">
                    {message.followup_questions.slice(0, MAX_SUGGESTED_QUESTIONS).map((question, qIndex) => (
                      <button
                        key={qIndex}
                        className="followup-question"
                        onClick={() => onSendMessage(question)}
                        disabled={isLoading}
                      >
                        {question}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
        
        {isLoading && (
          <div className="message bot">
            <div className="message-avatar">AI</div>
            <div className="message-content">
              <div className="loading">
                <span>Thinking</span>
                <div className="loading-dots">
                  <div className="loading-dot"></div>
                  <div className="loading-dot"></div>
                  <div className="loading-dot"></div>
                </div>
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>
      
      <div className="input-container">
        <form onSubmit={handleSubmit} className="input-wrapper">
          <div className="mode-pill" ref={modeMenuRef}>
            <button
              type="button"
              className={`mode-pill-btn ${useRag ? 'rag' : 'db'}`}
              onClick={() => setModeMenuOpen((v) => !v)}
              disabled={isLoading}
              title="Choose answer source"
              aria-haspopup="menu"
              aria-expanded={modeMenuOpen}
            >
              {useRag ? (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                </svg>
              ) : (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <ellipse cx="12" cy="5" rx="9" ry="3" />
                  <path d="M3 5v6c0 1.66 4.03 3 9 3s9-1.34 9-3V5" />
                  <path d="M3 11v6c0 1.66 4.03 3 9 3s9-1.34 9-3v-6" />
                </svg>
              )}
              <span className="mode-pill-label">{useRag ? 'Docs' : 'DB'}</span>
              <svg className="mode-pill-caret" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
            {modeMenuOpen && (
              <div className="mode-pill-menu" role="menu">
                <button
                  type="button"
                  role="menuitemradio"
                  aria-checked={!useRag}
                  className={`mode-pill-menu-item ${!useRag ? 'active' : ''}`}
                  onClick={() => {
                    onUseRagChange(false);
                    setModeMenuOpen(false);
                  }}
                >
                  <span className="mode-pill-menu-title">Database</span>
                  <span className="mode-pill-menu-sub">SQL · charts · tables</span>
                </button>
                <button
                  type="button"
                  role="menuitemradio"
                  aria-checked={useRag}
                  className={`mode-pill-menu-item ${useRag ? 'active' : ''}`}
                  onClick={() => {
                    onUseRagChange(true);
                    setModeMenuOpen(false);
                  }}
                >
                  <span className="mode-pill-menu-title">Documents (RAG)</span>
                  <span className="mode-pill-menu-sub">Answer from uploaded PDFs/DOCX</span>
                </button>

                {useRag && (
                  <div className="mode-pill-menu-options">
                    <label className="mode-pill-option">
                      <span className="mode-pill-option-label">Reranking</span>
                      <select
                        value={useReranker === null ? 'default' : useReranker ? 'on' : 'off'}
                        onChange={(e) => {
                          const v = e.target.value;
                          if (v === 'default') onUseRerankerChange(null);
                          else if (v === 'on') onUseRerankerChange(true);
                          else onUseRerankerChange(false);
                        }}
                      >
                        <option value="default">Default</option>
                        <option value="on">On</option>
                        <option value="off">Off</option>
                      </select>
                    </label>
                  </div>
                )}
              </div>
            )}
          </div>
          <textarea
            ref={textareaRef}
            className="input-field"
            value={inputText}
            onChange={handleInputChange}
            onKeyPress={handleKeyPress}
            placeholder={useRag ? 'Ask a question about your uploaded documents...' : 'Ask a question about your database...'}
            disabled={isLoading}
            rows={1}
            style={{
              minHeight: '40px',
              maxHeight: '120px',
              resize: 'none',
              overflow: 'hidden'
            }}
          />
          <button
            type="button"
            className={`mic-btn ${isRecording ? 'recording' : ''}`}
            onClick={toggleRecording}
            disabled={isLoading || isTranscribing}
            title={isRecording ? 'Stop recording' : 'Start voice input'}
          >
            {isRecording ? (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="2"/>
              </svg>
            ) : isTranscribing ? (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                <circle cx="12" cy="12" r="2">
                  <animate attributeName="r" values="2;4;2" dur="1s" repeatCount="indefinite"/>
                </circle>
              </svg>
            ) : (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
                <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
              </svg>
            )}
          </button>
          <button
            type="submit"
            className="send-btn"
            disabled={!inputText.trim() || isLoading}
            title="Send message"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
            </svg>
          </button>
        </form>
      </div>
    </div>
  );
}

export default ChatPanel;
