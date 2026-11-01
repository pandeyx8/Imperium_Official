import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Placement Excel Analyzer | University Placement Intelligence",
  description:
    "Production-grade Placement Excel Analyzer. Deterministic placement calculation engine with AI-grounded insights and institutional reporting.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `
              (function () {
                var theme = localStorage.getItem("placement_theme_v2");
                document.documentElement.classList.toggle("dark", theme === "dark");
              })();
            `,
          }}
        />
      </head>
      <body className="min-h-screen bg-white text-slate-900 antialiased selection:bg-blue-600 selection:text-white dark:bg-slate-950 dark:text-slate-100">
        {children}
      </body>
    </html>
  );
}
