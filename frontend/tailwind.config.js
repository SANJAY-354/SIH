/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          navy: "#162B4D",
          dark: "#0D2347",
          cardDark: "#1B3252",
          accentGreen: "#BAF7A5",
          accentGreenText: "#14532D",
          lightBg: "#F4F6F9",
          inputBg: "#F1F5F9",
          borderSlate: "#E2E8F0",
          riskPeach: "#FEF2F2",
          riskRed: "#EF4444",
        }
      }
    },
  },
  plugins: [],
}
