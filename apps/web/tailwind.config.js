/** Tailwind configuration shared by the ElderEase web app. */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{ts,tsx}",
    "../../shared/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Mirrors shared/design/tokens.css so utility classes stay on-brand.
        brand: {
          DEFAULT: "#0f6d84",
          dark: "#0b5468",
          soft: "#e7f3f6",
          ink: "#0f3d4e",
        },
        ink: "#1b2a32",
        paper: "#f6f8f9",
      },
      fontFamily: {
        sans: ['"Segoe UI"', "system-ui", "-apple-system", "Roboto", "sans-serif"],
      },
      minHeight: {
        target: "50px",
      },
    },
  },
  // The project ships its own calm base styles in src/styles/global.css.
  // Preflight would duplicate and occasionally fight them, so it is disabled.
  corePlugins: {
    preflight: false,
  },
  plugins: [],
};
