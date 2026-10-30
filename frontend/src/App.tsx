import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './store/authStore';
import { DashboardLayout } from './layouts/DashboardLayout';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { VerifyCertificatePage } from './pages/VerifyCertificatePage';
import { StudentDashboard } from './pages/StudentDashboard';
import { StudentCoursesPage } from './pages/StudentCoursesPage';
import { StudentCourseView } from './pages/StudentCourseView';
import { SectionLearningPortal } from './pages/SectionLearningPortal';
import { StudentCatalogPage } from './pages/StudentCatalogPage';
import { StudentCertificatesPage } from './pages/StudentCertificatesPage';
import { TeacherDashboard } from './pages/TeacherDashboard';
import { CourseCreatorPage } from './pages/CourseCreatorPage';
import { CourseBuilderPage } from './pages/CourseBuilderPage';
import { TeacherAnalyticsPage } from './pages/TeacherAnalyticsPage';
import { TeacherVoiceProfilePage } from './pages/TeacherVoiceProfilePage';
import { HodDashboard } from './pages/HodDashboard';
import { AdminDashboard } from './pages/AdminDashboard';
import { AdminUsersPage } from './pages/AdminUsersPage';
import { BulkEnrollmentPage } from './pages/BulkEnrollmentPage';
import { SystemHealthPage } from './pages/SystemHealthPage';

// Protected Route Component
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated } = useAuthStore();
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

// Root Redirect Component
const RootRedirect: React.FC = () => {
  const { user, isAuthenticated } = useAuthStore();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (user?.role === 'admin') return <Navigate to="/admin/dashboard" replace />;
  if (user?.role === 'hod') return <Navigate to="/hod/dashboard" replace />;
  if (user?.role === 'teacher') return <Navigate to="/teacher/dashboard" replace />;
  return <Navigate to="/dashboard" replace />;
};

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public Routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify-certificate/:code" element={<VerifyCertificatePage />} />

        {/* Protected Dashboard Routes */}
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<RootRedirect />} />

          {/* Student Routes */}
          <Route path="dashboard" element={<StudentDashboard />} />
          <Route path="courses" element={<StudentCoursesPage />} />
          <Route path="courses/:courseId" element={<StudentCourseView />} />
          <Route path="courses/:courseId/sections/:sectionId" element={<SectionLearningPortal />} />
          <Route path="catalog" element={<StudentCatalogPage />} />
          <Route path="certificates" element={<StudentCertificatesPage />} />

          {/* Teacher Routes */}
          <Route path="teacher/dashboard" element={<TeacherDashboard />} />
          <Route path="teacher/courses" element={<TeacherDashboard />} />
          <Route path="teacher/create-course" element={<CourseCreatorPage />} />
          <Route path="teacher/courses/:courseId/builder" element={<CourseBuilderPage />} />
          <Route path="teacher/analytics" element={<TeacherAnalyticsPage />} />
          <Route path="teacher/voice-profile" element={<TeacherVoiceProfilePage />} />

          {/* HOD Routes */}
          <Route path="hod/dashboard" element={<HodDashboard />} />
          <Route path="hod/approvals" element={<HodDashboard />} />

          {/* University Admin Routes */}
          <Route path="admin/dashboard" element={<AdminDashboard />} />
          <Route path="admin/departments" element={<AdminDashboard />} />
          <Route path="admin/users" element={<AdminUsersPage />} />
          <Route path="admin/bulk-enroll" element={<BulkEnrollmentPage />} />
          <Route path="admin/system-health" element={<SystemHealthPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
