import { useEffect, useMemo, useState } from 'react';
import Editor from '@monaco-editor/react';
import {
  getCalendar,
  getRepositoryFileContent,
  getRepositoryFiles,
  updateCalendarDay,
} from '../api/client.js';

const WEEKDAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'];
const MONTH_NAMES = [
  'JANUARY',
  'FEBRUARY',
  'MARCH',
  'APRIL',
  'MAY',
  'JUNE',
  'JULY',
  'AUGUST',
  'SEPTEMBER',
  'OCTOBER',
  'NOVEMBER',
  'DECEMBER',
];

// Calendar range: December 2026 (2026-12) through July 2028 (2028-07)
const START_YEAR = 2026;
const START_MONTH = 11; // 0-indexed (11 = December)
const END_YEAR = 2028;
const END_MONTH = 6; // 0-indexed (6 = July)
const REVISION_OFFSET_DAYS = 3;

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

function addDaysToDateKey(dateKey, days) {
  if (!dateKey) {
    return '';
  }
  const [year, month, day] = dateKey.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  date.setDate(date.getDate() + days);
  return toLocalDateKey(date);
}

function formatDisplayDate(dateKey) {
  if (!dateKey) {
    return '';
  }
  const [year, month, day] = dateKey.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'long',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date);
}

function getInitialMonth() {
  const now = new Date();
  const y = now.getFullYear();
  const m = now.getMonth();
  const afterStart = y > START_YEAR || (y === START_YEAR && m >= START_MONTH);
  const beforeEnd = y < END_YEAR || (y === END_YEAR && m <= END_MONTH);
  if (afterStart && beforeEnd) {
    return { year: y, month: m };
  }
  return { year: START_YEAR, month: START_MONTH };
}

function buildMonthGrid(year, month) {
  const firstDayOfMonth = new Date(year, month, 1);
  // Convert Sunday=0..Saturday=6 into Monday=0..Sunday=6
  const startOffset = (firstDayOfMonth.getDay() + 6) % 7;
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const totalCells = Math.ceil((startOffset + daysInMonth) / 7) * 7;

  const cells = [];
  for (let index = 0; index < totalCells; index += 1) {
    const dayNumber = index - startOffset + 1;
    if (dayNumber < 1 || dayNumber > daysInMonth) {
      cells.push(null);
    } else {
      const dateKey = `${year}-${String(month + 1).padStart(2, '0')}-${String(
        dayNumber,
      ).padStart(2, '0')}`;
      cells.push({ dayNumber, dateKey });
    }
  }
  return cells;
}

function getErrorMessage(error, fallback) {
  const detail = error.response?.data?.detail;
  if (typeof detail === 'string') {
    return detail;
  }
  return error.response ? fallback : 'Backend not running on port 8000';
}

