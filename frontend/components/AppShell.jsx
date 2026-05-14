"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { getModelInfo } from "@/lib/api";
import { StatusBadge, cx } from "./ui";

export default function AppShell({ children }) {
  const pathname = usePathname();
  const [model, setModel] = useState(null);

  useEffect(() => {
    getModelInfo().then(setModel).catch(() => setModel(null));
  }, []);

  const links = [
    { href: "/", label: "Upload" }
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3">
          <Link href="/" className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-md bg-slate-950 text-sm font-semibold text-white">
              AV
            </div>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-slate-950">AudioCluster VAE Studio</div>
              <div className="truncate text-xs text-slate-500">Local VAE audio clustering</div>
            </div>
          </Link>
          <nav className="hidden items-center gap-2 md:flex">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={cx(
                  "rounded-md px-3 py-2 text-sm font-medium",
                  pathname === link.href ? "bg-slate-100 text-slate-950" : "text-slate-600 hover:bg-slate-50"
                )}
              >
                {link.label}
              </Link>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <StatusBadge tone={model?.checkpoint_loaded ? "green" : "red"}>
              {model?.checkpoint_loaded ? "Checkpoint loaded" : "Checkpoint missing"}
            </StatusBadge>
            <StatusBadge tone={model?.device === "cuda" ? "cyan" : "slate"}>{model?.device || "offline"}</StatusBadge>
          </div>
        </div>
      </header>
      {children}
    </div>
  );
}
