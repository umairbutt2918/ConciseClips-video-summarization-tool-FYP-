export function Background() {
  return (
    <>
      {/* Main background */}
      <div className="fixed inset-0 -z-10 bg-gradient-to-b from-white to-purple-50 dark:from-gray-950 dark:to-purple-950/30" />

      {/* Decorative elements */}
      <div className="fixed top-0 left-0 right-0 -z-10 h-[500px] w-full bg-gradient-to-br from-purple-100 via-purple-50/50 to-transparent opacity-60 dark:from-purple-900/20 dark:via-purple-900/5 dark:to-transparent blur-3xl" />
      <div className="fixed bottom-0 left-0 right-0 -z-10 h-[500px] w-full bg-gradient-to-tr from-purple-100 via-purple-50/50 to-transparent opacity-60 dark:from-purple-900/20 dark:via-purple-900/5 dark:to-transparent blur-3xl" />

      {/* Accent blobs */}
      <div className="fixed top-1/4 left-1/4 -z-10 h-[300px] w-[300px] rounded-full bg-purple-200/50 blur-3xl dark:bg-purple-900/20" />
      <div className="fixed bottom-1/4 right-1/4 -z-10 h-[250px] w-[250px] rounded-full bg-indigo-200/50 blur-3xl dark:bg-indigo-900/20" />
    </>
  )
}
