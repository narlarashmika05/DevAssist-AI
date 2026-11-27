import { lazy, Suspense } from "react";
import { Link, Navigate, Route, Routes } from "react-router";
import ProtectedRoute from "./components/common/ProtectedRoute";
import AppLayout from "./components/layout/AppLayout";
import Spinner from "./components/common/Spinner";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";

// Code-split: heavy pages (markdown + syntax highlighting) load on demand.
const ChatPage = lazy(() => import("./pages/ChatPage"));
const CodeToolsPage = lazy(() => import("./pages/CodeToolsPage"));
const DocumentsPage = lazy(() => import("./pages/DocumentsPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const ProfilePage = lazy(() => import("./pages/ProfilePage"));
const StatusPage = lazy(() => import("./pages/StatusPage"));

function NotFound() {
  return (
    <div className="flex h-dvh flex-col items-center justify-center gap-3 bg-slate-950 text-slate-300">
      <p className="text-lg">Page not found</p>
      <Link to="/chat" className="text-indigo-400 hover:underline">Go to chat</Link>
    </div>
  );
}

const Loading = (
  <div className="flex h-full min-h-40 items-center justify-center">
    <Spinner label="Loading…" />
  </div>
);

export default function App() {
  return (
    <Suspense fallback={Loading}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/status" element={<StatusPage />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route index element={<Navigate to="/chat" replace />} />
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/chat/:conversationId" element={<ChatPage />} />
            <Route path="/code" element={<CodeToolsPage />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/profile" element={<ProfilePage />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  );
}
