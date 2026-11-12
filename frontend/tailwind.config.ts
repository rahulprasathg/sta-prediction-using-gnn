import type { Config } from "tailwindcss";
const config: Config = { content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./components/**/*.{js,ts,jsx,tsx,mdx}"], theme: { extend: { colors: { ink: "#07111f", panel: "#0d1b2c", line: "#1d3147", cyan: "#54d6e8", blue: "#6b8cff" } } }, plugins: [] };
export default config;
