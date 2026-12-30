import axios from 'axios';
import {
  ExamSession,
  LabDirectory,
  StudentExamSession,
  CreateExamSessionPayload,
  TelemetryEvent,
  LLMReviewResult,
  ReviewHistory,
  StudentAnalysisResult,
  ReviewStatus,
  StaffUser,
  AdminDashboardData,
} from '../types';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 8000,
});

// The first request after an idle period may need to wait for the API to start.
const signInTimeout = 120_000;

// Attach JWT Auth Token if present
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('staff_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// A late response from a previous session must never sign out a newer account.
api.interceptors.response.use(response => response, error => {
  if (axios.isAxiosError(error) && error.response?.status === 401 && error.config?.url !== '/auth/staff/login') {
    const token = localStorage.getItem('staff_token');
    if (token && error.config?.headers.Authorization === `Bearer ${token}`) {
      localStorage.removeItem('staff_token');
      localStorage.removeItem('staff_user');
      window.dispatchEvent(new Event('staff-session-ended'));
    }
  }
  return Promise.reject(error);
});

export const fetchExamSessions = async (status?: string): Promise<ExamSession[]> => {
  try {
    const url = status ? `/exam-sessions?status=${status}` : '/exam-sessions';
    const response = await api.get<ExamSession[]>(url);
    return response.data || [];
  } catch (error) {
    console.error('Error fetching exam sessions:', error);
    return [];
  }
};

export const fetchExamSessionById = async (sessionId: string): Promise<ExamSession | null> => {
  try {
    const response = await api.get<ExamSession>(`/exam-sessions/${sessionId}`);
    return response.data;
  } catch (error) {
    console.error(`Error fetching exam session ${sessionId}:`, error);
    return null;
  }
};

export const createExamSession = async (payload: CreateExamSessionPayload): Promise<ExamSession> => {
  const response = await api.post<ExamSession>('/exam-sessions', payload);
  return response.data;
};

export const forceEndExamSession = async (sessionId: string, reason: string = 'FACULTY_TERMINATED'): Promise<ExamSession> => {
  const response = await api.post<ExamSession>(`/exam-sessions/${sessionId}/end`, { reason });
  return response.data;
};

export const deleteExamSession = async (sessionId: string): Promise<boolean> => {
  try {
    await api.delete(`/exam-sessions/${sessionId}`);
    return true;
  } catch (error) {
    console.error(`Error deleting exam session ${sessionId}:`, error);
    return false;
  }
};


export const fetchSessionStudents = async (sessionId: string): Promise<StudentExamSession[]> => {
  try {
    const response = await api.get<StudentExamSession[]>(`/exam-sessions/${sessionId}/students`);
    return response.data || [];
  } catch (error) {
    console.error(`Error fetching students for session ${sessionId}:`, error);
    return [];
  }
};

export const fetchStudentSessionDetails = async (sessionId: string, studentId: string): Promise<StudentExamSession | null> => {
  try {
    const response = await api.get<StudentExamSession>(`/exam-sessions/${sessionId}/students/${studentId}`);
    return response.data;
  } catch (error) {
    console.error(`Error fetching student ${studentId} in session ${sessionId}:`, error);
    return null;
  }
};

export const fetchStudentTimeline = async (
  sessionId: string, studentId: string, params: URLSearchParams, signal: AbortSignal,
) => (await api.get<TelemetryEvent[]>(`/exam-sessions/${sessionId}/students/${studentId}/timeline`, { params, signal })).data;

export const fetchStudentAnalysis = async (sessionId: string, studentId: string): Promise<StudentAnalysisResult | null> => {
  try {
    const response = await api.get<StudentAnalysisResult>(`/exam-sessions/${sessionId}/students/${studentId}/analysis`);
    return response.data;
  } catch (error) {
    console.error(`Error running analysis for student ${studentId}:`, error);
    return null;
  }
};

export const fetchStudentLLMReview = async (sessionId: string, studentId: string, reviewId?: string): Promise<LLMReviewResult | null> => {
  try {
    const response = await api.get<LLMReviewResult>(`/exam-sessions/${sessionId}/students/${studentId}/llm-review`, { params: { review_id: reviewId } });
    return response.data;
  } catch (error) {
    console.error(`Error fetching existing LLM review for student ${studentId}:`, error);
    return null;
  }
};

export const requestStudentLLMReview = async (sessionId: string, studentId: string, examQuestion?: string, referenceCode?: string): Promise<LLMReviewResult | null> => {
  try {
    const payload = { exam_question: examQuestion, reference_code: referenceCode };
    const response = await api.post<LLMReviewResult>(`/exam-sessions/${sessionId}/students/${studentId}/llm-review`, payload, { timeout: 90000 });
    return response.data;
  } catch (error) {
    console.error(`Error requesting LLM review for student ${studentId}:`, error);
    return null;
  }
};

export const updateStudentReviewStatus = async (
  sessionId: string,
  studentId: string,
  reviewStatus: ReviewStatus,
  notes?: string,
  assessmentId?: string,
): Promise<boolean> => {
  try {
    await api.post(`/exam-sessions/${sessionId}/students/${studentId}/review`, {
      review_status: reviewStatus,
      notes,
      assessment_id: assessmentId,
    });
    return true;
  } catch (error) {
    console.error(`Error updating review status for student ${studentId}:`, error);
    return false;
  }
};

function saveDownload(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const exportSessionReport = async (sessionId: string, format: 'json' | 'csv') => {
  const response = await api.get(`/reports/${encodeURIComponent(sessionId)}/export`, {
    params: { format }, responseType: 'blob', timeout: 60000,
  });
  saveDownload(response.data, `session_${sessionId}_report.${format}`);
};

export type StaffIdentity = { name: string; email: string; role: 'STAFF' | 'ADMIN' };
export type StaffSession = { token: string; identity: StaffIdentity };

export const staffLogin = async (
  identifier: string, password: string, portal: 'ADMIN' | 'STAFF',
): Promise<StaffSession | { error: string }> => {
  try {
    const { data } = await api.post('/auth/staff/login',
      { username_or_email: identifier, password, portal },
      { timeout: signInTimeout });
    if (typeof data?.token !== 'string' || !data.token || data.role !== portal ||
        typeof data.name !== 'string' || typeof data.email !== 'string') {
      return { error: 'The sign-in response could not be verified. Try again.' };
    }
    localStorage.setItem('staff_token', data.token);
    localStorage.removeItem('staff_user');
    return { token: data.token, identity: { name: data.name, email: data.email, role: portal } };
  } catch (error) {
    if (axios.isAxiosError(error)) {
      const status = error.response?.status;
      const detail = error.response?.data?.detail;
      if ((status === 401 || status === 403) && typeof detail === 'string') return { error: detail };
      if (!status || status >= 500) return { error: 'The sign-in service is unavailable. Please try again.' };
    }
    return { error: 'Sign-in could not be completed. Check your details and try again.' };
  }
};

export const staffHeartbeat = async (currentSessionName?: string): Promise<boolean> => {
  try {
    await api.post('/auth/staff/heartbeat', { current_session: currentSessionName });
    return true;
  } catch (error) {
    return false;
  }
};

export const staffLogout = async (): Promise<void> => {
  try {
    await api.post('/auth/staff/logout');
  } catch (error) {
    // Ignore error on logout
  } finally {
    localStorage.removeItem('staff_token');
    localStorage.removeItem('staff_user');
  }
};

export const fetchAdminDashboard = async (): Promise<AdminDashboardData | null> => {
  try {
    const response = await api.get<AdminDashboardData>('/admin/dashboard');
    return response.data;
  } catch (error) {
    console.error('Error fetching admin dashboard:', error);
    return null;
  }
};

export const createStaffUser = async (payload: {
  username: string;
  name: string;
  email: string;
  password: string;
  role: 'STAFF' | 'ADMIN';
  department?: string;
}): Promise<StaffUser> => {
  const response = await api.post<StaffUser>('/admin/staff', payload);
  return response.data;
};

export const updateStaffUser = async (
  staffId: string,
  payload: {
    name?: string;
    email?: string;
    role?: 'STAFF' | 'ADMIN';
    department?: string;
    is_active?: boolean;
    password?: string;
  }
): Promise<StaffUser> => {
  const response = await api.put<StaffUser>(`/admin/staff/${staffId}`, payload);
  return response.data;
};

export const fetchStaffUsers = async (): Promise<StaffUser[]> => {
  try {
    const response = await api.get<StaffUser[]>('/admin/staff');
    return response.data || [];
  } catch (error) {
    console.error('Error fetching staff members:', error);
    return [];
  }
};

export const exportStudentRecord = async (sessionId: string, studentId: string): Promise<void> => {
  const response = await api.get(
    `/reports/${encodeURIComponent(sessionId)}/students/${encodeURIComponent(studentId)}/export`,
    { responseType: 'blob' },
  );
  saveDownload(response.data, `student-${studentId}-evidence.json`);
};

export const fetchReviewHistory = async (sessionId: string, studentId: string): Promise<ReviewHistory | null> => {
  try {
    const response = await api.get<ReviewHistory>(`/exam-sessions/${sessionId}/students/${studentId}/review-history`);
    return response.data;
  } catch {
    return null;
  }
};

export const fetchStaffIdentity = async (signal?: AbortSignal) =>
  (await api.get<StaffIdentity>(
    '/auth/staff/me', { timeout: signInTimeout, signal })).data;

export const loadStaffList = async () => (await api.get<StaffUser[]>('/admin/staff')).data;

export const fetchLabs = async () => (await api.get<LabDirectory>('/labs')).data;

export const createLab = async (name: string) => { await api.post('/labs', { name }); };

export const setLabAssignment = async (labId: string, staffId: string, assigned: boolean) => {
  const url = `/labs/${encodeURIComponent(labId)}/staff/${encodeURIComponent(staffId)}`;
  await api.request({ url, method: assigned ? 'PUT' : 'DELETE' });
};

export const searchExamSessions = async (
  params: { status?: string; lab_id?: string; search?: string; limit?: number; offset?: number },
  signal?: AbortSignal,
) => (await api.get<ExamSession[]>('/exam-sessions', { params, signal })).data;

export const loadExamRoster = async (examId: string, signal?: AbortSignal) =>
  (await api.get<StudentExamSession[]>(`/exam-sessions/${examId}/students`, { signal })).data;

export const loadExam = async (examId: string, signal?: AbortSignal) =>
  (await api.get<ExamSession>(`/exam-sessions/${examId}`, { signal })).data;

export const addRosterStudent = async (examId: string, rollNumber: string) =>
  api.post(`/exam-sessions/${examId}/students`, { roll_number: rollNumber });

export const requestError = (error: unknown, fallback: string) => {
  if (axios.isAxiosError(error)) {
    if (error.response?.status === 401) return 'Sign in again to continue.';
    if (error.response?.status === 403 || error.response?.status === 404) return 'This record is unavailable or outside your assignments.';
    if (typeof error.response?.data?.detail === 'string') return error.response.data.detail;
  }
  return fallback;
};
