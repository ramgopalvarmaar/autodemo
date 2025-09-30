import Link from "next/link";
import { History, Home, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";

export function Header() {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-white/10 bg-background/95 backdrop-blur">
      <div className="container flex h-16 items-center justify-between">
        <div className="flex items-center">
          <Link href="/" className="mr-8 flex items-center space-x-2 group">
            <Sparkles className="h-5 w-5 text-purple-400 group-hover:text-purple-300 transition-colors" />
            <span className="font-bold text-lg">AutoDemo</span>
          </Link>
          <nav className="hidden md:flex items-center space-x-6 text-sm font-medium">
            <Link 
              href="/" 
              className="transition-colors hover:text-foreground text-foreground/80"
            >
              Home
            </Link>
            <Link 
              href="/create" 
              className="transition-colors hover:text-foreground text-foreground/80"
            >
              Create Demo
            </Link>
            <Link 
              href="/history" 
              className="transition-colors hover:text-foreground text-foreground/80"
            >
              History
            </Link>
          </nav>
        </div>
        <div className="flex items-center gap-4">
          <Button asChild variant="default" size="sm" className="bg-white text-black hover:bg-white/90">
            <Link href="/create">Get Started</Link>
          </Button>
        </div>
      </div>
    </header>
  );
}
