import type React from "react"
import { Inter } from "next/font/google"
import "./globals.css"
import { ThemeProvider } from "@/components/theme-provider"
import { Background } from "@/components/ui/background"

const inter = Inter({ subsets: ["latin"] })

export const metadata = {
  title: "ConciseClip - AI Video Summarizer",
  description: "Upload your lecture videos or paste YouTube links to get instant AI-powered summaries",
    generator: 'v0.app'
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={inter.className}>
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
          <Background />
          {children}
        </ThemeProvider>
      </body>
    </html>
  )
}
