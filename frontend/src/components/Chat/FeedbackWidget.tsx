import { useState } from "react";
import { Star, MessageSquare, ThumbsDown, CheckCircle2 } from "lucide-react";
import type { ChatMessage } from "../../types/chat";
import { feedbackApi, getFeedbackTaskId } from "../../services/feedbackApi";

const QUICK_TAGS = [
  { id: "helpful", label: "有帮助" },
  { id: "incorrect", label: "不准确" },
  { id: "incomplete", label: "不完整" },
  { id: "slow", label: "太慢" },
];

export function FeedbackWidget({ message }: { message: ChatMessage }) {
  const [rating, setRating] = useState<number | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [comment, setComment] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [showCorrection, setShowCorrection] = useState(false);
  const [showRejection, setShowRejection] = useState(false);
  const [correctionText, setCorrectionText] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [alternativeAction, setAlternativeAction] = useState("");

  const toggleTag = (tagId: string) => {
    setTags((prev) =>
      prev.includes(tagId) ? prev.filter((t) => t !== tagId) : [...prev, tagId]
    );
  };

  const handleSubmitRating = async () => {
    if (!rating || submitted) return;
    setSubmitting(true);
    try {
      await feedbackApi.submitRating({
        sessionId: message.sessionId,
        taskId: getFeedbackTaskId(message),
        agentId: "chat-agent",
        stars: rating,
        tags,
        comment: comment.trim() || undefined,
        context: { messageId: message.id },
      });
      setSubmitted(true);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitCorrection = async () => {
    if (!correctionText.trim()) return;
    setSubmitting(true);
    try {
      await feedbackApi.submitCorrection({
        sessionId: message.sessionId,
        taskId: getFeedbackTaskId(message),
        agentId: "chat-agent",
        originalSuggestion: message.content,
        userCorrection: correctionText.trim(),
        context: { messageId: message.id },
      });
      setShowCorrection(false);
      setCorrectionText("");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitRejection = async () => {
    setSubmitting(true);
    try {
      await feedbackApi.submitRejection({
        sessionId: message.sessionId,
        taskId: getFeedbackTaskId(message),
        agentId: "chat-agent",
        reason: rejectionReason.trim() || undefined,
        alternativeAction: alternativeAction.trim() || undefined,
        context: { messageId: message.id },
      });
      setShowRejection(false);
      setRejectionReason("");
      setAlternativeAction("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mt-2 rounded-lg border border-grid-border/60 bg-grid-surface/60 px-3 py-2 text-xs text-grid-muted">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-grid-muted">反馈:</span>
        <div className="flex items-center gap-1">
          {[1, 2, 3, 4, 5].map((value) => (
            <button
              key={value}
              onClick={() => setRating(value)}
              className={`transition-colors ${
                rating && value <= rating ? "text-grid-accent" : "text-grid-muted/70"
              }`}
              aria-label={`rate-${value}`}
              type="button"
            >
              <Star className="w-3.5 h-3.5" />
            </button>
          ))}
        </div>
        {QUICK_TAGS.map((tag) => (
          <button
            key={tag.id}
            onClick={() => toggleTag(tag.id)}
            type="button"
            className={`px-2 py-0.5 rounded-full border text-2xs transition-colors ${
              tags.includes(tag.id)
                ? "border-grid-accent text-grid-accent bg-grid-accent/10"
                : "border-grid-border text-grid-muted hover:text-grid-text hover:border-grid-accent/40"
            }`}
          >
            {tag.label}
          </button>
        ))}
        <button
          onClick={handleSubmitRating}
          disabled={!rating || submitting || submitted}
          type="button"
          className="ml-auto flex items-center gap-1 rounded-full bg-grid-accent/10 px-2 py-0.5 text-grid-accent hover:bg-grid-accent/20 disabled:opacity-50"
        >
          <CheckCircle2 className="w-3 h-3" />
          {submitted ? "已提交" : "提交"}
        </button>
      </div>

      <div className="mt-2 flex flex-wrap gap-2">
        <button
          onClick={() => setShowCorrection(true)}
          type="button"
          className="flex items-center gap-1 rounded-md border border-grid-border px-2 py-1 text-2xs text-grid-muted hover:text-grid-text hover:border-grid-accent/40"
        >
          <MessageSquare className="w-3 h-3" />
          提出修正
        </button>
        <button
          onClick={() => setShowRejection(true)}
          type="button"
          className="flex items-center gap-1 rounded-md border border-grid-border px-2 py-1 text-2xs text-grid-muted hover:text-grid-text hover:border-grid-danger/40"
        >
          <ThumbsDown className="w-3 h-3" />
          拒绝建议
        </button>
      </div>

      {(showCorrection || showRejection) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-grid-bg/70 p-4">
          <div className="w-full max-w-md rounded-xl border border-grid-border bg-grid-panel p-4 shadow-elevated">
            {showCorrection && (
              <>
                <h4 className="font-display text-sm text-grid-text mb-2">修正建议</h4>
                <textarea
                  value={correctionText}
                  onChange={(e) => setCorrectionText(e.target.value)}
                  rows={4}
                  className="w-full rounded-md border border-grid-border bg-grid-surface p-2 text-xs text-grid-text"
                  placeholder="请说明你认为更准确的回答或操作步骤"
                />
                <div className="mt-3 flex justify-end gap-2">
                  <button
                    onClick={() => setShowCorrection(false)}
                    type="button"
                    className="px-3 py-1 text-xs text-grid-muted hover:text-grid-text"
                  >
                    取消
                  </button>
                  <button
                    onClick={handleSubmitCorrection}
                    type="button"
                    className="px-3 py-1 text-xs rounded-md bg-grid-accent/20 text-grid-accent hover:bg-grid-accent/30"
                  >
                    提交修正
                  </button>
                </div>
              </>
            )}

            {showRejection && (
              <>
                <h4 className="font-display text-sm text-grid-text mb-2">拒绝原因</h4>
                <textarea
                  value={rejectionReason}
                  onChange={(e) => setRejectionReason(e.target.value)}
                  rows={3}
                  className="w-full rounded-md border border-grid-border bg-grid-surface p-2 text-xs text-grid-text"
                  placeholder="说明拒绝原因（可选）"
                />
                <input
                  value={alternativeAction}
                  onChange={(e) => setAlternativeAction(e.target.value)}
                  className="mt-2 w-full rounded-md border border-grid-border bg-grid-surface p-2 text-xs text-grid-text"
                  placeholder="你最终采取了什么操作？（可选）"
                />
                <div className="mt-3 flex justify-end gap-2">
                  <button
                    onClick={() => setShowRejection(false)}
                    type="button"
                    className="px-3 py-1 text-xs text-grid-muted hover:text-grid-text"
                  >
                    取消
                  </button>
                  <button
                    onClick={handleSubmitRejection}
                    type="button"
                    className="px-3 py-1 text-xs rounded-md bg-grid-danger/20 text-grid-danger hover:bg-grid-danger/30"
                  >
                    提交
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
