import React, { useState, useEffect, useRef } from 'react';
import { getEndpointUrl, apiPost } from '../config';
import ChartRenderer from './ChartRenderer';

function Message({ message, showSql, onToggleSql }) {
  const [expandedChart, setExpandedChart] = useState(false);
  const [expandedTable, setExpandedTable] = useState(false);
  const chartWrapperRef = useRef(null);

  // Handle escape key to close expanded views
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape') {
        setExpandedChart(false);
        setExpandedTable(false);
      }
    };

    if (expandedChart || expandedTable) {
      document.addEventListener('keydown', handleEscape);
      return () => document.removeEventListener('keydown', handleEscape);
    }
  }, [expandedChart, expandedTable]);

  // Handle click outside to close expanded views
  const handleChartContainerClick = (e) => {
    if (e.target === e.currentTarget) {
      setExpandedChart(false);
    }
  };

  const handleTableContainerClick = (e) => {
    if (e.target === e.currentTarget) {
      setExpandedTable(false);
    }
  };

  // ---- Cell formatting helpers ------------------------------------------
  const isMoneyColumn = (col) => {
    const c = (col || '').toLowerCase();
    return (
      c.includes('value') ||
      c.includes('amount') ||
      c.includes('cost') ||
      c.includes('price') ||
      c.includes('total') ||
      c.includes('paid') ||
      c.includes('billed') ||
      c.includes('budget') ||
      c.includes('rate') ||
      c.includes('salary') ||
      c.includes('revenue') ||
      c.includes('hourly')
    );
  };

  const isDateColumn = (col) => {
    const c = (col || '').toLowerCase();
    return c.endsWith('_date') || c.endsWith('_at') || c.includes('date') || c === 'expiry' || c === 'planned' || c === 'actual';
  };

  const isNumericColumn = (col, rows) => {
    if (!rows || !rows.length) return false;
    let numericCount = 0;
    let total = 0;
    for (const r of rows) {
      const v = r?.[col];
      if (v === null || v === undefined || v === '') continue;
      total += 1;
      const n = typeof v === 'number' ? v : Number(v);
      if (!Number.isNaN(n) && Number.isFinite(n)) numericCount += 1;
    }
    return total > 0 && numericCount / total >= 0.7;
  };

  const formatCell = (value, col) => {
    if (value === null || value === undefined || value === '') {
      return { text: '—', isNull: true };
    }
    if (typeof value === 'object') {
      try {
        return { text: JSON.stringify(value), isNull: false };
      } catch {
        return { text: String(value), isNull: false };
      }
    }
    const colLc = (col || '').toLowerCase();
    if (isDateColumn(colLc)) {
      const d = new Date(value);
      if (!Number.isNaN(d.getTime())) {
        return { text: d.toISOString().slice(0, 10), isNull: false };
      }
    }
    const num = typeof value === 'number' ? value : Number(value);
    if (!Number.isNaN(num) && Number.isFinite(num) && /^[\s\-+0-9.,eE]+$/.test(String(value))) {
      if (isMoneyColumn(colLc)) {
        const abs = Math.abs(num);
        if (abs >= 1_000_000) return { text: `$${(num / 1_000_000).toLocaleString(undefined, { maximumFractionDigits: 2 })}M`, isNull: false };
        if (abs >= 1_000) return { text: `$${(num / 1_000).toLocaleString(undefined, { maximumFractionDigits: 1 })}K`, isNull: false };
        return { text: `$${num.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, isNull: false };
      }
      if (Number.isInteger(num)) {
        return { text: num.toLocaleString(), isNull: false };
      }
      return { text: num.toLocaleString(undefined, { maximumFractionDigits: 3 }), isNull: false };
    }
    return { text: String(value), isNull: false };
  };

  // Detect machine activity-based ranking so we can show a small explanatory note.
  // The backend rewrites "top machines by production" to a task-activity query because
  // Production.output_tons is plant-level only.
  const usesTaskActivityProxy = (msg) => {
    if (!msg) return false;
    const sql = (msg.sql || '').toLowerCase();
    if (
      sql.includes('count(t.task_id)') ||
      sql.includes('count( t.task_id )') ||
      /\btask_count\b/.test(sql)
    ) {
      return true;
    }
    const rows = Array.isArray(msg.results) ? msg.results : null;
    if (rows && rows.length > 0 && rows[0] && typeof rows[0] === 'object') {
      const keys = Object.keys(rows[0]).map((k) => k.toLowerCase());
      if (keys.includes('task_count')) return true;
    }
    return false;
  };

  const formatTime = (timestamp) => {
    try {
      if (!timestamp) return '';
      return new Date(timestamp).toLocaleTimeString([], { 
        hour: '2-digit', 
        minute: '2-digit' 
      });
    } catch (error) {
      console.error('Error formatting time:', error);
      return '';
    }
  };

  const downloadChart = (filename) => {
    try {
      const canvas = chartWrapperRef.current?.querySelector('canvas');
      if (!canvas) {
        alert('Chart is not ready to download yet.');
        return;
      }
      const link = document.createElement('a');
      link.href = canvas.toDataURL('image/png', 1.0);
      link.download = `${filename || 'chart'}_${new Date().toISOString().slice(0, 10)}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (error) {
      console.error('Error downloading chart:', error);
      alert('Failed to download chart. Please try again.');
    }
  };

  const downloadData = async (format, data, filename) => {
    try {
      if (!data || !Array.isArray(data) || data.length === 0) {
        alert('No data available to download.');
        return;
      }

      const response = await apiPost('DOWNLOAD', {
        results: data,
        filename: filename || 'data_export'
      }, {
        url: getEndpointUrl('DOWNLOAD') + `/${format}`
      });


      // Get the filename from the response headers or create a default one
      const contentDisposition = response.headers.get('Content-Disposition');
      let downloadFilename = `${filename || 'data_export'}.${format}`;
      
      if (contentDisposition) {
        const filenameMatch = contentDisposition.match(/filename="(.+)"/);
        if (filenameMatch) {
          downloadFilename = filenameMatch[1];
        }
      }

      // Create blob and download
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = downloadFilename;
      
      // Trigger download
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      
      // Clean up
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error(`Error downloading ${format}:`, error);
      alert(`Failed to download ${format.toUpperCase()}. Please try again.`);
    }
  };

  if (message.user) {
    // User message
    return (
      <div className="message user">
        <div className="message-avatar">You</div>
        <div className="message-content">
          {message.user}
        </div>
      </div>
    );
  }

  if (message.bot) {
    // Bot message
    return (
      <div className="message bot">
        <div className="message-avatar">AI</div>
        <div className="message-content">
          {message.answer_source === 'rag' && (
            <span className="answer-source-badge">From documents</span>
          )}
          {message.bot}
          
          {/* Error message */}
          {message.error && (
            <div className="error-message">
              Error: {message.error}
            </div>
          )}

          {message.rag_sources && message.rag_sources.length > 0 && (
            <div className="rag-sources">
              <div className="rag-sources-title">Sources</div>
              <ul className="rag-sources-list">
                {message.rag_sources.map((src, idx) => (
                  <li key={`${src.document_id}-${idx}`} className="rag-source-item">
                    <span className="rag-source-file">{src.filename}</span>
                    <span className="rag-source-meta">
                      {src.passage_count > 1 && `${src.passage_count} passages · `}
                      {src.score != null && `${(src.score * 100).toFixed(0)}% match`}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          
          {/* Chart display (react-chartjs-2) */}
          {message.chart_data && (
            <div className="chart-container">
              <div className="chart-header">
                <span className="chart-title">
                  {message.chart_data?.title || message.chart_title || 'Generated Chart'}
                </span>
                <div className="chart-controls">
                  <button
                    className="expand-btn"
                    onClick={() => setExpandedChart(!expandedChart)}
                    title={expandedChart ? 'Collapse chart' : 'Expand chart'}
                  >
                    <svg
                      width="14"
                      height="14"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      className="expand-icon"
                    >
                      <circle cx="11" cy="11" r="8"></circle>
                      <path d="m21 21-4.35-4.35"></path>
                    </svg>
                    <span className="expand-text">{expandedChart ? 'Collapse' : 'Expand'}</span>
                  </button>
                  <button
                    className="download-chart-btn"
                    onClick={() => downloadChart(message.chart_data?.title || message.chart_title || 'chart')}
                    title="Download chart as PNG"
                  >
                    <svg
                      width="14"
                      height="14"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      className="download-icon"
                    >
                      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                      <polyline points="7,10 12,15 17,10"></polyline>
                      <line x1="12" y1="15" x2="12" y2="3"></line>
                    </svg>
                    <span>Download</span>
                  </button>
                </div>
              </div>
              <div
                ref={chartWrapperRef}
                className={`chart-image-container chartjs-container ${expandedChart ? 'expanded' : ''}`}
                onClick={handleChartContainerClick}
              >
                <ChartRenderer chartData={message.chart_data} expanded={expandedChart} />
              </div>
            </div>
          )}
          
          {/* Activity-proxy note: shown when machines are ranked by task_count
              because Production.output_tons is plant-level (not per machine). */}
          {usesTaskActivityProxy(message) && (
            <div className="metric-note" role="note">
              <svg
                width="14"
                height="14"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="16" x2="12" y2="12" />
                <line x1="12" y1="8" x2="12.01" y2="8" />
              </svg>
              <span>
                <strong>Activity-based ranking:</strong> machine output isn’t recorded
                per machine in this database, so machines are ranked by{' '}
                <code>task_count</code> (tasks performed on each machine), not tons.
              </span>
            </div>
          )}

          {/* Results table display with expand functionality */}
          {message.results && Array.isArray(message.results) && message.results.length > 0 && message.results[0] && (
            <div className="results-container">
              <div className="results-header">
                <span>Query Results ({message.results.length} rows)</span>
                <div className="results-controls">
                  <button 
                    className="expand-btn"
                    onClick={() => setExpandedTable(!expandedTable)}
                    title={expandedTable ? "Collapse table" : "Expand table"}
                  >
                    <svg 
                      width="14" 
                      height="14" 
                      viewBox="0 0 24 24" 
                      fill="none" 
                      stroke="currentColor" 
                      strokeWidth="2" 
                      strokeLinecap="round" 
                      strokeLinejoin="round"
                      className="expand-icon"
                    >
                      <circle cx="11" cy="11" r="8"></circle>
                      <path d="m21 21-4.35-4.35"></path>
                    </svg>
                    <span className="expand-text">{expandedTable ? "Collapse" : "Expand"}</span>
                  </button>
                  <div className="download-buttons">
                    <button 
                      className="download-btn csv-btn"
                      onClick={() => downloadData('csv', message.results, 'query_results')}
                      title="Download as CSV"
                    >
                      <svg 
                        width="14" 
                        height="14" 
                        viewBox="0 0 24 24" 
                        fill="none" 
                        stroke="currentColor" 
                        strokeWidth="2" 
                        strokeLinecap="round" 
                        strokeLinejoin="round"
                        className="download-icon"
                      >
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                        <polyline points="7,10 12,15 17,10"></polyline>
                        <line x1="12" y1="15" x2="12" y2="3"></line>
                      </svg>
                      <span>CSV</span>
                    </button>
                    <button 
                      className="download-btn excel-btn"
                      onClick={() => downloadData('excel', message.results, 'query_results')}
                      title="Download as Excel"
                    >
                      <svg 
                        width="14" 
                        height="14" 
                        viewBox="0 0 24 24" 
                        fill="none" 
                        stroke="currentColor" 
                        strokeWidth="2" 
                        strokeLinecap="round" 
                        strokeLinejoin="round"
                        className="download-icon"
                      >
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                        <polyline points="7,10 12,15 17,10"></polyline>
                        <line x1="12" y1="15" x2="12" y2="3"></line>
                      </svg>
                      <span>Excel</span>
                    </button>
                  </div>
                </div>
              </div>
              <div
                className={`results-table-container ${expandedTable ? 'expanded' : ''}`}
                onClick={handleTableContainerClick}
              >
                {(() => {
                  const columns = Object.keys(message.results[0] || {});
                  const numericFlags = columns.map((c) => isNumericColumn(c, message.results));
                  return (
                    <div className="results-table-scroll">
                      <table className={`results-table ${expandedTable ? 'expanded' : ''}`}>
                        <thead>
                          <tr>
                            {columns.map((column, index) => (
                              <th
                                key={index}
                                className={numericFlags[index] ? 'cell-numeric' : ''}
                                title={column}
                              >
                                {column.replace(/_/g, ' ')}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {message.results.map((row, rowIndex) => (
                            <tr key={rowIndex}>
                              {columns.map((col, colIndex) => {
                                const cell = formatCell(row[col], col);
                                const classes = [];
                                if (numericFlags[colIndex] || isMoneyColumn(col)) classes.push('cell-numeric');
                                if (cell.isNull) classes.push('cell-null');
                                return (
                                  <td
                                    key={colIndex}
                                    className={classes.join(' ')}
                                    title={cell.text}
                                  >
                                    {cell.text}
                                  </td>
                                );
                              })}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  );
                })()}
              </div>
            </div>
          )}
          
          {/* SQL display */}
          {message.sql && (
            <div className="sql-container">
              <div 
                className="sql-header"
                onClick={onToggleSql}
              >
                <span>SQL Query</span>
                <span className={`sql-chevron ${showSql ? 'open' : ''}`}>▶</span>
              </div>
              <div className={`sql-content ${showSql ? '' : 'collapsed'}`}>
                {message.sql}
              </div>
            </div>
          )}
          
          {/* Timestamp */}
          <div className="message-meta">
            {formatTime(message.timestamp)}
          </div>
        </div>
      </div>
    );
  }

  return null;
}

export default Message;
