"use client"

import { useState, useEffect, useCallback } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  FileVideo,
  Clock,
  Settings,
  User,
  LogOut,
  BarChart3,
  HelpCircle,
  Search,
  Play,
  FileText,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  ChevronUp,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"

interface Video {
  name: string
  created_at: string
  has_summary: boolean
  summary_file?: string
}

interface Timestamp {
  start_time: string
  end_time: string
  text: string
}

interface VideoTimestampCollapsibleProps {
  videoName: string
  timestamps: Timestamp[]
}

function VideoTimestampCollapsible({ videoName, timestamps }: VideoTimestampCollapsibleProps) {
  const [isOpen, setIsOpen] = useState(false)

  return (
    <Collapsible open={isOpen} onOpenChange={setIsOpen}>
      <CollapsibleTrigger asChild>
        <Button
          variant="ghost"
          className="w-full justify-between p-4 h-auto hover:bg-purple-50 dark:hover:bg-purple-950/30"
        >
          <div className="flex items-center gap-2">
            <FileVideo className="h-5 w-5 text-purple-600 dark:text-purple-400" />
            <h3 className="font-medium text-purple-700 dark:text-purple-300">{videoName}</h3>
            <Badge variant="outline" className="ml-2">
              {timestamps.length} timestamp{timestamps.length !== 1 ? 's' : ''}
            </Badge>
          </div>
          {isOpen ? (
            <ChevronUp className="h-4 w-4 text-purple-600 dark:text-purple-400" />
          ) : (
            <ChevronDown className="h-4 w-4 text-purple-600 dark:text-purple-400" />
          )}
        </Button>
      </CollapsibleTrigger>
      <CollapsibleContent className="space-y-2 mt-2 ml-7">
        {timestamps.map((timestamp, index) => {
          // Calculate duration
          const [startM, startS] = timestamp.start_time.split(':').map(Number)
          const [endM, endS] = timestamp.end_time.split(':').map(Number)
          const startSeconds = startM * 60 + startS
          const endSeconds = endM * 60 + endS
          const durationSeconds = endSeconds - startSeconds
          const durationMinutes = Math.floor(durationSeconds / 60)
          const durationSecs = durationSeconds % 60
          const durationText = durationMinutes > 0 
            ? `${durationMinutes}:${durationSecs.toString().padStart(2, '0')}`
            : `00:${durationSecs.toString().padStart(2, '0')}`
          
          return (
            <div
              key={index}
              className="flex items-start gap-3 rounded-md border border-purple-100 p-3 hover:bg-purple-50 dark:border-purple-900/50 dark:hover:bg-purple-950/30"
            >
              <Badge
                variant="outline"
                className="h-6 shrink-0 border-purple-200 text-purple-700 dark:border-purple-800 dark:text-purple-400 whitespace-nowrap"
              >
                {timestamp.start_time} - {timestamp.end_time}
              </Badge>
              <div className="flex-1 min-w-0">
                <p className="text-sm text-gray-700 dark:text-gray-300">{timestamp.text}</p>
                <p className="text-xs text-muted-foreground mt-1">Duration: {durationText}</p>
              </div>
            </div>
          )
        })}
      </CollapsibleContent>
    </Collapsible>
  )
}

