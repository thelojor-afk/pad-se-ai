import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Pad SE AI — Asisten Pribadi",
  description: "Asisten AI pribadi untuk percakapan, ide, dan produktivitas.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="id"><body>{children}</body></html>;
}
