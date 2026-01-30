/**
 * DeleteConfirmDialog Component
 * Confirmation dialog for deleting entities
 */

import { memo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, Trash2 } from "lucide-react";

interface DeleteConfirmDialogProps {
  isOpen: boolean;
  entityName: string;
  onClose: () => void;
  onConfirm: () => void;
}

export const DeleteConfirmDialog = memo(function DeleteConfirmDialog({
  isOpen,
  entityName,
  onClose,
  onConfirm,
}: DeleteConfirmDialogProps) {
  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <motion.div
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-md"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
      >
        <motion.div
          className="relative w-full max-w-md mx-4 rounded-2xl overflow-hidden"
          initial={{ scale: 0.9, y: 20 }}
          animate={{ scale: 1, y: 0 }}
          exit={{ scale: 0.9, y: 20 }}
          style={{
            background: "linear-gradient(180deg, rgba(30, 15, 20, 0.98) 0%, rgba(20, 10, 15, 0.99) 100%)",
            border: "1px solid rgba(255, 55, 90, 0.4)",
            boxShadow: "0 0 40px rgba(255, 55, 90, 0.3), inset 0 1px 0 rgba(255,255,255,0.05)",
          }}
        >
          {/* Header */}
          <div className="relative p-5 border-b border-white/10 flex items-center gap-4">
            <motion.div
              className="w-12 h-12 rounded-xl flex items-center justify-center bg-red-500/20"
              animate={{
                boxShadow: ["0 0 15px rgba(255,55,90,0.3)", "0 0 25px rgba(255,55,90,0.5)", "0 0 15px rgba(255,55,90,0.3)"]
              }}
              transition={{ duration: 1.5, repeat: Infinity }}
            >
              <AlertTriangle className="w-6 h-6 text-red-400" />
            </motion.div>
            <h3 className="text-lg font-display font-bold text-white">
              Confirm Delete
            </h3>
          </div>

          {/* Content */}
          <div className="relative p-6">
            <p className="text-sm text-gray-300 leading-relaxed">
              Are you sure you want to delete{" "}
              <span className="font-bold text-white bg-white/10 px-2 py-0.5 rounded">{entityName}</span>?
              <br />
              <span className="text-red-400/80 text-xs mt-2 block">
                This action cannot be undone and will remove all related relationships.
              </span>
            </p>
          </div>

          {/* Footer */}
          <div className="relative p-5 border-t border-white/10 flex justify-end gap-3">
            <motion.button
              onClick={onClose}
              className="px-5 py-2.5 rounded-lg text-sm font-medium text-gray-300 bg-white/5 border border-white/10 hover:bg-white/10 transition-colors"
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              Cancel
            </motion.button>
            <motion.button
              onClick={onConfirm}
              className="px-5 py-2.5 rounded-lg text-sm font-medium text-white flex items-center gap-2 bg-gradient-to-r from-red-600 to-red-500"
              style={{ boxShadow: "0 0 20px rgba(255, 55, 90, 0.4)" }}
              whileHover={{ scale: 1.02, boxShadow: "0 0 30px rgba(255, 55, 90, 0.5)" }}
              whileTap={{ scale: 0.98 }}
            >
              <Trash2 className="w-4 h-4" />
              <span>Delete</span>
            </motion.button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
});
