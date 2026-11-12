import type { Metadata } from "next";
import "./globals.css";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
export const metadata: Metadata = { title: "SlackSense AI | Intelligent Timing Analysis", description: "Graph-neural-network-based timing slack prediction research prototype." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body><Navbar /><main>{children}</main><Footer /></body></html>; }
