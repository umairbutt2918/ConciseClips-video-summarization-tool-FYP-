import Link from "next/link"
import { Upload, FileVideo, ChevronRight, Search, CheckCircle, Info, HelpCircle } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

export default function HomePage() {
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
          <nav className="hidden md:flex items-center gap-6">
            <Link href="/about" className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1">
              <Info className="h-4 w-4" />
              About
            </Link>
            <Link
              href="/dashboard"
              className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
            >
              <CheckCircle className="h-4 w-4" />
              Dashboard
            </Link>
            <Link
              href="/search"
              className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
            >
              <Search className="h-4 w-4" />
              Search
            </Link>
            <Link href="/help" className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1">
              <HelpCircle className="h-4 w-4" />
              Help
            </Link>
          </nav>
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/login">Log in</Link>
            </Button>
            <Button
              size="sm"
              className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
              asChild
            >
              <Link href="/signup">Sign up</Link>
            </Button>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 overflow-hidden">
        <div className="container mx-auto h-full flex flex-col md:flex-row gap-6 p-4">
          {/* Left side - Hero and Search */}
          <div className="flex-1 flex flex-col gap-6">
            <div className="flex flex-col items-center justify-center space-y-4 text-center md:items-start md:text-left">
              <h1 className="text-4xl font-bold tracking-tight sm:text-5xl bg-gradient-to-r from-purple-700 to-indigo-700 bg-clip-text text-transparent dark:from-purple-400 dark:to-indigo-400">
                Summarize any video with AI
              </h1>
              <p className="text-muted-foreground max-w-[600px]">
                Upload your lecture videos or paste YouTube links to get instant AI-powered summaries
              </p>
              <div className="flex gap-4">
                <Button
                  className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                  asChild
                >
                  <Link href="/login">Get Started</Link>
                </Button>
                <Button
                  variant="outline"
                  className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300 bg-transparent"
                  asChild
                >
                  <Link href="/about">Learn More</Link>
                </Button>
              </div>
            </div>

            {/* Search Section with Purple Background */}
            <div className="relative flex-1 min-h-[300px]">
              <div className="absolute inset-0 bg-gradient-to-br from-purple-100 via-purple-50 to-transparent rounded-xl opacity-70 dark:from-purple-950 dark:via-purple-900 dark:opacity-20"></div>
              <div className="absolute -inset-1 bg-gradient-to-br from-purple-200 to-indigo-100 rounded-xl blur-xl opacity-30 dark:from-purple-900 dark:to-indigo-900"></div>

              <Card className="relative h-full border-purple-200 bg-white/80 backdrop-blur-sm dark:bg-black/50 dark:border-purple-900">
                <CardHeader>
                  <CardTitle className="text-2xl">Search Within Summarized Videos</CardTitle>
                  <CardDescription>
                    Find specific topics, concepts, or keywords in our library of summarized videos
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Tabs defaultValue="topics">
                    <TabsList className="mb-4 bg-purple-100 dark:bg-purple-900/50">
                      <TabsTrigger
                        value="topics"
                        className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
                      >
                        Topics
                      </TabsTrigger>
                      <TabsTrigger
                        value="videos"
                        className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
                      >
                        Videos
                      </TabsTrigger>
                      <TabsTrigger
                        value="timestamps"
                        className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
                      >
                        Timestamps
                      </TabsTrigger>
                    </TabsList>

                    <TabsContent value="topics" className="space-y-4">
                      <div className="flex gap-2">
                        <div className="relative flex-1">
                          <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input
                            placeholder="Search for specific topics within summarized videos..."
                            className="pl-10 h-12 bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm"
                          />
                        </div>
                        <Button className="h-12 bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800">
                          Search
                        </Button>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <p className="text-sm text-muted-foreground mr-2">Popular topics:</p>
                        <Badge
                          variant="secondary"
                          className="cursor-pointer bg-purple-100 text-purple-800 hover:bg-purple-200 dark:bg-purple-900 dark:text-purple-100"
                        >
                          Neural Networks
                        </Badge>
                        <Badge
                          variant="secondary"
                          className="cursor-pointer bg-purple-100 text-purple-800 hover:bg-purple-200 dark:bg-purple-900 dark:text-purple-100"
                        >
                          Data Structures
                        </Badge>
                        <Badge
                          variant="secondary"
                          className="cursor-pointer bg-purple-100 text-purple-800 hover:bg-purple-200 dark:bg-purple-900 dark:text-purple-100"
                        >
                          Algorithms
                        </Badge>
                      </div>
                    </TabsContent>

                    <TabsContent value="videos" className="space-y-4">
                      <div className="flex gap-2">
                        <div className="relative flex-1">
                          <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input
                            placeholder="Search for video titles or creators..."
                            className="pl-10 h-12 bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm"
                          />
                        </div>
                        <Button className="h-12 bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800">
                          Search
                        </Button>
                      </div>
                    </TabsContent>

                    <TabsContent value="timestamps" className="space-y-4">
                      <div className="flex gap-2">
                        <div className="relative flex-1">
                          <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                          <Input
                            placeholder="Find specific moments in videos..."
                            className="pl-10 h-12 bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm"
                          />
                        </div>
                        <Button className="h-12 bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800">
                          Search
                        </Button>
                      </div>
                    </TabsContent>
                  </Tabs>
                </CardContent>
                <CardFooter className="text-sm text-muted-foreground">
                  <Link
                    href="/search"
                    className="flex items-center text-purple-700 hover:text-purple-800 hover:underline dark:text-purple-400 dark:hover:text-purple-300"
                  >
                    Advanced search options <ChevronRight className="ml-1 h-3 w-3" />
                  </Link>
                </CardFooter>
              </Card>
            </div>
          </div>

          {/* Right side - Upload options */}
          <div className="md:w-[400px] flex flex-col gap-4">
            <Card className="border-2 border-dashed border-purple-200 bg-white/80 backdrop-blur-sm dark:bg-black/50 dark:border-purple-800/50">
              <CardHeader className="pb-2">
                <CardTitle>Upload Video</CardTitle>
                <CardDescription>Upload lecture videos directly from your device</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col items-center justify-center py-6">
                <div className="rounded-full bg-purple-100 p-4 mb-3 dark:bg-purple-900/30">
                  <Upload className="h-8 w-8 text-purple-600 dark:text-purple-400" />
                </div>
                <p className="text-sm text-muted-foreground mb-3">Drag and drop your video file or click to browse</p>
                <Button className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800">
                  Select File
                </Button>
              </CardContent>
            </Card>

            <Card className="border-2 border-dashed border-purple-200 bg-white/80 backdrop-blur-sm dark:bg-black/50 dark:border-purple-800/50">
              <CardHeader className="pb-2">
                <CardTitle>YouTube Link</CardTitle>
                <CardDescription>Paste a YouTube link to an educational video</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col items-center justify-center py-6">
                <div className="rounded-full bg-purple-100 p-4 mb-3 dark:bg-purple-900/30">
                  <FileVideo className="h-8 w-8 text-purple-600 dark:text-purple-400" />
                </div>
                <div className="w-full max-w-sm mb-0">
                  <div className="flex w-full items-center space-x-2">
                    <Input
                      type="text"
                      placeholder="https://youtube.com/watch?v=..."
                      className="bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm"
                    />
                    <Button
                      type="submit"
                      className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                    >
                      Submit
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>
    </div>
  )
}
