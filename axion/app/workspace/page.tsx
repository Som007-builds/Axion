import type { Metadata } from 'next'
import Workspace from './workspace'

export const metadata: Metadata = {
  title: 'Research workspace · Axion',
  description:
    'Start with an idea or bring your research. Read papers, save evidence and revisit your decisions.',
}

export default function WorkspacePage() {
  return <Workspace />
}
