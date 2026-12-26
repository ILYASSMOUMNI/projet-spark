import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SaaS Multi-Tenant — Console analytique Big Data",
  description:
    "Tableau de bord Next.js connecté aux couches Bronze, Silver, Gold (Delta Lake) et aux analyses GraphFrames / GraphX du projet Spark-Kafka.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
