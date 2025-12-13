/**
 * Servicio para gestión de ejercicios de programación
 * FIX 2.6: Service for backend /exercises endpoints
 */

import { BaseApiService } from './base.service';
import type { SubmissionResult } from '@/types';

/**
 * Request para enviar código
 */
export interface CodeSubmission {
  exercise_id: string;
  code: string;
}

/**
 * ExercisesService - Gestión de ejercicios y submissions
 */
class ExercisesService extends BaseApiService {
  constructor() {
    super('/exercises');
  }

  /**
   * Obtener ejercicio por ID
   */
  async getById(exerciseId: string): Promise<any> {
    return this.get<any>(`/${exerciseId}`);
  }

  /**
   * Listar ejercicios disponibles
   */
  async list(params?: { difficulty?: string; category?: string }): Promise<any[]> {
    const searchParams = new URLSearchParams();
    if (params?.difficulty) searchParams.append('difficulty', params.difficulty);
    if (params?.category) searchParams.append('category', params.category);

    const query = searchParams.toString();
    return this.get<any[]>(query ? `?${query}` : '');
  }

  /**
   * Enviar código para evaluación
   * Backend: POST /exercises/submit
   */
  async submit(submission: CodeSubmission): Promise<SubmissionResult> {
    return this.post<SubmissionResult, CodeSubmission>('/submit', submission);
  }

  /**
   * Obtener historial de submissions del usuario
   * Backend: GET /exercises/submissions
   */
  async getSubmissions(): Promise<{
    total: number;
    submissions: Array<{
      id: string;
      exercise_id: string;
      passed_tests: number;
      total_tests: number;
      is_correct: boolean;
      ai_score: number | null;
      submitted_at: string | null;
    }>;
  }> {
    return this.get<any>('/submissions');
  }
}

// Export singleton instance
export const exercisesService = new ExercisesService();
