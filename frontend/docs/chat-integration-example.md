# 聊天组件集成示例

本文档展示如何在聊天组件中集成用户体验增强组件。

## 完整示例

### 1. ChatContainer - 主聊天容器

```tsx
import React, { useState, useEffect } from 'react';
import {
  ChatListSkeleton,
  TypingIndicator,
  ErrorDisplay,
  useToast,
  useConfirm,
  CancellableAction
} from '@/components/ui';
import { useApiRetry } from '@/hooks/useSmartRetry';
import { createErrorFromResponse } from '@/components/ui';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export function ChatContainer() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [abortController, setAbortController] = useState<AbortController | null>(null);

  const { success, error: showError, ToastContainer } = useToast();
  const { confirm, Dialog } = useConfirm();

  // 使用智能重试获取历史消息
  const {
    execute: fetchMessages,
    state: fetchState
  } = useApiRetry(async () => {
    const response = await fetch('/api/chat/messages');
    if (!response.ok) {
      throw createErrorFromResponse(response);
    }
    return response.json();
  });

  // 加载历史消息
  useEffect(() => {
    fetchMessages()
      .then(data => {
        setMessages(data.messages);
        setIsLoading(false);
      })
      .catch(err => {
        setIsLoading(false);
        showError('加载失败', err.message);
      });
  }, []);

  // 发送消息
  const handleSendMessage = async (content: string) => {
    // 确认操作（可选）
    const shouldSend = await confirm({
      type: 'info',
      title: '发送消息',
      message: '确定要发送这条消息吗？'
    });

    if (!shouldSend) return;

    // 添加用户消息
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMessage]);

    // 开始流式响应
    setIsStreaming(true);
    setStreamingContent('');

    const controller = new AbortController();
    setAbortController(controller);

    try {
      const response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: content }),
        signal: controller.signal
      });

      if (!response.ok) {
        throw createErrorFromResponse(response);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      let accumulated = '';
      while (reader) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        accumulated += chunk;
        setStreamingContent(accumulated);
      }

      // 添加AI响应
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: accumulated,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, assistantMessage]);

      success('消息发送成功');
    } catch (err: any) {
      if (err.name === 'AbortError') {
        showError('操作已取消', '消息发送已被取消');
      } else {
        showError('发送失败', err.message);
      }
    } finally {
      setIsStreaming(false);
      setStreamingContent('');
      setAbortController(null);
    }
  };

  // 取消流式响应
  const handleCancelStreaming = () => {
    abortController?.abort();
  };

  // 清空对话
  const handleClearChat = async () => {
    const confirmed = await confirm({
      type: 'danger',
      title: '清空对话',
      message: '确定要清空所有对话记录吗？此操作无法撤销。',
      confirmText: '清空',
      cancelText: '取消'
    });

    if (confirmed) {
      setMessages([]);
      success('对话已清空');
    }
  };

  // 渲染加载状态
  if (isLoading) {
    return (
      <div className="chat-container">
        <ChatListSkeleton count={3} />
      </div>
    );
  }

  // 渲染错误状态
  if (fetchState.error && messages.length === 0) {
    return (
      <div className="chat-container">
        <ErrorDisplay
          error={fetchState.error}
          onRetry={fetchMessages}
          showSuggestions={true}
        />
      </div>
    );
  }

  return (
    <div className="chat-container">
      {/* 消息列表 */}
      <div className="messages-list">
        {messages.map(msg => (
          <ChatMessage key={msg.id} message={msg} />
        ))}

        {/* 显示正在输入 */}
        {isStreaming && (
          <TypingIndicator className="mt-4" />
        )}

        {/* 流式内容 */}
        {streamingContent && (
          <div className="streaming-message">
            <div className="prose prose-invert max-w-none">
              {streamingContent}
              <span className="inline-block w-2 h-4 bg-cyan-400 animate-pulse ml-0.5" />
            </div>
          </div>
        )}
      </div>

      {/* 可取消的操作 */}
      <CancellableAction
        isActive={isStreaming}
        message="AI正在生成回复..."
        onCancel={handleCancelStreaming}
      />

      {/* 输入区域 */}
      <ChatInput
        onSend={handleSendMessage}
        disabled={isStreaming}
      />

      {/* 工具栏 */}
      <div className="chat-toolbar">
        <button onClick={handleClearChat}>清空对话</button>
      </div>

      {/* Toast通知和对话框 */}
      {ToastContainer}
      {Dialog}
    </div>
  );
}
```

