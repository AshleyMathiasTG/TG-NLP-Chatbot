import React from 'react';

function SessionListItem({ session, isActive, onSelect, onDelete }) {
  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffInHours = (now - date) / (1000 * 60 * 60);
    
    if (diffInHours < 24) {
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } else if (diffInHours < 24 * 7) {
      return date.toLocaleDateString([], { weekday: 'short' });
    } else {
      return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
    }
  };

  const getSessionTitle = () => {
    // Use the title from backend if available, otherwise fallback to preview text
    if (session.title) {
      return session.title;
    }
    
    // Fallback to old logic if title is not available
    if (session.last) {
      if (session.last.user) {
        return session.last.user.length > 50 
          ? session.last.user.substring(0, 50) + '...'
          : session.last.user;
      }
      if (session.last.bot) {
        return session.last.bot.length > 50 
          ? session.last.bot.substring(0, 50) + '...'
          : session.last.bot;
      }
    }
    return 'New conversation';
  };

  const handleDelete = (e) => {
    e.stopPropagation();
    onDelete();
  };

  return (
    <div
      className={`session-item ${isActive ? 'active' : ''}`}
      onClick={onSelect}
    >
      <div className="session-content">
        <div className="session-title">
          {getSessionTitle()}
        </div>
        <div className="session-preview">
          {formatDate(session.last_activity)}
        </div>
      </div>
      
      <button
        className="delete-btn"
        onClick={handleDelete}
        title="Delete conversation"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <path d="M18 6L6 18M6 6l12 12" />
        </svg>
      </button>
    </div>
  );
}

export default SessionListItem;
