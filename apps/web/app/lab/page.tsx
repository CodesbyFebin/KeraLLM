import type { Metadata } from "next";
import LabWorkspace from "./workspace";
import "@fontsource/inter/400.css";
import "@fontsource/noto-sans-malayalam/400.css";
import "./lab.css";

export const metadata: Metadata = {
  title: "KeraLab — Malayalam data science workspace",
  description: "Private datasets, Python notebooks and exact-match competitions for Malayalam AI.",
};
export default function Page() { return <LabWorkspace />; }
