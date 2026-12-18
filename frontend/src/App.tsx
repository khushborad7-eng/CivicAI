import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { DashboardLayout, PublicLayout } from "@/layouts/AppLayouts";
import { useAuth } from "@/contexts/AuthContext";
import { LandingPage } from "@/pages/public/LandingPage";
import { AboutPage, CommunityPage, HowItWorksPage, PublicIssueMapPage } from "@/pages/public/PublicPages";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "@/pages/public/AuthPages";
import { CitizenDashboard } from "@/pages/citizen/CitizenDashboard";
import { ReportIssuePage } from "@/pages/citizen/ReportIssuePage";
import { CommunityMapPage, MyIssuesPage } from "@/pages/citizen/MyIssuesAndNearbyPages";
import { IssueDetailsPage } from "@/pages/citizen/IssueDetailsPage";
import {
  AchievementsPage,
  AIChatPage,
  ImpactPage,
  LeaderboardPage,
  NotificationsPage,
  ProfilePage,
} from "@/pages/citizen/CitizenEngagePages";
import { ModeratorDashboard } from "@/pages/moderator/ModeratorPortalPages";
import {
  AdminDashboard,
  AIInsightsPage,
  DepartmentManagementPage,
  UserManagementPage,
} from "@/pages/admin/AdminPortalPages";
import { StaffDashboard } from "@/pages/staff/StaffPortalPages";
import { LoadingSkeleton } from "@/components/common/BadgesAndStats";
import type { RoleName } from "@/types";

function ProtectedRoute({
  children,
  allowedRoles,
}: {
  children: React.ReactNode;
  allowedRoles?: RoleName[];
}) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8"><LoadingSkeleton rows={4} /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/app" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      {/* Public Routes */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<LandingPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/how-it-works" element={<HowItWorksPage />} />
        <Route path="/community" element={<CommunityPage />} />
        <Route path="/map" element={<PublicIssueMapPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      </Route>

      {/* Authenticated Portal Routes */}
      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<CitizenDashboard />} />
        <Route path="report" element={<ReportIssuePage />} />
        <Route path="my-issues" element={<MyIssuesPage mineOnly={true} />} />
        <Route path="nearby" element={<MyIssuesPage mineOnly={false} />} />
        <Route path="issues/:id" element={<IssueDetailsPage />} />
        <Route path="map" element={<CommunityMapPage />} />
        <Route path="ai-chat" element={<AIChatPage />} />
        <Route path="impact" element={<ImpactPage />} />
        <Route path="leaderboard" element={<LeaderboardPage />} />
        <Route path="achievements" element={<AchievementsPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="profile" element={<ProfilePage />} />

        {/* Moderator */}
        <Route
          path="moderator"
          element={
            <ProtectedRoute allowedRoles={["COMMUNITY_MODERATOR", "ADMINISTRATOR"]}>
              <ModeratorDashboard />
            </ProtectedRoute>
          }
        />

        {/* Admin */}
        <Route
          path="admin"
          element={
            <ProtectedRoute allowedRoles={["ADMINISTRATOR"]}>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin/users"
          element={
            <ProtectedRoute allowedRoles={["ADMINISTRATOR"]}>
              <UserManagementPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin/departments"
          element={
            <ProtectedRoute allowedRoles={["ADMINISTRATOR"]}>
              <DepartmentManagementPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin/ai-insights"
          element={
            <ProtectedRoute allowedRoles={["ADMINISTRATOR", "COMMUNITY_MODERATOR"]}>
              <AIInsightsPage />
            </ProtectedRoute>
          }
        />

        {/* Department Staff */}
        <Route
          path="staff"
          element={
            <ProtectedRoute allowedRoles={["DEPARTMENT_STAFF", "ADMINISTRATOR"]}>
              <StaffDashboard />
            </ProtectedRoute>
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
