/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#142B45",      // Полярная ночь — основной
        fjord: "#527D9B",     // Ледяной океан — вторичный
        aurora: "#A8D5E5",    // Северное сияние — акцент
        mist: "#EAF4F8",      // Арктический лёд — фон блоков
        snow: "#F7F9FA",      // Снежная вершина — основной фон
        gold: "#D6C69A",      // Звёздное золото — мелкие акценты
        glow: "#91BFAE",      // Мягкое сияние — редкий декор
        ink: "#191C1D",       // текст
        muted: "#43474D",     // вторичный текст
        line: "#C4C6CE",      // границы
      },
      fontFamily: {
        sans: ["Plus Jakarta Sans", "system-ui", "sans-serif"],
        display: ["Dela Gothic One", "sans-serif"],
        body: ["Huninn", "Plus Jakarta Sans", "sans-serif"],
      },
    },
  },
  plugins: [],
};