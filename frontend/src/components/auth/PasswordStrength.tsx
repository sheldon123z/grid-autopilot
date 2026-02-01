/**
 * Password Strength Indicator
 *
 * Visual indicator of password strength with requirements checklist
 */

import { Check, X } from 'lucide-react';
import { calculatePasswordStrength, getPasswordStrengthColor } from '../../utils/passwordStrength';
import type { PasswordStrength as PasswordStrengthType } from '../../types/auth';

export interface PasswordStrengthProps {
  password: string;
  showRequirements?: boolean;
}

export function PasswordStrength({ password, showRequirements = true }: PasswordStrengthProps) {
  const strength = calculatePasswordStrength(password);

  if (!password) {
    return null;
  }

  const strengthLabels = {
    weak: 'Weak',
    fair: 'Fair',
    good: 'Good',
    strong: 'Strong',
    'very-strong': 'Very Strong',
  };

  return (
    <div className="space-y-2">
      {/* Strength Bar */}
      <div className="space-y-1">
        <div className="flex items-center justify-between text-xs">
          <span className="text-gray-400">Password Strength</span>
          <span className={`font-medium ${
            strength.score === 0 ? 'text-red-500' :
            strength.score === 1 ? 'text-orange-500' :
            strength.score === 2 ? 'text-yellow-500' :
            strength.score === 3 ? 'text-green-500' :
            'text-emerald-500'
          }`}>
            {strengthLabels[strength.label]}
          </span>
        </div>
        <div className="flex gap-1">
          {[0, 1, 2, 3, 4].map((level) => (
            <div
              key={level}
              className={`h-1 flex-1 rounded-full ${
                level <= strength.score
                  ? getPasswordStrengthColor(strength.label)
                  : 'bg-gray-700'
              }`}
            />
          ))}
        </div>
      </div>

      {/* Requirements Checklist */}
      {showRequirements && (
        <div className="space-y-1">
          <RequirementItem
            met={strength.minLength}
            text="At least 8 characters"
          />
          <RequirementItem
            met={strength.hasUppercase}
            text="One uppercase letter"
          />
          <RequirementItem
            met={strength.hasLowercase}
            text="One lowercase letter"
          />
          <RequirementItem
            met={strength.hasNumber}
            text="One number"
          />
          <RequirementItem
            met={strength.hasSpecialChar}
            text="One special character"
          />
        </div>
      )}
    </div>
  );
}

function RequirementItem({ met, text }: { met: boolean; text: string }) {
  return (
    <div className="flex items-center gap-2 text-xs">
      {met ? (
        <Check className="w-3 h-3 text-green-500" />
      ) : (
        <X className="w-3 h-3 text-gray-500" />
      )}
      <span className={met ? 'text-green-500' : 'text-gray-500'}>{text}</span>
    </div>
  );
}
