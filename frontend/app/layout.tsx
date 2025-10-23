import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import { CopilotKit } from '@copilotkit/react-core'
import '@copilotkit/react-ui/styles.css'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'Weather Prediction Agent',
  description: 'AI-powered weather prediction with historical analysis',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <CopilotKit publicApiKey={process.env.NEXT_PUBLIC_COPILOT_API_KEY || "demo-key"}>
          {children}
        </CopilotKit>
      </body>
    </html>
  )
}
