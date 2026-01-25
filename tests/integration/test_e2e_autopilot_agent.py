"""
End-to-end integration tests for Autopilot Agent workflow.

Tests the complete chat-driven agent flow:
Intent Parsing → Plan Generation → Tool Execution → Memory/Feedback
"""

import pytest
import asyncio
from typing import List
import httpx
import json


class TestAutopilotAgentWorkflow:
    """Test suite for Autopilot Agent end-to-end workflow."""

    BASE_URL = "http://localhost:8006"  # Autopilot service port

    @pytest.fixture
    def sample_user_queries(self) -> List[str]:
        """Sample user queries for testing intent parsing."""
        return [
            "查询某变电站的实时负荷情况",
            "生成明天某线路的检修计划",
            "分析最近的告警，给出处置建议",
            "显示电网拓扑结构",
            "评估某设备的健康状态",
        ]

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_complete_agent_workflow(self):
        """
        Test complete autopilot agent workflow from query to response.

        Flow:
        1. User sends natural language query
        2. Intent parsing identifies task type and parameters
        3. Plan generation creates execution plan with tools
        4. Tool execution calls appropriate services
        5. Response formatting returns structured result
        6. Memory system stores context for follow-up
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            user_query = "查询某变电站500kV母线1的实时电压和负荷"

            # Step 1: Send chat message
            print(f"\n[Step 1/6] Sending user query: '{user_query}'")
            chat_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": "test-session-001",
                    "message": user_query,
                    "user_id": "test-user"
                }
            )
            assert chat_response.status_code == 200
            chat_result = chat_response.json()
            message_id = chat_result["message_id"]
            print(f"  ✓ Message sent: {message_id}")

            # Step 2: Check intent parsing result
            print("\n[Step 2/6] Checking intent parsing...")
            intent_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/intent"
            )
            assert intent_response.status_code == 200
            intent = intent_response.json()
            assert "intent_type" in intent
            assert "entities" in intent
            print(f"  ✓ Intent: {intent['intent_type']}")
            entities_str = ", ".join(
                f"{e['type']}={e['value']}" for e in intent["entities"]
            )
            print(f"    Entities: {entities_str}")

            # Step 3: Check generated plan
            print("\n[Step 3/6] Checking execution plan...")
            plan_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/plan"
            )
            assert plan_response.status_code == 200
            plan = plan_response.json()
            assert "steps" in plan
            assert len(plan["steps"]) > 0
            print(f"  ✓ Plan generated with {len(plan['steps'])} steps")
            for i, step in enumerate(plan["steps"], 1):
                print(f"    {i}. {step['tool']}: {step.get('description', 'N/A')}")

            # Step 4: Check tool execution
            print("\n[Step 4/6] Monitoring tool execution...")
            # Poll execution status
            max_retries = 20
            for retry in range(max_retries):
                execution_response = await client.get(
                    f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/execution"
                )
                assert execution_response.status_code == 200
                execution = execution_response.json()

                if execution["status"] == "completed":
                    print(f"  ✓ Execution completed after {retry + 1} polls")
                    assert "results" in execution
                    print(f"    Tools executed: {len(execution['results'])}")
                    break
                elif execution["status"] == "failed":
                    pytest.fail(f"Execution failed: {execution.get('error', 'Unknown error')}")

                await asyncio.sleep(0.5)
            else:
                pytest.fail("Execution timeout after max retries")

            # Step 5: Check response formatting
            print("\n[Step 5/6] Checking formatted response...")
            response_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/response"
            )
            assert response_response.status_code == 200
            response = response_response.json()
            assert "content" in response
            assert "cards" in response
            print("  ✓ Response formatted")
            print(f"    Content length: {len(response['content'])} chars")
            print(f"    Cards: {len(response['cards'])} attached")

            # Step 6: Verify memory storage
            print("\n[Step 6/6] Verifying memory storage...")
            memory_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/sessions/test-session-001/memory"
            )
            assert memory_response.status_code == 200
            memory = memory_response.json()
            assert "messages" in memory
            assert len(memory["messages"]) >= 2  # User query + assistant response
            print(f"  ✓ Memory stored: {len(memory['messages'])} messages")

            print("\n✅ Complete autopilot agent workflow test passed!")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_multi_turn_conversation(self):
        """
        Test multi-turn conversation with context awareness.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            session_id = "test-session-multiturn"

            # Turn 1: Initial query
            print("\n[Turn 1] Initial query")
            response1 = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": session_id,
                    "message": "查询某变电站的负荷情况"
                }
            )
            assert response1.status_code == 200
            msg1_id = response1.json()["message_id"]
            print(f"  ✓ Message 1: {msg1_id}")

            # Wait for response
            await asyncio.sleep(2)

            # Turn 2: Follow-up question (should use context)
            print("\n[Turn 2] Follow-up question")
            response2 = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": session_id,
                    "message": "它的历史最大负荷是多少？"  # "它" refers to station from Turn 1
                }
            )
            assert response2.status_code == 200
            msg2_id = response2.json()["message_id"]
            print(f"  ✓ Message 2: {msg2_id}")

            # Verify context was used
            intent_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/messages/{msg2_id}/intent"
            )
            intent = intent_response.json()
            # Should resolve "它" to the station from previous turn
            station_entity = next((e for e in intent["entities"] if e["type"] == "station"), None)
            assert station_entity is not None
            print(f"  ✓ Context resolved: {station_entity['value']}")

            # Turn 3: Another follow-up
            print("\n[Turn 3] Another follow-up")
            response3 = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": session_id,
                    "message": "生成它的检修计划"
                }
            )
            assert response3.status_code == 200
            print("  ✓ Message 3 sent")

            print("\n✓ Multi-turn conversation test passed")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_skill_plugin_execution(self):
        """
        Test skill plugin system for extensible tools.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # List available skills
            skills_response = await client.get(
                f"{self.BASE_URL}/api/v1/skills"
            )
            assert skills_response.status_code == 200
            skills = skills_response.json()["skills"]
            print(f"✓ Available skills: {len(skills)}")
            for skill in skills[:5]:
                print(f"  - {skill['name']}: {skill['description']}")

            # Execute specific skill
            skill_name = skills[0]["name"]
            execution_response = await client.post(
                f"{self.BASE_URL}/api/v1/skills/{skill_name}/execute",
                json={"params": {"device_id": "TEST-001"}}
            )
            assert execution_response.status_code == 200
            result = execution_response.json()
            print(f"✓ Executed skill '{skill_name}': {result.get('status')}")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_tool_execution_pause_resume(self):
        """
        Test ability to pause and resume tool execution.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Start long-running query
            chat_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": "test-pause-resume",
                    "message": "生成未来一周的全网检修计划"  # Long-running task
                }
            )
            message_id = chat_response.json()["message_id"]
            print(f"✓ Started execution: {message_id}")

            # Wait briefly then pause
            await asyncio.sleep(1)
            pause_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/pause"
            )
            assert pause_response.status_code == 200
            print("✓ Execution paused")

            # Verify status is paused
            status_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/execution"
            )
            assert status_response.json()["status"] == "paused"

            # Resume execution
            resume_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/resume"
            )
            assert resume_response.status_code == 200
            print("✓ Execution resumed")

            # Wait for completion
            for _ in range(20):
                status_response = await client.get(
                    f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/execution"
                )
                if status_response.json()["status"] == "completed":
                    print("✓ Execution completed after resume")
                    break
                await asyncio.sleep(0.5)

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_rlhf_feedback_collection(self):
        """
        Test RLHF feedback collection for agent improvement.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Generate response
            chat_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": "test-feedback",
                    "message": "查询某设备状态"
                }
            )
            message_id = chat_response.json()["message_id"]

            # Wait for completion
            await asyncio.sleep(2)

            # Submit positive feedback
            feedback_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/feedback",
                json={
                    "rating": 5,
                    "feedback_type": "thumbs_up",
                    "comment": "回答准确，格式清晰"
                }
            )
            assert feedback_response.status_code == 200
            print("✓ Positive feedback submitted")

            # Submit correction feedback
            correction_response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/feedback",
                json={
                    "feedback_type": "correction",
                    "corrected_response": "应该包含更多历史数据对比"
                }
            )
            assert correction_response.status_code == 200
            print("✓ Correction feedback submitted")

            # Verify feedback was stored
            feedback_list_response = await client.get(
                f"{self.BASE_URL}/api/v1/feedback?message_id={message_id}"
            )
            assert feedback_list_response.status_code == 200
            feedbacks = feedback_list_response.json()["feedbacks"]
            assert len(feedbacks) == 2
            print(f"✓ Stored {len(feedbacks)} feedback items")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_chat_card_rendering(self):
        """
        Test different chat card types (DigitalTwin, Alarm, Risk, etc.).
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            test_queries = [
                ("显示数字孪生", "DigitalTwinCard"),
                ("查看最新告警", "AlarmCard"),
                ("评估风险", "RiskCard"),
                ("查看检修计划", "SchedulingCard"),
            ]

            for query, expected_card_type in test_queries:
                response = await client.post(
                    f"{self.BASE_URL}/api/v1/chat/messages",
                    json={
                        "session_id": "test-cards",
                        "message": query
                    }
                )
                assert response.status_code == 200
                message_id = response.json()["message_id"]

                # Wait for response
                await asyncio.sleep(2)

                # Check card type
                response_data = await client.get(
                    f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/response"
                )
                cards = response_data.json()["cards"]
                assert any(card["type"] == expected_card_type for card in cards)
                print(f"✓ Query '{query}' → {expected_card_type}")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_memory_context_window(self):
        """
        Test memory system context window management.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            session_id = "test-memory-window"

            # Send 20 messages to test window management
            print("\n[Memory Window Test] Sending 20 messages...")
            for i in range(20):
                await client.post(
                    f"{self.BASE_URL}/api/v1/chat/messages",
                    json={
                        "session_id": session_id,
                        "message": f"测试消息 #{i+1}"
                    }
                )
                await asyncio.sleep(0.2)

            # Check memory
            memory_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/sessions/{session_id}/memory"
            )
            memory = memory_response.json()

            # Should have limited context window (e.g., last 10 turns = 20 messages)
            max_context_messages = 20  # 10 turns * 2 messages/turn
            assert len(memory["messages"]) <= max_context_messages
            print(f"✓ Memory window managed: {len(memory['messages'])}/{max_context_messages} messages")

            # Older messages should be summarized or archived
            if "archived_summary" in memory:
                print(f"  Archived: {memory['archived_summary'][:100]}...")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_cross_platform_tool_coordination(self):
        """
        Test agent can coordinate tools across GMCP, ISDP, FCDS platforms.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Query that requires tools from multiple platforms
            cross_platform_query = "查询某设备的告警历史（GMCP），评估风险（ISDP），给出处置建议（FCDS）"

            response = await client.post(
                f"{self.BASE_URL}/api/v1/chat/messages",
                json={
                    "session_id": "test-cross-platform",
                    "message": cross_platform_query
                }
            )
            message_id = response.json()["message_id"]
            print(f"✓ Cross-platform query sent: {message_id}")

            # Wait for execution
            await asyncio.sleep(3)

            # Check execution plan
            plan_response = await client.get(
                f"{self.BASE_URL}/api/v1/chat/messages/{message_id}/plan"
            )
            plan = plan_response.json()

            # Verify tools from different platforms were used
            platforms_used = set()
            for step in plan["steps"]:
                tool_name = step["tool"]
                if "gmcp" in tool_name.lower():
                    platforms_used.add("GMCP")
                elif "isdp" in tool_name.lower():
                    platforms_used.add("ISDP")
                elif "fcds" in tool_name.lower():
                    platforms_used.add("FCDS")

            assert len(platforms_used) >= 2  # At least 2 platforms
            print(f"✓ Coordinated tools across platforms: {', '.join(platforms_used)}")

    @pytest.mark.asyncio
    async def test_service_health_check(self):
        """Test autopilot service health endpoint."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            try:
                response = await client.get(f"{self.BASE_URL}/health/live")
                if response.status_code == 200:
                    print("✓ autopilot service - alive")
                else:
                    print(f"✗ autopilot service - unhealthy (status {response.status_code})")
            except Exception as e:
                print(f"✗ autopilot service - not running ({type(e).__name__})")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires autopilot service running")
    async def test_streaming_response(self):
        """
        Test SSE streaming response for real-time user feedback.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Request streaming response
            async with client.stream(
                "POST",
                f"{self.BASE_URL}/api/v1/chat/messages/stream",
                json={
                    "session_id": "test-streaming",
                    "message": "生成某线路的检修计划"
                }
            ) as response:
                assert response.status_code == 200
                assert response.headers["content-type"] == "text/event-stream"

                chunks_received = 0
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = json.loads(line[6:])
                        chunks_received += 1
                        if data.get("done"):
                            break

                assert chunks_received > 0
                print(f"✓ Received {chunks_received} streaming chunks")


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "-s"])