### 2. ChatMessage - 消息组件

```tsx
import React, { useState } from 'react';
import { useConfirm, useToast, InlineStatus } from '@/components/ui';

interface ChatMessageProps {
  message: Message;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const [isDeleting, setIsDeleting] = useState(false);
  const { confirm, Dialog } = useConfirm();
  const { success, error, ToastContainer } = useToast();

  const handleDelete = async () => {
    const confirmed = await confirm({
      type: 'danger',
      title: '删除消息',
      message: '确定要删除这条消息吗？',
      confirmText: '删除',
      cancelText: '取消'
    });

    if (!confirmed) return;

    setIsDeleting(true);

    try {
      await fetch(`/api/chat/messages/${message.id}`, {
        method: 'DELETE'
      });
      success('消息已删除');
    } catch (err) {
      error('删除失败', err.message);
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className={`chat-bubble ${message.role === 'user' ? 'chat-bubble-user' : 'chat-bubble-assistant'}`}>
      <div className="message-content">
        {message.content}
      </div>

      <div className="message-footer">
        <span className="text-xs text-grid-muted">
          {new Date(message.timestamp).toLocaleTimeString()}
        </span>

        {isDeleting && (
          <InlineStatus status="loading" text="删除中..." size="sm" />
        )}

        <button
          onClick={handleDelete}
          disabled={isDeleting}
          className="text-xs text-red-400 hover:text-red-300"
        >
          删除
        </button>
      </div>

      {Dialog}
      {ToastContainer}
    </div>
  );
}
```

### 3. ChatInput - 输入组件

```tsx
import React, { useState } from 'react';
import { InlineError } from '@/components/ui';

interface ChatInputProps {
  onSend: (message: string) => void;
  disabled?: boolean;
}

export function ChatInput({ onSend, disabled = false }: ChatInputProps) {
  const [input, setInput] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const trimmed = input.trim();

    // 验证
    if (!trimmed) {
      setError('消息不能为空');
      return;
    }

    if (trimmed.length > 1000) {
      setError('消息长度不能超过1000字符');
      return;
    }

    // 发送
    setError(null);
    onSend(trimmed);
    setInput('');
  };

  return (
    <form onSubmit={handleSubmit} className="chat-input-form">
      <div className="input-wrapper">
        <textarea
          value={input}
          onChange={(e) => {
            setInput(e.target.value);
            setError(null);
          }}
          placeholder="输入消息..."
          disabled={disabled}
          className="input"
          rows={3}
        />

        {error && <InlineError message={error} />}
      </div>

      <button
        type="submit"
        disabled={disabled || !input.trim()}
        className="btn btn-primary"
      >
        {disabled ? '发送中...' : '发送'}
      </button>
    </form>
  );
}
```

### 4. FileUpload - 文件上传组件

```tsx
import React, { useState } from 'react';
import {
  ProgressDialog,
  useToast,
  ErrorDisplay,
  createErrorFromResponse
} from '@/components/ui';
import { useSmartRetry } from '@/hooks/useSmartRetry';

export function FileUpload() {
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploadAbortController, setUploadAbortController] = useState<AbortController | null>(null);

  const { success, error: showError, ToastContainer } = useToast();

  const uploadFile = async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);

    const controller = new AbortController();
    setUploadAbortController(controller);

    const xhr = new XMLHttpRequest();

    return new Promise((resolve, reject) => {
      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
          const percentComplete = (e.loaded / e.total) * 100;
          setProgress(percentComplete);
        }
      });

      xhr.addEventListener('load', () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          reject(createErrorFromResponse(new Response(xhr.responseText, { status: xhr.status })));
        }
      });

      xhr.addEventListener('error', () => reject(new Error('Upload failed')));
      xhr.addEventListener('abort', () => reject(new Error('Upload cancelled')));

      controller.signal.addEventListener('abort', () => xhr.abort());

      xhr.open('POST', '/api/upload');
      xhr.send(formData);
    });
  };

  const { execute: upload, state } = useSmartRetry(
    uploadFile,
    {
      maxAttempts: 3,
      initialDelay: 2000,
      onRetryAttempt: (attempt, delay) => {
        showError('上传失败', `正在重试第${attempt}次，${delay}ms后重试`);
      }
    }
  );

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // 文件大小验证
    if (file.size > 10 * 1024 * 1024) {
      showError('文件太大', '文件大小不能超过10MB');
      return;
    }

    setIsUploading(true);
    setProgress(0);

    try {
      await upload(file);
      success('上传成功', `文件 ${file.name} 已成功上传`);
    } catch (err: any) {
      if (err.message !== 'Upload cancelled') {
        showError('上传失败', err.message);
      }
    } finally {
      setIsUploading(false);
      setProgress(0);
      setUploadAbortController(null);
    }
  };

  const handleCancelUpload = () => {
    uploadAbortController?.abort();
  };

  return (
    <div>
      <input
        type="file"
        onChange={handleFileSelect}
        disabled={isUploading}
      />

      <ProgressDialog
        isOpen={isUploading}
        title="正在上传文件"
        message="请稍候，正在上传您的文件..."
        progress={progress}
        canCancel={true}
        onCancel={handleCancelUpload}
      />

      {state.error && (
        <ErrorDisplay
          error={state.error}
          onRetry={() => upload(file)}
          showSuggestions={true}
        />
      )}

      {ToastContainer}
    </div>
  );
}
```

