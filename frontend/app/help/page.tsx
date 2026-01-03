import Link from "next/link"
import { FileVideo, ChevronLeft, Mail } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

export default function HelpPage() {
  return (
    <div className="flex flex-col h-screen">
      {/* Navbar */}
      <header className="border-b bg-background py-3 px-4">
        <div className="container mx-auto flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileVideo className="h-6 w-6 text-purple-600" />
            <h1 className="text-xl font-bold bg-gradient-to-r from-purple-700 to-indigo-700 bg-clip-text text-transparent dark:from-purple-400 dark:to-indigo-400">
              ConciseClips
            </h1>
          </div>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/" className="flex items-center gap-2">
              <ChevronLeft className="h-4 w-4" />
              Back
            </Link>
          </Button>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <div className="container mx-auto max-w-2xl p-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-3xl">Help & Support</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h2 className="text-xl font-semibold text-purple-700 dark:text-purple-400">Contact Us</h2>
                <p className="text-muted-foreground leading-relaxed">
                  For any queries or support, please reach out to us:
                </p>
              </div>

              <div className="flex items-center gap-3 p-4 bg-purple-50 dark:bg-purple-950/30 rounded-lg border border-purple-200 dark:border-purple-800">
                <Mail className="h-5 w-5 text-purple-600 dark:text-purple-400 flex-shrink-0" />
                <a
                  href="mailto:l217588@lhr.nu.edu.pk"
                  className="text-purple-700 dark:text-purple-400 hover:underline font-medium"
                >
                  l217588@lhr.nu.edu.pk
                </a>
              </div>

              <p className="text-sm text-muted-foreground">
                We'll get back to you as soon as possible with answers to your questions.
              </p>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}
