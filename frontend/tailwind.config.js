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
        navy: {
          950: '#050B18',
          900: '#091326',
          850: '#0D1B34',
          800: '#112344',
          700: '#1B3158',
          600: '#274375',
        },
        electric: {
          400: '#60A5FA',
          500: '#3B82F6',
          600: '#2563EB',
          sky: '#38BDF8',
          cyan: '#0EA5E9',
        },
        cyber: {
          900: '#050B18',
          800: '#0D1B34',
          700: '#1B3158',
          600: '#274375',
          blue: '#2563EB',
          cyan: '#38BDF8',
          emerald: '#10B981',
          amber: '#F59E0B',
          orange: '#F97316',
          rose: '#F43F5E',
          red: '#EF4444'
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      animation: {
        'fade-in': 'fadeIn 0.25s ease-out',
        'slide-up': 'slideUp 0.28s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
