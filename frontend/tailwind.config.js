/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        academic: {
          ivory: "var(--bg-primary)",
          paper: "var(--bg-secondary)",
          surface: "var(--bg-surface)",
          ink: "var(--text-primary)",
          graphite: "var(--text-secondary)",
          muted: "var(--text-muted)",
          forest: "var(--accent-primary)",
          forestHover: "var(--accent-primary-hover)",
          orange: "var(--accent-secondary)",
          sage: "var(--highlight-sage)",
          border: "var(--border-color)",
          borderSubtle: "var(--border-subtle)",
        }
      },
      fontFamily: {
        sans: ['Inter', 'Manrope', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        serif: ['Georgia', 'Cambria', '"Times New Roman"', 'serif'],
        mono: ['"JetBrains Mono"', 'Menlo', 'Monaco', 'Courier New', 'monospace'],
      },
      boxShadow: {
        'academic-sm': '0 1px 2px 0 rgba(32, 36, 33, 0.04)',
        'academic-md': '0 4px 6px -1px rgba(32, 36, 33, 0.06), 0 2px 4px -1px rgba(32, 36, 33, 0.04)',
        'academic-lg': '0 10px 15px -3px rgba(32, 36, 33, 0.08), 0 4px 6px -2px rgba(32, 36, 33, 0.04)',
      }
    },
  },
  plugins: [],
}
