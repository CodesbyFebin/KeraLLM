import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "KeraLLM — മലയാളത്തിന്റെ AI", description:"Malayalam-first text, voice and creative AI workspace",
  manifest:"/manifest.json"
};
export default function RootLayout({children}:{children:React.ReactNode}) {
  return <html lang="ml"><body>{children}</body></html>;
}
