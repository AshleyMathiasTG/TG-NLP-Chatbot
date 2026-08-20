import React, { useState, useEffect, useRef } from 'react';
import { getApiUrl, apiCall } from '../config';

const STRATEGY_LABELS = {
  fixed: 'Fixed (default)',
  recursive: 'Recursive',
  paragraph: 'Paragraph',
  sentence: 'Sentence',
};

const STRATEGY_HINTS = {
  fixed: 'Fixed-size character windows with overlap. Reliable for most files.',
  recursive: 'Splits on paragraphs → sentences → words. Best for mixed documents.',
  paragraph: 'One paragraph per chunk, packed up to chunk size. Keeps topical units intact.',
  sentence: 'Whole sentences packed up to chunk size. Best when sentence boundaries matter.',
};

function DocumentsSection() {
  const [documents, setDocuments] = useState([]);
  const [ragEnabled, setRagEnabled] = useState(false);
  const [rerankingEnabled, setRerankingEnabled] = useState(false);
  const [strategies, setStrategies] = useState(['fixed']);
  const [defaultStrategy, setDefaultStrategy] = useState('fixed');

  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [pendingStrategy, setPendingStrategy] = useState('');
  const [pendingFile, setPendingFile] = useState(null);
  const [modalError, setModalError] = useState(null);
  const fileInputRef = useRef(null);

  const formatApiError = (text) => {
    try {
      const data = JSON.parse(text);
      if (Array.isArray(data.detail)) {
        return data.detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
      }
      return data.detail || data.message || text;
    } catch {
      return text || 'Upload failed';
    }
  };

  const loadDocuments = async () => {
    try {
      const response = await apiCall('RAG_DOCUMENTS', { method: 'GET' });
      const data = await response.json();
      setDocuments(data.documents || []);
      setRagEnabled(Boolean(data.rag_enabled));
      setRerankingEnabled(Boolean(data.reranking_enabled));
      if (Array.isArray(data.chunking_strategies) && data.chunking_strategies.length) {
        setStrategies(data.chunking_strategies);
      }
      if (data.default_chunking_strategy) {
        setDefaultStrategy(data.default_chunking_strategy);
      }
      setError(null);
    } catch (err) {
      setError(err.message);
      setDocuments([]);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, []);

  useEffect(() => {
    if (!modalOpen) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape' && !uploading) {
        closeModal();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [modalOpen, uploading]);

  const openModal = () => {
    setPendingStrategy('');
    setPendingFile(null);
    setModalError(null);
    setError(null);
    setSuccess(null);
    setModalOpen(true);
  };

  const closeModal = () => {
    if (uploading) return;
    setModalOpen(false);
    setPendingStrategy('');
    setPendingFile(null);
    setModalError(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handlePickFile = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith('.pdf') && !lower.endsWith('.docx')) {
      setModalError('Only PDF and DOCX files are supported.');
      setPendingFile(null);
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setModalError('File too large (max 20MB).');
      setPendingFile(null);
      return;
    }
    setPendingFile(file);
    setModalError(null);
  };

  const handleConfirmUpload = async () => {
    if (!pendingFile) {
      setModalError('Please select a PDF or DOCX file.');
      return;
    }

    setUploading(true);
    setModalError(null);
    setError(null);
    setSuccess(null);

    try {
      const formData = new FormData();
      formData.append('file', pendingFile);
      if (pendingStrategy) {
        formData.append('chunking_strategy', pendingStrategy);
      }
      const response = await fetch(getApiUrl('/api/rag/upload'), {
        method: 'POST',
        body: formData,
      });
      const text = await response.text();
      if (!response.ok) {
        if (response.status === 404) {
          throw new Error(
            'Upload API not found. Restart the backend (uvicorn) so RAG routes load.'
          );
        }
        throw new Error(formatApiError(text));
      }
      let payload = {};
      try {
        payload = JSON.parse(text);
      } catch {
        /* ignore */
      }
      setSuccess(payload.message || `Uploaded ${pendingFile.name}`);
      await loadDocuments();
      setModalOpen(false);
      setPendingStrategy('');
      setPendingFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (err) {
      setModalError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (documentId) => {
    if (!window.confirm('Remove this document from the knowledge base?')) return;
    try {
      const response = await apiCall('RAG_DOCUMENTS', {
        method: 'DELETE',
        url: `${getApiUrl('/api/rag/documents')}/${documentId}`,
      });
      if (!response.ok) {
        throw new Error('Delete failed');
      }
      await loadDocuments();
    } catch (err) {
      setError(err.message);
    }
  };

  const effectiveStrategy = pendingStrategy || defaultStrategy;

  return (
    <div className="integrations-section documents-section">
      <div className="integrations-header">
        <span className="integrations-title">Documents (RAG)</span>
        <div className="documents-header-badges">
          {rerankingEnabled && (
            <span className="rerank-badge" title="bge-reranker-v2-m3 ONNX reranking">
              Reranking on
            </span>
          )}
          {!ragEnabled && <span className="integrations-badge">Config</span>}
        </div>
      </div>
      <p className="documents-hint">
        Upload PDF or DOCX, then switch chat to Documents mode to use them.
      </p>

      <button
        type="button"
        className="documents-upload-btn"
        onClick={openModal}
        disabled={uploading}
      >
        {uploading ? 'Uploading…' : 'Upload document'}
      </button>
      {success && <div className="documents-success">{success}</div>}
      {error && <div className="documents-error">{error}</div>}
      <ul className="integrations-list documents-list">
        {documents.length === 0 ? (
          <li className="integration-item documents-empty">No documents yet</li>
        ) : (
          documents.map((doc) => (
            <li key={doc.document_id} className="document-item">
              <span className="document-name" title={doc.filename}>
                {doc.filename}
              </span>
              <span className="document-meta">
                {doc.chunk_count} chunks
                {doc.chunking_strategy ? ` · ${doc.chunking_strategy}` : ''}
              </span>
              <button
                type="button"
                className="document-delete-btn"
                onClick={() => handleDelete(doc.document_id)}
                title="Remove document"
                aria-label={`Remove ${doc.filename}`}
              >
                ×
              </button>
            </li>
          ))
        )}
      </ul>

      {modalOpen && (
        <div
          className="upload-modal-overlay"
          role="dialog"
          aria-modal="true"
          aria-labelledby="upload-modal-title"
          onClick={(e) => {
            if (e.target === e.currentTarget) closeModal();
          }}
        >
          <div className="upload-modal">
            <div className="upload-modal-header">
              <h3 id="upload-modal-title" className="upload-modal-title">
                Upload document
              </h3>
              <button
                type="button"
                className="upload-modal-close"
                onClick={closeModal}
                disabled={uploading}
                aria-label="Close"
              >
                ×
              </button>
            </div>

            <div className="upload-modal-body">
              <div className="upload-modal-field">
                <label htmlFor="upload-strategy" className="upload-modal-label">
                  Chunking strategy
                </label>
                <select
                  id="upload-strategy"
                  className="upload-modal-select"
                  value={pendingStrategy}
                  onChange={(e) => setPendingStrategy(e.target.value)}
                  disabled={uploading}
                >
                  <option value="">
                    Default ({STRATEGY_LABELS[defaultStrategy] || defaultStrategy})
                  </option>
                  {strategies.map((s) => (
                    <option key={s} value={s}>
                      {STRATEGY_LABELS[s] || s}
                    </option>
                  ))}
                </select>
                <p className="upload-modal-hint">
                  {STRATEGY_HINTS[effectiveStrategy] || ''}
                </p>
              </div>

              <div className="upload-modal-field">
                <label className="upload-modal-label">File</label>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  onChange={handlePickFile}
                  className="documents-file-input"
                  disabled={uploading}
                />
                <button
                  type="button"
                  className="upload-modal-file-btn"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploading}
                >
                  {pendingFile ? 'Choose a different file' : 'Choose PDF or DOCX'}
                </button>
                {pendingFile && (
                  <div className="upload-modal-file" title={pendingFile.name}>
                    <span className="upload-modal-file-name">{pendingFile.name}</span>
                    <span className="upload-modal-file-size">
                      {(pendingFile.size / 1024).toFixed(0)} KB
                    </span>
                  </div>
                )}
              </div>

              {modalError && (
                <div className="upload-modal-error">{modalError}</div>
              )}
            </div>

            <div className="upload-modal-actions">
              <button
                type="button"
                className="upload-modal-cancel"
                onClick={closeModal}
                disabled={uploading}
              >
                Cancel
              </button>
              <button
                type="button"
                className="upload-modal-ok"
                onClick={handleConfirmUpload}
                disabled={!pendingFile || uploading}
              >
                {uploading ? 'Uploading…' : 'OK'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default DocumentsSection;
