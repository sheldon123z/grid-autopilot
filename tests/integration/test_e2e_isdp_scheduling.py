"""
End-to-end integration tests for ISDP scheduling workflow.

Tests the complete intelligent scheduling decision flow:
LLM Engine → Knowledge Retrieval → Scheduling → Risk Check → Ticket Generation
"""

import pytest
import asyncio
from typing import Dict, Any, List
from datetime import datetime, timedelta
import httpx


class TestISDPSchedulingWorkflow:
    """Test suite for ISDP end-to-end scheduling workflow."""

    BASE_URLS = {
        "llm": "http://localhost:8000",
        "retrieval": "http://localhost:8001",
        "scheduling": "http://localhost:8002",
        "risk_check": "http://localhost:8003",
        "ticket_gen": "http://localhost:8004",
    }

    @pytest.fixture
    def sample_operation_request(self) -> Dict[str, Any]:
        """Sample operation request for scheduling."""
        return {
            "operation_type": "line_maintenance",
            "description": "500kV线路检修作业",
            "equipment": [
                {"type": "line", "id": "LINE-500-001", "name": "某-某500kV线路"},
                {"type": "breaker", "id": "BRK-500-001", "name": "某变500kV断路器"}
            ],
            "time_window": {
                "start": (datetime.now() + timedelta(days=1)).isoformat(),
                "end": (datetime.now() + timedelta(days=1, hours=4)).isoformat(),
            },
            "constraints": {
                "weather_safe": True,
                "load_limit": 0.8,
                "n_1_secure": True,
            }
        }

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires all ISDP services running")
    async def test_complete_scheduling_workflow(self, sample_operation_request):
        """
        Test complete ISDP scheduling workflow from request to ticket.

        Flow:
        1. LLM analyzes request and extracts key information
        2. Retrieval fetches relevant regulations and procedures
        3. Scheduling generates optimal operation plan
        4. Risk check validates plan safety (power flow analysis)
        5. Ticket gen produces formatted operation ticket
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Step 1: LLM analyzes request
            print("\n[Step 1/5] LLM analyzing operation request...")
            llm_response = await client.post(
                f"{self.BASE_URLS['llm']}/v1/completions",
                json={
                    "prompt": f"分析以下作业请求，提取关键信息:\n{sample_operation_request['description']}",
                    "max_tokens": 500,
                    "temperature": 0.1,
                }
            )
            assert llm_response.status_code == 200
            llm_result = llm_response.json()
            print(f"  ✓ LLM analysis: {llm_result['choices'][0]['text'][:100]}...")

            # Step 2: Retrieve relevant regulations
            print("\n[Step 2/5] Retrieving regulations and procedures...")
            retrieval_response = await client.post(
                f"{self.BASE_URLS['retrieval']}/api/v1/retrieve",
                json={
                    "query": sample_operation_request["description"],
                    "top_k": 5,
                    "filters": {"category": "operation_procedures"}
                }
            )
            assert retrieval_response.status_code == 200
            retrieval_result = retrieval_response.json()
            assert len(retrieval_result["results"]) > 0
            print(f"  ✓ Retrieved {len(retrieval_result['results'])} relevant documents")

            # Step 3: Generate scheduling plan
            print("\n[Step 3/5] Generating scheduling plan...")
            scheduling_response = await client.post(
                f"{self.BASE_URLS['scheduling']}/api/v1/schedules",
                json={
                    **sample_operation_request,
                    "context": {
                        "llm_analysis": llm_result["choices"][0]["text"],
                        "regulations": retrieval_result["results"][:3]
                    }
                }
            )
            assert scheduling_response.status_code == 201
            schedule = scheduling_response.json()
            schedule_id = schedule["id"]
            assert "tasks" in schedule
            assert len(schedule["tasks"]) > 0
            print(f"  ✓ Generated schedule with {len(schedule['tasks'])} tasks")
            print(f"    Schedule ID: {schedule_id}")

            # Step 4: Risk check (power flow analysis)
            print("\n[Step 4/5] Running risk check and power flow analysis...")
            risk_check_response = await client.post(
                f"{self.BASE_URLS['risk_check']}/api/v1/power-flow",
                json={
                    "schedule_id": schedule_id,
                    "network_state": {
                        "buses": sample_operation_request["equipment"],
                        "load_forecast": {"peak": 0.75}
                    },
                    "contingencies": ["n_1"]
                }
            )
            assert risk_check_response.status_code == 200
            risk_result = risk_check_response.json()
            assert "is_safe" in risk_result
            assert risk_result["is_safe"] == True
            print(f"  ✓ Risk check passed: {risk_result.get('message', 'Safe')}")
            if "violations" in risk_result and len(risk_result["violations"]) > 0:
                print(f"    Warnings: {len(risk_result['violations'])} minor violations")

            # Step 5: Generate operation ticket
            print("\n[Step 5/5] Generating operation ticket...")
            ticket_response = await client.post(
                f"{self.BASE_URLS['ticket_gen']}/api/v1/tickets",
                json={
                    "schedule_id": schedule_id,
                    "risk_analysis": risk_result,
                    "format": "pdf",
                    "template": "standard_operation"
                }
            )
            assert ticket_response.status_code == 201
            ticket = ticket_response.json()
            assert "ticket_id" in ticket
            assert "download_url" in ticket
            print(f"  ✓ Ticket generated: {ticket['ticket_id']}")
            print(f"    Download URL: {ticket['download_url']}")

            # Verify final ticket content
            print("\n[Verification] Checking ticket content...")
            ticket_detail_response = await client.get(
                f"{self.BASE_URLS['ticket_gen']}/api/v1/tickets/{ticket['ticket_id']}"
            )
            assert ticket_detail_response.status_code == 200
            ticket_detail = ticket_detail_response.json()
            assert ticket_detail["schedule_id"] == schedule_id
            assert ticket_detail["status"] == "generated"
            print("  ✓ Ticket content verified")

            print("\n✅ Complete ISDP scheduling workflow test passed!")
            print(f"   Total time: LLM → Retrieval → Scheduling → Risk Check → Ticket")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires ISDP services running")
    async def test_scheduling_with_risk_violation(self, sample_operation_request):
        """
        Test scheduling workflow when risk check fails.

        Should trigger plan adjustment and retry.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Create risky operation (overload scenario)
            risky_request = {
                **sample_operation_request,
                "equipment": [
                    {"type": "line", "id": "LINE-500-001", "name": "主干线路"},
                    {"type": "line", "id": "LINE-500-002", "name": "备用线路"},  # Both lines out
                ],
                "constraints": {
                    "weather_safe": False,  # Risky weather
                    "load_limit": 0.95,  # High load
                    "n_1_secure": True,
                }
            }

            # Generate schedule
            scheduling_response = await client.post(
                f"{self.BASE_URLS['scheduling']}/api/v1/schedules",
                json=risky_request
            )
            assert scheduling_response.status_code == 201
            schedule = scheduling_response.json()
            schedule_id = schedule["id"]

            # Risk check should fail
            risk_check_response = await client.post(
                f"{self.BASE_URLS['risk_check']}/api/v1/power-flow",
                json={
                    "schedule_id": schedule_id,
                    "network_state": {"load_forecast": {"peak": 0.95}},
                    "contingencies": ["n_1"]
                }
            )
            assert risk_check_response.status_code == 200
            risk_result = risk_check_response.json()
            assert risk_result["is_safe"] == False
            assert len(risk_result["violations"]) > 0
            print(f"✓ Risk check correctly identified {len(risk_result['violations'])} violations")

            # Request plan adjustment
            adjustment_response = await client.post(
                f"{self.BASE_URLS['scheduling']}/api/v1/schedules/{schedule_id}/adjust",
                json={
                    "violations": risk_result["violations"],
                    "strategy": "reduce_scope"
                }
            )
            assert adjustment_response.status_code == 200
            adjusted_schedule = adjustment_response.json()
            assert adjusted_schedule["id"] != schedule_id  # New schedule ID
            print(f"✓ Plan adjusted, new schedule: {adjusted_schedule['id']}")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires ISDP services running")
    async def test_parallel_schedule_generation(self):
        """
        Test system can handle multiple concurrent schedule requests.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Create 5 concurrent scheduling requests
            tasks = []
            for i in range(5):
                request = {
                    "operation_type": "maintenance",
                    "description": f"作业请求 #{i+1}",
                    "equipment": [{"type": "line", "id": f"LINE-{i}", "name": f"线路{i}"}],
                    "time_window": {
                        "start": (datetime.now() + timedelta(days=i+1)).isoformat(),
                        "end": (datetime.now() + timedelta(days=i+1, hours=2)).isoformat(),
                    }
                }
                task = client.post(
                    f"{self.BASE_URLS['scheduling']}/api/v1/schedules",
                    json=request
                )
                tasks.append(task)

            # Execute all requests concurrently
            responses = await asyncio.gather(*tasks, return_exceptions=True)

            # Verify all succeeded
            successful = [r for r in responses if not isinstance(r, Exception) and r.status_code == 201]
            assert len(successful) == 5
            print(f"✓ Successfully processed {len(successful)} concurrent requests")

            # Verify schedule IDs are unique
            schedule_ids = [r.json()["id"] for r in successful]
            assert len(set(schedule_ids)) == 5
            print("✓ All schedules have unique IDs")

    @pytest.mark.asyncio
    async def test_service_health_checks(self):
        """Test all ISDP services health endpoints."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            for service_name, base_url in self.BASE_URLS.items():
                try:
                    response = await client.get(f"{base_url}/health/live")
                    if response.status_code == 200:
                        print(f"✓ {service_name:15s} - alive")
                    else:
                        print(f"✗ {service_name:15s} - unhealthy (status {response.status_code})")
                except Exception as e:
                    print(f"✗ {service_name:15s} - not running ({type(e).__name__})")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires ISDP services running")
    async def test_knowledge_retrieval_quality(self):
        """
        Test retrieval service returns relevant and high-quality results.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            test_queries = [
                "500kV线路检修操作规程",
                "主变停电作业安全措施",
                "N-1故障处理流程",
                "负荷转供操作步骤",
            ]

            for query in test_queries:
                response = await client.post(
                    f"{self.BASE_URLS['retrieval']}/api/v1/retrieve",
                    json={"query": query, "top_k": 3}
                )
                assert response.status_code == 200
                results = response.json()["results"]
                assert len(results) > 0

                # Verify results have required fields
                for result in results:
                    assert "content" in result
                    assert "score" in result
                    assert result["score"] > 0.5  # Relevance threshold
                    assert len(result["content"]) > 50  # Meaningful content

                print(f"✓ Query '{query[:20]}...' returned {len(results)} relevant results")


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "-s"])
