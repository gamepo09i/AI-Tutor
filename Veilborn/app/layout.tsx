import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000"),
  title: "Veilborn — The Eternal Hunt",
  description: "An open-world action RPG. Hunt monsters, claim powerful loot, level up, and challenge the Fallen Seraph.",
  icons: { icon: "/favicon.svg", shortcut: "/favicon.svg" },
  openGraph: {
    title: "Veilborn — The Eternal Hunt",
    description: "Hunt monsters. Take their power. Conquer the Shattered Realm.",
    type: "website",
    images: [{ url: "/og-veilborn.png", width: 1795, height: 941, alt: "Veilborn — The Eternal Hunt." }],
  },
  twitter: { card: "summary_large_image", title: "Veilborn — The Eternal Hunt", description: "Hunt monsters. Take their power. Conquer the Shattered Realm.", images: ["/og-veilborn.png"] },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body className={`${geistSans.variable} ${geistMono.variable}`}>{children}</body></html>;
}
