import js from '@eslint/js';
import react from '@eslint-react/eslint-plugin';

const browserGlobals = Object.fromEntries(
  [
    'AbortController', 'Blob', 'DOMException', 'Event', 'File', 'FormData', 'Headers', 'Response', 'URL', 'URLSearchParams', 'alert',
    'AudioContext', 'WebSocket', 'clearTimeout', 'document', 'fetch', 'localStorage', 'navigator', 'setImmediate', 'setTimeout', 'window',
  ].map((name) => [name, 'readonly']),
);
const frontendFiles = ['src/**/*.{js,jsx}'];

export default [
  { ignores: ['dist/**', 'node_modules/**'] },
  { ...js.configs.recommended, files: frontendFiles },
  { ...react.configs.recommended, files: frontendFiles },
  { ...react.configs.jsx, files: frontendFiles },
  { ...react.configs.dom, files: frontendFiles },
  {
    files: frontendFiles,
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: browserGlobals,
    },
    rules: {
      'no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
      '@eslint-react/dom-no-unknown-property': 'error',
    },
  },
];
