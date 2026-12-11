const RAW_API_URL = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/+$/, '');
const API_BASE = RAW_API_URL.endsWith('/api/v1') ? RAW_API_URL : `${RAW_API_URL}/api/v1`;
export const API_ORIGIN = API_BASE.replace(/\/api\/v1$/, '');

export function resolveApiUrl(path?: string | null): string {
  if (!path) return '';
  if (/^https?:\/\//i.test(path)) return path;
  if (path.startsWith('/')) return `${API_ORIGIN}${path}`;
  return `${API_ORIGIN}/${path}`;
}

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
  logout: () => apiRequest('/auth/logout', { method: 'POST' }),
  demoStatus: () => apiRequest('/auth/demo-status'),
  demoLogin: (role: string) => apiRequest(`/auth/demo-login/${encodeURIComponent(role)}`, { method: 'POST' }),
  getBranding: () => apiRequest('/auth/institution'),
  getMe: () => apiRequest('/auth/me'),

  // Courses
  getCourses: (publishedOnly?: boolean) => apiRequest(`/courses/${publishedOnly ? '?is_published=true' : ''}`),
  getCourseDetail: (id: string) => apiRequest(`/courses/${id}`),
  generateCourse: (data: any) => apiRequest('/courses/generate', { method: 'POST', body: JSON.stringify(data) }),
  updateCourse: (id: string, data: any) => apiRequest(`/courses/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  retryFailedChapters: (id: string) => apiRequest(`/courses/${id}/retry-failed`, { method: 'POST' }),
  getGenerationJob: (jobId: string) => apiRequest(`/courses/jobs/${jobId}`),
  publishCourse: (id: string, direct = false) =>
    apiRequest(`/courses/${id}/publish${direct ? '?direct=true' : ''}`, { method: 'POST' }),
  publishCourseUpdates: (id: string) => apiRequest(`/courses/${id}/publish-updates`, { method: 'POST' }),
  deleteCourse: (id: string) => apiRequest(`/courses/${id}`, { method: 'DELETE' }),
  approveCourse: (id: string, data: any) => apiRequest(`/courses/${id}/approve`, { method: 'POST', body: JSON.stringify(data) }),
  uploadMaterials: (courseId: string, formData: FormData) => apiRequest(`/courses/${courseId}/materials`, { method: 'POST', body: formData }),

  // Sections / Chapters
  getSection: (id: string) => apiRequest(`/sections/${id}`),
  createSection: (courseId: string, data: any) => apiRequest(`/sections/courses/${courseId}/sections`, { method: 'POST', body: JSON.stringify(data) }),
  deleteSection: (id: string) => apiRequest(`/sections/${id}`, { method: 'DELETE' }),
  reorderSections: (courseId: string, orderedIds: string[]) =>
    apiRequest(`/sections/courses/${courseId}/sections/reorder`, {
      method: 'POST',
      body: JSON.stringify({ ordered_section_ids: orderedIds }),
    }),
  updateScript: (id: string, data: any) => apiRequest(`/sections/${id}/script`, { method: 'PATCH', body: JSON.stringify(data) }),
  regenerateChapter: (id: string) => apiRequest(`/sections/${id}/regenerate-chapter`, { method: 'POST' }),
  regenerateArtifact: (id: string, type: string) => apiRequest(`/sections/${id}/regenerate-artifact?artifact_type=${type}`, { method: 'POST' }),

  // Quizzes
  getQuiz: (id: string) => apiRequest(`/quizzes/${id}`),
  submitQuiz: (id: string, answers: any) => apiRequest(`/quizzes/${id}/submit`, { method: 'POST', body: JSON.stringify(answers) }),
  updateQuizQuestion: (questionId: string, data: any) => apiRequest(`/quizzes/questions/${questionId}`, { method: 'PATCH', body: JSON.stringify(data) }),

  // Progress
  updateVideoProgress: (data: any) => apiRequest('/progress/video', { method: 'POST', body: JSON.stringify(data) }),
  getStudentCourseProgress: (courseId: string) => apiRequest(`/progress/course/${courseId}`),

  // Enrollments
  getMyEnrollments: () => apiRequest('/enrollments/my'),
  enrollCourse: (courseId: string) => apiRequest(`/enrollments/enroll/${courseId}`, { method: 'POST' }),

  // Analytics
  getTeacherAnalytics: (courseId?: string) => apiRequest(`/analytics/teacher${courseId ? `?course_id=${courseId}` : ''}`),
  getStudentDashboardStats: () => apiRequest('/analytics/student'),
  getHodAnalytics: () => apiRequest('/analytics/hod'),

  // Chat RAG
  askChat: (data: any) => apiRequest('/chat/ask', { method: 'POST', body: JSON.stringify(data) }),
  listChatConversations: (courseId?: string, sectionId?: string) => {
    const q = new URLSearchParams();
    if (courseId) q.set('course_id', courseId);
    if (sectionId) q.set('section_id', sectionId);
    const qs = q.toString();
    return apiRequest(`/chat/conversations${qs ? `?${qs}` : ''}`);
  },
  getChatMessages: (conversationId: string) => apiRequest(`/chat/conversations/${conversationId}/messages`),
  deleteChatConversation: (conversationId: string) => apiRequest(`/chat/conversations/${conversationId}`, { method: 'DELETE' }),

  // Adaptive
  getAdaptiveRecommendation: (sectionId: string, conceptTag: string, forceRefresh = false) =>
    apiRequest(`/adaptive/recommendation/${sectionId}/${encodeURIComponent(conceptTag)}${forceRefresh ? '?force_refresh=true' : ''}`),
  getAdaptiveHistory: () => apiRequest('/adaptive/history'),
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
  uploadTeacherVoice: (formData: FormData) => apiRequest('/teachers/media-profile/upload-voice', { method: 'POST', body: formData }),
  uploadTeacherPortrait: (formData: FormData) => apiRequest('/teachers/media-profile/upload-portrait', { method: 'POST', body: formData }),
};
