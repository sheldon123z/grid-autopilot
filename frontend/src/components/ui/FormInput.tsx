/**
 * Form Input Components
 *
 * Reusable form input components with validation support
 */

import { ReactNode, InputHTMLAttributes, TextareaHTMLAttributes, SelectHTMLAttributes } from 'react';
import { AlertCircle, Eye, EyeOff } from 'lucide-react';
import { useState } from 'react';

// ============================================
// Base Input Props
// ============================================

interface BaseInputProps {
  /** Input label */
  label: string;
  /** Error message */
  error?: string;
  /** Helper text */
  helperText?: string;
  /** Required field */
  required?: boolean;
  /** Container className */
  containerClassName?: string;
}

// ============================================
// Text Input
// ============================================

export interface TextInputProps extends BaseInputProps, Omit<InputHTMLAttributes<HTMLInputElement>, 'className'> {
  /** Input variant */
  variant?: 'default' | 'search';
  /** Icon element */
  icon?: ReactNode;
}

export function TextInput({
  label,
  error,
  helperText,
  required,
  containerClassName = '',
  variant = 'default',
  icon,
  ...inputProps
}: TextInputProps) {
  const inputId = inputProps.id || inputProps.name || `input-${label.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className={`space-y-1 ${containerClassName}`}>
      <label htmlFor={inputId} className="block text-sm font-medium text-gray-200">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>
      <div className="relative">
        {icon && (
          <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
            {icon}
          </div>
        )}
        <input
          id={inputId}
          className={`
            w-full px-3 py-2 bg-gray-800 border rounded-lg text-white
            placeholder:text-gray-500
            focus:outline-none focus:ring-2 focus:ring-blue-500
            disabled:opacity-50 disabled:cursor-not-allowed
            ${error ? 'border-red-500' : 'border-gray-700'}
            ${icon ? 'pl-10' : ''}
          `}
          {...inputProps}
        />
      </div>
      {error && (
        <div className="flex items-center gap-1 text-sm text-red-500">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}
      {helperText && !error && (
        <p className="text-sm text-gray-400">{helperText}</p>
      )}
    </div>
  );
}

// ============================================
// Password Input
// ============================================

export interface PasswordInputProps extends BaseInputProps, Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'className'> {
  /** Show password strength */
  showStrength?: boolean;
}

export function PasswordInput({
  label,
  error,
  helperText,
  required,
  containerClassName = '',
  showStrength,
  ...inputProps
}: PasswordInputProps) {
  const [showPassword, setShowPassword] = useState(false);
  const inputId = inputProps.id || inputProps.name || `input-${label.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className={`space-y-1 ${containerClassName}`}>
      <label htmlFor={inputId} className="block text-sm font-medium text-gray-200">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>
      <div className="relative">
        <input
          id={inputId}
          type={showPassword ? 'text' : 'password'}
          className={`
            w-full px-3 py-2 pr-10 bg-gray-800 border rounded-lg text-white
            placeholder:text-gray-500
            focus:outline-none focus:ring-2 focus:ring-blue-500
            disabled:opacity-50 disabled:cursor-not-allowed
            ${error ? 'border-red-500' : 'border-gray-700'}
          `}
          {...inputProps}
        />
        <button
          type="button"
          onClick={() => setShowPassword(!showPassword)}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-300"
          tabIndex={-1}
        >
          {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
        </button>
      </div>
      {error && (
        <div className="flex items-center gap-1 text-sm text-red-500">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}
      {helperText && !error && (
        <p className="text-sm text-gray-400">{helperText}</p>
      )}
    </div>
  );
}

// ============================================
// Textarea
// ============================================

export interface TextareaProps extends BaseInputProps, Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, 'className'> {
  /** Textarea rows */
  rows?: number;
}

export function Textarea({
  label,
  error,
  helperText,
  required,
  containerClassName = '',
  rows = 4,
  ...textareaProps
}: TextareaProps) {
  const inputId = textareaProps.id || textareaProps.name || `textarea-${label.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className={`space-y-1 ${containerClassName}`}>
      <label htmlFor={inputId} className="block text-sm font-medium text-gray-200">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>
      <textarea
        id={inputId}
        rows={rows}
        className={`
          w-full px-3 py-2 bg-gray-800 border rounded-lg text-white
          placeholder:text-gray-500
          focus:outline-none focus:ring-2 focus:ring-blue-500
          disabled:opacity-50 disabled:cursor-not-allowed
          resize-none
          ${error ? 'border-red-500' : 'border-gray-700'}
        `}
        {...textareaProps}
      />
      {error && (
        <div className="flex items-center gap-1 text-sm text-red-500">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}
      {helperText && !error && (
        <p className="text-sm text-gray-400">{helperText}</p>
      )}
    </div>
  );
}

// ============================================
// Select
// ============================================

export interface SelectOption {
  value: string | number;
  label: string;
  disabled?: boolean;
}

export interface SelectProps extends BaseInputProps, Omit<SelectHTMLAttributes<HTMLSelectElement>, 'className'> {
  /** Select options */
  options: SelectOption[];
  /** Placeholder */
  placeholder?: string;
}

export function Select({
  label,
  error,
  helperText,
  required,
  containerClassName = '',
  options,
  placeholder,
  ...selectProps
}: SelectProps) {
  const inputId = selectProps.id || selectProps.name || `select-${label.toLowerCase().replace(/\s+/g, '-')}`;

  return (
    <div className={`space-y-1 ${containerClassName}`}>
      <label htmlFor={inputId} className="block text-sm font-medium text-gray-200">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>
      <select
        id={inputId}
        className={`
          w-full px-3 py-2 bg-gray-800 border rounded-lg text-white
          focus:outline-none focus:ring-2 focus:ring-blue-500
          disabled:opacity-50 disabled:cursor-not-allowed
          ${error ? 'border-red-500' : 'border-gray-700'}
        `}
        {...selectProps}
      >
        {placeholder && (
          <option value="" disabled>
            {placeholder}
          </option>
        )}
        {options.map((option) => (
          <option
            key={option.value}
            value={option.value}
            disabled={option.disabled}
          >
            {option.label}
          </option>
        ))}
      </select>
      {error && (
        <div className="flex items-center gap-1 text-sm text-red-500">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}
      {helperText && !error && (
        <p className="text-sm text-gray-400">{helperText}</p>
      )}
    </div>
  );
}

// ============================================
// Checkbox
// ============================================

export interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type' | 'className'> {
  /** Checkbox label */
  label: string | ReactNode;
  /** Error message */
  error?: string;
  /** Container className */
  containerClassName?: string;
}

export function Checkbox({
  label,
  error,
  containerClassName = '',
  ...inputProps
}: CheckboxProps) {
  return (
    <div className={`space-y-1 ${containerClassName}`}>
      <label className="flex items-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          className={`
            w-4 h-4 rounded bg-gray-800 border-gray-700
            text-blue-600 focus:ring-2 focus:ring-blue-500
            disabled:opacity-50 disabled:cursor-not-allowed
            ${error ? 'border-red-500' : ''}
          `}
          {...inputProps}
        />
        <span className="text-sm text-gray-200">{label}</span>
      </label>
      {error && (
        <div className="flex items-center gap-1 text-sm text-red-500">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
