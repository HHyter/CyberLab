import js from '@eslint/js';
import react from '@eslint-react/eslint-plugin';

const browserGlobals = Object.fromEntries(
  [
    'AbortController', 'Blob', 'Event', 'File', 'FormData', 'Response', 'URL', 'alert',
    'document', 'fetch', 'localStorage', 'navigator', 'window',
  ].map((name) => [name, 'readonly']),
);
const m03Files = [
  'src/App.jsx',
  'src/components/ui.jsx',
  'src/services/**/*.{js,jsx}',
  'src/features/{auth,dashboard,users,roles,profile,audit}/**/*.{js,jsx}',
];

export default [
  { ignores: ['dist/**', 'node_modules/**'] },
  { ...js.configs.recommended, files: m03Files },
  { ...react.configs.recommended, files: m03Files },
  { ...react.configs.jsx, files: m03Files },
  { ...react.configs.dom, files: m03Files },
  {
    files: m03Files,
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
