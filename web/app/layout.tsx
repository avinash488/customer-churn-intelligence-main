import type { Metadata } from "next";
import { AppProvider } from "@/lib/state";
import { Shell } from "@/components/Shell";
import "./globals.css";

export const metadata: Metadata = { title: "Customer Churn Intelligence" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body><AppProvider><Shell>{children}</Shell></AppProvider></body>
    </html>
  );
}