export default function SearchPage() {
  const router = useRouter()
  const [searchQuery, setSearchQuery] = useState("")
  const [videos, setVideos] = useState<Video[]>([])
  const [videoSummaries, setVideoSummaries] = useState<Record<string, string>>({})
  const [videoTimestamps, setVideoTimestamps] = useState<Record<string, Array<{start_time: string, end_time: string, text: string}>>>({})
  const [loading, setLoading] = useState(false)
  const [filteredVideos, setFilteredVideos] = useState<Video[]>([])

  // Function to parse timestamp summary text
  const parseTimestampSummary = (text: string): Array<{start_time: string, end_time: string, text: string}> => {
    const timestamps: Array<{start_time: string, end_time: string, text: string}> = []
    
    // Look for "Matching Audio Segments:" section
    const segmentsSection = text.split("Matching Audio Segments:")[1]
    if (!segmentsSection) return timestamps
    
    // Split by "Segment" markers
    const segmentMatches = segmentsSection.split(/Segment \d+:/g).slice(1) // Skip first empty match
    
    for (const segment of segmentMatches) {
      // Extract timestamp: [MM:SS - MM:SS]
      const timestampMatch = segment.match(/Timestamp: \[(\d{2}:\d{2}) - (\d{2}:\d{2})\]/)
      if (!timestampMatch) continue
      
      const start_time = timestampMatch[1]
      const end_time = timestampMatch[2]
      
      // Extract Original Text
      const textMatch = segment.match(/Original Text: (.+?)(?:\n|Summary Sentence:|$)/s)
      const text = textMatch ? textMatch[1].trim() : ""
      
      if (start_time && end_time && text) {
        timestamps.push({ start_time, end_time, text })
      }
    }
    
    return timestamps
  }

  const fetchVideos = useCallback(async () => {
    setLoading(true)
    try {
      const token = localStorage.getItem('token')
      const response = await fetch("http://localhost:5000/api/videos", {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      })
      if (response.ok) {
        const data = await response.json()
        setVideos(data.videos || [])
        setFilteredVideos(data.videos || [])
        
        // Fetch summaries and timestamps for all videos
        const summaries: Record<string, string> = {}
        const timestamps: Record<string, Array<{start_time: string, end_time: string, text: string}>> = {}
        
        for (const video of data.videos || []) {
          try {
            // Fetch regular summary
            const summaryResponse = await fetch(`http://localhost:5000/api/summary-content/${encodeURIComponent(video.name)}`, {
              headers: token ? { 'Authorization': `Bearer ${token}` } : {},
            })
            if (summaryResponse.ok) {
              const summaryData = await summaryResponse.json()
              summaries[video.name] = summaryData.summary_text || ""
            }
            
            // Fetch timestamp summary
            const timestampResponse = await fetch(`http://localhost:5000/api/summary-content/${encodeURIComponent(video.name)}?include_timestamps=true`, {
              headers: token ? { 'Authorization': `Bearer ${token}` } : {},
            })
            if (timestampResponse.ok) {
              const timestampData = await timestampResponse.json()
              const timestampText = timestampData.summary_text || ""
              
              // Parse timestamp summary to extract segments
              if (timestampText) {
                const parsedTimestamps = parseTimestampSummary(timestampText)
                if (parsedTimestamps.length > 0) {
                  timestamps[video.name] = parsedTimestamps
                }
              }
            }
          } catch (error) {
            console.error(`Error fetching data for ${video.name}:`, error)
          }
        }
        setVideoSummaries(summaries)
        setVideoTimestamps(timestamps)
      }
    } catch (error) {
      console.error("Error fetching videos:", error)
    } finally {
      setLoading(false)
    }
  }, [])

  // Load videos on mount
  useEffect(() => {
    fetchVideos()
  }, [fetchVideos])

  // Filter videos based on search query
  useEffect(() => {
    if (!searchQuery.trim()) {
      setFilteredVideos(videos)
      return
    }

    const query = searchQuery.toLowerCase()
    const filtered = videos.filter((video) => {
      const nameMatch = video.name.toLowerCase().includes(query)
      const summaryMatch = videoSummaries[video.name]?.toLowerCase().includes(query)
      return nameMatch || summaryMatch
    })
    setFilteredVideos(filtered)
  }, [searchQuery, videos, videoSummaries])

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <div className="hidden w-64 flex-col bg-white/80 backdrop-blur-sm border-r border-purple-100 p-4 md:flex dark:bg-black/50 dark:border-purple-900/50">
        <div className="flex items-center gap-2 px-2 py-4">
          <FileVideo className="h-6 w-6 text-purple-600 dark:text-purple-400" />
          <h1 className="text-xl font-bold text-purple-800 dark:text-purple-300">ConciseClip</h1>
        </div>
        <nav className="mt-8 flex flex-col gap-2">
          <Button
            variant="ghost"
            className="justify-start text-purple-700 hover:text-purple-800 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
            asChild
          >
            <Link href="/dashboard">
              <BarChart3 className="mr-2 h-5 w-5" />
              Dashboard
            </Link>
          </Button>
          <Button
            variant="ghost"
            className="justify-start bg-purple-100 text-purple-800 dark:bg-purple-900/50 dark:text-purple-300"
            asChild
          >
            <Link href="/search">
              <Search className="mr-2 h-5 w-5" />
              Search Videos
            </Link>
          </Button>
          <Button
            variant="ghost"
            className="justify-start text-purple-700 hover:text-purple-800 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
            asChild
          >
            <Link href="/quiz">
              <HelpCircle className="mr-2 h-5 w-5" />
              Quiz Generator
            </Link>
          </Button>
          <Button
            variant="ghost"
            className="justify-start text-purple-700 hover:text-purple-800 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
            asChild
          >
            <Link href="/profile">
              <User className="mr-2 h-5 w-5" />
              Profile
            </Link>
          </Button>
        </nav>
        <div className="mt-auto">
          <Button variant="ghost" className="w-full justify-start text-red-500">
            <LogOut className="mr-2 h-5 w-5" />
            Logout
          </Button>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 overflow-auto">
        <header className="border-b border-purple-100 bg-white/80 backdrop-blur-sm p-4 dark:bg-black/50 dark:border-purple-900/50">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" asChild className="md:hidden">
                <Link href="/dashboard">
                  <ChevronLeft className="h-4 w-4" />
                </Link>
              </Button>
              <h1 className="text-xl font-bold md:text-2xl text-purple-800 dark:text-purple-300">Search Videos</h1>
            </div>
            <div className="flex items-center gap-4">
              <Badge
                variant="outline"
                className="hidden md:inline-flex border-purple-200 text-purple-700 dark:border-purple-800 dark:text-purple-400"
              >
                User
              </Badge>
              <Avatar className="bg-white">
                <AvatarImage src="/user.logo.png" alt="User" />
                <AvatarFallback className="bg-white text-purple-800 dark:bg-white dark:text-purple-300">
                  JD
                </AvatarFallback>
              </Avatar>
            </div>
          </div>
        </header>

        <main className="container mx-auto p-4 md:p-6">
          <div className="mb-6">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search for topics, keywords, or concepts..."
                  className="pl-10 h-12 bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <Button 
                className="h-12 bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                onClick={() => {
                  // The search is already handled by the useEffect that filters videos based on searchQuery
                  // This button can trigger a search or just be visual
                }}
              >
                Search
              </Button>
            </div>
          </div>

          <Tabs defaultValue="videos">
            <TabsList className="bg-purple-100 dark:bg-purple-900/50">
              <TabsTrigger value="videos" className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950">
                Videos
              </TabsTrigger>
              <TabsTrigger
                value="summaries"
                className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
              >
                Summaries
              </TabsTrigger>
              <TabsTrigger
                value="timestamps"
                className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
              >
                Timestamps
              </TabsTrigger>
            </TabsList>

            <TabsContent value="videos" className="mt-6">
              {loading ? (
                <div className="text-center py-8 text-muted-foreground">Loading videos...</div>
              ) : filteredVideos.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  {searchQuery ? "No videos found matching your search." : "No videos available."}
                </div>
              ) : (
              <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                  {filteredVideos.map((video) => {
                    const createdDate = new Date(video.created_at)
                    const now = new Date()
                    const diffTime = Math.abs(now.getTime() - createdDate.getTime())
                    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
                    const dateText = diffDays === 1 ? "1 day ago" : `${diffDays} days ago`
                    
                    return (
                  <Card
                        key={video.name}
                    className="overflow-hidden bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50"
                  >
                        <div className="relative aspect-video w-full overflow-hidden bg-purple-100 dark:bg-purple-900 flex items-center justify-center">
                          <FileVideo className="h-16 w-16 text-purple-600 dark:text-purple-400" />
                    </div>
                    <CardHeader className="p-4">
                          <CardTitle className="text-lg line-clamp-2 text-purple-700 dark:text-purple-300">{video.name}</CardTitle>
                          <CardDescription>{dateText}</CardDescription>
                    </CardHeader>
                    <CardFooter className="p-4 pt-0 flex justify-between">
                        <Button
                          variant="ghost"
                          size="sm"
                            className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                            asChild
                        >
                            <Link href={`/quiz?video=${encodeURIComponent(video.name)}`}>
                              <HelpCircle className="mr-2 h-4 w-4" />
                              Quiz
                            </Link>
                        </Button>
                          {video.has_summary && (
                        <Button
                          variant="ghost"
                          size="sm"
                              className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                              onClick={() => {
                                router.push(`/dashboard?video=${encodeURIComponent(video.name)}&tab=summary`)
                              }}
                        >
                              <FileText className="mr-2 h-4 w-4" />
                              View
                        </Button>
                          )}
                    </CardFooter>
                  </Card>
                    )
                  })}
              </div>
              )}

              <div className="mt-6 flex items-center justify-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                >
                  <ChevronLeft className="mr-2 h-4 w-4" />
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                >
                  1
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                >
                  2
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                >
                  3
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                >
                  Next
                  <ChevronRight className="ml-2 h-4 w-4" />
                </Button>
              </div>
            </TabsContent>

            <TabsContent value="summaries" className="mt-6">
              {loading ? (
                <div className="text-center py-8 text-muted-foreground">Loading summaries...</div>
              ) : filteredVideos.filter((video) => videoSummaries[video.name] && video.has_summary).length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  {searchQuery ? "No summaries found matching your search." : "No summaries available."}
                </div>
              ) : (
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {filteredVideos
                    .filter((video) => videoSummaries[video.name] && video.has_summary)
                    .map((video) => {
                      const createdDate = new Date(video.created_at)
                      const now = new Date()
                      const diffTime = Math.abs(now.getTime() - createdDate.getTime())
                      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
                      const dateText = diffDays === 1 ? "1 day ago" : `${diffDays} days ago`
                      
                      return (
                  <Card
                          key={video.name}
                          className="overflow-hidden bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50"
                  >
                          <CardHeader className="p-4">
                            <CardTitle className="text-lg line-clamp-2 text-purple-700 dark:text-purple-300">{video.name}</CardTitle>
                            <CardDescription>{dateText}</CardDescription>
                    </CardHeader>
                          <CardContent className="p-4 pt-0">
                            {videoSummaries[video.name] && (
                              <div className="max-h-48 overflow-auto p-3 bg-gray-50 dark:bg-gray-900 rounded-md text-sm whitespace-pre-wrap">
                                {videoSummaries[video.name]}
                      </div>
                            )}
                    </CardContent>
                          <CardFooter className="p-4 pt-0 flex justify-between">
                      <Button
                              variant="ghost"
                        size="sm"
                              className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                              asChild
                            >
                              <Link href={`/quiz?video=${encodeURIComponent(video.name)}`}>
                                <HelpCircle className="mr-2 h-4 w-4" />
                                Quiz
                              </Link>
                      </Button>
                      <Button
                              variant="ghost"
                        size="sm"
                              className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                              onClick={() => {
                                router.push(`/dashboard?video=${encodeURIComponent(video.name)}&tab=summary`)
                              }}
                      >
                              <FileText className="mr-2 h-4 w-4" />
                              View
                      </Button>
                    </CardFooter>
                  </Card>
                      )
                    })}
              </div>
              )}
            </TabsContent>

            <TabsContent value="timestamps" className="mt-6">
              <Card className="bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
                <CardHeader>
                  <CardTitle className="text-purple-700 dark:text-purple-300">
                    Video Timestamps
                  </CardTitle>
                  <CardDescription>
                    {loading 
                      ? "Loading timestamps..." 
                      : `${Object.keys(videoTimestamps).length} video(s) with timestamps available`}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {loading ? (
                    <div className="text-center py-8 text-muted-foreground">Loading timestamps...</div>
                  ) : Object.keys(videoTimestamps).length === 0 ? (
                    <div className="text-center py-8 text-muted-foreground">
                      <Clock className="mx-auto h-12 w-12 mb-4 opacity-50" />
                      <p>No timestamps available. Process a video with timestamps enabled to see them here.</p>
                        </div>
                  ) : (
                    <div className="space-y-4">
                      {filteredVideos
                        .filter((video) => videoTimestamps[video.name] && videoTimestamps[video.name].length > 0)
                        .map((video) => (
                          <VideoTimestampCollapsible
                            key={video.name}
                            videoName={video.name}
                            timestamps={videoTimestamps[video.name]}
                          />
                          ))}
                        </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </main>
      </div>
    </div>
  )
}
