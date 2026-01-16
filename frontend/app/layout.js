import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ variable: "--font-inter", subsets: ["latin"], display: "swap" });

export const metadata = {
    title: "Pratidwandhi - Real-time Exercise Analysis",
    description: "AI-powered exercise tracking with real-time pose detection and analytics",
    manifest: "/manifest.json",
    appleWebApp: {
        capable: true,
        statusBarStyle: "black-translucent",
        title: "Pratidwandhi"
    },
    icons: {
        icon: [
            {
                url: "/icon-192.png",
                sizes: "192x192",
                type: "image/png"
            }, {
                url: "/icon-512.png",
                sizes: "512x512",
                type: "image/png"
            },
        ],
        apple: [
            {
                url: "/icon-192.png",
                sizes: "192x192",
                type: "image/png"
            },
        ]
    }
};

export const viewport = {
    themeColor: "#00d4ff",
    width: "device-width",
    initialScale: 1,
    maximumScale: 1,
    userScalable: false
};

import Navbar from '@/components/Navbar';

export default function RootLayout({ children }) {
    return (
        <html lang="en">
            <head>
                <meta name="application-name" content="Pratidwandhi" />
                <meta name="apple-mobile-web-app-capable" content="yes" />
                <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
                <meta name="apple-mobile-web-app-title" content="Pratidwandhi" />
                <meta name="mobile-web-app-capable" content="yes" />
                <meta name="msapplication-TileColor" content="#0a0f1a" />
                <link rel="apple-touch-icon" href="/icon-192.png" />
            </head>
            <body className={inter.variable}>
                <div id="app-root">
                    {children}
                </div>
                <Navbar />
            </body>
        </html>
    );
}
