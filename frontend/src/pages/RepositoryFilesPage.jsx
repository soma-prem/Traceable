import { useEffect, useMemo, useState } from 'react';
import { deleteRepositoryFile, getRepositoryFiles } from '../api/client.js';

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(' ');
  }
  return error.response
    ? 'Could not load or update repository files. Please try again.'
    : 'Backend not running on port 8000';
}

function formatFileSize(size) {
  if (size < 1024) {
    return `${size} B`;
  }
  return `${(size / 1024).toFixed(1)} KB`;
}

function toLocalDateKey(value) {
  if (!value) {
    return '';
  }
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) {
    return '';
  }
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function formatModifiedDate(isoString) {
  if (!isoString) {
    return 'Date unavailable';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable';
  }
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date);
}

export default function RepositoryFilesPage({ settings }) {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');
  const [refreshVersion, setRefreshVersion] = useState(0);
  const [selectedFile, setSelectedFile] = useState(null);
  const [commitMessage, setCommitMessage] = useState('');
  const [deleteError, setDeleteError] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [deletedFile, setDeletedFile] = useState(null);
  const [selectedDate, setSelectedDate] = useState(() => toLocalDateKey(new Date()));

  useEffect(() => {
    let active = true;
    setLoading(true);
    setErrorMessage('');

    getRepositoryFiles()
      .then((result) => {
        if (active) {
          setFiles(result.files);
        }
      })
      .catch((error) => {
        if (active) {
          setErrorMessage(getErrorMessage(error));
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [refreshVersion]);

  useEffect(() => {
    if (!selectedFile) {
      return undefined;
    }

    function handleEscape(event) {
      if (event.key === 'Escape' && !deleting) {
        setSelectedFile(null);
      }
    }

    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [deleting, selectedFile]);

  function openDeleteDialog(file) {
    setSelectedFile(file);
    setCommitMessage(`Delete file: ${file.name}`);
    setDeleteError('');
  }

  async function confirmDelete(event) {
    event.preventDefault();
    if (!selectedFile || !commitMessage.trim()) {
      setDeleteError('Commit message cannot be empty.');
      return;
    }

    const filename = selectedFile.name;
    setDeleting(true);
    setDeleteError('');
    try {
      const result = await deleteRepositoryFile({
        filename,
        commit_message: commitMessage.trim(),
      });
      setFiles((currentFiles) =>
        currentFiles.filter((file) => file.name !== result.filename),
      );
      setDeletedFile(result);
      setSelectedFile(null);
    } catch (error) {
      setDeleteError(getErrorMessage(error));
    } finally {
      setDeleting(false);
    }
  }

  function handleBackdropMouseDown(event) {
    if (event.target === event.currentTarget && !deleting) {
      setSelectedFile(null);
    }
  }

  const visibleFiles = useMemo(() => {
    if (!selectedDate) {
      return files;
    }

    return files.filter((file) => toLocalDateKey(file.last_modified) === selectedDate);
  }, [files, selectedDate]);

  return (
    <section
      aria-labelledby="repository-files-title"
      className="repository-files-page"
    >
      <div className="repository-files-heading">
        <div>
          <h1 id="repository-files-title">Repository root files</h1>
          <p>
            {settings.username}/{settings.repo} on {settings.branch}
          </p>
        </div>
        <button
          className="secondary-button"
          disabled={loading}
          onClick={() => setRefreshVersion((version) => version + 1)}
          type="button"
        >
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {errorMessage && (
        <div className="form-error" role="alert">
          {errorMessage}
        </div>
      )}

      {deletedFile && (
        <div aria-live="polite" className="repository-success" role="status">
          <span>
            Deleted <strong>{deletedFile.filename}</strong> and committed the
            change.
          </span>
          <a href={deletedFile.commit_url} rel="noreferrer" target="_blank">
            View commit
          </a>
        </div>
      )}

      {loading ? (
        <p aria-live="polite" className="loading-state" role="status">
          Loading repository files...
        </p>
      ) : errorMessage ? null : files.length === 0 ? (
        <p className="repository-empty">There are no files in the repository root.</p>
      ) : (
        <>
          <div className="repository-filter-bar">
            <div className="repository-filter-controls">
              <label className="repository-filter-field" htmlFor="filter-date-input">
                <span>Filter by date</span>
                <input
                  id="filter-date-input"
                  onChange={(event) => setSelectedDate(event.target.value)}
                  type="date"
                  value={selectedDate}
                />
              </label>

              {selectedDate && (
                <button
                  className="secondary-button repository-clear-filter"
                  onClick={() => setSelectedDate('')}
                  type="button"
                >
                  Clear
                </button>
              )}
            </div>

            <div className="repository-filter-meta">
              <span>
                Showing {visibleFiles.length} of {files.length} files
              </span>
            </div>
          </div>

          {visibleFiles.length === 0 ? (
            <p className="repository-empty">
              No files match the selected date filter.
            </p>
          ) : (
            <ul className="repository-file-list">
              {visibleFiles.map((file) => (
                <li className="repository-file-row" key={file.name}>
                  <div className="repository-file-info">
                    <a href={file.html_url} rel="noreferrer" target="_blank">
                      {file.name}
                    </a>
                    <span title={file.last_modified || undefined}>
                      {formatFileSize(file.size)} · {formatModifiedDate(file.last_modified)}
                    </span>
                  </div>
                  <button
                    className="danger-button"
                    onClick={() => openDeleteDialog(file)}
                    type="button"
                  >
                    Delete
                  </button>
                </li>
              ))}
            </ul>
          )}
        </>
      )}

      {selectedFile && (
        <div
          className="modal-backdrop"
          onMouseDown={handleBackdropMouseDown}
          role="presentation"
        >
          <section
            aria-labelledby="delete-file-title"
            aria-modal="true"
            className="upload-modal"
            role="dialog"
          >
            <div className="modal-heading">
              <div>
                <p className="eyebrow">GITHUB</p>
                <h2 id="delete-file-title">Delete repository file?</h2>
              </div>
              <button
                aria-label="Close delete confirmation"
                className="modal-close"
                disabled={deleting}
                onClick={() => setSelectedFile(null)}
                type="button"
              >
                ×
              </button>
            </div>

            <p className="upload-preview">
              Delete <strong>{selectedFile.name}</strong> from{' '}
              {settings.username}/{settings.repo} on {settings.branch}. This
              action creates a GitHub commit.
            </p>

            <form className="upload-form" onSubmit={confirmDelete}>
              <label className="field" htmlFor="delete-commit-message">
                <span>Commit message</span>
                <input
                  autoComplete="off"
                  id="delete-commit-message"
                  onChange={(event) => setCommitMessage(event.target.value)}
                  required
                  value={commitMessage}
                />
              </label>

              {deleteError && (
                <div className="form-error" role="alert">
                  {deleteError}
                </div>
              )}

              <div className="form-actions">
                <button
                  className="secondary-button"
                  disabled={deleting}
                  onClick={() => setSelectedFile(null)}
                  type="button"
                >
                  Cancel
                </button>
                <button
                  className="danger-button"
                  disabled={deleting || !commitMessage.trim()}
                  type="submit"
                >
                  {deleting ? 'Deleting...' : 'Confirm delete'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  );
}
