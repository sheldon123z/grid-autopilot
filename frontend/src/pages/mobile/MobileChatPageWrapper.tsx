/**
 * MobileChatPageWrapper - 移动端 Chat 页面包装器
 *
 * 用于路由的页面级组件，包装 MobileChatPage 组件
 */

import { useNavigate, useParams } from "react-router-dom";
import { MobileChatPage } from "../../components/Chat/mobile";

type Platform = "gmcp" | "isdp" | "fcds";

export function MobileChatPageWrapper() {
  const navigate = useNavigate();
  const { platform } = useParams<{ platform?: string }>();

  // Validate platform
  const validPlatform: Platform | undefined =
    platform && ["gmcp", "isdp", "fcds"].includes(platform)
      ? (platform as Platform)
      : undefined;

  return (
    <MobileChatPage
      onBack={() => navigate(-1)}
      platform={validPlatform}
      standalone
    />
  );
}

export default MobileChatPageWrapper;
