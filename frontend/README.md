# AutoDemo Frontend (Next.js)

Modern, dark-themed landing page and application for AutoDemo - an AI-powered demo video generator.

## Features

- 🎨 **Modern Landing Page**: Marketing-focused homepage with SEO optimization
- 🎬 **Demo Creator**: Full-featured video recording and processing interface
- 📊 **History Dashboard**: View and manage all your demo videos
- 🎭 **Dark Theme**: Elegant dark UI with subtle animations
- 📱 **Responsive Design**: Mobile-first design that works on all devices
- 🚀 **SEO Optimized**: Structured data, sitemap, and meta tags for search engines

## Pages

- `/` - Landing page with product features and use cases
- `/create` - Create new demo videos (record or upload)
- `/history` - View all created demos
- `/editor/[jobId]` - Edit individual demo videos

## Development

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Create environment file:
```bash
# .env.local
NEXT_PUBLIC_API_BASE=http://localhost:8000
NEXT_PUBLIC_BASE_URL=http://localhost:3000
```

3. Run development server:
```bash
npm run dev
```

4. Open http://localhost:3000

## Build for Production

```bash
npm run build
npm start
```

## Tech Stack

- **Framework**: Next.js 13+ (App Router)
- **Styling**: Tailwind CSS with custom animations
- **UI Components**: Shadcn UI
- **Icons**: Lucide React
- **Type Safety**: TypeScript

## SEO Features

- Comprehensive meta tags (title, description, keywords)
- Open Graph and Twitter Card metadata
- Structured data (JSON-LD) for rich search results
- Sitemap generation at `/sitemap.xml`
- Robots.txt for search engine crawling
- Semantic HTML structure

## Environment Variables

- `NEXT_PUBLIC_API_BASE`: Backend API URL (default: http://localhost:8000)
- `NEXT_PUBLIC_BASE_URL`: Frontend base URL for SEO (default: http://localhost:3000)
