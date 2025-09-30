"use client";

import { Plus } from "lucide-react";
import { Button } from "./ui/button";

export function NewDemoButton({ onClick }: { onClick: () => void }) {
  return (
    <div className="fixed bottom-8 right-8 z-50 animate-fade-in">
      <div className="absolute inset-0 -z-10 rounded-full bg-gradient-to-tr from-foreground/15 via-foreground/10 to-transparent blur-2xl" />
      <Button
        aria-label="New Demo"
        onClick={onClick}
        size="lg"
        className="rounded-[2rem] px-6 py-5 bg-white/5 border border-white/10 text-white backdrop-blur-md hover:bg-white/10 hover:border-white/20 shadow-lg transition"
      >
        <Plus className="mr-3 h-5 w-5" />
        New Demo
      </Button>
    </div>
  );
}
