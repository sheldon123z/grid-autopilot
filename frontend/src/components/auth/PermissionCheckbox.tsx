/**
 * Permission Checkbox Component
 *
 * Displays permissions grouped by resource with checkbox selection
 * Supports select all, search, and bulk operations
 */

import { useState, useMemo } from 'react';
import { Search, CheckSquare, Square, MinusSquare } from 'lucide-react';
import type { Permission, PermissionGroup } from '../../types/auth';

export interface PermissionCheckboxProps {
  /** All available permissions */
  permissions: Permission[];
  /** Selected permission IDs */
  selectedIds: number[];
  /** Selection change callback */
  onChange: (selectedIds: number[]) => void;
  /** Disable selection */
  disabled?: boolean;
}

export function PermissionCheckbox({
  permissions,
  selectedIds,
  onChange,
  disabled,
}: PermissionCheckboxProps) {
  const [searchQuery, setSearchQuery] = useState('');

  // Group permissions by resource
  const permissionGroups = useMemo(() => {
    const groups: Record<string, PermissionGroup> = {};

    permissions.forEach((permission) => {
      if (!groups[permission.resource]) {
        groups[permission.resource] = {
          resource: permission.resource,
          permissions: [],
        };
      }
      groups[permission.resource].permissions.push(permission);
    });

    return Object.values(groups);
  }, [permissions]);

  // Filter groups by search query
  const filteredGroups = useMemo(() => {
    if (!searchQuery) return permissionGroups;

    return permissionGroups
      .map((group) => ({
        ...group,
        permissions: group.permissions.filter((p) =>
          p.resource.toLowerCase().includes(searchQuery.toLowerCase()) ||
          p.action.toLowerCase().includes(searchQuery.toLowerCase()) ||
          (p.description && p.description.toLowerCase().includes(searchQuery.toLowerCase()))
        ),
      }))
      .filter((group) => group.permissions.length > 0);
  }, [permissionGroups, searchQuery]);

  // Check if a permission is selected
  const isSelected = (permissionId: number) => {
    return selectedIds.includes(permissionId);
  };

  // Check if all permissions in a group are selected
  const isGroupSelected = (group: PermissionGroup) => {
    return group.permissions.every((p) => isSelected(p.id));
  };

  // Check if some permissions in a group are selected
  const isGroupIndeterminate = (group: PermissionGroup) => {
    const selectedCount = group.permissions.filter((p) => isSelected(p.id)).length;
    return selectedCount > 0 && selectedCount < group.permissions.length;
  };

  // Toggle permission selection
  const togglePermission = (permissionId: number) => {
    if (disabled) return;

    if (isSelected(permissionId)) {
      onChange(selectedIds.filter((id) => id !== permissionId));
    } else {
      onChange([...selectedIds, permissionId]);
    }
  };

  // Toggle group selection
  const toggleGroup = (group: PermissionGroup) => {
    if (disabled) return;

    const groupIds = group.permissions.map((p) => p.id);

    if (isGroupSelected(group)) {
      // Deselect all in group
      onChange(selectedIds.filter((id) => !groupIds.includes(id)));
    } else {
      // Select all in group
      const newIds = [...selectedIds];
      groupIds.forEach((id) => {
        if (!newIds.includes(id)) {
          newIds.push(id);
        }
      });
      onChange(newIds);
    }
  };

  // Select all permissions
  const selectAll = () => {
    if (disabled) return;
    onChange(permissions.map((p) => p.id));
  };

  // Clear all selections
  const clearAll = () => {
    if (disabled) return;
    onChange([]);
  };

  return (
    <div className="space-y-4">
      {/* Search and Bulk Actions */}
      <div className="flex items-center gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search permissions..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <button
          onClick={selectAll}
          disabled={disabled}
          className="px-3 py-2 text-sm text-blue-400 hover:text-blue-300 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Select All
        </button>
        <button
          onClick={clearAll}
          disabled={disabled}
          className="px-3 py-2 text-sm text-gray-400 hover:text-gray-300 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Clear All
        </button>
      </div>

      {/* Permission Groups */}
      <div className="space-y-4 max-h-96 overflow-y-auto">
        {filteredGroups.length === 0 ? (
          <div className="text-center py-8 text-gray-400">
            No permissions found
          </div>
        ) : (
          filteredGroups.map((group) => (
            <div key={group.resource} className="space-y-2">
              {/* Group Header */}
              <button
                onClick={() => toggleGroup(group)}
                disabled={disabled}
                className="flex items-center gap-2 w-full p-2 rounded-lg hover:bg-gray-800 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isGroupSelected(group) ? (
                  <CheckSquare className="w-5 h-5 text-blue-500" />
                ) : isGroupIndeterminate(group) ? (
                  <MinusSquare className="w-5 h-5 text-blue-500" />
                ) : (
                  <Square className="w-5 h-5 text-gray-400" />
                )}
                <span className="font-medium text-white capitalize">
                  {group.resource}
                </span>
                <span className="text-sm text-gray-400">
                  ({group.permissions.filter((p) => isSelected(p.id)).length}/{group.permissions.length})
                </span>
              </button>

              {/* Group Permissions */}
              <div className="ml-7 space-y-1">
                {group.permissions.map((permission) => (
                  <button
                    key={permission.id}
                    onClick={() => togglePermission(permission.id)}
                    disabled={disabled}
                    className="flex items-start gap-2 w-full p-2 rounded-lg hover:bg-gray-800 transition-colors disabled:opacity-50 disabled:cursor-not-allowed text-left"
                  >
                    {isSelected(permission.id) ? (
                      <CheckSquare className="w-4 h-4 mt-0.5 text-blue-500 flex-shrink-0" />
                    ) : (
                      <Square className="w-4 h-4 mt-0.5 text-gray-400 flex-shrink-0" />
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="text-sm text-white">
                        {permission.resource}:<span className="font-medium">{permission.action}</span>
                        {permission.is_system && (
                          <span className="ml-2 text-xs text-gray-500">(System)</span>
                        )}
                      </div>
                      {permission.description && (
                        <div className="text-xs text-gray-400 mt-0.5">
                          {permission.description}
                        </div>
                      )}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          ))
        )}
      </div>

      {/* Selected Count */}
      <div className="text-sm text-gray-400">
        {selectedIds.length} permission{selectedIds.length !== 1 ? 's' : ''} selected
      </div>
    </div>
  );
}
