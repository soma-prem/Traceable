import { useEffect, useRef, useState } from 'react';
import { uploadCode } from '../api/client.js';

const PUBLIC_CLASS_PATTERN =
  /\bpublic\s+(?:(?:abstract|final|sealed|non-sealed|strictfp)\s+)*class\s+([A-Za-z_$][\w$]*)/;
const JAVA_FILENAME_PATTERN = /^[A-Za-z_$][A-Za-z0-9_$]*\.java$/;

function extractPublicClassName(code) {
  const match = code.match(PUBLIC_CLASS_PATTERN);
  return match?.[1] ?? null;
}

function getSuggestedFilename(code) {
  const className = extractPublicClassName(code);
  return className ? `${className}.java` : '';
}

function isValidJavaFilename(filename) {
  return JAVA_FILENAME_PATTERN.test(filename);
}

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(' ');
  }
  return error.response
    ? 'Could not upload the Java file. Please try again.'
    : 'Backend not running on port 8000';
}

export default function UploadModal({
  code,
  settings,
  onClose,
  onSuccess,
  returnFocusRef,
}) {
  const [folder, setFolder] = useState('');
  const [commitMessage, setCommitMessage] = useState('');
  const [filename, setFilename] = useState(() => getSuggestedFilename(code));
  const [phase, setPhase] = useState('form');
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [conflictingFilename, setConflictingFilename] = useState('');
  const filenameInputRef = useRef(null);

  useEffect(() => {
    filenameInputRef.current?.focus();
    return () => returnFocusRef?.current?.focus();
  }, [returnFocusRef]);

  useEffect(() => {
    function handleEscape(event) {
      if (event.key === 'Escape') {
        onClose();
      }
    }

    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [onClose]);

  async function submit(overwrite) {
    setErrorMessage('');
    setLoading(true);
    let result;

    try {
      result = await uploadCode({
        code,
        filename: filename.trim(),
        commit_message: commitMessage.trim(),
        overwrite,
        folder,
      });
    } catch (error) {
      if (error.response?.status === 409 && !overwrite) {
        setConflictingFilename(
          error.response?.data?.filename ?? filename.trim(),
        );
        setPhase('conflict');
      } else {
        setErrorMessage(getErrorMessage(error));
      }
    } finally {
      setLoading(false);
    }

    if (result) {
      onSuccess(result);
      onClose();
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    if (!isValidJavaFilename(filename.trim())) {
      setErrorMessage(
        'Enter a valid Java filename using letters, numbers, underscores, or dollar signs.',
      );
      return;
    }
    if (!commitMessage.trim()) {
      setErrorMessage('Commit message cannot be empty.');
      return;
    }
    void submit(false);
  }

  function handleBackdropMouseDown(event) {
    if (event.target === event.currentTarget && !loading) {
      onClose();
    }
  }

  return (
    <div
      className="modal-backdrop"
      onMouseDown={handleBackdropMouseDown}
      role="presentation"
    >
      <section
        aria-labelledby="upload-modal-title"
        aria-modal="true"
        className="upload-modal"
        role="dialog"
      >
        <div className="modal-heading">
          <div>
            <p className="eyebrow">GITHUB</p>
            <h2 id="upload-modal-title">Upload Java file</h2>
          </div>
          <button
            aria-label="Close upload dialog"
            className="modal-close"
            disabled={loading}
            onClick={onClose}
            type="button"
          >
            ×
          </button>
        </div>

        <p className="upload-preview">
          {`Repository: ${settings.username}/${settings.repo}${folder ? `/${folder}` : ''} (${settings.branch})`}
        </p>

        {phase === 'form' ? (
          <form className="upload-form" onSubmit={handleSubmit}>
            <label className="field" htmlFor="upload-folder">
              <span>Repository</span>
              <select
                id="upload-folder"
                onChange={(event) => setFolder(event.target.value)}
                value={folder}
              >
                <option value="">
                  {`${settings.username}/${settings.repo} (${settings.branch})`}
                </option>
                <option value="Leetcode">
                  {`${settings.repo}/Leetcode (${settings.branch})`}
                </option>
              </select>
            </label>

            <label className="field" htmlFor="upload-filename">
              <span>File name</span>
              <input
                autoComplete="off"
                id="upload-filename"
                maxLength={128}
                onChange={(event) => setFilename(event.target.value)}
                pattern="[A-Za-z_$][A-Za-z0-9_$]*[.]java"
                placeholder="Main.java"
                ref={filenameInputRef}
                required
                value={filename}
              />
              <span className="field-help">
                Suggested from the public class name. Change it to keep
                programs separate; existing files require confirmation before
                updating. For Java compilation, keep it matching the public
                class name.
              </span>
            </label>

            <label className="field" htmlFor="commit-message">
              <span>Commit message</span>
              <input
                autoComplete="off"
                id="commit-message"
                onChange={(event) => setCommitMessage(event.target.value)}
                placeholder="Add Java solution"
                required
                value={commitMessage}
              />
            </label>

            {errorMessage && (
              <div className="form-error" role="alert">
                {errorMessage}
              </div>
            )}

            <div className="form-actions">
              <button
                className="secondary-button"
                disabled={loading}
                onClick={onClose}
                type="button"
              >
                Cancel
              </button>
              <button
                className="primary-button"
                disabled={loading || !isValidJavaFilename(filename.trim())}
                type="submit"
              >
                {loading && <span aria-hidden="true" className="spinner" />}
                {loading ? 'Uploading...' : 'Upload'}
              </button>
            </div>
          </form>
        ) : (
          <div className="overwrite-prompt">
            <p>
              <strong>{conflictingFilename}</strong> already exists. Update it?
            </p>
            {errorMessage && (
              <div className="form-error" role="alert">
                {errorMessage}
              </div>
            )}
            <div className="form-actions">
              <button
                className="secondary-button"
                disabled={loading}
                onClick={() => {
                  setErrorMessage('');
                  setPhase('form');
                }}
                type="button"
              >
                Cancel
              </button>
              <button
                className="primary-button"
                disabled={loading}
                onClick={() => void submit(true)}
                type="button"
              >
                {loading && <span aria-hidden="true" className="spinner" />}
                {loading ? 'Updating...' : 'Update'}
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
