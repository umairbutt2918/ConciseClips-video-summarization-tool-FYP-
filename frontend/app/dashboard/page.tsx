"use client"

import { useState, useEffect, useCallback, useRef } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  Upload,
  FileVideo,
  Clock,
  CheckCircle,
  AlertCircle,
  BarChart3,
  Settings,
  User,
  LogOut,
  HelpCircle,
  Search,
  Download,
  Sliders,
  FileText,
  PenTool,
  Share2,
  Volume2,
  Video,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Input } from "@/components/ui/input"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Progress } from "@/components/ui/progress"
import { Label } from "@/components/ui/label"
import { Slider } from "@/components/ui/slider"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { Badge } from "@/components/ui/badge"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog"

interface User {
  id: number
  email: string
  first_name: string
  last_name: string
  bio?: string
  created_at: string
  is_active: boolean
}

interface SummaryFile {
  filename: string
  path: string
  size: number
  size_mb: number
}

interface SummaryFiles {
  transcription_summaries: SummaryFile[]
  timestamp_summaries: SummaryFile[]
  audio_summaries: SummaryFile[]
  video_summaries: SummaryFile[]
}

interface Video {
  name: string
  created_at: string
  has_summary: boolean
  summary_file?: string
}

export default function DashboardPage() {
  const router = useRouter()
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [isUploading, setIsUploading] = useState(false)
  const [activeTab, setActiveTab] = useState("upload")
  const [summaryLength, setSummaryLength] = useState(50)
  const [includeTimestamps, setIncludeTimestamps] = useState(true)
  const [useCnnKeyframes, setUseCnnKeyframes] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")
  const [selectedVideo, setSelectedVideo] = useState<string | null>(null)
  const [exportFormat, setExportFormat] = useState<string | null>(null)
  const [showExportOptions, setShowExportOptions] = useState(false)
  const [processingComplete, setProcessingComplete] = useState(false)
  const [showIncompatibleWarning, setShowIncompatibleWarning] = useState(false)
  const [youtubeUrl, setYoutubeUrl] = useState("")
  const [urlValid, setUrlValid] = useState(true)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploadStatus, setUploadStatus] = useState<string>("")
  const [downloadId, setDownloadId] = useState<string | null>(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [processingProgress, setProcessingProgress] = useState(0)
  const [processingStage, setProcessingStage] = useState("")
  const [processingMessage, setProcessingMessage] = useState("")
  const [summaryFiles, setSummaryFiles] = useState<SummaryFiles>({
    transcription_summaries: [] as SummaryFile[],
    timestamp_summaries: [] as SummaryFile[],
    audio_summaries: [] as SummaryFile[],
    video_summaries: [] as SummaryFile[]
  })
  const [timestampSummaryText, setTimestampSummaryText] = useState<Record<string, string>>({})
  const [videos, setVideos] = useState<Video[]>([])
  const [videoSummaries, setVideoSummaries] = useState<Record<string, string>>({})
  const [loadingVideos, setLoadingVideos] = useState(false)
  const fetchingVideosRef = useRef(false)

  // Check authentication on component mount
  useEffect(() => {
    checkAuth()
  }, [])

  // Handle URL parameters for video and tab
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search)
      const videoParam = params.get('video')
      const tabParam = params.get('tab')
      
      if (videoParam) {
        setSelectedVideo(decodeURIComponent(videoParam))
      }
      
      if (tabParam) {
        setActiveTab(tabParam)
      }
    }
  }, [])

  // Function to fetch videos from database
  const fetchVideos = useCallback(async () => {
    // Prevent concurrent fetches using ref
    if (fetchingVideosRef.current) {
      return
    }
    
    fetchingVideosRef.current = true
    setLoadingVideos(true)
    try {
      const token = localStorage.getItem('token')
      const response = await fetch('http://localhost:5000/api/videos', {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      })
      if (response.ok) {
        const data = await response.json()
        setVideos(data.videos || [])
        // Fetch summaries for all videos
        const summaries: Record<string, string> = {}
        for (const video of data.videos || []) {
          try {
            const token = localStorage.getItem('token')
            const summaryResponse = await fetch(`http://localhost:5000/api/summary-content/${encodeURIComponent(video.name)}`, {
              headers: token ? { 'Authorization': `Bearer ${token}` } : {},
            })
            if (summaryResponse.ok) {
              const summaryData = await summaryResponse.json()
              summaries[video.name] = summaryData.summary_text || ""
            }
          } catch (error) {
            console.error(`Error fetching summary for ${video.name}:`, error)
          }
        }
        setVideoSummaries(summaries)
      } else {
        console.error('Failed to fetch videos')
    }
    } catch (error) {
      console.error('Error fetching videos:', error)
    } finally {
      setLoadingVideos(false)
      fetchingVideosRef.current = false
    }
  }, [])

  // Function to fetch summary files (for current processing output)
  const fetchSummaryFiles = async () => {
    try {
      const token = localStorage.getItem('token')
      const response = await fetch('http://localhost:5000/api/summary-files', {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      })
      if (response.ok) {
        const data = await response.json()
        setSummaryFiles(data)
      } else {
        console.error('Failed to fetch summary files')
      }
    } catch (error) {
      console.error('Error fetching summary files:', error)
    }
  }

  // Function to fetch summary files for a specific video
  const fetchVideoSummaryFiles = async (videoName: string) => {
    try {
      const token = localStorage.getItem('token')
      const response = await fetch(`http://localhost:5000/api/summary-files/${encodeURIComponent(videoName)}`, {
        headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      })
      if (response.ok) {
        const data = await response.json()
        setSummaryFiles(data)
      } else {
        console.error('Failed to fetch video summary files')
        // Fallback to empty files
        setSummaryFiles({
          transcription_summaries: [],
          timestamp_summaries: [],
          audio_summaries: [],
          video_summaries: []
        })
      }
    } catch (error) {
      console.error('Error fetching video summary files:', error)
        // Fallback to empty files
        setSummaryFiles({
          transcription_summaries: [],
          timestamp_summaries: [],
          audio_summaries: [],
          video_summaries: []
        })
    }
  }

  // Function to fetch timestamp summary text
  const fetchTimestampSummaryText = async (videoName: string, filePath: string) => {
    try {
      // Read the file content directly from the API
      const response = await fetch(`http://localhost:5000/api/summary-content/${encodeURIComponent(videoName)}?include_timestamps=true`)
      if (response.ok) {
        const data = await response.json()
        setTimestampSummaryText(prev => ({
          ...prev,
          [videoName]: data.summary_text || ""
        }))
      }
    } catch (error) {
      console.error('Error fetching timestamp summary text:', error)
    }
  }

  // Fetch videos on mount
  useEffect(() => {
    fetchVideos()
  }, [fetchVideos])

  // Fetch videos when switching to summary tab
  useEffect(() => {
    if (activeTab === 'summary' && !fetchingVideosRef.current) {
      fetchVideos()
    }
  }, [activeTab, fetchVideos])

  // Fetch summary files when video is selected or when videos are loaded
  useEffect(() => {
    if (activeTab === 'summary') {
      if (selectedVideo) {
        fetchVideoSummaryFiles(selectedVideo)
      } else if (videos.length > 0) {
        // If no video selected, load the latest video's summary files
        const latestVideo = videos.filter(v => v.has_summary)[0]
        if (latestVideo) {
          fetchVideoSummaryFiles(latestVideo.name)
        } else {
          fetchSummaryFiles()
        }
      }
    }
  }, [activeTab, selectedVideo, videos.length])

  // Fetch timestamp summary text when summary files are loaded
  useEffect(() => {
    if (activeTab === 'summary' && summaryFiles.timestamp_summaries.length > 0) {
      const currentVideo = selectedVideo || videos.filter(v => v.has_summary)[0]?.name
      if (currentVideo) {
        const timestampFile = summaryFiles.timestamp_summaries[0]
        fetchTimestampSummaryText(currentVideo, timestampFile.path)
      }
    }
  }, [summaryFiles.timestamp_summaries, selectedVideo, activeTab])

  // Function to download files
  const downloadFile = (filePath: string) => {
    const downloadUrl = `http://localhost:5000/api/download-summary/${filePath}`
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = filePath.split('/').pop() || 'download'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }


  const checkAuth = async () => {
    const token = localStorage.getItem('token')
    if (!token) {
      router.push('/login')
      return
    }

    try {
      const response = await fetch('http://localhost:5000/api/auth/verify', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        }
      })

      if (response.ok) {
        const data = await response.json()
        setUser(data.user)
      } else {
        // Token is invalid, redirect to login
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        router.push('/login')
      }
    } catch (error) {
      // Network error, redirect to login
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    } finally {
      setIsLoading(false)
    }
  }

  const handleLogout = async () => {
    try {
      const token = localStorage.getItem('token')
      if (token) {
        await fetch('http://localhost:5000/api/auth/logout', {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
          }
        })
      }
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      // Clear local storage and redirect to login
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    }
  }

  const sanitizeFileName = (fileName: string): string => {
    // Remove or replace invalid characters
    const sanitized = fileName
      .replace(/[^a-zA-Z0-9.-]/g, '_') // Replace invalid chars with underscore
      .replace(/_{2,}/g, '_') // Replace multiple underscores with single
      .replace(/^_+|_+$/g, '') // Remove leading/trailing underscores
      .toLowerCase()
    
    // Ensure it has a valid extension
    const validExtensions = ['.mp4', '.mov', '.avi']
    const hasValidExtension = validExtensions.some(ext => sanitized.endsWith(ext))
    
    if (!hasValidExtension) {
      return sanitized + '.mp4' // Default to mp4 if no valid extension
    }
    
    return sanitized
  }

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      // Check file type
      const validTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo']
      if (!validTypes.includes(file.type)) {
        setUploadStatus('Please select a valid video file (MP4, MOV, or AVI)')
        return
      }
      
      // Check file size (2GB limit)
      if (file.size > 2 * 1024 * 1024 * 1024) {
        setUploadStatus('File size must be less than 2GB')
        return
      }
      
      setSelectedFile(file)
      setUploadStatus('')
    }
  }

  const handleUpload = async () => {
    if (!selectedFile) {
      setUploadStatus('Please select a file first')
      return
    }

    setIsUploading(true)
    setUploadProgress(0)
    setProcessingComplete(false)
    setUploadStatus('Uploading...')

    try {
      const formData = new FormData()
      const sanitizedFileName = sanitizeFileName(selectedFile.name)
      formData.append('file', selectedFile, sanitizedFileName)

      // Simulate upload progress
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval)
            return prev
          }
          return prev + 10
        })
      }, 200)

      // Upload to backend
      const response = await fetch('http://localhost:5000/api/upload', {
        method: 'POST',
        body: formData,
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        }
      })

      clearInterval(progressInterval)
      setUploadProgress(100)

      if (response.ok) {
        setUploadStatus('Upload successful!')
        setProcessingComplete(true)
        // Switch to customize tab after successful upload
        setTimeout(() => {
          setActiveTab("customize")
        }, 1000)
      } else {
        setUploadStatus('Upload failed. Please try again.')
        setIsUploading(false)
        setUploadProgress(0)
      }
    } catch (error) {
      setUploadStatus('Upload failed. Please try again.')
      setIsUploading(false)
      setUploadProgress(0)
    }
  }

  const handleYoutubeSubmit = async () => {
    // Basic URL validation
    const isValid = youtubeUrl.includes("youtube.com") || youtubeUrl.includes("youtu.be")
    setUrlValid(isValid)

    if (!isValid) {
      return
    }

    setIsUploading(true)
    setUploadProgress(0)
    setUploadStatus('Starting download...')

    try {
      // Call YouTube download endpoint
      const response = await fetch('http://localhost:5000/api/youtube-download', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({ url: youtubeUrl })
      })

      if (response.ok) {
        const data = await response.json()
        setDownloadId(data.download_id)
        
        // Start polling for progress
        const progressInterval = setInterval(async () => {
          try {
            const progressResponse = await fetch(`http://localhost:5000/api/youtube-progress/${data.download_id}`)
            if (progressResponse.ok) {
              const progressData = await progressResponse.json()
              setUploadProgress(progressData.progress)
              setUploadStatus(progressData.status)
              
              if (progressData.completed) {
                clearInterval(progressInterval)
                setProcessingComplete(true)
                setTimeout(() => {
                  setActiveTab("customize")
                }, 1000)
              } else if (progressData.error) {
                clearInterval(progressInterval)
                setUploadStatus(`Download failed: ${progressData.error}`)
                setIsUploading(false)
                setUploadProgress(0)
              }
            }
          } catch (error) {
            console.error('Progress polling error:', error)
          }
        }, 1000) // Poll every second
        
        // Clean up interval after 5 minutes
        setTimeout(() => {
          clearInterval(progressInterval)
        }, 300000)
        
      } else {
        const errorData = await response.json()
        setUploadStatus(`Download failed: ${errorData.error}`)
        setIsUploading(false)
        setUploadProgress(0)
      }
    } catch (error) {
      setUploadStatus('Download failed. Please try again.')
      setIsUploading(false)
      setUploadProgress(0)
    }
  }

  const handleApplyCustomization = async () => {
    // Check for incompatible parameters
    if (summaryLength < 20 && includeTimestamps) {
      setShowIncompatibleWarning(true)
      return
    }

    try {
      // Call the processing endpoint
      const response = await fetch('http://localhost:5000/api/process-video', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({
          summary_length: summaryLength,
          include_timestamps: includeTimestamps,
          use_cnn_keyframes: useCnnKeyframes,
        })
      })

      if (response.ok) {
        const data = await response.json()
        console.log('Processing started:', data)
        
        // Start processing - stay on customize tab
        setIsProcessing(true)
        setProcessingProgress(0)
        setProcessingStage("Starting...")
        setProcessingMessage("")
        
        // Track if we've seen processing actually start (stage > 0)
        let hasStartedProcessing = false
        
        // Start monitoring progress
        const progressInterval = setInterval(async () => {
          try {
            const progressResponse = await fetch('http://localhost:5000/api/processing-progress')
            if (progressResponse.ok) {
              const progressData = await progressResponse.json()
              console.log('Progress update:', progressData) // Debug log
              
              // Track if processing has actually started (not just initialized)
              if (progressData.stage > 0) {
                hasStartedProcessing = true
              }
              
              // Always update progress values
              const newProgress = (progressData.stage / progressData.total_stages) * 100
              setProcessingProgress(newProgress)
              setProcessingStage(progressData.current_stage)
              setProcessingMessage(progressData.message)
              
              // Only switch to summary tab if processing is completed AND we've seen it start
              // This prevents switching based on stale completed status from previous runs
              if (progressData.completed && hasStartedProcessing) {
                clearInterval(progressInterval)
                setProcessingProgress(100)
                setProcessingStage("Processing completed!")
                setProcessingMessage("All processing stages completed successfully")
                // Refresh videos list to show the latest summary
                fetchVideos()
                // Switch to summary tab when complete
                setTimeout(() => {
                  setIsProcessing(false)
                  setActiveTab("summary")
                }, 3000) // Wait 3 seconds to show completion message
              } else if (progressData.error) {
                clearInterval(progressInterval)
                setProcessingStage("Processing failed")
                setProcessingMessage(progressData.error)
                setIsProcessing(false)
              }
            } else {
              console.error('Failed to fetch progress:', progressResponse.status)
            }
          } catch (error) {
            console.error('Progress monitoring error:', error)
            // Don't clear the interval on network errors, keep trying
          }
        }, 1000) // Check every second
        
        // Clean up interval after 30 minutes
        setTimeout(() => {
          clearInterval(progressInterval)
        }, 1800000)
        
      } else {
        const errorData = await response.json()
        console.error('Processing failed:', errorData.error)
        // You might want to show an error message to the user
      }
    } catch (error) {
      console.error('Error starting processing:', error)
      // You might want to show an error message to the user
    }
  }

  const handleExport = (format: string) => {
    setExportFormat(format)
    setShowExportOptions(false)
    // In a real app, this would trigger the export process
  }


  // Show loading state while checking authentication
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
          <p className="mt-4 text-muted-foreground">Loading...</p>
        </div>
      </div>
    )
  }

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
            className="justify-start text-purple-700 hover:text-purple-800 hover:bg-purple-50 dark:text-purple-400 dark:hover:text-purple-300 dark:hover:bg-purple-950/50"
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
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button variant="ghost" className="w-full justify-start text-red-500">
                <LogOut className="mr-2 h-5 w-5" />
                Logout
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Are you sure you want to logout?</AlertDialogTitle>
                <AlertDialogDescription>You will be redirected to the login page.</AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction onClick={handleLogout}>
                  Logout
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 overflow-auto">
        <header className="border-b bg-background p-4">
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-bold md:text-2xl">Dashboard</h1>
            <div className="flex items-center gap-4">
              <div className="relative w-64 hidden md:block">
                <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search within videos..."
                  className="pl-8"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <Badge variant="outline" className="hidden md:inline-flex">
                User
              </Badge>
              <Avatar className="bg-white">
                <AvatarImage src="/user.logo.png" alt="User" />
                <AvatarFallback className="bg-white">
                  {user ? `${user.first_name?.[0] || ''}${user.last_name?.[0] || ''}` : 'U'}
                </AvatarFallback>
              </Avatar>
            </div>
          </div>
        </header>

        <main className="container mx-auto p-4 md:p-6">
          <Tabs defaultValue="upload" className="space-y-4" value={activeTab} onValueChange={setActiveTab}>
            <TabsList>
              <TabsTrigger value="upload">Upload Video</TabsTrigger>
              <TabsTrigger value="youtube">YouTube Link</TabsTrigger>
              <TabsTrigger value="customize">Customize</TabsTrigger>
              <TabsTrigger value="summary">Summary</TabsTrigger>
            </TabsList>

            <TabsContent value="upload" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Upload Video</CardTitle>
                  <CardDescription>Upload a lecture or educational video to generate a summary</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {!isUploading ? (
                    <div className="border-2 border-dashed border-muted-foreground/25 rounded-lg p-12 text-center">
                      <div className="mx-auto w-fit rounded-full bg-primary/10 p-6 mb-4">
                        <Upload className="h-10 w-10 text-primary" />
                      </div>
                      <h3 className="text-lg font-medium mb-2">Drag and drop your video file</h3>
                      <p className="text-sm text-muted-foreground mb-4">Supports MP4, MOV, AVI up to 2GB</p>
                      <div className="space-y-2">
                        <input
                          type="file"
                          accept=".mp4,.mov,.avi,video/mp4,video/quicktime,video/x-msvideo"
                          onChange={handleFileSelect}
                          className="hidden"
                          id="video-upload"
                        />
                        <Button asChild>
                          <label htmlFor="video-upload" className="cursor-pointer">
                            Select File
                          </label>
                        </Button>
                        {selectedFile && (
                          <div className="mt-2">
                            <p className="text-sm text-green-600">Selected: {selectedFile.name}</p>
                            <p className="text-xs text-muted-foreground">
                              Size: {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                            </p>
                          </div>
                        )}
                        {uploadStatus && (
                          <p className={`text-sm ${uploadStatus.includes('successful') ? 'text-green-600' : 'text-red-600'}`}>
                            {uploadStatus}
                          </p>
                        )}
                        {selectedFile && (
                          <Button onClick={handleUpload} className="mt-2">
                            Upload Video
                          </Button>
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <div className="flex items-center gap-4">
                        <FileVideo className="h-10 w-10 text-primary" />
                        <div className="flex-1">
                          <div className="flex justify-between mb-1">
                            <span className="text-sm font-medium">
                              {selectedFile ? sanitizeFileName(selectedFile.name) : 'video.mp4'}
                            </span>
                            <span className="text-sm text-muted-foreground">{uploadProgress}%</span>
                          </div>
                          <Progress value={uploadProgress} className="h-2" />
                          {uploadStatus && (
                            <p className={`text-xs mt-1 ${uploadStatus.includes('successful') ? 'text-green-600' : 'text-blue-600'}`}>
                              {uploadStatus}
                            </p>
                          )}
                        </div>
                      </div>
                      {uploadProgress === 100 && (
                        <div className="flex justify-end gap-2">
                          <Button variant="outline" onClick={() => setActiveTab("customize")}>
                            Customize Summary
                          </Button>
                          <Button onClick={() => setActiveTab("summary")}>Generate Summary</Button>
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="youtube" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>YouTube Link</CardTitle>
                  <CardDescription>Paste a YouTube link to an educational video</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {!isUploading ? (
                    <div className="space-y-2">
                      <Label htmlFor="youtube-link">YouTube URL</Label>
                      <div className="flex gap-2">
                        <Input
                          id="youtube-link"
                          placeholder="https://youtube.com/watch?v=..."
                          value={youtubeUrl}
                          onChange={(e) => {
                            setYoutubeUrl(e.target.value)
                            setUrlValid(true) // Reset validation on change
                          }}
                          className={!urlValid ? "border-red-500" : ""}
                        />
                        <Button onClick={handleYoutubeSubmit}>Download</Button>
                      </div>
                      {!urlValid && <p className="text-sm text-red-500">Please enter a valid YouTube URL</p>}
                      {uploadStatus && (
                        <p className={`text-sm ${uploadStatus.includes('successful') ? 'text-green-600' : 'text-red-600'}`}>
                          {uploadStatus}
                        </p>
                      )}
                    </div>
                  ) : (
                    <div className="space-y-4">
                      <div className="flex items-center gap-4">
                        <FileVideo className="h-10 w-10 text-primary" />
                        <div className="flex-1">
                          <div className="flex justify-between mb-1">
                            <span className="text-sm font-medium">Downloading from YouTube...</span>
                            <span className="text-sm text-muted-foreground">{uploadProgress}%</span>
                          </div>
                          <Progress value={uploadProgress} className="h-2" />
                          {uploadStatus && (
                            <p className={`text-xs mt-1 ${uploadStatus.includes('successful') ? 'text-green-600' : 'text-blue-600'}`}>
                              {uploadStatus}
                            </p>
                          )}
                        </div>
                      </div>
                      {uploadProgress === 100 && (
                        <div className="flex justify-end gap-2">
                          <Button variant="outline" onClick={() => setActiveTab("customize")}>
                            Customize Summary
                          </Button>
                          <Button onClick={() => setActiveTab("summary")}>Generate Summary</Button>
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="customize" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Customize Summary</CardTitle>
                  <CardDescription>Adjust parameters to customize your video summary</CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Label htmlFor="summary-length">Summary Length: {summaryLength}%</Label>
                    </div>
                    <Slider
                      id="summary-length"
                      min={10}
                      max={90}
                      step={5}
                      value={[summaryLength]}
                      onValueChange={(value) => setSummaryLength(value[0])}
                    />
                    <p className="text-xs text-muted-foreground">
                      Shorter summaries are more concise, longer ones include more details
                    </p>
                  </div>

                  <div className="space-y-4">
                    <Label>Include in Summary</Label>
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <Switch id="timestamps" checked={includeTimestamps} onCheckedChange={setIncludeTimestamps} />
                          <Label htmlFor="timestamps">Timestamps</Label>
                        </div>
                        <Badge variant="outline">Recommended</Badge>
                      </div>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <Switch
                            id="cnn-keyframes"
                            checked={useCnnKeyframes}
                            onCheckedChange={setUseCnnKeyframes}
                          />
                          <Label htmlFor="cnn-keyframes">Use CNN keyframes (visual segments)</Label>
                        </div>
                        <Badge variant="outline">Experimental</Badge>
                      </div>
                    </div>
                  </div>
                </CardContent>
                
                {isProcessing && (
                  <CardContent className="space-y-4">
                    <div className="space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-sm font-medium">{processingStage}</span>
                        <span className="text-sm text-muted-foreground">{Math.round(processingProgress)}%</span>
                      </div>
                      <Progress value={processingProgress} className="h-2" />
                      {processingMessage && (
                        <p className="text-xs text-muted-foreground">{processingMessage}</p>
                      )}
                    </div>
                  </CardContent>
                )}
                
                <CardFooter className="flex justify-between">
                  <Button variant="outline" onClick={() => setActiveTab(isUploading ? "upload" : "youtube")}>
                    Back
                  </Button>
                  <Button onClick={handleApplyCustomization} disabled={isProcessing}>
                    {isProcessing ? "Processing..." : "Apply & Generate"}
                  </Button>
                </CardFooter>
              </Card>

              {/* Warning dialog for incompatible parameters */}
              <AlertDialog open={showIncompatibleWarning} onOpenChange={setShowIncompatibleWarning}>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Parameter Warning</AlertDialogTitle>
                    <AlertDialogDescription>
                      The selected parameters may result in an incomplete summary. A very short summary length with timestamps
                      enabled may not include all requested information.
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Adjust Parameters</AlertDialogCancel>
                    <AlertDialogAction onClick={() => setActiveTab("summary")}>Continue Anyway</AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </TabsContent>

            <TabsContent value="summary" className="space-y-4">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between">
                  <div>
                    <CardTitle>Generated Summaries</CardTitle>
                    <CardDescription>Download your AI-generated summary files</CardDescription>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={() => setActiveTab("customize")}>
                      <Sliders className="mr-2 h-4 w-4" />
                      Customize
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Show selected video summary if one is selected */}
                  {selectedVideo && videoSummaries[selectedVideo] && (
                    <div className="space-y-4">
                      <h3 className="font-medium flex items-center">
                        <FileText className="mr-2 h-4 w-4" />
                        Summary: {selectedVideo}
                      </h3>
                      <div className="p-4 border rounded-lg space-y-3">
                        <div className="max-h-96 overflow-auto p-3 bg-gray-50 dark:bg-gray-900 rounded-md text-sm whitespace-pre-wrap">
                          {videoSummaries[selectedVideo]}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Show latest summary by default if no video is selected */}
                  {!selectedVideo && videos.filter(v => v.has_summary).length > 0 && (
                    <div className="space-y-4">
                      <h3 className="font-medium flex items-center">
                        <FileText className="mr-2 h-4 w-4" />
                        Latest Summary: {videos.filter(v => v.has_summary)[0]?.name}
                      </h3>
                      <div className="p-4 border rounded-lg space-y-3">
                        <div className="max-h-96 overflow-auto p-3 bg-gray-50 dark:bg-gray-900 rounded-md text-sm whitespace-pre-wrap">
                          {videoSummaries[videos.filter(v => v.has_summary)[0]?.name] || ""}
                        </div>
                      </div>
                    </div>
                  )}


                  {/* No summaries message */}
                  {!selectedVideo && videos.filter(v => v.has_summary).length === 0 && !loadingVideos && (
                    <div className="text-center py-8 text-muted-foreground">
                      <FileText className="mx-auto h-12 w-12 mb-4 opacity-50" />
                      <p>No summaries available. Process a video to generate summaries.</p>
                    </div>
                  )}

                  {/* Summary Files - Show selected video's files or latest video's files */}
                  {(summaryFiles.transcription_summaries.length > 0 || 
                    summaryFiles.timestamp_summaries.length > 0 ||
                    summaryFiles.audio_summaries.length > 0 || 
                    summaryFiles.video_summaries.length > 0) && (
                    <div className="space-y-4 pt-4 border-t">
                      <h3 className="font-medium flex items-center">
                        <FileText className="mr-2 h-4 w-4" />
                        {selectedVideo ? `Summary Files: ${selectedVideo}` : `Summary Files: ${videos.filter(v => v.has_summary)[0]?.name || 'Latest'}`}
                      </h3>
                      {/* Only show timestamp summaries if they exist (meaning include_timestamps was True) */}
                      {summaryFiles.timestamp_summaries.length > 0 && (selectedVideo || videos.filter(v => v.has_summary)[0]) && (
                        <div className="space-y-2">
                          <h4 className="text-sm font-medium">Timestamp Summaries</h4>
                          {timestampSummaryText[selectedVideo || videos.filter(v => v.has_summary)[0]?.name || ''] && (
                            <div className="p-3 border rounded-lg mb-2">
                              <div className="max-h-64 overflow-auto p-3 bg-gray-50 dark:bg-gray-900 rounded-md text-sm whitespace-pre-wrap">
                                {timestampSummaryText[selectedVideo || videos.filter(v => v.has_summary)[0]?.name || '']}
                              </div>
                            </div>
                          )}
                          <div className="grid gap-2">
                            {summaryFiles.timestamp_summaries.map((file, index) => (
                              <div key={index} className="flex items-center justify-between p-3 border rounded-lg">
                                <div className="flex items-center space-x-3">
                                  <FileText className="h-5 w-5 text-purple-500" />
                                  <div>
                                    <p className="font-medium">{file.filename}</p>
                                    <p className="text-sm text-muted-foreground">{file.size_mb} MB</p>
                                  </div>
                                </div>
                                <Button 
                                  variant="outline" 
                                  size="sm"
                                  onClick={() => downloadFile(file.path)}
                                >
                                  <Download className="mr-2 h-4 w-4" />
                                  Download
                                </Button>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {summaryFiles.transcription_summaries.length > 0 && (
                        <div className="space-y-2">
                          <h4 className="text-sm font-medium">Text Summaries</h4>
                      <div className="grid gap-2">
                        {summaryFiles.transcription_summaries.map((file, index) => (
                          <div key={index} className="flex items-center justify-between p-3 border rounded-lg">
                            <div className="flex items-center space-x-3">
                              <FileText className="h-5 w-5 text-blue-500" />
                              <div>
                                <p className="font-medium">{file.filename}</p>
                                <p className="text-sm text-muted-foreground">{file.size_mb} MB</p>
                              </div>
                            </div>
                            <Button 
                              variant="outline" 
                              size="sm"
                              onClick={() => downloadFile(file.path)}
                            >
                              <Download className="mr-2 h-4 w-4" />
                              Download
                            </Button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Audio Summaries */}
                  {summaryFiles.audio_summaries.length > 0 && (
                    <div className="space-y-2">
                      <h3 className="font-medium flex items-center">
                        <Volume2 className="mr-2 h-4 w-4" />
                        Audio Summaries
                      </h3>
                      <div className="grid gap-4">
                        {summaryFiles.audio_summaries.map((file, index) => (
                          <div key={index} className="p-4 border rounded-lg space-y-3">
                            <div className="flex items-center justify-between">
                              <div className="flex items-center space-x-3">
                                <Volume2 className="h-5 w-5 text-green-500" />
                                <div>
                                  <p className="font-medium">{file.filename}</p>
                                  <p className="text-sm text-muted-foreground">{file.size_mb} MB</p>
                                </div>
                              </div>
                              <Button 
                                variant="outline" 
                                size="sm"
                                onClick={() => downloadFile(file.path)}
                              >
                                <Download className="mr-2 h-4 w-4" />
                                Download
                              </Button>
                            </div>
                            <audio 
                              controls 
                              className="w-full"
                              src={`http://localhost:5000/api/download-summary/${file.path}`}
                            >
                              Your browser does not support the audio element.
                            </audio>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Video Summaries */}
                  {summaryFiles.video_summaries.length > 0 && (
                    <div className="space-y-2">
                      <h3 className="font-medium flex items-center">
                        <Video className="mr-2 h-4 w-4" />
                        Video Summaries
                      </h3>
                      <div className="grid gap-4">
                        {summaryFiles.video_summaries.map((file, index) => (
                          <div key={index} className="p-4 border rounded-lg space-y-3">
                            <div className="flex items-center justify-between">
                              <div className="flex items-center space-x-3">
                                <Video className="h-5 w-5 text-purple-500" />
                                <div>
                                  <p className="font-medium">{file.filename}</p>
                                  <p className="text-sm text-muted-foreground">{file.size_mb} MB</p>
                                </div>
                              </div>
                              <Button 
                                variant="outline" 
                                size="sm"
                                onClick={() => downloadFile(file.path)}
                              >
                                <Download className="mr-2 h-4 w-4" />
                                Download
                              </Button>
                            </div>
                            <video 
                              controls 
                              className="w-full max-w-2xl mx-auto"
                              src={`http://localhost:5000/api/download-summary/${file.path}`}
                            >
                              Your browser does not support the video element.
                            </video>
                          </div>
                        ))}
                      </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* No files message */}
                  {videos.length === 0 && 
                   summaryFiles.transcription_summaries.length === 0 && 
                   summaryFiles.audio_summaries.length === 0 && 
                   summaryFiles.video_summaries.length === 0 && (
                    <div className="text-center py-8 text-muted-foreground">
                      <FileText className="mx-auto h-12 w-12 mb-4 opacity-50" />
                      <p>No summary files found. Process a video to generate summaries.</p>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <div className="flex gap-2">
                      <Dialog>
                        <DialogTrigger asChild>
                          <Button variant="outline" size="sm" onClick={() => setShowExportOptions(true)}>
                            <Download className="mr-2 h-4 w-4" />
                            Export
                          </Button>
                        </DialogTrigger>
                        <DialogContent>
                          <DialogHeader>
                            <DialogTitle>Export Summary</DialogTitle>
                            <DialogDescription>Choose a format to export your summary</DialogDescription>
                          </DialogHeader>
                          <div className="grid gap-4 py-4">
                            <div className="grid grid-cols-2 gap-4">
                              <Button variant="outline" onClick={() => handleExport("pdf")}>
                                <FileText className="mr-2 h-4 w-4" />
                                PDF Document
                              </Button>
                              <Button variant="outline" onClick={() => handleExport("text")}>
                                <FileText className="mr-2 h-4 w-4" />
                                Text File
                              </Button>
                              <Button variant="outline" onClick={() => handleExport("word")}>
                                <FileText className="mr-2 h-4 w-4" />
                                Word Document
                              </Button>
                              <Button variant="outline" onClick={() => handleExport("markdown")}>
                                <FileText className="mr-2 h-4 w-4" />
                                Markdown
                              </Button>
                            </div>
                          </div>
                          <DialogFooter>
                            <Button variant="outline" onClick={() => setShowExportOptions(false)}>
                              Cancel
                            </Button>
                          </DialogFooter>
                        </DialogContent>
                      </Dialog>

                      <Dialog>
                        <DialogTrigger asChild>
                          <Button variant="outline" size="sm">
                            <Share2 className="mr-2 h-4 w-4" />
                            Share
                          </Button>
                        </DialogTrigger>
                        <DialogContent>
                          <DialogHeader>
                            <DialogTitle>Share Summary</DialogTitle>
                            <DialogDescription>Share this summary with others</DialogDescription>
                          </DialogHeader>
                          <div className="grid gap-4 py-4">
                            <div className="space-y-2">
                              <Label htmlFor="share-email">Email</Label>
                              <Input id="share-email" placeholder="Enter email address" />
                            </div>
                            <div className="space-y-2">
                              <Label>Permission</Label>
                              <Select defaultValue="view">
                                <SelectTrigger>
                                  <SelectValue placeholder="Select permission" />
                                </SelectTrigger>
                                <SelectContent>
                                  <SelectItem value="view">View only</SelectItem>
                                  <SelectItem value="edit">Can edit</SelectItem>
                                </SelectContent>
                              </Select>
                            </div>
                            <div className="space-y-2">
                              <Label>Or share via link</Label>
                              <div className="flex gap-2">
                                <Input value="https://conciseclip.com/s/abc123" readOnly />
                                <Button variant="outline" size="sm">
                                  Copy
                                </Button>
                              </div>
                            </div>
                          </div>
                          <DialogFooter>
                            <Button variant="outline">Cancel</Button>
                            <Button>Share</Button>
                          </DialogFooter>
                        </DialogContent>
                      </Dialog>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        onClick={() => {
                          // Navigate to quiz generation
                          window.location.href = "/quiz"
                        }}
                      >
                        <HelpCircle className="mr-2 h-4 w-4" />
                        Generate Quiz
                      </Button>
                      <Button>Save to Library</Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>


          <div className="mt-8">
            <h2 className="text-xl font-bold mb-4">Recent Summaries</h2>
            {loadingVideos ? (
              <div className="text-center py-8 text-muted-foreground">Loading summaries...</div>
            ) : videos.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <FileText className="mx-auto h-12 w-12 mb-4 opacity-50" />
                <p>No summaries available. Process a video to generate summaries.</p>
              </div>
            ) : (
            <div className="grid gap-4 md:grid-cols-3">
                {videos
                  .filter((video) => video.has_summary)
                  .map((video) => {
                    const createdDate = new Date(video.created_at)
                    const now = new Date()
                    const diffTime = Math.abs(now.getTime() - createdDate.getTime())
                    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
                    const dateText = diffDays === 1 ? "1 day ago" : `${diffDays} days ago`
                    
                    return (
                      <Card key={video.name} className="overflow-hidden">
                        <div className="aspect-video w-full overflow-hidden bg-purple-100 dark:bg-purple-900 flex items-center justify-center">
                          <FileVideo className="h-16 w-16 text-purple-600 dark:text-purple-400" />
                  </div>
                  <CardHeader className="p-4">
                          <CardTitle className="text-lg line-clamp-2">{video.name}</CardTitle>
                    <CardDescription>
                            {dateText}
                    </CardDescription>
                  </CardHeader>
                  <CardFooter className="p-4 pt-0 flex justify-between">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                              setSelectedVideo(video.name)
                        setActiveTab("summary")
                      }}
                    >
                      <FileText className="mr-2 h-4 w-4" />
                      View
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                              router.push(`/quiz?video=${encodeURIComponent(video.name)}`)
                      }}
                    >
                      <HelpCircle className="mr-2 h-4 w-4" />
                      Quiz
                    </Button>
                  </CardFooter>
                </Card>
                    )
                  })}
            </div>
            )}
          </div>

          <div className="mt-8">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Summaries</CardTitle>
                <CheckCircle className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {videos.filter(v => v.has_summary).length}
                </div>
                <p className="text-xs text-muted-foreground">
                  {videos.filter(v => v.has_summary).length === 1 ? 'summary available' : 'summaries available'}
                </p>
              </CardContent>
            </Card>
          </div>
        </main>
      </div>
    </div>
  )
}
