import Editor from '@monaco-editor/react';

export default function CodeEditor({ code, onChange }) {
  return (
    <Editor
      height="100%"
      language="java"
      onChange={(value) => onChange(value ?? '')}
      options={{
        automaticLayout: true,
        fontFamily: "'Cascadia Code', 'SFMono-Regular', Consolas, monospace",
        fontSize: 14,
        lineHeight: 23,
        minimap: { enabled: false },
        padding: { top: 18 },
        scrollBeyondLastLine: false,
        tabSize: 4,
        wordWrap: 'on',
      }}
      theme="vs-dark"
      value={code}
    />
  );
}
