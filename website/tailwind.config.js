/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: ['class', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        bg: 'rgb(var(--bg) / <alpha-value>)',
        surface: 'rgb(var(--surface) / <alpha-value>)',
        sunken: 'rgb(var(--sunken) / <alpha-value>)',
        ink: 'rgb(var(--ink) / <alpha-value>)',
        muted: 'rgb(var(--muted) / <alpha-value>)',
        line: 'rgb(var(--line) / <alpha-value>)',
        accent: 'rgb(var(--accent) / <alpha-value>)',
        'accent-ink': 'rgb(var(--accent-ink) / <alpha-value>)',
        st: {
          validated: 'rgb(var(--st-validated) / <alpha-value>)',
          screening: 'rgb(var(--st-screening) / <alpha-value>)',
          demo: 'rgb(var(--st-demo) / <alpha-value>)',
          experimental: 'rgb(var(--st-experimental) / <alpha-value>)',
        },
        urg: {
          critical: 'rgb(var(--urg-critical) / <alpha-value>)',
          urgent: 'rgb(var(--urg-urgent) / <alpha-value>)',
          review: 'rgb(var(--urg-review) / <alpha-value>)',
          normal: 'rgb(var(--urg-normal) / <alpha-value>)',
        },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque Variable"', '"Noto Sans Devanagari"', 'system-ui', 'sans-serif'],
        sans: ['"IBM Plex Sans"', '"Noto Sans Devanagari"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
