"use client"

import { useState, useEffect } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { Github, Mail, Loader2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

export default function LoginPage() {
  const router = useRouter()
  const [isLoading, setIsLoading] = useState(false)
  const [isCheckingAuth, setIsCheckingAuth] = useState(true)
  const [formData, setFormData] = useState({
    email: "",
    password: ""
  })
  const [errors, setErrors] = useState({})

  // Check if user is already logged in
  useEffect(() => {
    const token = localStorage.getItem('token')
    if (token) {
      // Verify token with backend
      verifyToken(token)
    } else {
      setIsCheckingAuth(false)
    }
  }, [])

  const verifyToken = async (token) => {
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
        if (data.valid && data.user) {
          // Token is valid, redirect to dashboard
          console.log('Token is valid, redirecting to dashboard')
          router.push('/dashboard')
        } else {
          // Invalid response, remove token
          console.log('Invalid token response, removing token')
          localStorage.removeItem('token')
          localStorage.removeItem('user')
          setIsCheckingAuth(false)
        }
      } else {
        // Token is invalid, remove it
        console.log('Token verification failed, removing token')
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        setIsCheckingAuth(false)
      }
    } catch (error) {
      // Network error, remove token and stay on login page
      console.log('Network error during token verification:', error)
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      setIsCheckingAuth(false)
      // Don't redirect on network error - let user try to login
    }
  }

  const handleInputChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
    // Clear error when user starts typing
    if (errors[name]) {
      setErrors(prev => ({
        ...prev,
        [name]: ""
      }))
    }
  }

  const validateForm = () => {
    const newErrors = {}
    
    if (!formData.email.trim()) {
      newErrors.email = "Email is required"
    } else if (!/\S+@\S+\.\S+/.test(formData.email)) {
      newErrors.email = "Email is invalid"
    }
    
    if (!formData.password) {
      newErrors.password = "Password is required"
    }
    
    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    console.log('Login form submitted')
    console.log('Form data:', formData)
    
    if (!validateForm()) {
      console.log('Form validation failed')
      console.log('Errors:', errors)
      return
    }
    
    setIsLoading(true)
    console.log('Making login request...')
    
    try {
      const requestBody = {
        email: formData.email,
        password: formData.password
      }
      console.log('Request body:', requestBody)
      
      const response = await fetch('http://localhost:5000/api/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody)
      })
      
      console.log('Response status:', response.status)
      console.log('Response headers:', response.headers)
      
      const data = await response.json()
      console.log('Response data:', data)
      
      if (response.ok) {
        // Store token and user data in localStorage
        localStorage.setItem('token', data.token)
        localStorage.setItem('user', JSON.stringify(data.user))
        
        console.log('Login successful, redirecting to dashboard')
        // Redirect to dashboard
        router.push('/dashboard')
      } else {
        console.log('Login failed:', data.error)
        setErrors({ submit: data.error || 'Login failed' })
      }
    } catch (error) {
      console.log('Network error:', error)
      console.log('Error details:', error.message)
      setErrors({ submit: 'Network error. Please try again.' })
    } finally {
      setIsLoading(false)
    }
  }

  // Show loading state while checking authentication
  if (isCheckingAuth) {
    return (
      <div className="container flex h-screen w-screen flex-col items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
          <p className="mt-4 text-muted-foreground">Checking authentication...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="container flex h-screen w-screen flex-col items-center justify-center">
      <div className="mx-auto flex w-full flex-col justify-center space-y-6 sm:w-[350px]">
        <div className="flex flex-col space-y-2 text-center">
          <h1 className="text-2xl font-semibold tracking-tight bg-gradient-to-r from-purple-700 to-indigo-700 bg-clip-text text-transparent dark:from-purple-400 dark:to-indigo-400">
            Welcome back
          </h1>
          <p className="text-sm text-muted-foreground">Enter your email to sign in to your account</p>
        </div>
        <Card className="bg-white/80 backdrop-blur-sm border-purple-100 dark:bg-black/50 dark:border-purple-900/50">
          <CardHeader className="space-y-1">
            <CardTitle className="text-xl text-purple-800 dark:text-purple-300">Sign in</CardTitle>
            <CardDescription>Choose your preferred sign in method</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4">
            <div className="grid grid-cols-1 gap-3">
              <Button
                variant="outline"
                className="border-purple-200 hover:bg-purple-50 hover:text-purple-800 dark:border-purple-800 dark:hover:bg-purple-950 dark:hover:text-purple-300"
              >
                <Mail className="mr-2 h-4 w-4" />
                Continue with Google
              </Button>
            </div>
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-purple-200 dark:border-purple-800" />
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-background px-2 text-muted-foreground">Or continue with</span>
              </div>
            </div>
            <form onSubmit={handleSubmit} className="grid gap-4">
              <div className="grid gap-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  name="email"
                  type="email"
                  placeholder="m@example.com"
                  value={formData.email}
                  onChange={handleInputChange}
                  className={`bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm ${errors.email ? 'border-red-500' : ''}`}
                />
                {errors.email && <p className="text-xs text-red-500">{errors.email}</p>}
              </div>
              <div className="grid gap-2">
                <div className="flex items-center justify-between">
                  <Label htmlFor="password">Password</Label>
                  <Link
                    href="/forgot-password"
                    className="text-sm text-purple-700 underline-offset-4 hover:underline dark:text-purple-400"
                  >
                    Forgot password?
                  </Link>
                </div>
                <Input 
                  id="password" 
                  name="password"
                  type="password" 
                  value={formData.password}
                  onChange={handleInputChange}
                  className={`bg-white/70 dark:bg-gray-950/70 backdrop-blur-sm ${errors.password ? 'border-red-500' : ''}`} 
                />
                {errors.password && <p className="text-xs text-red-500">{errors.password}</p>}
              </div>
              {errors.submit && <p className="text-xs text-red-500">{errors.submit}</p>}
              
              <Button 
                type="submit" 
                className="w-full bg-purple-600 hover:bg-purple-700 dark:bg-purple-700 dark:hover:bg-purple-800"
                disabled={isLoading}
              >
                {isLoading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Signing In...
                  </>
                ) : (
                  'Sign In'
                )}
              </Button>
            </form>
          </CardContent>
          <CardFooter className="flex flex-col">
            <p className="mt-4 text-center text-sm text-muted-foreground">
              Don&apos;t have an account?{" "}
              <Link href="/signup" className="text-purple-700 underline-offset-4 hover:underline dark:text-purple-400">
                Sign up
              </Link>
            </p>
          </CardFooter>
        </Card>
      </div>
    </div>
  )
}
