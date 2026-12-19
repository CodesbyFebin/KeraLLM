import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "KeraLLM — മലയാളത്തിന്റെ AI", description:"Malayalam-first text, voice and creative AI workspace",
  manifest:"/manifest.json",
  metadataBase:new URL(process.env.KERALLM_SITE_URL || "https://kerallm.in"),
  openGraph:{title:"KeraLLM",description:"Malayalam-first AI — Chat, Voice, Create, Agents",images:[{url:"/kerallm-share.webp",width:1280,height:640,alt:"KeraLLM — Malayalam-first AI"}]},
  twitter:{card:"summary_large_image",images:["/kerallm-share.webp"]}
};
export default function RootLayout({children}:{children:React.ReactNode}) {
  return <html lang="ml"><body>{children}</body></html>;
}
