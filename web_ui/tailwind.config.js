/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#0F172A",
        card: "#111827",
        primary: "#4F46E5",
        success: "#10B981",
        warning: "#F59E0B",
        text: "#F8FAFC",
        secondary: "#94A3B8",
      },
      boxShadow: {
        glow: "0 0 60px rgba(79, 70, 229, 0.22)",
        card: "0 24px 80px rgba(0, 0, 0, 0.28)",
      },
    },
  },
  plugins: [],
};
