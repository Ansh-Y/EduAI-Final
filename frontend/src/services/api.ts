const API_BASE = '/api/v1';

export async function apiRequest<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = localStorage.getItem('eduai_token');
  const headers = new Headers(options.headers || {});

  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // If not on login page, handle session expiration
    if (!window.location.pathname.includes('/login')) {
      localStorage.removeItem('eduai_token');
      localStorage.removeItem('eduai_user');
      window.location.href = '/login';
    }
  }

  if (!response.ok) {
    let errorDetail = 'An unexpected error occurred';
    try {
      const errorJson = await response.json();
      errorDetail = errorJson.detail || errorJson.message || JSON.stringify(errorJson);
    } catch {
      errorDetail = response.statusText;
    }
    throw new Error(errorDetail);
  }

  return response.json();
}

export const api = {
  // Auth
  login: (data: any) => apiRequest('/auth/login', { method: 'POST', body: JSON.stringify(data) }),
  register: (data: any) => apiRequest('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  getMe: () => apiRequest('/auth/me'),

  // Courses
  getCourses: (publishedOnly?: boolean) => apiRequest(`/courses/${publishedOnly ? '?is_published=true' : ''}`),
  getCourseDetail: (id: string) => apiRequest(`/courses/${id}`),
  generateCourse: (data: any) => apiRequest('/courses/generate', { method: 'POST', body: JSON.stringify(data) }),
  getGenerationJob: (jobId: string) => apiRequest(`/courses/jobs/${jobId}`),
  publishCourse: (id: string) => apiRequest(`/courses/${id}/publish`, { method: 'POST' }),
  deleteCourse: (id: string) => apiRequest(`/courses/${id}`, { method: 'DELETE' }),
  approveCourse: (id: string, data: any) => apiRequest(`/courses/${id}/approve`, { method: 'POST', body: JSON.stringify(data) }),
  uploadMaterials: (courseId: string, formData: FormData) => apiRequest(`/courses/${courseId}/materials`, { method: 'POST', body: formData }),

  // Sections
  getSection: (id: string) => apiRequest(`/sections/${id}`),
  updateScript: (id: string, data: any) => apiRequest(`/sections/${id}/script`, { method: 'PATCH', body: JSON.stringify(data) }),
  regenerateArtifact: (id: string, type: string) => apiRequest(`/sections/${id}/regenerate-artifact?artifact_type=${type}`, { method: 'POST' }),

  // Quizzes
  getQuiz: (id: string) => apiRequest(`/quizzes/${id}`),
  submitQuiz: (id: string, answers: any) => apiRequest(`/quizzes/${id}/submit`, { method: 'POST', body: JSON.stringify(answers) }),

  // Progress
  updateVideoProgress: (data: any) => apiRequest('/progress/video', { method: 'POST', body: JSON.stringify(data) }),
  getStudentCourseProgress: (courseId: string) => apiRequest(`/progress/course/${courseId}`),

  // Enrollments
  getMyEnrollments: () => apiRequest('/enrollments/my'),
  enrollCourse: (courseId: string) => apiRequest(`/enrollments/enroll/${courseId}`, { method: 'POST' }),

  // Analytics
  getTeacherAnalytics: (courseId?: string) => apiRequest(`/analytics/teacher${courseId ? `?course_id=${courseId}` : ''}`),
  getStudentDashboardStats: () => apiRequest('/analytics/student'),

  // Chat RAG
  askChat: (data: any) => apiRequest('/chat/ask', { method: 'POST', body: JSON.stringify(data) }),

  // Adaptive
  getAdaptiveRecommendation: (sectionId: string, conceptTag: string) => apiRequest(`/adaptive/recommendation/${sectionId}/${encodeURIComponent(conceptTag)}`),
  submitMiniQuiz: (data: any) => apiRequest('/adaptive/submit-mini-quiz', { method: 'POST', body: JSON.stringify(data) }),

  // Certificates
  getMyCertificates: () => apiRequest('/certificates/my'),
  verifyCertificate: (code: string) => apiRequest(`/certificates/verify/${code}`),

  // Notifications
  getNotifications: () => apiRequest('/notifications/'),
  markNotificationRead: (id: string) => apiRequest(`/notifications/${id}/read`, { method: 'PATCH' }),
  markAllNotificationsRead: () => apiRequest('/notifications/mark-all-read', { method: 'POST' }),

  // Admin
  getInstitution: () => apiRequest('/admin/institution'),
  updateInstitution: (data: any) => apiRequest('/admin/institution', { method: 'PATCH', body: JSON.stringify(data) }),
  getDepartments: () => apiRequest('/admin/departments'),
  createDepartment: (data: any) => apiRequest('/admin/departments', { method: 'POST', body: JSON.stringify(data) }),
  getUsers: (params?: { role?: string; search?: string }) => {
    const q = new URLSearchParams(params as any).toString();
    return apiRequest(`/admin/users${q ? `?${q}` : ''}`);
  },
  updateUserRole: (id: string, role: string) => apiRequest(`/admin/users/${id}/role`, { method: 'PATCH', body: JSON.stringify({ role }) }),
  toggleUserStatus: (id: string) => apiRequest(`/admin/users/${id}/toggle-status`, { method: 'PATCH' }),
  bulkEnroll: (formData: FormData) => apiRequest('/admin/bulk-enroll', { method: 'POST', body: formData }),
  getSystemHealth: () => apiRequest('/admin/system-health'),

  // Integrations
  getIntegrations: () => apiRequest('/integrations/'),
  testIntegration: (providerId: string) => apiRequest(`/integrations/test/${providerId}`, { method: 'POST' }),

  // Teacher Profile
  getTeacherMediaProfile: () => apiRequest('/teachers/media-profile'),
  updateTeacherConsent: (consent_given: boolean) => apiRequest('/teachers/media-profile/consent', { method: 'POST', body: JSON.stringify({ consent_given }) }),
};
