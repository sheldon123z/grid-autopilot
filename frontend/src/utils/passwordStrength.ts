/**
 * Password Strength Utilities
 *
 * Functions to evaluate password strength and provide feedback
 */

import type { PasswordStrength } from '../types/auth';

/**
 * Calculate password strength
 */
export function calculatePasswordStrength(password: string): PasswordStrength {
  if (!password) {
    return {
      score: 0,
      label: 'weak',
      hasUppercase: false,
      hasLowercase: false,
      hasNumber: false,
      hasSpecialChar: false,
      minLength: false,
    };
  }

  // Check requirements
  const hasUppercase = /[A-Z]/.test(password);
  const hasLowercase = /[a-z]/.test(password);
  const hasNumber = /[0-9]/.test(password);
  const hasSpecialChar = /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(password);
  const minLength = password.length >= 8;

  // Calculate score (0-4)
  let score = 0;
  if (hasUppercase) score++;
  if (hasLowercase) score++;
  if (hasNumber) score++;
  if (hasSpecialChar) score++;
  if (minLength) score++;

  // Adjust score based on length
  if (password.length >= 12) score = Math.min(5, score + 1);
  if (password.length >= 16) score = Math.min(5, score + 1);

  // Normalize score to 0-4
  score = Math.min(4, Math.floor(score / 1.5));

  // Determine label
  const labels: PasswordStrength['label'][] = ['weak', 'fair', 'good', 'strong', 'very-strong'];
  const label = labels[score];

  return {
    score,
    label,
    hasUppercase,
    hasLowercase,
    hasNumber,
    hasSpecialChar,
    minLength,
  };
}

/**
 * Get password strength color
 */
export function getPasswordStrengthColor(strength: PasswordStrength['label']): string {
  const colors = {
    weak: 'bg-red-500',
    fair: 'bg-orange-500',
    good: 'bg-yellow-500',
    strong: 'bg-green-500',
    'very-strong': 'bg-emerald-500',
  };
  return colors[strength];
}

/**
 * Validate password meets requirements
 */
export interface PasswordValidation {
  isValid: boolean;
  feedback: string[];
}

export function validatePassword(password: string): PasswordValidation {
  const feedback: string[] = [];

  if (!password) {
    return {
      isValid: false,
      feedback: ['Password is required'],
    };
  }

  if (password.length < 8) {
    feedback.push('Password must be at least 8 characters');
  }

  const strength = calculatePasswordStrength(password);

  if (!strength.hasUppercase) {
    feedback.push('Password must contain at least one uppercase letter');
  }

  if (!strength.hasLowercase) {
    feedback.push('Password must contain at least one lowercase letter');
  }

  if (!strength.hasNumber) {
    feedback.push('Password must contain at least one number');
  }

  if (!strength.hasSpecialChar) {
    feedback.push('Password must contain at least one special character');
  }

  return {
    isValid: feedback.length === 0,
    feedback,
  };
}
