"use client"

import { useEffect, useMemo, useState } from "react"
import {
  Users,
  FileVideo,
  BarChart3,
  LogOut,
  Search,
  MoreHorizontal,
  ChevronLeft,
  ChevronRight,
  HelpCircle,
  Shield,
  RefreshCw,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

export default function AdminDashboardPage() {
  const [searchQuery, setSearchQuery] = useState("")
  const [userSearchQuery, setUserSearchQuery] = useState("")
  const [videoSearchQuery, setVideoSearchQuery] = useState("")
  const [quizSearchQuery, setQuizSearchQuery] = useState("")
  const [activeTab, setActiveTab] = useState("dashboard")
  const [selectedModel, setSelectedModel] = useState("default")
  const [overview, setOverview] = useState({ users: 0, videos: 0, quizzes: 0, avg_processing_time: 0 })
  const [activity, setActivity] = useState<{ time: string; level: string; message: string }[]>([])
  const [usersData, setUsersData] = useState<any[]>([])
  const [videosData, setVideosData] = useState<any[]>([])
  const [quizzesData, setQuizzesData] = useState<any[]>([])
  const [usersPage, setUsersPage] = useState(1)
  const USERS_PER_PAGE = 10
  const [activityPage, setActivityPage] = useState(1)
  const ACTIVITIES_PER_PAGE = 15
  const [loading, setLoading] = useState(true)

  const handleAdminLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    window.location.href = "/login"
  }

  const adminHeaders = useMemo(() => {
    return {
      "Content-Type": "application/json",
      "X-Admin-Secret": process.env.NEXT_PUBLIC_ADMIN_SECRET || "admin-secret",
    }
  }, [])

  const apiBase = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:5000"

  useEffect(() => {
    async function fetchAdminData() {
      try {
        const [overviewRes, activityRes, usersRes, videosRes, quizzesRes] = await Promise.all([
          fetch(`${apiBase}/api/admin/analytics/overview`, { headers: adminHeaders }),
          fetch(`${apiBase}/api/admin/analytics/activity`, { headers: adminHeaders }),
          fetch(`${apiBase}/api/admin/users`, { headers: adminHeaders }),
          fetch(`${apiBase}/api/admin/videos`, { headers: adminHeaders }),
          fetch(`${apiBase}/api/admin/quizzes`, { headers: adminHeaders }),
        ])

        if (overviewRes.ok) {
          const data = await overviewRes.json()
          setOverview({
            users: data.users || 0,
            videos: data.videos || 0,
            quizzes: data.quizzes || 0,
            avg_processing_time: data.avg_processing_time || 0,
          })
        }
        if (activityRes.ok) {
          const data = await activityRes.json()
          setActivity(data.activity || [])
        }
        if (usersRes.ok) {
          const data = await usersRes.json()
          setUsersData(data.users || [])
        }
        if (videosRes.ok) {
          const data = await videosRes.json()
          setVideosData(data.videos || [])
        }
        if (quizzesRes.ok) {
          const data = await quizzesRes.json()
          setQuizzesData(data.quizzes || [])
        }
      } catch (err) {
        console.error("Failed to fetch admin data", err)
      } finally {
        setLoading(false)
      }
    }

    fetchAdminData()
  }, [adminHeaders, apiBase])

  // Reset page when search query changes
  useEffect(() => {
    setUsersPage(1)
  }, [userSearchQuery])

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <div className="hidden w-64 flex-col bg-muted p-4 md:flex">
        <div className="flex items-center gap-2 px-2 py-4">
          <Shield className="h-6 w-6" />
          <h1 className="text-xl font-bold">Admin Panel</h1>
        </div>
        <nav className="mt-8 flex flex-col gap-2">
          <Button variant="ghost" className="justify-start" onClick={() => setActiveTab("dashboard")}>
            <BarChart3 className="mr-2 h-5 w-5" />
            Dashboard
          </Button>
          <Button variant="ghost" className="justify-start" onClick={() => setActiveTab("users")}>
            <Users className="mr-2 h-5 w-5" />
            Users
          </Button>
          <Button variant="ghost" className="justify-start" onClick={() => setActiveTab("videos")}>
            <FileVideo className="mr-2 h-5 w-5" />
            Videos
          </Button>
          <Button variant="ghost" className="justify-start" onClick={() => setActiveTab("quizzes")}>
            <HelpCircle className="mr-2 h-5 w-5" />
            Quizzes
          </Button>
        </nav>
        <div className="mt-auto">
          <Button variant="ghost" className="w-full justify-start text-red-500" onClick={handleAdminLogout}>
            <LogOut className="mr-2 h-5 w-5" />
            Logout
          </Button>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 overflow-auto">
        <header className="border-b bg-background p-4">
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-bold md:text-2xl">Admin Dashboard</h1>
            <div className="flex items-center gap-4">
              <div className="relative w-64">
                <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search..."
                  className="pl-8"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <Badge variant="outline">Admin</Badge>
              <Avatar className="bg-white">
                <AvatarImage src="/user.logo.png" alt="Admin" />
                <AvatarFallback className="bg-white">AD</AvatarFallback>
              </Avatar>
            </div>
          </div>
        </header>

        <main className="container mx-auto p-4 md:p-6">
          <Tabs defaultValue="dashboard" value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="mb-4">
              <TabsTrigger value="dashboard">Dashboard</TabsTrigger>
              <TabsTrigger value="users">Users</TabsTrigger>
              <TabsTrigger value="videos">Videos</TabsTrigger>
              <TabsTrigger value="quizzes">Quizzes</TabsTrigger>
            </TabsList>

            <TabsContent value="dashboard" className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Users</CardTitle>
                    <Users className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">
                      {loading ? "..." : overview.users.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">Users</p>
                  </CardContent>
                </Card>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Videos Processed</CardTitle>
                    <FileVideo className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">
                      {loading ? "..." : overview.videos.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">Across all sources</p>
                  </CardContent>
                </Card>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Quizzes Generated</CardTitle>
                    <HelpCircle className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">
                      {loading ? "..." : overview.quizzes.toLocaleString()}
                    </div>
                    <p className="text-xs text-muted-foreground">Total quizzes</p>
                  </CardContent>
                </Card>
              </div>

              <div className="grid gap-4">
                <Card className="w-full">
                  <CardHeader>
                    <CardTitle>Recent Activity</CardTitle>
                    <CardDescription>Latest system events</CardDescription>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    <div className="space-y-4 break-words">
                      {(activity.length > 0 ? activity.slice((activityPage - 1) * ACTIVITIES_PER_PAGE, activityPage * ACTIVITIES_PER_PAGE) : [
                        { time: "—", level: "INFO", message: "No recent activity yet" },
                      ]).map((log, i) => {
                        const isGreenEvent = ["USER_LOGIN", "SUMMARY_START", "QUIZ_COMPLETE", "QUIZ_SUBMIT"].includes(log.level)
                        return (
                          <div key={i} className={`flex items-start gap-2 rounded-md border p-2 whitespace-pre-wrap ${isGreenEvent ? "bg-green-50 dark:bg-green-950/20 border-green-200 dark:border-green-800" : ""}`}>
                            <span className="text-xs text-muted-foreground shrink-0">{log.time}</span>
                            <Badge
                              variant={
                                isGreenEvent ? "default" :
                                log.level === "INFO" ? "default" : 
                                log.level === "WARN" ? "secondary" : 
                                "destructive"
                              }
                              className={`h-5 text-xs ${isGreenEvent ? "bg-green-600 hover:bg-green-700 text-white" : ""}`}
                            >
                              {log.level}
                            </Badge>
                            <span className={`text-sm break-words ${isGreenEvent ? "text-green-700 dark:text-green-300" : ""}`}>{log.message}</span>
                          </div>
                        )
                      })}
                    </div>
                    {activity.length > ACTIVITIES_PER_PAGE && (
                      <div className="flex items-center justify-between pt-4 border-t">
                        <div className="text-sm text-muted-foreground">
                          Showing {(activityPage - 1) * ACTIVITIES_PER_PAGE + 1}-
                          {Math.min(activityPage * ACTIVITIES_PER_PAGE, activity.length)} of {activity.length} activities
                        </div>
                        <div className="flex items-center space-x-2">
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={activityPage === 1}
                            onClick={() => setActivityPage((p) => Math.max(1, p - 1))}
                          >
                            <ChevronLeft className="h-4 w-4" />
                          </Button>
                          <span className="text-sm px-2">
                            Page {activityPage} / {Math.max(1, Math.ceil(activity.length / ACTIVITIES_PER_PAGE))}
                          </span>
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={activityPage >= Math.ceil(activity.length / ACTIVITIES_PER_PAGE)}
                            onClick={() => setActivityPage((p) => p + 1)}
                          >
                            <ChevronRight className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    )}
                  </CardContent>
                  <CardFooter>
                    <Button variant="outline" size="sm" className="w-full">
                      View All Logs
                    </Button>
                  </CardFooter>
                </Card>
              </div>
            </TabsContent>

            <TabsContent value="users" className="space-y-4">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>User Management</CardTitle>
                      <CardDescription>Manage user accounts and permissions</CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-end mb-4">
                    <div className="relative w-64">
                      <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                      <Input 
                        placeholder="Search users..." 
                        className="pl-8" 
                        value={userSearchQuery}
                        onChange={(e) => setUserSearchQuery(e.target.value)}
                      />
                    </div>
                  </div>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[100px]">ID</TableHead>
                        <TableHead>Name</TableHead>
                        <TableHead>Email</TableHead>
                        <TableHead>Role</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Last Login</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {(usersData.length > 0 ? usersData
                        .filter((user) => {
                          if (!userSearchQuery) return true
                          const query = userSearchQuery.toLowerCase()
                          return (
                            user.email?.toLowerCase().includes(query) ||
                            user.first_name?.toLowerCase().includes(query) ||
                            user.last_name?.toLowerCase().includes(query) ||
                            `${user.first_name || ""} ${user.last_name || ""}`.toLowerCase().includes(query) ||
                            user.id?.toString().includes(query)
                          )
                        })
                        .slice((usersPage - 1) * USERS_PER_PAGE, usersPage * USERS_PER_PAGE) : []).map((user) => (
                        <TableRow key={user.id}>
                          <TableCell className="font-medium">{user.id}</TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              <Avatar className="h-8 w-8 bg-white">
                                <AvatarImage src="/user.logo.png" alt="User" />
                                <AvatarFallback className="bg-white">{(user.first_name || "?").charAt(0)}</AvatarFallback>
                              </Avatar>
                              {`${user.first_name || ""} ${user.last_name || ""}`.trim() || user.email}
                            </div>
                          </TableCell>
                          <TableCell>{user.email}</TableCell>
                          <TableCell>
                            <Badge variant="outline">{user.role || "user"}</Badge>
                          </TableCell>
                          <TableCell>
                            <Badge
                              variant={
                                (user.status || "active").toLowerCase() === "active"
                                  ? "default"
                                  : (user.status || "").toLowerCase() === "inactive"
                                    ? "secondary"
                                    : "destructive"
                              }
                            >
                              {user.status || "active"}
                            </Badge>
                          </TableCell>
                          <TableCell>{user.lastLogin || "—"}</TableCell>
                          <TableCell className="text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" className="h-8 w-8 p-0">
                                  <span className="sr-only">Open menu</span>
                                  <MoreHorizontal className="h-4 w-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuLabel>Actions</DropdownMenuLabel>
                                <DropdownMenuItem
                                  onClick={() => {
                                    window.open(`/profile?user=${encodeURIComponent(user.id)}`, "_blank")
                                  }}
                                >
                                  View profile
                                </DropdownMenuItem>
                                <DropdownMenuSeparator />
                                <DropdownMenuItem
                                  className="text-red-600"
                                  onClick={() => {
                                    const token = localStorage.getItem('token')
                                    fetch(`${apiBase}/api/admin/users/${encodeURIComponent(user.id)}`, {
                                      method: "DELETE",
                                      headers: {
                                        "Content-Type": "application/json",
                                        ...(token ? { Authorization: `Bearer ${token}` } : {}),
                                        ...adminHeaders,
                                      },
                                    }).then(() => {
                                      setUsersData((prev) => prev.filter((u) => u.id !== user.id))
                                    }).catch((err) => console.error("Delete user failed", err))
                                  }}
                                >
                                  Delete user
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </TableCell>
                        </TableRow>
                      ))}
                      {usersData.filter((user) => {
                        if (!userSearchQuery) return true
                        const query = userSearchQuery.toLowerCase()
                        return (
                          user.email?.toLowerCase().includes(query) ||
                          user.first_name?.toLowerCase().includes(query) ||
                          user.last_name?.toLowerCase().includes(query) ||
                          `${user.first_name || ""} ${user.last_name || ""}`.toLowerCase().includes(query) ||
                          user.id?.toString().includes(query)
                        )
                      }).length === 0 && (
                        <TableRow>
                          <TableCell colSpan={7} className="text-center text-muted-foreground">
                            {loading ? "Loading users..." : userSearchQuery ? "No users match your search" : "No users found"}
                          </TableCell>
                        </TableRow>
                      )}
                    </TableBody>
                  </Table>
                  <div className="flex items-center justify-between py-4">
                    <div className="text-sm text-muted-foreground">
                      Showing {(usersPage - 1) * USERS_PER_PAGE + 1}-
                      {Math.min(usersPage * USERS_PER_PAGE, usersData.filter((user) => {
                        if (!userSearchQuery) return true
                        const query = userSearchQuery.toLowerCase()
                        return (
                          user.email?.toLowerCase().includes(query) ||
                          user.first_name?.toLowerCase().includes(query) ||
                          user.last_name?.toLowerCase().includes(query) ||
                          `${user.first_name || ""} ${user.last_name || ""}`.toLowerCase().includes(query) ||
                          user.id?.toString().includes(query)
                        )
                      }).length)} of {usersData.filter((user) => {
                        if (!userSearchQuery) return true
                        const query = userSearchQuery.toLowerCase()
                        return (
                          user.email?.toLowerCase().includes(query) ||
                          user.first_name?.toLowerCase().includes(query) ||
                          user.last_name?.toLowerCase().includes(query) ||
                          `${user.first_name || ""} ${user.last_name || ""}`.toLowerCase().includes(query) ||
                          user.id?.toString().includes(query)
                        )
                      }).length} users
                    </div>
                    <div className="flex items-center space-x-2">
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={usersPage === 1}
                        onClick={() => setUsersPage((p) => Math.max(1, p - 1))}
                      >
                        <ChevronLeft className="h-4 w-4" />
                      </Button>
                      <span className="text-sm px-2">
                        Page {usersPage} / {Math.max(1, Math.ceil((usersData.filter((user) => {
                          if (!userSearchQuery) return true
                          const query = userSearchQuery.toLowerCase()
                          return (
                            user.email?.toLowerCase().includes(query) ||
                            user.first_name?.toLowerCase().includes(query) ||
                            user.last_name?.toLowerCase().includes(query) ||
                            `${user.first_name || ""} ${user.last_name || ""}`.toLowerCase().includes(query) ||
                            user.id?.toString().includes(query)
                          )
                        }).length || 0) / USERS_PER_PAGE))}
                      </span>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={usersPage >= Math.ceil((usersData.filter((user) => {
                          if (!userSearchQuery) return true
                          const query = userSearchQuery.toLowerCase()
                          return (
                            user.email?.toLowerCase().includes(query) ||
                            user.first_name?.toLowerCase().includes(query) ||
                            user.last_name?.toLowerCase().includes(query) ||
                            `${user.first_name || ""} ${user.last_name || ""}`.toLowerCase().includes(query) ||
                            user.id?.toString().includes(query)
                          )
                        }).length || 0) / USERS_PER_PAGE)}
                        onClick={() => setUsersPage((p) => p + 1)}
                      >
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            <TabsContent value="quizzes" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Quizzes</CardTitle>
                  <CardDescription>All quizzes across users</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-end mb-4">
                    <div className="relative w-64">
                      <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                      <Input 
                        placeholder="Search quizzes..." 
                        className="pl-8" 
                        value={quizSearchQuery}
                        onChange={(e) => setQuizSearchQuery(e.target.value)}
                      />
                    </div>
                  </div>
                  {quizzesData.filter((quiz) => {
                    if (!quizSearchQuery) return true
                    const query = quizSearchQuery.toLowerCase()
                    return (
                      quiz.video_name?.toLowerCase().includes(query) ||
                      quiz.user_name?.toLowerCase().includes(query) ||
                      quiz.quiz_filename?.toLowerCase().includes(query) ||
                      quiz.quiz_id?.toLowerCase().includes(query) ||
                      quiz.user_id?.toString().includes(query)
                    )
                  }).length === 0 && (
                    <div className="text-center py-6 text-muted-foreground">
                      {quizSearchQuery ? "No quizzes match your search" : "No quizzes found."}
                    </div>
                  )}
                  {quizzesData.filter((quiz) => {
                    if (!quizSearchQuery) return true
                    const query = quizSearchQuery.toLowerCase()
                    return (
                      quiz.video_name?.toLowerCase().includes(query) ||
                      quiz.user_name?.toLowerCase().includes(query) ||
                      quiz.quiz_filename?.toLowerCase().includes(query) ||
                      quiz.quiz_id?.toLowerCase().includes(query) ||
                      quiz.user_id?.toString().includes(query)
                    )
                  }).length > 0 && (
                    <Table>
                      <TableHeader>
                        <TableRow>
                        <TableHead className="w-[100px]">Quiz ID</TableHead>
                        <TableHead>Video</TableHead>
                        <TableHead>User</TableHead>
                        <TableHead>Questions</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Latest Score</TableHead>
                        <TableHead>Created</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {quizzesData
                          .filter((quiz) => {
                            if (!quizSearchQuery) return true
                            const query = quizSearchQuery.toLowerCase()
                            return (
                              quiz.video_name?.toLowerCase().includes(query) ||
                              quiz.user_name?.toLowerCase().includes(query) ||
                              quiz.quiz_filename?.toLowerCase().includes(query) ||
                              quiz.quiz_id?.toLowerCase().includes(query) ||
                              quiz.user_id?.toString().includes(query)
                            )
                          })
                          .map((quiz, idx) => (
                          <TableRow key={`${quiz.quiz_filename}-${idx}`}>
                            <TableCell className="font-medium">{quiz.quiz_id || quiz.quiz_filename}</TableCell>
                            <TableCell>{quiz.video_name || "—"}</TableCell>
                          <TableCell>{quiz.user_name || quiz.user_id || "—"}</TableCell>
                            <TableCell>{quiz.num_questions || "—"}</TableCell>
                            <TableCell>
                              <Badge variant={quiz.status === "unsolved" ? "secondary" : "default"}>
                                {quiz.status || "—"}
                              </Badge>
                            </TableCell>
                            <TableCell>{quiz.latest_score != null ? `${quiz.latest_score}%` : "—"}</TableCell>
                            <TableCell>{quiz.created_at ? new Date(quiz.created_at).toLocaleString() : "—"}</TableCell>
                          <TableCell className="text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" className="h-8 w-8 p-0">
                                  <span className="sr-only">Open menu</span>
                                  <MoreHorizontal className="h-4 w-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuLabel>Actions</DropdownMenuLabel>
                                <DropdownMenuItem
                                  className="text-red-600"
                                  onClick={() => {
                                    const token = localStorage.getItem('token')
                                    fetch(`${apiBase}/api/admin/quizzes/${encodeURIComponent(quiz.quiz_filename)}?user_id=${encodeURIComponent(quiz.user_id)}`, {
                                      method: "DELETE",
                                      headers: {
                                        "Content-Type": "application/json",
                                        ...(token ? { Authorization: `Bearer ${token}` } : {}),
                                        ...adminHeaders,
                                      },
                                    }).then(() => {
                                      setQuizzesData((prev) => prev.filter((q) => q.quiz_filename !== quiz.quiz_filename))
                                    }).catch((err) => console.error("Delete quiz failed", err))
                                  }}
                                >
                                  Delete
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  )}
                </CardContent>
              </Card>
            </TabsContent>


            <TabsContent value="videos" className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Video Management</CardTitle>
          <CardDescription>Monitor and manage processed videos</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-end mb-4">
                    <div className="relative w-64">
                      <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                      <Input 
                        placeholder="Search videos..." 
                        className="pl-8" 
                        value={videoSearchQuery}
                        onChange={(e) => setVideoSearchQuery(e.target.value)}
                      />
                    </div>
                  </div>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[100px]">ID</TableHead>
                        <TableHead>Title</TableHead>
                        <TableHead>User</TableHead>
                        <TableHead>Date</TableHead>
                        <TableHead>Duration</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {(videosData.length > 0 ? videosData
                        .filter((video) => {
                          if (!videoSearchQuery) return true
                          const query = videoSearchQuery.toLowerCase()
                          return (
                            video.title?.toLowerCase().includes(query) ||
                            video.name?.toLowerCase().includes(query) ||
                            video.user_name?.toLowerCase().includes(query) ||
                            video.user_id?.toString().includes(query) ||
                            video.id?.toString().includes(query)
                          )
                        }) : []).map((video) => (
                        <TableRow key={video.id}>
                          <TableCell className="font-medium">{video.id}</TableCell>
                          <TableCell>{video.title}</TableCell>
                          <TableCell>{video.user_name || video.user_id || "—"}</TableCell>
                          <TableCell>{video.created_at || "—"}</TableCell>
                          <TableCell>{video.duration || "—"}</TableCell>
                          <TableCell>
                            <Badge
                              variant={
                                (video.status || "completed").toLowerCase() === "completed"
                                  ? "default"
                                  : (video.status || "").toLowerCase() === "processing"
                                    ? "secondary"
                                    : "destructive"
                              }
                            >
                              {video.status}
                            </Badge>
                          </TableCell>
                          <TableCell className="text-right">
                            <DropdownMenu>
                              <DropdownMenuTrigger asChild>
                                <Button variant="ghost" className="h-8 w-8 p-0">
                                  <span className="sr-only">Open menu</span>
                                  <MoreHorizontal className="h-4 w-4" />
                                </Button>
                              </DropdownMenuTrigger>
                              <DropdownMenuContent align="end">
                                <DropdownMenuLabel>Actions</DropdownMenuLabel>
                                <DropdownMenuItem
                                  className="text-red-600"
                                  onClick={() => {
                                    const token = localStorage.getItem('token')
                                    fetch(`${apiBase}/api/admin/videos/${encodeURIComponent(video.id || video.title)}`, {
                                      method: "DELETE",
                                      headers: {
                                        "Content-Type": "application/json",
                                        ...(token ? { Authorization: `Bearer ${token}` } : {}),
                                        ...adminHeaders,
                                      },
                                    }).then(() => {
                                      setVideosData((prev) => prev.filter((v) => v.id !== video.id))
                                    }).catch((err) => console.error("Delete video failed", err))
                                  }}
                                >
                                  Delete
                                </DropdownMenuItem>
                              </DropdownMenuContent>
                            </DropdownMenu>
                          </TableCell>
                        </TableRow>
                      ))}
                      {videosData.filter((video) => {
                        if (!videoSearchQuery) return true
                        const query = videoSearchQuery.toLowerCase()
                        return (
                          video.title?.toLowerCase().includes(query) ||
                          video.name?.toLowerCase().includes(query) ||
                          video.user_name?.toLowerCase().includes(query) ||
                          video.user_id?.toString().includes(query) ||
                          video.id?.toString().includes(query)
                        )
                      }).length === 0 && (
                        <TableRow>
                          <TableCell colSpan={7} className="text-center text-muted-foreground">
                            {loading ? "Loading videos..." : videoSearchQuery ? "No videos match your search" : "No videos found"}
                          </TableCell>
                        </TableRow>
                      )}
                    </TableBody>
                  </Table>
                  <div className="flex items-center justify-between py-4">
                    <div className="text-sm text-muted-foreground">Showing 5 of 123 videos</div>
                    <div className="flex items-center space-x-2">
                      <Button variant="outline" size="sm">
                        <ChevronLeft className="h-4 w-4" />
                      </Button>
                      <Button variant="outline" size="sm">
                        1
                      </Button>
                      <Button variant="outline" size="sm">
                        2
                      </Button>
                      <Button variant="outline" size="sm">
                        3
                      </Button>
                      <Button variant="outline" size="sm">
                        <ChevronRight className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </main>
      </div>
    </div>
  )
}
