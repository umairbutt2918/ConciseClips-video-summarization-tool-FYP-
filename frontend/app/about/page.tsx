import Link from "next/link"
import { FileVideo, ChevronLeft } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"

export default function AboutPage() {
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
              <CardTitle className="text-3xl">About ConciseClips</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h2 className="text-xl font-semibold text-purple-700 dark:text-purple-400">FYP Project</h2>
                <p className="text-muted-foreground leading-relaxed">FYP project made by students of FAST</p>
              </div>

              <div className="space-y-4">
                <h2 className="text-xl font-semibold text-purple-700 dark:text-purple-400">Team Members</h2>
                <ul className="space-y-2 text-muted-foreground">
                  <li className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-purple-600 dark:bg-purple-400"></span>
                    Muhammad Usman
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-purple-600 dark:bg-purple-400"></span>
                    Hassan Afzal
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full bg-purple-600 dark:bg-purple-400"></span>
                    Umair BUTT
                  </li>
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}
