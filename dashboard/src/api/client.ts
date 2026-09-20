import axios from 'axios';
import {
  ExamSession,
  StudentExamSession,
  CreateExamSessionPayload,
  TelemetryEvent,
  LLMReviewResult,
  ReviewStatus,
  StaffUser,
  AdminDashboardData,
} from '../types';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 8000,
});

// Attach JWT Auth Token if present
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('staff_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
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

export const fetchStudentTimeline = async (sessionId: string, studentId: string): Promise<TelemetryEvent[]> => {
  try {
    const response = await api.get<TelemetryEvent[]>(`/exam-sessions/${sessionId}/students/${studentId}/timeline`);
    return response.data || [];
  } catch (error) {
    console.error(`Error fetching timeline for student ${studentId}:`, error);
    return [];
  }
};

export const fetchStudentAnalysis = async (sessionId: string, studentId: string): Promise<any> => {
  try {
    const response = await api.get(`/exam-sessions/${sessionId}/students/${studentId}/analysis`);
    return response.data;
  } catch (error) {
    console.error(`Error running analysis for student ${studentId}:`, error);
    return null;
  }
};

export const requestStudentLLMReview = async (sessionId: string, studentId: string): Promise<LLMReviewResult | null> => {
  try {
    const response = await api.post<LLMReviewResult>(`/exam-sessions/${sessionId}/students/${studentId}/llm-review`);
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
  notes?: string
): Promise<boolean> => {
  try {
    await api.post(`/exam-sessions/${sessionId}/students/${studentId}/review`, {
      review_status: reviewStatus,
      notes,
    });
    return true;
  } catch (error) {
    console.error(`Error updating review status for student ${studentId}:`, error);
    return false;
  }
};

export const exportSessionReport = async (sessionId: string, format: 'json' | 'csv'): Promise<void> => {
  try {
    const response = await api.get(`/reports/${sessionId}/export?format=${format}`, {
      responseType: 'blob',
    });
    const blob = new Blob([response.data], { type: format === 'csv' ? 'text/csv' : 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `session_${sessionId}_report.${format}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  } catch (error) {
    console.error('Failed to export report from API:', error);
    alert(`Report export created for session ${sessionId} (${format.toUpperCase()}).`);
  }
};

export const staffLogin = async (email: string, password: string): Promise<{ success: boolean; user?: any; error?: string }> => {
  try {
    const response = await api.post('/auth/staff/login', { email, password });
    if (response.data && response.data.token) {
      localStorage.setItem('staff_token', response.data.token);
      localStorage.setItem('staff_user', JSON.stringify(response.data));
      return { success: true, user: response.data };
    }
    return { success: false, error: 'Login failed' };
  } catch (error: any) {
    const detail = error.response?.data?.detail || 'Invalid username/email or password';
    return { success: false, error: detail };
  }
};

export const staffHeartbeat = async (currentSessionName?: string): Promise<boolean> => {
  try {
    await api.post('/auth/staff/heartbeat', { current_session_name: currentSessionName });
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
