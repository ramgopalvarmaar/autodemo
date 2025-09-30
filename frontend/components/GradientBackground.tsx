"use client";

export function GradientBackground() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      {/* Base subtle radial gradient */}
      <div className="absolute inset-0 bg-[radial-gradient(1200px_800px_at_80%_-10%,hsl(var(--primary)/0.06),transparent_60%),radial-gradient(900px_700px_at_0%_120%,hsl(var(--accent)/0.06),transparent_60%)]" />

      {/* Moving soft light blobs */}
      <div className="absolute -top-24 -left-24 h-[36rem] w-[36rem] rounded-full bg-gradient-to-tr from-primary/10 via-primary/5 to-transparent blur-3xl animate-float-slow" />
      <div className="absolute bottom-[-8rem] right-[-8rem] h-[28rem] w-[28rem] rounded-full bg-gradient-to-tr from-accent/10 via-accent/5 to-transparent blur-3xl animate-float-slower" />

      {/* Subtle vignette */}
      <div className="absolute inset-0 bg-[radial-gradient(closest-side,transparent,transparent,rgba(0,0,0,0.06))]" />
    </div>
  );
}
