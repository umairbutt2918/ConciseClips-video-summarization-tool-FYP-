"use client"

import { useState, useEffect } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { ChevronLeft, Save, User, Clock, FileVideo, CheckCircle, X, LogOut } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Separator } from "@/components/ui/separator"
import { Checkbox } from "@/components/ui/checkbox"
import { Textarea } from "@/components/ui/textarea"
import { Badge } from "@/components/ui/badge"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"

export default function ProfilePage() {
  const router = useRouter()
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isEditing, setIsEditing] = useState(false)
  const [firstName, setFirstName] = useState("")
  const [lastName, setLastName] = useState("")
  const [email, setEmail] = useState("")
  const [bio, setBio] = useState("")
  const [showValidationError, setShowValidationError] = useState(false)
  const [showUpdateSuccess, setShowUpdateSuccess] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [activeTab, setActiveTab] = useState("account")
  const [historyItems, setHistoryItems] = useState<any[]>([])

  // Check authentication and load user data
  useEffect(() => {
    checkAuth()
  }, [])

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
        setFirstName(data.user.first_name || '')
        setLastName(data.user.last_name || '')
        setEmail(data.user.email || '')
        setBio(data.user.bio || '')
        await fetchHistory()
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

  const fetchHistory = async () => {
    try {
      const token = localStorage.getItem('token')
      if (!token) return
      const response = await fetch('http://localhost:5000/api/summary-files', {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      })
      if (response.ok) {
        const data = await response.json()
        const summaryItems = (data.transcription_summaries || []).map((item) => ({
          title: item.filename,
          path: item.path,
          mtime: item.mtime,
          size_mb: item.size_mb,
          type: "summary",
        }))
        // fetch videos
        const videosRes = await fetch('http://localhost:5000/api/videos', {
          headers: {
            'Authorization': `Bearer ${token}`,
          },
        })
        let videoItems: any[] = []
        if (videosRes.ok) {
          const vdata = await videosRes.json()
          videoItems = (vdata.videos || []).map((v: any) => ({
            title: v.name,
            path: '',
            mtime: v.created_at ? Date.parse(v.created_at) / 1000 : null,
            size_mb: null,
            type: "video",
          }))
        }
        setHistoryItems([...videoItems, ...summaryItems])
      }
    } catch (error) {
      console.error('Failed to load history', error)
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
          },
        })
      }
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    }
  }

  const handleSaveProfile = async () => {
    // Validate required fields
    if (!firstName || !lastName) {
      setShowValidationError(true)
      return
    }

    setShowValidationError(false)
    setIsSaving(true)
    
    try {
      const token = localStorage.getItem('token')
      if (!token) {
        console.error('No token found')
        alert('Please log in again')
        router.push('/login')
        return
      }

      const response = await fetch('http://localhost:5000/api/auth/profile', {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          first_name: firstName,
          last_name: lastName,
          bio: bio
        })
      })

      if (response.ok) {
        const data = await response.json()
        setUser(data.user)
        setIsEditing(false)
        setShowUpdateSuccess(true)
        // Reset validation error on success
        setShowValidationError(false)
      } else {
        const errorData = await response.json().catch(() => ({ error: 'Unknown error' }))
        console.error('Profile update failed:', errorData)
        alert(`Failed to update profile: ${errorData.error || 'Unknown error'}`)
      }
    } catch (error) {
      console.error('Profile update error:', error)
      alert(`Error updating profile: ${error instanceof Error ? error.message : 'Unknown error'}`)
    } finally {
      setIsSaving(false)
    }
  }

  // Show loading state while checking authentication
  if (isLoading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
            <p className="mt-4 text-muted-foreground">Loading profile...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-6">
        <Button variant="ghost" size="sm" asChild>
          <Link href="/dashboard">
            <ChevronLeft className="mr-2 h-4 w-4" />
            Back to Dashboard
          </Link>
        </Button>
      </div>

      <div className="grid gap-8 md:grid-cols-[1fr_3fr]">
        <Card>
          <CardContent className="p-6">
            <div className="flex flex-col items-center space-y-4">
              <Avatar className="h-24 w-24 bg-white">
                <AvatarImage src="/user.logo.png" alt="User" />
                <AvatarFallback className="text-2xl bg-white">
                  {user ? `${user.first_name?.[0] || ''}${user.last_name?.[0] || ''}` : 'U'}
                </AvatarFallback>
              </Avatar>
              <div className="text-center">
                <h2 className="text-xl font-bold">{firstName} {lastName}</h2>
                <p className="text-sm text-muted-foreground">{email}</p>
              </div>
              <Button variant="outline" size="sm" className="w-full">
                Change Avatar
              </Button>
            </div>

            <Separator className="my-6" />

            <nav className="space-y-2">
              <Button variant="ghost" className="w-full justify-start" onClick={() => setActiveTab("account")}>
                <User className="mr-2 h-4 w-4" />
                Account
              </Button>
              <Button variant="ghost" className="w-full justify-start" onClick={() => setActiveTab("history")}>
                <Clock className="mr-2 h-4 w-4" />
                History
              </Button>
              <Button variant="ghost" className="w-full justify-start" onClick={() => setActiveTab("subscription")}>
                <FileVideo className="mr-2 h-4 w-4" />
                Subscription
              </Button>
              <Button variant="ghost" className="w-full justify-start text-red-500" onClick={handleLogout}>
                <LogOut className="mr-2 h-4 w-4" />
                Logout
              </Button>
            </nav>
          </CardContent>
        </Card>

        <div className="space-y-8">
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList>
              <TabsTrigger value="account">Account</TabsTrigger>
              <TabsTrigger value="history">History</TabsTrigger>
              <TabsTrigger value="subscription">Subscription</TabsTrigger>
            </TabsList>
            <TabsContent value="account" className="space-y-4">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Profile Information</CardTitle>
                      <CardDescription>Update your account details</CardDescription>
                    </div>
                    <Button variant="outline" onClick={() => setIsEditing(!isEditing)}>
                      {isEditing ? "Cancel" : "Edit Profile"}
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid gap-4 md:grid-cols-2">
                    <div className="space-y-2">
                      <Label htmlFor="first-name">
                        First Name <span className="text-red-500">*</span>
                      </Label>
                      <Input
                        id="first-name"
                        value={firstName}
                        onChange={(e) => setFirstName(e.target.value)}
                        readOnly={!isEditing}
                        required
                        className={showValidationError && !firstName ? "border-red-500" : ""}
                      />
                      {showValidationError && !firstName && (
                        <p className="text-xs text-red-500">First name is required</p>
                      )}
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="last-name">
                        Last Name <span className="text-red-500">*</span>
                      </Label>
                      <Input
                        id="last-name"
                        value={lastName}
                        onChange={(e) => setLastName(e.target.value)}
                        readOnly={!isEditing}
                        required
                        className={showValidationError && !lastName ? "border-red-500" : ""}
                      />
                      {showValidationError && !lastName && (
                        <p className="text-xs text-red-500">Last name is required</p>
                      )}
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="username">
                      Username
                    </Label>
                    <Input
                      id="username"
                      value={`${firstName.toLowerCase()}.${lastName.toLowerCase()}`}
                      readOnly={true}
                      className="bg-gray-50 dark:bg-gray-800 cursor-not-allowed"
                    />
                    <p className="text-xs text-muted-foreground">Username is auto-generated from your name</p>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="email">
                      Email
                    </Label>
                    <Input
                      id="email"
                      type="email"
                      value={email}
                      readOnly={true}
                      className="bg-gray-50 dark:bg-gray-800 cursor-not-allowed"
                    />
                    <p className="text-xs text-muted-foreground">Email cannot be changed</p>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="bio">Bio</Label>
                    <Textarea
                      id="bio"
                      placeholder="Tell us about yourself"
                      value={bio}
                      onChange={(e) => setBio(e.target.value)}
                      readOnly={!isEditing}
                      className="min-h-[100px] resize-none"
                    />
                  </div>
                </CardContent>
                <CardFooter className="flex justify-end">
                  {isEditing && (
                    <Button 
                      type="button"
                      onClick={handleSaveProfile} 
                      disabled={isSaving}
                    >
                      <Save className="mr-2 h-4 w-4" />
                      {isSaving ? 'Saving...' : 'Save Changes'}
                    </Button>
                  )}
                </CardFooter>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Email Preferences</CardTitle>
                  <CardDescription>Manage your email notification settings</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex items-center space-x-2">
                    <Checkbox id="marketing" />
                    <label
                      htmlFor="marketing"
                      className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                    >
                      Marketing emails
                    </label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Checkbox id="social" defaultChecked />
                    <label
                      htmlFor="social"
                      className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                    >
                      Social updates
                    </label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Checkbox id="security" defaultChecked />
                    <label
                      htmlFor="security"
                      className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                    >
                      Security alerts
                    </label>
                  </div>
                </CardContent>
                <CardFooter>
                  <Button variant="outline">Save Preferences</Button>
                </CardFooter>
              </Card>
            </TabsContent>

            <TabsContent value="history">
              <Card>
                <CardHeader>
                  <CardTitle>Video Summary History</CardTitle>
                  <CardDescription>Your recently generated video summaries</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {historyItems.length === 0 && (
                      <p className="text-sm text-muted-foreground">No summaries yet.</p>
                    )}
                    {historyItems.map((item, idx) => (
                      <div key={idx} className="flex items-start gap-4 rounded-lg border p-4">
                        <div className="h-12 w-12 rounded bg-muted flex items-center justify-center">
                          <FileVideo className="h-6 w-6 text-primary" />
                        </div>
                        <div className="flex-1 space-y-1">
                          <div className="flex items-center justify-between">
                            <h4 className="font-medium">{item.title}</h4>
                            <span className="text-xs text-muted-foreground">
                              {item.mtime ? new Date(item.mtime * 1000).toLocaleDateString() : ""}
                            </span>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            {item.type === "video" ? "Processed video" : item.path}
                          </p>
                          <div className="flex gap-2">
                            {item.type === "summary" && (
                              <Button variant="ghost" size="sm" onClick={() => window.open(`http://localhost:5000/api/download-summary/${item.path}`, "_blank")}>
                                View / Download
                              </Button>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
                <CardFooter>
                  <Button variant="outline" className="w-full">
                    Load More
                  </Button>
                </CardFooter>
              </Card>
            </TabsContent>

            <TabsContent value="subscription">
              <Card>
                <CardHeader>
                  <CardTitle>Subscription Plan</CardTitle>
                  <CardDescription>Manage your subscription and billing</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="rounded-lg border p-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="font-medium">Free Plan</h3>
                        <p className="text-sm text-muted-foreground">Basic features with limited usage</p>
                      </div>
                      <Badge>Current Plan</Badge>
                    </div>
                    <Separator className="my-4" />
                    <ul className="space-y-2 text-sm">
                      <li className="flex items-center">
                        <CheckCircle className="mr-2 h-4 w-4 text-primary" />5 video summaries per month
                      </li>
                      <li className="flex items-center">
                        <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                        Max 10 minutes per video
                      </li>
                      <li className="flex items-center">
                        <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                        Basic summary format
                      </li>
                      <li className="flex items-center text-muted-foreground">
                        <X className="mr-2 h-4 w-4" />
                        Advanced AI features
                      </li>
                    </ul>
                  </div>

                  <div className="grid gap-4 md:grid-cols-2">
                    <Card>
                      <CardHeader className="pb-2">
                        <CardTitle>Pro Plan</CardTitle>
                        <CardDescription>$9.99/month</CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        <ul className="space-y-2 text-sm">
                          <li className="flex items-center">
                            <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                            Unlimited summaries
                          </li>
                          <li className="flex items-center">
                            <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                            Videos up to 60 minutes
                          </li>
                          <li className="flex items-center">
                            <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                            Advanced summary formats
                          </li>
                        </ul>
                      </CardContent>
                      <CardFooter>
                        <Button className="w-full">Upgrade</Button>
                      </CardFooter>
                    </Card>

                    <Card>
                      <CardHeader className="pb-2">
                        <CardTitle>Enterprise Plan</CardTitle>
                        <CardDescription>$29.99/month</CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        <ul className="space-y-2 text-sm">
                          <li className="flex items-center">
                            <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                            Everything in Pro
                          </li>
                          <li className="flex items-center">
                            <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                            Unlimited video length
                          </li>
                          <li className="flex items-center">
                            <CheckCircle className="mr-2 h-4 w-4 text-primary" />
                            API access
                          </li>
                        </ul>
                      </CardContent>
                      <CardFooter>
                        <Button className="w-full">Upgrade</Button>
                      </CardFooter>
                    </Card>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      </div>

      {/* Success Dialog */}
      <Dialog open={showUpdateSuccess} onOpenChange={setShowUpdateSuccess}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Profile Updated</DialogTitle>
            <DialogDescription>Your profile information has been successfully updated.</DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button onClick={() => setShowUpdateSuccess(false)}>OK</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
