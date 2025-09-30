import './globals.css'
import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import { Header } from '@/components/Header'
import { ThemeProvider } from '@/components/theme-provider'
import { Footer } from '@/components/Footer'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'AutoDemo - AI-Powered Demo Video Generator | Create Professional Videos in Minutes',
  description: 'Turn screen recordings into polished demo videos automatically with AI. AutoDemo analyzes your video, generates narration, adds professional voiceover, and creates stunning demos with captions—all in minutes.',
  keywords: 'demo video, screen recording, AI video editing, automatic captions, voiceover, video narration, product demo, demo maker, video generator',
  authors: [{ name: 'AutoDemo' }],
  icons: {
    icon: [
      { url: '/icon-192.png', sizes: '192x192', type: 'image/png' },
      { url: '/icon-512.png', sizes: '512x512', type: 'image/png' },
    ],
    apple: [
      { url: '/apple-icon.png', sizes: '180x180', type: 'image/png' },
    ],
    shortcut: '/favicon.ico',
  },
  openGraph: {
    title: 'AutoDemo - AI-Powered Demo Video Generator',
    description: 'Turn screen recordings into polished demo videos automatically with AI',
    type: 'website',
    locale: 'en_US',
    images: [
      {
        url: '/icon-512.png',
        width: 512,
        height: 512,
        alt: 'AutoDemo Logo',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'AutoDemo - AI-Powered Demo Video Generator',
    description: 'Turn screen recordings into polished demo videos automatically with AI',
    images: ['/icon-512.png'],
  },
  robots: 'index, follow',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.className} bg-background text-foreground min-h-screen flex flex-col`}>
            <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
          <Header />
          <main className="flex-grow">{children}</main>
          <Footer />
        </ThemeProvider>
      </body>
    </html>
  )
}
