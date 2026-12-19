import type { Metadata } from "next";
import EcosystemHome from "./ecosystem-home";
import "@fontsource/inter/400.css";
import "@fontsource/inter/600.css";
import "@fontsource/noto-sans-malayalam/400.css";
import "@fontsource/anek-malayalam/600.css";
import "./ecosystem-home.css";
export const metadata: Metadata = {
 title:"KeraLLM — Malayalam-first AI ecosystem",
 description:"One KeraLLM workspace for local AI, Malayalam learning and creation, datasets, notebooks and model evaluation.",
};
export default function Page(){return <EcosystemHome/>;}
