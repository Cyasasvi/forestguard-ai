/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          50:  '#f0f7f0',
          100: '#d9eeda',
          200: '#b3ddb4',
          300: '#7ec480',
          400: '#4ca64f',
          500: '#2d8a30',
          600: '#1e6b22',
          700: '#185320',
          800: '#154019',
          900: '#0f2f12',
          950: '#071a09',
        },
        earth: {
          50:  '#fdf8f0',
          100: '#f8edda',
          200: '#f0d9b0',
          300: '#e5c07d',
          400: '#d8a04a',
          500: '#c8862a',
          600: '#a66b1f',
          700: '#85521a',
          800: '#6b4019',
          900: '#573317',
        },
      },
      fontFamily: {
        display: ['"Playfair Display"', 'Georgia', 'serif'],
        body:    ['"Inter"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
