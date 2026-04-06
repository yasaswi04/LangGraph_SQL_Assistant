/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'chat-bg': '#343541',
        'chat-sidebar': '#202123',
        'chat-hover': '#2A2B32',
        'chat-border': '#4D4D4F',
        'chat-text': '#ECECF1',
        'chat-text-secondary': '#8E8EA0',
        'chat-accent': '#10A37F',
        'chat-user': '#343541',
        'chat-assistant': '#444654',
      }
    },
  },
  plugins: [],
}
