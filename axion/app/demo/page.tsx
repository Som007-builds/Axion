import type { Metadata } from 'next'
import { Investigation } from './investigation'

export const metadata: Metadata = {
  title: 'One answer or forty? · Axion',
  description: 'Follow three papers from a reported accuracy gain to a test of what that gain costs.',
}

export default function DemoPage() {
  return <Investigation />
}
