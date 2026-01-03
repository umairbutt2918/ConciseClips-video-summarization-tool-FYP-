"use client"

import { useState, useEffect } from "react"
import Link from "next/link"
import {
  FileVideo,
  User,
  BarChart3,
  BookOpen,
  CheckCircle,
  HelpCircle,
  Download,
  Share2,
  Edit,
  Search,
  Award,
  AlertTriangle,
  Loader2,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Label } from "@/components/ui/label"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Slider } from "@/components/ui/slider"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Separator } from "@/components/ui/separator"
import { Badge } from "@/components/ui/badge"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Progress } from "@/components/ui/progress"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"

interface Video {
  name: string
  created_at: string
  has_summary: boolean
}

interface Question {
  id: string
  type: "mcq" | "true_false"
  question: string
  options?: string[]
}

interface QuizHistoryItem {
  quiz_id: string
  quiz_filename: string
  video_name: string
  created_at: string
  num_questions: number
  status: "solved" | "unsolved"
  latest_score?: number
}

export default function QuizPage() {
  const [selectedVideo, setSelectedVideo] = useState<string | null>(null)
  const [selectedVideoName, setSelectedVideoName] = useState<string | null>(null)
  const [summaryText, setSummaryText] = useState<string>("")
  const [videoSummaryPath, setVideoSummaryPath] = useState<string | null>(null)
  const [videos, setVideos] = useState<Video[]>([])
  const [loadingVideos, setLoadingVideos] = useState(false)
  const [loadingSummary, setLoadingSummary] = useState(false)
  const [questionCount, setQuestionCount] = useState(5)
  const [includeMultipleChoice, setIncludeMultipleChoice] = useState(true)
  const [includeTrueFalse, setIncludeTrueFalse] = useState(true)
  const [quizGenerated, setQuizGenerated] = useState(false)
  const [generatingQuiz, setGeneratingQuiz] = useState(false)
  const [activeQuizTab, setActiveQuizTab] = useState("create")
  const [quizQuestions, setQuizQuestions] = useState<Question[]>([])
  const [quizFilename, setQuizFilename] = useState<string | null>(null)
  const [quizScore, setQuizScore] = useState<number | null>(null)
  const [quizSubmitted, setQuizSubmitted] = useState(false)
  const [submittingQuiz, setSubmittingQuiz] = useState(false)
  const [quizResults, setQuizResults] = useState<any[]>([])
  const [showUnansweredWarning, setShowUnansweredWarning] = useState(false)
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [quizHistory, setQuizHistory] = useState<QuizHistoryItem[]>([])
  const [loadingHistory, setLoadingHistory] = useState(false)
  const [selectedHistoryQuiz, setSelectedHistoryQuiz] = useState<string | null>(null)
  const [quizProgress, setQuizProgress] = useState(0)
  const [quizProgressMessage, setQuizProgressMessage] = useState("")

  // Load videos on mount
  useEffect(() => {
    fetchVideos()
    fetchQuizHistory()
  }, [])

  // Load summary when video is selected
  useEffect(() => {
    if (selectedVideo) {
      fetchSummary(selectedVideo)
    }
  }, [selectedVideo])

  const fetchVideos = async () => {
    setLoadingVideos(true)
    try {
      const token = localStorage.getItem("token")
      const response = await fetch("http://localhost:5000/api/videos", {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      const data = await response.json()
      if (data.videos) {
        setVideos(data.videos)
      }
    } catch (error) {
      console.error("Error fetching videos:", error)
    } finally {
      setLoadingVideos(false)
    }
  }

  const fetchSummary = async (videoName: string) => {
    setLoadingSummary(true)
    try {
      const token = localStorage.getItem("token")
      const response = await fetch(`http://localhost:5000/api/summary-content/${encodeURIComponent(videoName)}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      const data = await response.json()
      if (data.summary_text) {
        setSummaryText(data.summary_text)
      }
      
      // Also fetch video summary path
      const videoResponse = await fetch(`http://localhost:5000/api/video-summary/${encodeURIComponent(videoName)}`)
      if (videoResponse.ok) {
        const videoData = await videoResponse.json()
        if (videoData.video_summary_path) {
          setVideoSummaryPath(videoData.video_summary_path)
        }
      }
    } catch (error) {
      console.error("Error fetching summary:", error)
      setSummaryText("")
      setVideoSummaryPath(null)
    } finally {
      setLoadingSummary(false)
    }
  }

  const fetchQuizHistory = async () => {
    setLoadingHistory(true)
    try {
      const token = localStorage.getItem('token')
      const response = await fetch("http://localhost:5000/api/quiz/history", {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      })
      const data = await response.json()
      if (data.quizzes) {
        setQuizHistory(data.quizzes)
      }
    } catch (error) {
      console.error("Error fetching quiz history:", error)
    } finally {
      setLoadingHistory(false)
    }
  }

  const handleGenerateQuiz = async () => {
    if (!selectedVideo) {
      return
    }

    setGeneratingQuiz(true)
    setQuizProgress(0)
    setQuizProgressMessage("Starting quiz generation...")
    
    try {
      // Use EventSource for Server-Sent Events (SSE)
      const token = localStorage.getItem('token')
      const response = await fetch("http://localhost:5000/api/quiz/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          video_name: selectedVideo,
          num_questions: questionCount,
          include_mcq: includeMultipleChoice,
          include_true_false: includeTrueFalse,
        }),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()
      let buffer = ""

      if (!reader) {
        throw new Error("Response body is not readable")
      }

      while (true) {
        const { done, value } = await reader.read()
        
        if (done) {
          break
        }

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split("\n")
        buffer = lines.pop() || ""

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const data = JSON.parse(line.slice(6))
              
              if (data.error) {
                alert("Failed to generate quiz: " + data.error)
                setGeneratingQuiz(false)
                return
              }
              
              if (data.progress !== undefined) {
                setQuizProgress(data.progress)
                setQuizProgressMessage(data.message || "")
              }
              
              if (data.complete && data.questions) {
                setQuizQuestions(data.questions)
                setQuizFilename(data.quiz_filename)
    setQuizGenerated(true)
    setActiveQuizTab("preview")
                setAnswers({})
                setQuizSubmitted(false)
                setQuizResults([])
                setQuizProgress(100)
                setQuizProgressMessage("Quiz generation complete!")
              }
            } catch (e) {
              console.error("Error parsing SSE data:", e)
            }
          }
        }
      }
    } catch (error) {
      console.error("Error generating quiz:", error)
      alert("Failed to generate quiz: " + (error instanceof Error ? error.message : "Unknown error"))
    } finally {
      setGeneratingQuiz(false)
      // Reset progress after a short delay
      setTimeout(() => {
        setQuizProgress(0)
        setQuizProgressMessage("")
      }, 2000)
    }
  }

  const handleSubmitQuiz = async () => {
    if (!quizFilename) {
      return
    }

    // Check if all questions are answered
    const totalQuestions = quizQuestions.length
    const answeredQuestions = Object.keys(answers).length

    if (answeredQuestions < totalQuestions) {
      setShowUnansweredWarning(true)
      return
    }

    setSubmittingQuiz(true)
    try {
      const token = localStorage.getItem('token')
      const response = await fetch("http://localhost:5000/api/quiz/submit", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          quiz_filename: quizFilename,
          answers: answers,
        }),
      })

      const data = await response.json()
      if (data.results) {
        setQuizResults(data.results)
        setQuizScore(data.score)
    setQuizSubmitted(true)
        fetchQuizHistory() // Refresh history
      } else {
        alert("Failed to submit quiz: " + (data.error || "Unknown error"))
      }
    } catch (error) {
      console.error("Error submitting quiz:", error)
      alert("Failed to submit quiz")
    } finally {
      setSubmittingQuiz(false)
    }
  }

  const handleAnswerChange = (questionId: string, value: string) => {
    setAnswers((prev) => ({
      ...prev,
      [questionId]: value,
    }))
  }

  const handleVideoSelect = (videoName: string) => {
    setSelectedVideo(videoName)
    setSelectedVideoName(videoName)
    setQuizGenerated(false)
    setQuizQuestions([])
    setAnswers({})
    setQuizSubmitted(false)
    setQuizResults([])
  }

  const handleRetakeQuiz = (quizFilename: string) => {
    // Load quiz and go to take quiz tab
    const token = localStorage.getItem("token")
    fetch(`http://localhost:5000/api/quiz/${encodeURIComponent(quizFilename)}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
      .then((res) => res.json())
      .then((data) => {
        if (data.questions) {
          setQuizQuestions(data.questions)
          setQuizFilename(quizFilename)
          setSelectedVideo(data.video_name)
          setQuizGenerated(true)
          setActiveQuizTab("take")
          setAnswers({})
          setQuizSubmitted(false)
          setQuizResults([])
        }
      })
      .catch((error) => {
        console.error("Error loading quiz:", error)
      })
  }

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
            <Link
              href="/dashboard"
              className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
            >
              <BarChart3 className="h-4 w-4" />
              Dashboard
            </Link>
            <Link
              href="/search"
              className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
            >
              <Search className="h-4 w-4" />
              Search
            </Link>
            <Link
              href="/quiz"
              className="text-sm text-purple-700 font-medium hover:text-purple-800 flex items-center gap-1 dark:text-purple-400 dark:hover:text-purple-300"
            >
              <HelpCircle className="h-4 w-4" />
              Quiz
            </Link>
            <Link
              href="/profile"
              className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
            >
              <User className="h-4 w-4" />
              Profile
            </Link>
          </nav>
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="hidden md:inline-flex">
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

      {/* Main content */}
      <main className="flex-1 overflow-hidden p-4">
        <div className="container mx-auto h-full">
          <Tabs
            defaultValue={quizGenerated ? "preview" : "create"}
            value={activeQuizTab}
            onValueChange={setActiveQuizTab}
            className="h-full flex flex-col"
          >
            <TabsList className="mb-2 bg-purple-100 dark:bg-purple-900/50">
              <TabsTrigger value="create" className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950">
                Create Quiz
              </TabsTrigger>
              <TabsTrigger
                value="preview"
                disabled={!quizGenerated}
                className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
              >
                Preview Quiz
              </TabsTrigger>
              <TabsTrigger
                value="take"
                disabled={!quizGenerated}
                className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
              >
                Take Quiz
              </TabsTrigger>
              <TabsTrigger
                value="history"
                className="data-[state=active]:bg-white dark:data-[state=active]:bg-gray-950"
              >
                History
              </TabsTrigger>
            </TabsList>

            <div className="flex-1 overflow-auto">
              <TabsContent value="create" className="h-full">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 h-full">
                  {/* Summary Selection */}
                  <Card className="h-full flex flex-col bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
                    <CardHeader className="pb-2">
                      <CardTitle className="text-purple-700 dark:text-purple-300">Select Summary</CardTitle>
                      <CardDescription>Choose a video summary to generate a quiz from</CardDescription>
                    </CardHeader>
                    <CardContent className="flex-1 overflow-auto">
                      {loadingVideos ? (
                        <div className="flex items-center justify-center py-8">
                          <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
                        </div>
                      ) : videos.length === 0 ? (
                        <div className="text-center py-8 text-muted-foreground">
                          No videos available. Process a video first.
                        </div>
                      ) : (
                      <div className="grid gap-3">
                          {videos.map((video) => (
                          <div
                              key={video.name}
                              className={`flex cursor-pointer gap-3 rounded-lg border p-3 transition-colors hover:bg-purple-50 dark:hover:bg-purple-950/30 ${selectedVideo === video.name ? "border-purple-300 bg-purple-50 dark:border-purple-700 dark:bg-purple-950/30" : "border-purple-100 dark:border-purple-900/50"}`}
                              onClick={() => handleVideoSelect(video.name)}
                          >
                              <div className="h-16 w-24 overflow-hidden rounded-md bg-purple-100 dark:bg-purple-900 flex items-center justify-center">
                                <FileVideo className="h-8 w-8 text-purple-600 dark:text-purple-400" />
                            </div>
                            <div className="flex flex-1 flex-col justify-between">
                              <div>
                                  <h3 className="font-medium">{video.name}</h3>
                                  <p className="text-sm text-muted-foreground">
                                    {new Date(video.created_at).toLocaleDateString()}
                                  </p>
                              </div>
                              <div className="flex items-center justify-between">
                                  <span className="text-xs text-muted-foreground">
                                    {video.has_summary ? "Summary available" : "No summary"}
                                  </span>
                                  {selectedVideo === video.name && (
                                  <CheckCircle className="h-4 w-4 text-purple-600 dark:text-purple-400" />
                                )}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                      )}
                      {selectedVideo && (
                        <div className="mt-4 pt-4 border-t space-y-4">
                          {videoSummaryPath && (
                            <div>
                              <Label className="mb-2 block">Video Summary:</Label>
                              <video 
                                controls 
                                className="w-full rounded-md"
                                src={`http://localhost:5000/api/download-summary/${videoSummaryPath}`}
                              >
                                Your browser does not support the video element.
                              </video>
                            </div>
                          )}
                          <div>
                            <Label className="mb-2 block">Summary Text:</Label>
                            {loadingSummary ? (
                              <div className="flex items-center justify-center py-4">
                                <Loader2 className="h-4 w-4 animate-spin text-purple-600" />
                              </div>
                            ) : (
                              <div className="max-h-48 overflow-auto p-3 bg-gray-50 dark:bg-gray-900 rounded-md text-sm whitespace-pre-wrap">
                                {summaryText || "No summary available"}
                              </div>
                            )}
                          </div>
                        </div>
                      )}
                    </CardContent>
                  </Card>

                  {/* Quiz Settings */}
                  <Card className="h-full flex flex-col bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
                    <CardHeader className="pb-2">
                      <CardTitle className="text-purple-700 dark:text-purple-300">Quiz Settings</CardTitle>
                      <CardDescription>Customize your quiz parameters</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4 flex-1 overflow-auto">
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                          <Label htmlFor="question-count">Number of Questions: {questionCount}</Label>
                        </div>
                        <Slider
                          id="question-count"
                          min={3}
                          max={15}
                          step={1}
                          value={[questionCount]}
                          onValueChange={(value) => setQuestionCount(value[0])}
                          className="[&>span]:bg-purple-600 dark:[&>span]:bg-purple-700"
                        />
                      </div>

                      <div className="space-y-2">
                        <Label>Question Types</Label>
                        <div className="space-y-2">
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-2">
                              <Switch
                                id="multiple-choice"
                                checked={includeMultipleChoice}
                                onCheckedChange={setIncludeMultipleChoice}
                                className="data-[state=checked]:bg-purple-600 data-[state=checked]:border-purple-600 dark:data-[state=checked]:bg-purple-700 dark:data-[state=checked]:border-purple-700"
                              />
                              <Label htmlFor="multiple-choice">Multiple Choice</Label>
                            </div>
                          </div>

                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-2">
                              <Switch
                                id="true-false"
                                checked={includeTrueFalse}
                                onCheckedChange={setIncludeTrueFalse}
                                className="data-[state=checked]:bg-purple-600 data-[state=checked]:border-purple-600 dark:data-[state=checked]:bg-purple-700 dark:data-[state=checked]:border-purple-700"
                              />
                              <Label htmlFor="true-false">True/False</Label>
                            </div>
                          </div>
                            </div>
                          </div>
                    </CardContent>
                    <CardFooter className="border-t pt-3 flex flex-col gap-3">
                      {generatingQuiz && (
                        <div className="w-full space-y-2">
                          <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400">
                            <span>{quizProgressMessage || "Generating quiz..."}</span>
                            <span>{quizProgress}%</span>
                        </div>
                          <div className="w-full bg-gray-200 rounded-full h-2.5 dark:bg-gray-700">
                            <div
                              className="bg-purple-600 h-2.5 rounded-full transition-all duration-300 dark:bg-purple-500"
                              style={{ width: `${quizProgress}%` }}
                            />
                          </div>
                          </div>
                      )}
                      <div className="flex justify-between w-full">
                        <Button
                          variant="outline"
                          className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                        >
                          Reset
                        </Button>
                        <Button
                          onClick={handleGenerateQuiz}
                          disabled={!selectedVideo || generatingQuiz || (!includeMultipleChoice && !includeTrueFalse)}
                          className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                        >
                          {generatingQuiz ? (
                            <>
                              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                              Generating...
                            </>
                          ) : (
                            "Generate Quiz"
                          )}
                        </Button>
                      </div>
                    </CardFooter>
                  </Card>
                </div>
              </TabsContent>

              <TabsContent value="preview" className="h-full">
                <Card className="h-full flex flex-col bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
                  <CardHeader className="flex flex-row items-center justify-between pb-2">
                    <div>
                      <CardTitle className="text-purple-700 dark:text-purple-300">
                        {selectedVideoName || "Quiz Preview"}
                      </CardTitle>
                      <CardDescription>{quizQuestions.length} questions</CardDescription>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setActiveQuizTab("create")}
                        className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                      >
                        <Edit className="mr-2 h-4 w-4" />
                        Edit
                      </Button>
                      <Button
                        size="sm"
                        onClick={() => setActiveQuizTab("take")}
                        className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                      >
                        <BookOpen className="mr-2 h-4 w-4" />
                        Take Quiz
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent className="flex-1 overflow-auto">
                    {quizQuestions.length === 0 ? (
                      <div className="text-center py-8 text-muted-foreground">
                        No questions generated yet. Generate a quiz first.
                      </div>
                    ) : (
                    <div className="space-y-4">
                        {quizQuestions.map((question, index) => (
                          <div key={question.id} className="space-y-3 rounded-lg border border-purple-100 p-3 dark:border-purple-900/50">
                        <div className="flex items-center gap-2">
                          <Badge className="h-6 w-6 rounded-full p-0 flex items-center justify-center bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-100">
                                {index + 1}
                          </Badge>
                              <h3 className="font-medium">{question.question}</h3>
                        </div>
                            {question.type === "mcq" && question.options ? (
                              <div className="space-y-2 pl-8">
                                {question.options.map((option, optIndex) => (
                                  <div key={optIndex} className="text-sm text-muted-foreground">
                                    {option}
                          </div>
                                ))}
                          </div>
                            ) : (
                              <div className="space-y-2 pl-8">
                                <div className="text-sm text-muted-foreground">True</div>
                                <div className="text-sm text-muted-foreground">False</div>
                          </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="take" className="h-full">
                <Card className="h-full flex flex-col bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
                  <CardHeader className="pb-2">
                    <div className="flex justify-between items-center">
                      <div>
                        <CardTitle className="text-purple-700 dark:text-purple-300">
                          {selectedVideoName || "Quiz"}
                        </CardTitle>
                        <CardDescription>{quizQuestions.length} questions</CardDescription>
                      </div>
                      {quizSubmitted && (
                        <Badge className="bg-green-600">
                          <CheckCircle className="mr-1 h-3 w-3" />
                          Completed
                        </Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent className="flex-1 overflow-auto">
                    {quizQuestions.length === 0 ? (
                      <div className="text-center py-8 text-muted-foreground">
                        No quiz loaded. Generate a quiz first.
                      </div>
                    ) : quizSubmitted ? (
                      <div className="space-y-4">
                        <div className="rounded-lg border border-purple-100 p-4 text-center dark:border-purple-900/50">
                          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-purple-100 dark:bg-purple-900/30">
                            <Award className="h-8 w-8 text-purple-600 dark:text-purple-400" />
                          </div>
                          <h2 className="mb-2 text-xl font-bold text-purple-700 dark:text-purple-300">
                            Quiz Completed!
                          </h2>
                          <p className="mb-3 text-muted-foreground">You scored {quizScore}% on this quiz</p>
                          <div className="mx-auto mb-3 w-full max-w-md">
                            <Progress
                              value={quizScore || 0}
                              className="h-2 [&>div]:bg-purple-600 dark:[&>div]:bg-purple-700"
                            />
                          </div>
                          <div className="flex justify-center gap-4">
                            <div className="text-center">
                              <div className="text-xl font-bold text-green-600">
                                {quizResults.filter((r) => r.is_correct).length}
                              </div>
                              <div className="text-xs text-muted-foreground">Correct</div>
                            </div>
                            <Separator orientation="vertical" className="bg-purple-200 dark:bg-purple-800" />
                            <div className="text-center">
                              <div className="text-xl font-bold text-red-600">
                                {quizResults.filter((r) => !r.is_correct).length}
                              </div>
                              <div className="text-xs text-muted-foreground">Incorrect</div>
                            </div>
                            <Separator orientation="vertical" className="bg-purple-200 dark:bg-purple-800" />
                            <div className="text-center">
                              <div className="text-xl font-bold">{quizResults.length}</div>
                              <div className="text-xs text-muted-foreground">Total</div>
                            </div>
                          </div>
                        </div>
                      <div className="space-y-4">
                          {quizResults.map((result, index) => (
                            <div
                              key={result.question_id}
                              className={`space-y-3 rounded-lg border p-3 ${
                                result.is_correct
                                  ? "border-green-200 bg-green-50 dark:border-green-800 dark:bg-green-900/20"
                                  : "border-red-200 bg-red-50 dark:border-red-800 dark:bg-red-900/20"
                              }`}
                            >
                          <div className="flex items-center gap-2">
                                <Badge
                                  className={`h-6 w-6 rounded-full p-0 flex items-center justify-center ${
                                    result.is_correct
                                      ? "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-100"
                                      : "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-100"
                                  }`}
                                >
                                  {index + 1}
                            </Badge>
                                <h3 className="font-medium">{result.question}</h3>
                          </div>
                              <div className="pl-8 space-y-1">
                                <div className="text-sm">
                                  <span className="font-medium">Your answer: </span>
                                  <span className={result.is_correct ? "text-green-700 dark:text-green-400" : "text-red-700 dark:text-red-400"}>
                                    {result.user_answer}
                                  </span>
                            </div>
                                {!result.is_correct && (
                                  <div className="text-sm">
                                    <span className="font-medium">Correct answer: </span>
                                    <span className="text-green-700 dark:text-green-400">{result.correct_answer}</span>
                            </div>
                                )}
                            </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-4">
                        {quizQuestions.map((question, index) => (
                          <div key={question.id} className="space-y-3 rounded-lg border border-purple-100 p-3 dark:border-purple-900/50">
                          <div className="flex items-center gap-2">
                            <Badge className="h-6 w-6 rounded-full p-0 flex items-center justify-center bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-100">
                                {index + 1}
                            </Badge>
                              <h3 className="font-medium">{question.question}</h3>
                          </div>
                            {question.type === "mcq" && question.options ? (
                              <RadioGroup
                                value={answers[question.id] || ""}
                                onValueChange={(value) => handleAnswerChange(question.id, value)}
                              >
                                {question.options.map((option, optIndex) => {
                                  const optionLabel =
                                    typeof option === "string"
                                      ? option
                                      : `${String.fromCharCode(65 + optIndex)}: ${String(option)}`
                                  const optionLetter = optionLabel.split(":")[0].trim()
                                  return (
                                    <div key={optIndex} className="flex items-center space-x-2">
                                      <RadioGroupItem
                                        value={optionLetter}
                                        id={`${question.id}-${optIndex}`}
                                        className="border-purple-300 text-purple-600 dark:border-purple-700 dark:text-purple-400"
                                      />
                                      <Label htmlFor={`${question.id}-${optIndex}`}>{optionLabel}</Label>
                                    </div>
                                  )
                                })}
                              </RadioGroup>
                            ) : (
                              <RadioGroup
                                value={answers[question.id] || ""}
                                onValueChange={(value) => handleAnswerChange(question.id, value)}
                              >
                            <div className="flex items-center space-x-2">
                              <RadioGroupItem
                                    value="True"
                                    id={`${question.id}-true`}
                                className="border-purple-300 text-purple-600 dark:border-purple-700 dark:text-purple-400"
                              />
                                  <Label htmlFor={`${question.id}-true`}>True</Label>
                            </div>
                            <div className="flex items-center space-x-2">
                              <RadioGroupItem
                                    value="False"
                                    id={`${question.id}-false`}
                                className="border-purple-300 text-purple-600 dark:border-purple-700 dark:text-purple-400"
                              />
                                  <Label htmlFor={`${question.id}-false`}>False</Label>
                            </div>
                          </RadioGroup>
                            )}
                        </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                  <CardFooter className="border-t pt-3">
                    <div className="flex justify-between w-full">
                      {!quizSubmitted ? (
                        <>
                          <Button
                            variant="outline"
                            onClick={() => setActiveQuizTab("preview")}
                            className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                          >
                            Back to Preview
                          </Button>
                          <Button
                            onClick={handleSubmitQuiz}
                            disabled={submittingQuiz}
                            className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                          >
                            {submittingQuiz ? (
                              <>
                                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                Submitting...
                              </>
                            ) : (
                              "Submit Quiz"
                            )}
                          </Button>
                        </>
                      ) : (
                        <>
                          <Button
                            variant="outline"
                            onClick={() => handleRetakeQuiz(quizFilename!)}
                            className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300"
                          >
                            Retake Quiz
                          </Button>
                          <Button
                            onClick={() => setActiveQuizTab("create")}
                            className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                          >
                            Create New Quiz
                          </Button>
                        </>
                      )}
                    </div>
                  </CardFooter>
                </Card>
              </TabsContent>

              <TabsContent value="history" className="h-full">
                <Card className="h-full flex flex-col bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-purple-700 dark:text-purple-300">Quiz History</CardTitle>
                    <CardDescription>Your previously generated quizzes</CardDescription>
                  </CardHeader>
                  <CardContent className="flex-1 overflow-auto">
                    {loadingHistory ? (
                      <div className="flex items-center justify-center py-8">
                        <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
                      </div>
                    ) : quizHistory.length === 0 ? (
                      <div className="text-center py-8 text-muted-foreground">
                        No quiz history. Generate a quiz first.
                      </div>
                    ) : (
                    <div className="space-y-3">
                        {quizHistory.map((quiz) => (
                        <div
                            key={quiz.quiz_id}
                          className="flex items-center justify-between rounded-lg border border-purple-100 p-3 dark:border-purple-900/50"
                        >
                          <div className="flex items-center gap-3">
                            <div className="rounded-full bg-purple-100 p-2 dark:bg-purple-900/30">
                              <HelpCircle className="h-4 w-4 text-purple-600 dark:text-purple-400" />
                            </div>
                            <div>
                                <h3 className="font-medium">{quiz.video_name} Quiz</h3>
                              <p className="text-xs text-muted-foreground">
                                  {quiz.num_questions} questions • Created {new Date(quiz.created_at).toLocaleDateString()}
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center gap-3">
                              {quiz.status === "solved" && quiz.latest_score !== undefined && (
                            <Badge
                              variant="outline"
                              className="border-purple-200 text-purple-700 dark:border-purple-800 dark:text-purple-400"
                            >
                                  {quiz.latest_score}%
                            </Badge>
                              )}
                              {quiz.status === "unsolved" && (
                                <Badge variant="outline" className="border-yellow-200 text-yellow-700 dark:border-yellow-800 dark:text-yellow-400">
                                  Unsolved
                                </Badge>
                              )}
                            <div className="flex gap-1">
                                {quiz.status === "unsolved" ? (
                              <Button
                                variant="ghost"
                                    size="sm"
                                    onClick={() => handleRetakeQuiz(quiz.quiz_filename)}
                                    className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                              >
                                    <BookOpen className="mr-2 h-4 w-4" />
                                    Take Quiz
                              </Button>
                                ) : (
                                  <>
                              <Button
                                variant="ghost"
                                      size="sm"
                                      onClick={() => {
                                        fetch(`http://localhost:5000/api/quiz/${encodeURIComponent(quiz.quiz_filename)}`)
                                          .then((res) => res.json())
                                          .then((data) => {
                                            if (data.latest_attempt) {
                                              setQuizResults(
                                                Object.entries(data.latest_attempt.user_answers).map(([qId, answer]) => ({
                                                  question_id: qId,
                                                  user_answer: answer,
                                                  is_correct: false, // Will be set from results
                                                }))
                                              )
                                              setQuizScore(data.latest_attempt.score)
                                              setQuizSubmitted(true)
                                              setQuizQuestions(data.questions)
                                              setQuizFilename(quiz.quiz_filename)
                                              setSelectedVideo(data.video_name)
                                              setActiveQuizTab("take")
                                            }
                                          })
                                      }}
                                      className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                              >
                                      View Results
                              </Button>
                                    <Button
                                      variant="ghost"
                                      size="sm"
                                      onClick={() => handleRetakeQuiz(quiz.quiz_filename)}
                                      className="text-purple-600 hover:text-purple-700 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
                                    >
                                      Retake
                                    </Button>
                                  </>
                                )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>
            </div>
          </Tabs>
        </div>
      </main>

      {/* Warning dialog for unanswered questions */}
      <AlertDialog open={showUnansweredWarning} onOpenChange={setShowUnansweredWarning}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Unanswered Questions</AlertDialogTitle>
            <AlertDialogDescription>
              You have unanswered questions in your quiz. Would you like to review them before submitting?
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="border-purple-200 text-purple-700 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:text-purple-400 dark:hover:bg-purple-950 dark:hover:text-purple-300">
              Review Questions
            </AlertDialogCancel>
            <AlertDialogAction
              onClick={handleSubmitQuiz}
              className="bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
            >
              Submit Anyway
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