export default function MarkdownCalendarPage({ settings }) {
  const [currentMonth, setCurrentMonth] = useState(getInitialMonth);
  const [selectedDateKey, setSelectedDateKey] = useState(() => {
    const todayKey = toLocalDateKey(new Date());
    if (todayKey >= '2026-12-01' && todayKey <= '2028-07-31') {
      return todayKey;
    }
    return '2026-12-01';
  });
  const [calendarDays, setCalendarDays] = useState({});
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const [activePreviewFile, setActivePreviewFile] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setErrorMessage('');

    Promise.all([getCalendar(), getRepositoryFiles()])
      .then(([calendarRes, filesRes]) => {
        if (!active) {
          return;
        }
        setCalendarDays(calendarRes.days ?? {});
        setFiles(filesRes.files ?? []);
      })
      .catch((error) => {
        if (active) {
          setErrorMessage(
            getErrorMessage(error, 'Could not load calendar or GitHub files.'),
          );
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
  }, []);

  // Map revisionDateKey -> list of files due for revision on that date (+3 days from upload)
  const revisionsByDate = useMemo(() => {
    const map = {};
    for (const file of files) {
      const solvedKey = toLocalDateKey(file.last_modified);
      if (!solvedKey) {
        continue;
      }
      const dueKey = addDaysToDateKey(solvedKey, REVISION_OFFSET_DAYS);
      if (!map[dueKey]) {
        map[dueKey] = [];
      }
      map[dueKey].push({
        ...file,
        solvedDateKey: solvedKey,
      });
    }
    return map;
  }, [files]);

  const cells = useMemo(
    () => buildMonthGrid(currentMonth.year, currentMonth.month),
    [currentMonth.year, currentMonth.month],
  );

  const isAtStart =
    currentMonth.year === START_YEAR && currentMonth.month === START_MONTH;
  const isAtEnd =
    currentMonth.year === END_YEAR && currentMonth.month === END_MONTH;

  function goToPreviousMonth() {
    if (isAtStart) {
      return;
    }
    setCurrentMonth(({ year, month }) =>
      month === 0 ? { year: year - 1, month: 11 } : { year, month: month - 1 },
    );
  }

  function goToNextMonth() {
    if (isAtEnd) {
      return;
    }
    setCurrentMonth(({ year, month }) =>
      month === 11 ? { year: year + 1, month: 0 } : { year, month: month + 1 },
    );
  }

  async function saveDayUpdate(dateKey, payload) {
    setSaving(true);
    setErrorMessage('');
    try {
      const result = await updateCalendarDay(dateKey, payload);
      setCalendarDays((current) => ({
        ...current,
        [dateKey]: result.entry,
      }));
      return true;
    } catch (error) {
      setErrorMessage(getErrorMessage(error, 'Could not save calendar update.'));
      return false;
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleRevisionComplete() {
    const nextRevisionDone = !selectedEntry.revision_done;
    const saved = await saveDayUpdate(selectedDateKey, {
      revision_done: nextRevisionDone,
    });
    if (saved && nextRevisionDone) {
      setActivePreviewFile(null);
      setPreviewError('');
    }
  }

  function handleSelectDate(dateKey) {
    setSelectedDateKey(dateKey);
    setPreviewError('');
  }

  async function handlePreviewProblem(filename) {
    setPreviewLoading(true);
    setPreviewError('');
    try {
      const result = await getRepositoryFileContent(filename);
      setActivePreviewFile(result);
    } catch (error) {
      setPreviewError(
        getErrorMessage(error, `Could not load ${filename} from GitHub.`),
      );
    } finally {
      setPreviewLoading(false);
    }
  }

  const selectedEntry = calendarDays[selectedDateKey] ?? {
    coding_done: false,
    revision_done: false,
    checked_problems: [],
  };
  const dueProblems = revisionsByDate[selectedDateKey] ?? [];
  const checkedSet = new Set(selectedEntry.checked_problems ?? []);
  const allDueChecked =
    dueProblems.length === 0 ||
    dueProblems.every((problem) => checkedSet.has(problem.name));

  function handleToggleProblem(filename) {
    const nextChecked = new Set(selectedEntry.checked_problems ?? []);
    if (nextChecked.has(filename)) {
      nextChecked.delete(filename);
    } else {
      nextChecked.add(filename);
    }
    const nextList = Array.from(nextChecked);
    const stillAllChecked =
      dueProblems.length === 0 ||
      dueProblems.every((problem) => nextChecked.has(problem.name));

    saveDayUpdate(selectedDateKey, {
      checked_problems: nextList,
      ...(selectedEntry.revision_done && !stillAllChecked
        ? { revision_done: false }
        : {}),
    });
  }

  const todayKey = toLocalDateKey(new Date());
  const isPreviewOpen = Boolean(previewLoading || previewError || activePreviewFile);

  return (
    <section
      aria-labelledby="markdown-calendar-title"
      className="markdown-calendar-page"
    >
      <div
        className={`calendar-stage ${
          isPreviewOpen ? 'calendar-stage-preview' : ''
        }`}
      >
        <div className="calendar-card">
          <div className="calendar-header">
            <div className="calendar-title-group">
              <h1 id="markdown-calendar-title">
                {MONTH_NAMES[currentMonth.month]}
              </h1>
              <span className="calendar-year-badge">• {currentMonth.year} •</span>
            </div>

            <div className="calendar-nav">
              <button
                aria-label="Previous month"
                className="secondary-button calendar-nav-btn"
                disabled={isAtStart}
                onClick={goToPreviousMonth}
                type="button"
              >
                ← Prev
              </button>
              <button
                aria-label="Next month"
                className="secondary-button calendar-nav-btn"
                disabled={isAtEnd}
                onClick={goToNextMonth}
                type="button"
              >
                Next →
              </button>
            </div>
          </div>

          <div className="calendar-legend">
            <span className="legend-item">
              <span className="legend-swatch swatch-default" /> Not started
            </span>
            <span className="legend-item">
              <span className="legend-swatch swatch-coding" /> Coding done (Blue)
            </span>
            <span className="legend-item">
              <span className="legend-swatch swatch-complete" /> Coding + Revision
              (Green)
            </span>
            <span className="legend-range">Dec 2026 – Jul 2028</span>
          </div>

          {errorMessage && (
            <div className="form-error" role="alert">
              {errorMessage}
            </div>
          )}

          {loading ? (
            <p aria-live="polite" className="loading-state" role="status">
              Loading calendar and GitHub files...
            </p>
          ) : (
            <div className="calendar-grid-wrapper">
              <div className="calendar-weekdays">
                {WEEKDAYS.map((day) => (
                  <div className="calendar-weekday" key={day}>
                    {day}
                  </div>
                ))}
              </div>
              <div className="calendar-grid">
                {cells.map((cell, index) => {
                  if (!cell) {
                    return (
                      <div
                        aria-hidden="true"
                        className="calendar-cell calendar-cell-empty"
                        key={`empty-${index}`}
                      />
                    );
                  }

                  const entry = calendarDays[cell.dateKey];
                  const isCoding = Boolean(entry?.coding_done);
                  const isComplete = Boolean(entry?.coding_done && entry?.revision_done);
                  const dueCount = (revisionsByDate[cell.dateKey] ?? []).length;
                  const isSelected = cell.dateKey === selectedDateKey;
                  const isToday = cell.dateKey === todayKey;

                  const stateClass = isComplete
                    ? 'calendar-cell-green'
                    : isCoding
                      ? 'calendar-cell-blue'
                      : '';

                  return (
                    <button
                      aria-pressed={isSelected}
                      className={`calendar-cell ${stateClass} ${
                        isSelected ? 'calendar-cell-selected' : ''
                      } ${isToday ? 'calendar-cell-today' : ''}`}
                      key={cell.dateKey}
                      onClick={() => handleSelectDate(cell.dateKey)}
                      type="button"
                    >
                      <span className="calendar-day-number">{cell.dayNumber}</span>
                      {dueCount > 0 && (
                        <span className="calendar-due-pill">
                          {dueCount} rev
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <aside className="calendar-detail-card">
          {isPreviewOpen && (
            <div className="detail-back-row">
              <button
                className="secondary-button calendar-back-btn"
                onClick={() => {
                  setActivePreviewFile(null);
                  setPreviewError('');
                }}
                type="button"
              >
                ← Back to calendar
              </button>
            </div>
          )}
          <div className="detail-header">
            <div>
              <p className="eyebrow">SELECTED DATE</p>
              <h2>{formatDisplayDate(selectedDateKey)}</h2>
            </div>
            <span
              className={`detail-status-pill ${
                selectedEntry.coding_done && selectedEntry.revision_done
                  ? 'pill-green'
                  : selectedEntry.coding_done
                    ? 'pill-blue'
                    : 'pill-neutral'
              }`}
            >
              {selectedEntry.coding_done && selectedEntry.revision_done
                ? 'All Complete'
                : selectedEntry.coding_done
                  ? 'Coding Done'
                  : 'Pending'}
            </span>
          </div>

          <div className="detail-actions-box">
            <div className="detail-step">
              <div className="detail-step-info">
                <strong>Step 1: Coding</strong>
                <span>Mark today&apos;s coding practice done</span>
              </div>
              <button
                className={
                  selectedEntry.coding_done
                    ? 'secondary-button'
                    : 'primary-button'
                }
                disabled={saving}
                onClick={() =>
                  saveDayUpdate(selectedDateKey, {
                    coding_done: !selectedEntry.coding_done,
                  })
                }
                type="button"
              >
                {selectedEntry.coding_done ? 'Coding Done ✓' : 'Mark Coding'}
              </button>
            </div>

            {selectedEntry.coding_done && (
              <div className="detail-step">
                <div className="detail-step-info">
                  <strong>Step 2: Revision</strong>
                  <span>
                    {allDueChecked
                      ? 'All due problems checked — ready to complete'
                      : 'Check off all due problems below first'}
                  </span>
                </div>
                <button
                  className={
                    selectedEntry.revision_done
                      ? 'secondary-button'
                      : 'primary-button'
                  }
                  disabled={
                    saving || (!selectedEntry.revision_done && !allDueChecked)
                  }
                  onClick={handleToggleRevisionComplete}
                  type="button"
                >
                  {selectedEntry.revision_done
                    ? 'Revision Complete ✓'
                    : 'Mark Revision Complete'}
                </button>
              </div>
            )}
          </div>

          <div className="revision-section">
            <div className="revision-section-header">
              <h3>Scheduled Revisions (+3 days)</h3>
              <span className="revision-count">
                {dueProblems.length}{' '}
                {dueProblems.length === 1 ? 'problem' : 'problems'}
              </span>
            </div>

            {dueProblems.length === 0 ? (
              <p className="revision-empty">
                No problems due for revision on this date (problems solved 3 days
                earlier appear here automatically).
              </p>
            ) : (
              <ul className="revision-list">
                {dueProblems.map((problem) => {
                  const isChecked = checkedSet.has(problem.name);
                  const isViewing =
                    activePreviewFile?.filename === problem.name;
                  return (
                    <li
                      className={`revision-item ${
                        isViewing ? 'revision-item-active' : ''
                      }`}
                      key={problem.name}
                    >
                      <label className="revision-checkbox-label">
                        <input
                          checked={isChecked}
                          disabled={saving}
                          onChange={() => handleToggleProblem(problem.name)}
                          type="checkbox"
                        />
                        <span className="sr-only">
                          Mark {problem.name} revised
                        </span>
                      </label>
                      <button
                        className="revision-file-btn"
                        onClick={() => handlePreviewProblem(problem.name)}
                        type="button"
                      >
                        <span className="revision-file-name">
                          {problem.name}
                        </span>
                        <span className="revision-file-meta">
                          Solved {problem.solvedDateKey} · Click to view code
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </aside>

        <section
          aria-hidden={!isPreviewOpen}
          aria-label="GitHub file preview"
          className="calendar-code-preview"
        >
          <div className="preview-toolbar">
            <div>
              <p className="eyebrow">
                GITHUB SOURCE · {settings.username}/{settings.repo}
              </p>
              <h3>
                {previewLoading
                  ? 'Loading file from GitHub...'
                  : activePreviewFile?.filename ?? 'File preview'}
              </h3>
            </div>
            <div className="preview-actions">
              {activePreviewFile?.html_url && (
                <a
                  className="secondary-button"
                  href={activePreviewFile.html_url}
                  rel="noreferrer"
                  target="_blank"
                >
                  Open on GitHub
                </a>
              )}
              <button
                className="secondary-button"
                onClick={() => {
                  setActivePreviewFile(null);
                  setPreviewError('');
                }}
                type="button"
              >
                Close
              </button>
            </div>
          </div>

          {previewError ? (
            <div className="form-error" role="alert">
              {previewError}
            </div>
          ) : previewLoading ? (
            <p className="loading-state">Fetching code from GitHub...</p>
          ) : activePreviewFile ? (
            <div className="preview-editor-container">
              <Editor
                height="100%"
                language="java"
                options={{
                  automaticLayout: true,
                  fontFamily:
                    "'Cascadia Code', 'SFMono-Regular', Consolas, monospace",
                  fontSize: 13.5,
                  lineHeight: 22,
                  minimap: { enabled: false },
                  padding: { top: 14 },
                  readOnly: true,
                  scrollBeyondLastLine: false,
                  wordWrap: 'on',
                }}
                theme="vs-dark"
                value={activePreviewFile.content}
              />
            </div>
          ) : null}
        </section>
      </div>
    </section>
  );
}
