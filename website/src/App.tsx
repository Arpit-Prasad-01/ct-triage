import { lazy, Suspense, type ReactNode } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import SiteLayout, { PageLoader } from './components/SiteLayout'

const HomePage = lazy(() => import('./pages/HomePage'))
const AnalyzePage = lazy(() => import('./pages/AnalyzePage'))
const ExplorerPage = lazy(() => import('./pages/BrainExplorerPage'))
const CatalogPage = lazy(() => import('./pages/CatalogPage'))
const HowItWorksPage = lazy(() => import('./pages/HowItWorksPage'))
const AboutPage = lazy(() => import('./pages/AboutPage'))
const HealthyBrainPage = lazy(() => import('./pages/HealthyBrainPage'))
const AuthPage = lazy(() => import('./pages/AuthPage'))
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'))

function Lazy({ children }: { children: ReactNode }) {
  return <Suspense fallback={<PageLoader />}>{children}</Suspense>
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<SiteLayout />}>
          <Route path="/" element={<Lazy><HomePage /></Lazy>} />
          <Route path="/analyze" element={<Lazy><AnalyzePage /></Lazy>} />
          <Route path="/explorer" element={<Lazy><ExplorerPage /></Lazy>} />
          <Route path="/catalog" element={<Lazy><CatalogPage /></Lazy>} />
          <Route path="/how-it-works" element={<Lazy><HowItWorksPage /></Lazy>} />
          <Route path="/team" element={<Lazy><AboutPage /></Lazy>} />
          <Route path="/healthy-brain" element={<Lazy><HealthyBrainPage /></Lazy>} />
          <Route path="/login" element={<Lazy><AuthPage mode="login" /></Lazy>} />
          <Route path="/signup" element={<Lazy><AuthPage mode="signup" /></Lazy>} />
          <Route path="*" element={<Lazy><NotFoundPage /></Lazy>} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
