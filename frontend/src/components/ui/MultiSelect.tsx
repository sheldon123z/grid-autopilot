/**
 * MultiSelect Component
 *
 * Dropdown with multi-select support using checkboxes
 */

import { useState, useRef, useEffect } from 'react';
import { Check, ChevronDown, X } from 'lucide-react';

export interface MultiSelectOption {
  value: string | number;
  label: string;
  disabled?: boolean;
}

export interface MultiSelectProps {
  /** Select label */
  label: string;
  /** Options */
  options: MultiSelectOption[];
  /** Selected values */
  value: (string | number)[];
  /** Change callback */
  onChange: (values: (string | number)[]) => void;
  /** Placeholder */
  placeholder?: string;
  /** Required field */
  required?: boolean;
  /** Error message */
  error?: string;
  /** Disabled state */
  disabled?: boolean;
  /** Container className */
  containerClassName?: string;
}

export function MultiSelect({
  label,
  options,
  value,
  onChange,
  placeholder = 'Select...',
  required,
  error,
  disabled,
  containerClassName = '',
}: MultiSelectProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Toggle option selection
  const toggleOption = (optionValue: string | number) => {
    if (value.includes(optionValue)) {
      onChange(value.filter((v) => v !== optionValue));
    } else {
      onChange([...value, optionValue]);
    }
  };

  // Remove single value
  const removeValue = (optionValue: string | number) => {
    onChange(value.filter((v) => v !== optionValue));
  };

  // Get selected option labels
  const selectedLabels = options
    .filter((option) => value.includes(option.value))
    .map((option) => option.label);

  return (
    <div ref={containerRef} className={`space-y-1 relative ${containerClassName}`}>
      <label
        id={`multiselect-label-${label.replace(/\s+/g, '-').toLowerCase()}`}
        className="block text-sm font-medium text-gray-200"
      >
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </label>

      {/* Selected Values Display */}
      <div
        role="combobox"
        aria-expanded={isOpen}
        aria-controls="multiselect-dropdown"
        aria-labelledby={`multiselect-label-${label.replace(/\s+/g, '-').toLowerCase()}`}
        tabIndex={disabled ? -1 : 0}
        onClick={() => !disabled && setIsOpen(!isOpen)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            !disabled && setIsOpen(!isOpen);
          }
        }}
        className={`
          w-full px-3 py-2 bg-gray-800 border rounded-lg text-left cursor-pointer
          focus:outline-none focus:ring-2 focus:ring-blue-500
          disabled:opacity-50 disabled:cursor-not-allowed
          ${error ? 'border-red-500' : 'border-gray-700'}
          ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
        `}
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex-1 flex flex-wrap gap-1">
            {selectedLabels.length > 0 ? (
              selectedLabels.map((label, index) => (
                <span
                  key={index}
                  className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-600 text-white text-sm rounded"
                >
                  {label}
                  <span
                    role="button"
                    tabIndex={0}
                    onClick={(e) => {
                      e.stopPropagation();
                      removeValue(value[index]);
                    }}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        e.stopPropagation();
                        removeValue(value[index]);
                      }
                    }}
                    className="hover:bg-blue-700 rounded p-0.5 cursor-pointer"
                    aria-label={`Remove ${label}`}
                  >
                    <X className="w-3 h-3" />
                  </span>
                </span>
              ))
            ) : (
              <span className="text-gray-500">{placeholder}</span>
            )}
          </div>
          <ChevronDown
            className={`w-5 h-5 text-gray-400 transition-transform ${
              isOpen ? 'rotate-180' : ''
            }`}
          />
        </div>
      </div>

      {/* Dropdown Options */}
      {isOpen && (
        <div
          id="multiselect-dropdown"
          role="listbox"
          className="absolute z-10 w-full mt-1 bg-gray-800 border border-gray-700 rounded-lg shadow-lg max-h-60 overflow-y-auto"
        >
          {options.length === 0 ? (
            <div className="px-3 py-2 text-sm text-gray-400">No options available</div>
          ) : (
            options.map((option) => {
              const isSelected = value.includes(option.value);
              return (
                <div
                  key={option.value}
                  role="option"
                  aria-selected={isSelected}
                  onClick={() => !option.disabled && toggleOption(option.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      !option.disabled && toggleOption(option.value);
                    }
                  }}
                  tabIndex={option.disabled ? -1 : 0}
                  className={`
                    w-full px-3 py-2 text-left text-sm flex items-center gap-2
                    hover:bg-gray-700 transition-colors cursor-pointer
                    disabled:opacity-50 disabled:cursor-not-allowed
                    ${isSelected ? 'bg-gray-700/50' : ''}
                    ${option.disabled ? 'opacity-50 cursor-not-allowed' : ''}
                  `}
                >
                  <div
                    className={`
                      w-4 h-4 border rounded flex items-center justify-center
                      ${isSelected ? 'bg-blue-600 border-blue-600' : 'border-gray-600'}
                    `}
                  >
                    {isSelected && <Check className="w-3 h-3 text-white" />}
                  </div>
                  <span className="text-white">{option.label}</span>
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="flex items-center gap-1 text-sm text-red-500">
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}
