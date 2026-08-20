import React from 'react';
import SessionListItem from './SessionListItem';
import DocumentsSection from './DocumentsSection';

function Sidebar({ 
  sessions, 
  currentSessionId, 
  onNewSession, 
  onSelectSession, 
  onDeleteSession 
}) {
  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <button className="new-chat-btn" onClick={onNewSession}>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
            <path d="M12 5v14M5 12h14" />
          </svg>
          New Chat
        </button>
      </div>
      <div className="sidebar-chats">
        <div className="sidebar-section-label">Conversations</div>
        <div className="sessions-list">
          {sessions.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon" aria-hidden="true">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </svg>
              </div>
              <div className="empty-title">No conversations yet</div>
              <div className="empty-subtitle">Start a new chat to begin</div>
            </div>
          ) : (
            sessions.map(session => (
              <SessionListItem
                key={session.session_id}
                session={session}
                isActive={session.session_id === currentSessionId}
                onSelect={() => onSelectSession(session.session_id)}
                onDelete={() => onDeleteSession(session.session_id)}
              />
            ))
          )}
        </div>
      </div>
      <DocumentsSection />
    </div>
  );
}

export default Sidebar;
