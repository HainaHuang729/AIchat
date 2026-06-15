import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Local Companion AI",
  description: "A local-first AI voice companion MVP"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
