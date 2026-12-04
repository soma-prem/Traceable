import { useEffect, useRef, useState } from 'react';
import CodeEditor from '../components/CodeEditor.jsx';
import MarkdownCalendarPage from './MarkdownCalendarPage.jsx';
import RepositoryFilesPage from './RepositoryFilesPage.jsx';
import UploadModal from '../components/UploadModal.jsx';

const STORAGE_KEY = 'java-practice-lab-code';
const STARTER_CODE = `public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}`;

function getStoredCode() {
  return window.localStorage.getItem(STORAGE_KEY) ?? STARTER_CODE;
}

export default function WorkspacePage({ settings }) {
  const [code, setCode] = useState(getStoredCode);
  const [activeTab, setActiveTab] = useState('editor');
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const uploadButtonRef = useRef(null);

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, code);
  }, [code]);

  return (
    <section aria-label="Java workspace" className="workspace-page">
      <nav aria-label="Workspace pages" className="workspace-tabs">
        <button
          aria-current={activeTab === 'editor' ? 'page' : undefined}
          className={
            activeTab === 'editor'
              ? 'workspace-tab workspace-tab-active'
              : 'workspace-tab'
          }
          onClick={() => setActiveTab('editor')}
          type="button"
        >
          Code editor
        </button>
        <button
          aria-current={activeTab === 'files' ? 'page' : undefined}
          className={
            activeTab === 'files'
              ? 'workspace-tab workspace-tab-active'
              : 'workspace-tab'
          }
          onClick={() => setActiveTab('files')}
          type="button"
        >
          GitHub files
        </button>
        <button
          aria-current={activeTab === 'calendar' ? 'page' : undefined}
          className={
            activeTab === 'calendar'
              ? 'workspace-tab workspace-tab-active'
              : 'workspace-tab'
          }
          onClick={() => setActiveTab('calendar')}
          type="button"
        >
          Mark down Calender
        </button>
      </nav>

      <div className="workspace-tab-content">
        {activeTab === 'editor' ? (
          <>
            <div className="editor-panel">
              <div className="editor-toolbar">
                <div className="editor-file">
                  <span aria-hidden="true" className="java-file-icon">
                    J
                  </span>
                  <span>Java source</span>
                </div>
                <div className="toolbar-actions">
                  <button
                    className="primary-button upload-button"
                    onClick={() => setShowUploadModal(true)}
                    ref={uploadButtonRef}
                    type="button"
                  >
                    Upload to GitHub
                  </button>
                </div>
              </div>
              <div className="editor-container">
                <CodeEditor code={code} onChange={setCode} />
              </div>
            </div>

            {uploadResult && (
              <div aria-live="polite" className="upload-toast" role="status">
                <div>
                  <strong>
                    {uploadResult.action === 'updated' ? 'Updated' : 'Created'}{' '}
                    {uploadResult.filename}
                  </strong>
                  <div className="toast-links">
                    <a
                      href={uploadResult.commit_url}
                      rel="noreferrer"
                      target="_blank"
                    >
                      View commit
                    </a>
                    <a
                      href={uploadResult.file_url}
                      rel="noreferrer"
                      target="_blank"
                    >
                      View file
                    </a>
                  </div>
                </div>
                <button
                  aria-label="Dismiss upload message"
                  className="toast-dismiss"
                  onClick={() => setUploadResult(null)}
                  type="button"
                >
                  ×
                </button>
              </div>
            )}
            {showUploadModal && (
              <UploadModal
                code={code}
                onClose={() => setShowUploadModal(false)}
                onSuccess={setUploadResult}
                returnFocusRef={uploadButtonRef}
                settings={settings}
              />
            )}
          </>
        ) : activeTab === 'files' ? (
          <RepositoryFilesPage settings={settings} />
        ) : (
          <MarkdownCalendarPage settings={settings} />
        )}
      </div>
    </section>
  );
}
