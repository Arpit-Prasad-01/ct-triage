import { GoogleOAuthProvider } from "@react-oauth/google"
import { AuthProvider, RequireAuth } from "./lib/auth"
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
    <GoogleOAuthProvider clientId="347917185669-ukmqgfq94mehc2cm5fi3fi18b6370eq6.apps.googleusercontent.com"><BrowserRouter><AuthProvider>
      <Routes>
        <Route element={<SiteLayout />}>
          <Route path="/" element={<Lazy><HomePage /></Lazy>} />
          <Route path="/analyze" element={<RequireAuth><Lazy><AnalyzePage /></Lazy></RequireAuth>} />
          <Route path="/explorer" element={<RequireAuth><Lazy><ExplorerPage /></Lazy></RequireAuth>} />
          <Route path="/catalog" element={<RequireAuth><Lazy><CatalogPage /></Lazy></RequireAuth>} />
          <Route path="/how-it-works" element={<RequireAuth><Lazy><HowItWorksPage /></Lazy></RequireAuth>} />
          <Route path="/team" element={<RequireAuth><Lazy><AboutPage /></Lazy></RequireAuth>} />
          <Route path="/healthy-brain" element={<RequireAuth><Lazy><HealthyBrainPage /></Lazy></RequireAuth>} />
          <Route path="/login" element={<Lazy><AuthPage mode="login" /></Lazy>} />
          <Route path="/signup" element={<Lazy><AuthPage mode="signup" /></Lazy>} />
          <Route path="*" element={<Lazy><NotFoundPage /></Lazy>} />
        </Route>
      </Routes>
    </AuthProvider></BrowserRouter></GoogleOAuthProvider>
  )
}
