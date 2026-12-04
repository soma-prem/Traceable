import { useState } from 'react';
import { saveSettings } from '../api/client.js';

const TOKEN_PREFIXES = [
  'github_pat_',
  'ghp_',
  'gho_',
  'ghu_',
  'ghs_',
  'ghr_',
];

function maskToken(token) {
  const prefix = TOKEN_PREFIXES.find((candidate) =>
    token.startsWith(candidate),
  ) ?? '';
  const suffix = token.length > 4 ? token.slice(-4) : '';
  return `${prefix}****${suffix}`;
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
    ? 'Could not save settings. Please try again.'
    : 'Backend not running on port 8000';
}

export default function SetupPage({ settings, onSaved, onCancel }) {
  const isEditing = settings?.configured === true;
  const [username, setUsername] = useState(settings?.username ?? '');
  const [repo, setRepo] = useState(settings?.repo ?? '');
  const [branch, setBranch] = useState(settings?.branch ?? 'main');
  const [token, setToken] = useState('');
  const [showToken, setShowToken] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage('');
    setSubmitting(true);

    try {
      await saveSettings({
        username: username.trim(),
        repo: repo.trim(),
        branch: branch.trim(),
        token,
      });

      onSaved({
        configured: true,
        username: username.trim(),
        repo: repo.trim(),
        branch: branch.trim(),
        token_masked: token ? maskToken(token) : settings?.token_masked ?? '',
      });
    } catch (error) {
      setErrorMessage(getErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="setup-card" aria-labelledby="setup-title">
      <p className="eyebrow">{isEditing ? 'REPOSITORY SETTINGS' : 'GET STARTED'}</p>
      <h2 id="setup-title">
        {isEditing ? 'Change repository settings' : 'Connect your GitHub repository'}
      </h2>
      <p className="setup-intro">
        Choose the GitHub repository where your Java work will be saved.
      </p>

      <form className="setup-form" onSubmit={handleSubmit}>
        <label className="field">
          <span>GitHub username</span>
          <input
            autoComplete="username"
            name="username"
            onChange={(event) => setUsername(event.target.value)}
            required
            value={username}
          />
        </label>

        <label className="field">
          <span>Repository name</span>
          <input
            autoComplete="off"
            name="repo"
            onChange={(event) => setRepo(event.target.value)}
            required
            value={repo}
          />
        </label>

        <label className="field">
          <span>Branch name</span>
          <input
            autoComplete="off"
            name="branch"
            onChange={(event) => setBranch(event.target.value)}
            required
            value={branch}
          />
        </label>

        <label className="field">
          <span>Personal Access Token</span>
          <span className="token-input-wrap">
            <input
              autoComplete="new-password"
              name="token"
              onChange={(event) => setToken(event.target.value)}
              placeholder={isEditing ? settings.token_masked : ''}
              required={!isEditing}
              type={showToken ? 'text' : 'password'}
              value={token}
            />
            <button
              aria-label={showToken ? 'Hide token' : 'Show token'}
              aria-pressed={showToken}
              className="token-toggle"
              onClick={() => setShowToken((visible) => !visible)}
              type="button"
            >
              {showToken ? 'Hide' : 'Show'}
            </button>
          </span>
          <span className="field-help">
            Needs Contents: Read and write permission on this repo. Stored only on
            your computer.
          </span>
        </label>

        {errorMessage && (
          <div className="form-error" role="alert">
            {errorMessage}
          </div>
        )}

        <div className="form-actions">
          {isEditing && (
            <button
              className="secondary-button"
              disabled={submitting}
              onClick={onCancel}
              type="button"
            >
              Cancel
            </button>
          )}
          <button
            className="primary-button"
            disabled={submitting}
            type="submit"
          >
            {submitting && <span aria-hidden="true" className="spinner" />}
            {submitting ? 'Validating...' : 'Save settings'}
          </button>
        </div>
      </form>
    </section>
  );
}
