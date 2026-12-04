import { useEffect, useState } from 'react';
import { getSettings } from './api/client.js';
import traceableLogo from './assets/traceable-logo.png';
import SetupPage from './pages/SetupPage.jsx';
import WorkspacePage from './pages/WorkspacePage.jsx';
import './App.css';

function App() {
  const [settingsState, setSettingsState] = useState({ status: 'loading' });
  const [showSetup, setShowSetup] = useState(false);

  useEffect(() => {
    let active = true;

    getSettings()
      .then((settings) => {
        if (active) {
          setSettingsState({ status: 'ready', settings });
        }
      })
      .catch((error) => {
        if (active) {
          const message = error.response
            ? 'Could not load settings. Please try again.'
            : 'Backend not running on port 8000';
          setSettingsState({ status: 'error', message });
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const configured =
    settingsState.status === 'ready' && settingsState.settings.configured;

  return (
    <div className="app-shell">
      <header className="app-header">
        <a aria-label="Traceable home" className="brand" href="/">
          <img alt="Traceable" className="brand-logo" src={traceableLogo} />
        </a>
        {configured && (
          <button
            className="secondary-button"
            onClick={() => setShowSetup((isShowing) => !isShowing)}
            type="button"
          >
            {showSetup ? 'Back to workspace' : 'Change settings'}
          </button>
        )}
        <div aria-hidden="true" className="navbar-snail-track">
          <span className="navbar-snail">
            <svg
              fill="none"
              height="16"
              viewBox="0 0 28 18"
              width="24"
              xmlns="http://www.w3.org/2000/svg"
            >
              {/* Soft body */}
              <path
                d="M2 15.5C4.5 15.5 7 15.5 19.5 15.5C22.2 15.5 24 13.8 24 11.8C24 10.3 22.8 9.2 21.3 9.2C20.2 9.2 19.4 9.9 19 11C18.3 12.6 16.5 13.5 14 13.5H5C3.5 13.5 2.4 14.3 2 15.5Z"
                fill="#93c5fd"
              />
              {/* Shell */}
              <circle cx="11.5" cy="9.2" fill="#3b82f6" r="5.3" />
              <path
                d="M11.5 6.4C13 6.4 14.2 7.6 14.2 9.1C14.2 10.4 13.1 11.4 11.8 11.4C10.7 11.4 9.9 10.6 9.9 9.5C9.9 8.7 10.5 8.1 11.3 8.1"
                stroke="#dbeafe"
                strokeLinecap="round"
                strokeWidth="1.2"
              />
              {/* Antennae */}
              <path
                d="M22.2 9.4L23.8 5.5M23.3 10.1L25.6 7"
                stroke="#bfdbfe"
                strokeLinecap="round"
                strokeWidth="1.2"
              />
              <circle cx="24" cy="5.2" fill="#e0f2fe" r="0.9" />
              <circle cx="25.8" cy="6.8" fill="#e0f2fe" r="0.9" />
            </svg>
          </span>
        </div>
      </header>

      <main
        className={
          configured && !showSetup
            ? 'app-main app-main-workspace'
            : 'app-main'
        }
      >
        {settingsState.status === 'loading' && (
          <p aria-live="polite" className="loading-state" role="status">
            Loading...
          </p>
        )}

        {settingsState.status === 'error' && (
          <div className="error-banner" role="alert">
            {settingsState.message}
          </div>
        )}

        {settingsState.status === 'ready' &&
          (configured && !showSetup ? (
            <WorkspacePage settings={settingsState.settings} />
          ) : (
            <SetupPage
              onCancel={configured ? () => setShowSetup(false) : undefined}
              onSaved={(updatedSettings) => {
                setSettingsState((current) => ({
                  status: 'ready',
                  settings: {
                    ...(current.status === 'ready' ? current.settings : {}),
                    ...updatedSettings,
                  },
                }));
                setShowSetup(false);
              }}
              settings={settingsState.settings}
            />
          ))}
      </main>
    </div>
  );
}

export default App;