---

## 关键特性

### 1. 加载状态管理
- 使用 `ChatListSkeleton` 显示加载骨架屏
- 使用 `TypingIndicator` 显示AI正在输入
- 流式响应时显示实时内容

### 2. 错误处理
- 使用 `useApiRetry` 自动重试失败的请求
- 使用 `ErrorDisplay` 显示友好的错误信息
- 提供具体的解决建议和重试选项

### 3. 用户反馈
- 使用 `useToast` 显示操作结果通知
- 使用 `ConfirmDialog` 确认危险操作
- 使用 `CancellableAction` 允许取消长时间操作

### 4. 进度追踪
- 使用 `ProgressDialog` 显示上传进度
- 支持取消正在进行的操作
- 实时更新进度百分比

---

## 性能优化建议

1. **使用React.memo优化重渲染**
```tsx
export const ChatMessage = React.memo(ChatMessageComponent);
```

2. **使用虚拟滚动处理大量消息**
```tsx
import { useVirtualizer } from '@tanstack/react-virtual';
```

3. **懒加载历史消息**
```tsx
const loadMore = useCallback(async () => {
  const olderMessages = await fetchOlderMessages(lastMessageId);
  setMessages(prev => [...olderMessages, ...prev]);
}, [lastMessageId]);
```

4. **防抖输入**
```tsx
const debouncedSend = useMemo(
  () => debounce(handleSendMessage, 300),
  []
);
```

---

## 无障碍性支持

所有组件都包含完整的ARIA属性:

```tsx
<div
  role="alert"
  aria-live="polite"
  aria-atomic="true"
>
  <ErrorDisplay error={error} />
</div>

<button
  aria-label="删除消息"
  aria-describedby="delete-confirm-msg"
>
  删除
</button>
```

---

## 测试建议

### 单元测试
```tsx
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

describe('ChatContainer', () => {
  it('should show skeleton while loading', () => {
    render(<ChatContainer />);
    expect(screen.getByTestId('chat-skeleton')).toBeInTheDocument();
  });

  it('should handle send message', async () => {
    render(<ChatContainer />);
    const input = screen.getByPlaceholderText('输入消息...');
    const sendButton = screen.getByRole('button', { name: '发送' });

    await userEvent.type(input, 'Hello');
    await userEvent.click(sendButton);

    await waitFor(() => {
      expect(screen.getByText('Hello')).toBeInTheDocument();
    });
  });
});
```

### 集成测试
使用Playwright测试完整流程:
```typescript
test('chat flow', async ({ page }) => {
  await page.goto('/chat');

  // 等待加载完成
  await page.waitForSelector('.chat-container');

  // 发送消息
  await page.fill('textarea', 'Hello AI');
  await page.click('button:has-text("发送")');

  // 验证消息显示
  await expect(page.locator('.chat-bubble-user')).toContainText('Hello AI');

  // 等待AI响应
  await page.waitForSelector('.typing-indicator');
  await page.waitForSelector('.chat-bubble-assistant');
});
```
