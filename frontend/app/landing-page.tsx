"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { 
  Sparkles, 
  Video, 
  Mic2, 
  Wand2, 
  Clock, 
  Zap, 
  CheckCircle2,
  ArrowRight,
  Play,
  Cpu,
  Languages,
  Palette
} from "lucide-react";
import Head from "next/head";

export default function LandingPage() {
  const structuredData = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": "AutoDemo",
    "applicationCategory": "VideoApplication",
    "operatingSystem": "Web",
    "offers": {
      "@type": "Offer",
      "price": "0",
      "priceCurrency": "USD"
    },
    "description": "AI-powered tool that automatically generates polished demo videos from screen recordings with narration, voiceover, and captions.",
    "featureList": [
      "Smart Video Analysis",
      "Automatic Narration Generation",
      "Professional Voiceover",
      "Synchronized Captions",
      "Custom Branding",
      "Fast Processing"
    ]
  };

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData) }}
      />
      <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative overflow-hidden py-20 md:py-32">
        {/* Animated Background Elements */}
        <div className="absolute inset-0 -z-10">
          <div className="absolute top-20 left-10 w-72 h-72 bg-purple-500/10 rounded-full blur-3xl animate-float-slow"></div>
          <div className="absolute bottom-20 right-10 w-96 h-96 bg-blue-500/10 rounded-full blur-3xl animate-float-slower"></div>
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-gradient-to-r from-purple-500/5 to-blue-500/5 rounded-full blur-3xl"></div>
        </div>

        <div className="container mx-auto px-6">
          <div className="max-w-4xl mx-auto text-center space-y-8 animate-fade-in">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/5 border border-white/10 backdrop-blur-sm">
              <Sparkles className="w-4 h-4 text-purple-400" />
              <span className="text-sm text-muted-foreground">AI-Powered Demo Video Generation</span>
            </div>

            <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight">
              Turn Screen Recordings Into
              <span className="block mt-2 bg-gradient-to-r from-purple-400 via-blue-400 to-cyan-400 bg-clip-text text-transparent">
                Polished Demo Videos
              </span>
            </h1>

            <p className="text-xl md:text-2xl text-muted-foreground max-w-3xl mx-auto leading-relaxed">
              AutoDemo uses AI to analyze your screen recordings, generate natural narration, 
              add professional voiceovers, and create stunning demo videos—automatically.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center pt-4">
              <Button asChild size="lg" className="text-lg px-8 py-6 bg-white text-black hover:bg-white/90 group">
                <Link href="/create" className="flex items-center gap-2">
                  Create Your First Demo
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline" className="text-lg px-8 py-6 border-white/20 hover:bg-white/5">
                <Link href="#how-it-works" className="flex items-center gap-2">
                  <Play className="w-5 h-5" />
                  See How It Works
                </Link>
              </Button>
            </div>

            <div className="flex items-center justify-center gap-6 pt-8 text-sm text-muted-foreground">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-green-400" />
                <span>No credit card required</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-green-400" />
                <span>Free to try</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 relative">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16 animate-fade-in">
            <h2 className="text-3xl md:text-5xl font-bold mb-4">
              Everything You Need to Create
              <span className="block mt-2 text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-blue-400">
                Professional Demo Videos
              </span>
            </h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Powered by cutting-edge AI, AutoDemo handles every step of the demo creation process.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6 max-w-7xl mx-auto">
            <Card className="group hover:border-purple-500/50 transition-all duration-300 animate-fade-in [animation-delay:100ms]">
              <CardContent className="p-6 space-y-4">
                <div className="w-12 h-12 rounded-lg bg-purple-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Video className="w-6 h-6 text-purple-400" />
                </div>
                <h3 className="text-xl font-semibold">Smart Video Analysis</h3>
                <p className="text-muted-foreground">
                  AI analyzes your screen recording to understand context, detect UI elements, and identify key actions.
                </p>
              </CardContent>
            </Card>

            <Card className="group hover:border-blue-500/50 transition-all duration-300 animate-fade-in [animation-delay:200ms]">
              <CardContent className="p-6 space-y-4">
                <div className="w-12 h-12 rounded-lg bg-blue-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Wand2 className="w-6 h-6 text-blue-400" />
                </div>
                <h3 className="text-xl font-semibold">Auto Narration</h3>
                <p className="text-muted-foreground">
                  Generates natural, engaging narration that explains what's happening in your demo step-by-step.
                </p>
              </CardContent>
            </Card>

            <Card className="group hover:border-cyan-500/50 transition-all duration-300 animate-fade-in [animation-delay:300ms]">
              <CardContent className="p-6 space-y-4">
                <div className="w-12 h-12 rounded-lg bg-cyan-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Mic2 className="w-6 h-6 text-cyan-400" />
                </div>
                <h3 className="text-xl font-semibold">Professional Voiceover</h3>
                <p className="text-muted-foreground">
                  Choose from multiple high-quality AI voices to add professional voiceover to your demos.
                </p>
              </CardContent>
            </Card>

            <Card className="group hover:border-green-500/50 transition-all duration-300 animate-fade-in [animation-delay:400ms]">
              <CardContent className="p-6 space-y-4">
                <div className="w-12 h-12 rounded-lg bg-green-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Clock className="w-6 h-6 text-green-400" />
                </div>
                <h3 className="text-xl font-semibold">Perfect Timing</h3>
                <p className="text-muted-foreground">
                  Automatically syncs voiceover with video and generates perfectly timed captions.
                </p>
              </CardContent>
            </Card>

            <Card className="group hover:border-yellow-500/50 transition-all duration-300 animate-fade-in [animation-delay:500ms]">
              <CardContent className="p-6 space-y-4">
                <div className="w-12 h-12 rounded-lg bg-yellow-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Palette className="w-6 h-6 text-yellow-400" />
                </div>
                <h3 className="text-xl font-semibold">Custom Branding</h3>
                <p className="text-muted-foreground">
                  Automatically detects your brand colors and logo to create intros that match your identity.
                </p>
              </CardContent>
            </Card>

            <Card className="group hover:border-red-500/50 transition-all duration-300 animate-fade-in [animation-delay:600ms]">
              <CardContent className="p-6 space-y-4">
                <div className="w-12 h-12 rounded-lg bg-red-500/10 flex items-center justify-center group-hover:scale-110 transition-transform">
                  <Zap className="w-6 h-6 text-red-400" />
                </div>
                <h3 className="text-xl font-semibold">Lightning Fast</h3>
                <p className="text-muted-foreground">
                  Process videos in minutes, not hours. Get your polished demo ready to share immediately.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className="py-20 relative">
        <div className="absolute inset-0 -z-10">
          <div className="absolute top-1/2 left-1/4 w-96 h-96 bg-purple-500/5 rounded-full blur-3xl"></div>
        </div>

        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-5xl font-bold mb-4">
              From Recording to
              <span className="block mt-2 text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-cyan-400">
                Professional Demo in Minutes
              </span>
            </h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Four simple steps to create studio-quality demo videos
            </p>
          </div>

          <div className="max-w-4xl mx-auto space-y-8">
            {[
              {
                step: "01",
                title: "Record or Upload",
                description: "Record your screen directly in the browser or upload an existing video file. No special software needed.",
                icon: Video,
                iconBg: "bg-purple-500/10",
                iconColor: "text-purple-400"
              },
              {
                step: "02",
                title: "AI Analysis",
                description: "Our AI analyzes your video, understands the flow, detects your brand, and identifies key moments.",
                icon: Cpu,
                iconBg: "bg-blue-500/10",
                iconColor: "text-blue-400"
              },
              {
                step: "03",
                title: "Generate Narration",
                description: "AI writes natural, engaging narration and converts it to professional voiceover with your choice of voice.",
                icon: Languages,
                iconBg: "bg-cyan-500/10",
                iconColor: "text-cyan-400"
              },
              {
                step: "04",
                title: "Polish & Export",
                description: "Add branded intro, sync captions, and export your polished demo ready to share with the world.",
                icon: Sparkles,
                iconBg: "bg-green-500/10",
                iconColor: "text-green-400"
              }
            ].map((item, i) => (
              <Card key={i} className="group hover:border-purple-500/50 transition-all duration-300 animate-fade-in" style={{animationDelay: `${i * 100}ms`}}>
                <CardContent className="p-8">
                  <div className="flex items-start gap-6">
                    <div className="flex-shrink-0">
                      <div className={`w-16 h-16 rounded-xl ${item.iconBg} flex items-center justify-center group-hover:scale-110 transition-transform`}>
                        <item.icon className={`w-8 h-8 ${item.iconColor}`} />
                      </div>
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-4 mb-3">
                        <span className="text-4xl font-bold text-white/20">{item.step}</span>
                        <h3 className="text-2xl font-semibold">{item.title}</h3>
                      </div>
                      <p className="text-lg text-muted-foreground">{item.description}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Use Cases Section */}
      <section className="py-20">
        <div className="container mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-5xl font-bold mb-4">
              Perfect For Every Team
            </h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              From startups to enterprises, AutoDemo helps teams create better demos faster
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 max-w-7xl mx-auto">
            {[
              {
                title: "Product Marketing",
                description: "Create compelling product demos for landing pages, social media, and campaigns.",
                emoji: "🚀"
              },
              {
                title: "Sales Teams",
                description: "Produce customized demo videos for prospects and close deals faster.",
                emoji: "💼"
              },
              {
                title: "Customer Success",
                description: "Build onboarding videos and tutorials to help users get started quickly.",
                emoji: "🎓"
              },
              {
                title: "Developer Relations",
                description: "Document APIs and SDKs with clear, narrated walkthroughs.",
                emoji: "👨‍💻"
              }
            ].map((useCase, i) => (
              <Card key={i} className="group hover:border-white/20 transition-all duration-300 hover:scale-105 animate-fade-in" style={{animationDelay: `${i * 100}ms`}}>
                <CardContent className="p-6 space-y-4 text-center">
                  <div className="text-5xl mb-2">{useCase.emoji}</div>
                  <h3 className="text-xl font-semibold">{useCase.title}</h3>
                  <p className="text-muted-foreground">{useCase.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 relative overflow-hidden">
        <div className="absolute inset-0 -z-10">
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[400px] bg-gradient-to-r from-purple-500/20 via-blue-500/20 to-cyan-500/20 rounded-full blur-3xl animate-pulse"></div>
        </div>

        <div className="container mx-auto px-6">
          <Card className="max-w-4xl mx-auto border-white/10 bg-gradient-to-br from-white/5 to-white/0 backdrop-blur-xl">
            <CardContent className="p-12 text-center space-y-6">
              <h2 className="text-3xl md:text-5xl font-bold">
                Ready to Create Amazing Demos?
              </h2>
              <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
                Join teams creating professional demo videos in minutes, not hours.
              </p>
              <div className="flex flex-col sm:flex-row gap-4 justify-center items-center pt-4">
                <Button asChild size="lg" className="text-lg px-8 py-6 bg-white text-black hover:bg-white/90 group">
                  <Link href="/create" className="flex items-center gap-2">
                    Start Creating Now
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Stats Section */}
      <section className="py-20 border-t border-white/10">
        <div className="container mx-auto px-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 max-w-5xl mx-auto">
            {[
              { value: "10x", label: "Faster than manual editing" },
              { value: "5+", label: "Professional voices" },
              { value: "100%", label: "Automatic captions" },
              { value: "<5min", label: "Average processing time" }
            ].map((stat, i) => (
              <div key={i} className="text-center space-y-2 animate-fade-in" style={{animationDelay: `${i * 100}ms`}}>
                <div className="text-4xl md:text-5xl font-bold bg-gradient-to-r from-purple-400 to-cyan-400 bg-clip-text text-transparent">
                  {stat.value}
                </div>
                <div className="text-sm text-muted-foreground">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>
      </div>
    </>
  );
}
