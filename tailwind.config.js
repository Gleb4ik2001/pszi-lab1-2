/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./**/templates/**/*.html",
    "./**/*.py",
    "./static/src/**/*.{js,ts}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#134635",
        accent: "#f6c445",
      },
      borderRadius: { '2xl': '1rem' },
    },
  },
  plugins: [],
}
