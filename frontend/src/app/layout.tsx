import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/lib/app-context";
import Header from "@/components/header";

export const metadata: Metadata = {
  title: "Energy Usage Forecasting",
  description: "Hourly electricity usage forecasts and load optimization.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        <AppProvider>
          <Header />
          {children}
        </AppProvider>
      </body>
    </html>
  );
}
