"""
End-to-end integration tests for FCDS fault handling workflow.

Tests the complete fault collaborative decision flow:
Alarm Fusion → Situation Awareness → Diagnosis → Decision Making
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List

import httpx
import pytest


class TestFCDSFaultHandlingWorkflow:
    """Test suite for FCDS end-to-end fault handling workflow."""

    BASE_URLS = {
        "alarm_fusion": "http://localhost:7000",
        "diagnosis": "http://localhost:7001",
        "decision": "http://localhost:7002",
        "situation": "http://localhost:7003",
    }

    @pytest.fixture
    def sample_alarm_sequence(self) -> list[dict[str, Any]]:
        """Sample alarm sequence for fault detection."""
        base_time = datetime.now()
        return [
            {
                "alarm_id": "ALM-001",
                "timestamp": (base_time - timedelta(seconds=5)).isoformat(),
                "source": "PROT-001",
                "type": "breaker_trip",
                "severity": "critical",
                "device": "断路器500kV #1",
                "message": "断路器跳闸",
                "raw_data": {"phase": "A", "trip_coil": "T1"},
            },
            {
                "alarm_id": "ALM-002",
                "timestamp": (base_time - timedelta(seconds=4)).isoformat(),
                "source": "PROT-001",
                "type": "overcurrent",
                "severity": "high",
                "device": "线路500kV #1",
                "message": "过流保护动作",
                "raw_data": {"current": 3200, "threshold": 2500},
            },
            {
                "alarm_id": "ALM-003",
                "timestamp": (base_time - timedelta(seconds=3)).isoformat(),
                "source": "SCADA-001",
                "type": "voltage_drop",
                "severity": "medium",
                "device": "母线500kV #1",
                "message": "母线电压骤降",
                "raw_data": {"voltage": 480, "normal": 525},
            },
            {
                "alarm_id": "ALM-004",
                "timestamp": (base_time - timedelta(seconds=2)).isoformat(),
                "source": "PROT-002",
                "type": "distance_protection",
                "severity": "high",
                "device": "线路500kV #1",
                "message": "距离保护Ⅰ段动作",
                "raw_data": {"zone": 1, "distance_km": 5.2},
            },
        ]

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires all FCDS services running")
    async def test_complete_fault_handling_workflow(self, sample_alarm_sequence):
        """
        Test complete FCDS fault handling workflow from alarms to decision.

        Flow:
        1. Alarm fusion correlates and aggregates multiple alarms
        2. Situation awareness analyzes grid state with ST-GNN
        3. Diagnosis identifies fault type and location
        4. Decision making generates optimal mitigation strategy
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Step 1: Alarm Fusion
            print("\n[Step 1/4] Fusing and correlating alarms...")
            fusion_response = await client.post(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/fuse",
                json={"alarms": sample_alarm_sequence},
            )
            assert fusion_response.status_code == 200
            fusion_result = fusion_response.json()
            assert "events" in fusion_result
            assert len(fusion_result["events"]) > 0
            event_id = fusion_result["events"][0]["event_id"]
            print(
                f"  ✓ Fused {len(sample_alarm_sequence)} alarms into {len(fusion_result['events'])} event(s)"
            )
            print(f"    Primary event: {event_id}")
            print(f"    Event type: {fusion_result['events'][0]['type']}")
            print(f"    Confidence: {fusion_result['events'][0].get('confidence', 0):.2f}")

            # Step 2: Situation Awareness
            print("\n[Step 2/4] Analyzing situation with ST-GNN model...")
            situation_response = await client.post(
                f"{self.BASE_URLS['situation']}/api/v1/analyze",
                json={
                    "event_id": event_id,
                    "alarms": sample_alarm_sequence,
                    "network_snapshot": {
                        "buses": ["BUS-001", "BUS-002", "BUS-003"],
                        "lines": ["LINE-001", "LINE-002"],
                    },
                },
            )
            assert situation_response.status_code == 200
            situation_result = situation_response.json()
            assert "risk_level" in situation_result
            assert "affected_area" in situation_result
            print("  ✓ Situation analysis complete")
            print(f"    Risk level: {situation_result['risk_level']}")
            print(f"    Affected area: {len(situation_result['affected_area'])} devices")
            if "propagation_forecast" in situation_result:
                print(
                    f"    Propagation forecast: {len(situation_result['propagation_forecast'])} steps"
                )

            # Step 3: Fault Diagnosis
            print("\n[Step 3/4] Diagnosing fault type and location...")
            diagnosis_response = await client.post(
                f"{self.BASE_URLS['diagnosis']}/api/v1/diagnose",
                json={
                    "event_id": event_id,
                    "situation": situation_result,
                    "historical_patterns": True,
                },
            )
            assert diagnosis_response.status_code == 200
            diagnosis_result = diagnosis_response.json()
            assert "fault_type" in diagnosis_result
            assert "fault_location" in diagnosis_result
            assert "confidence" in diagnosis_result
            print("  ✓ Diagnosis complete")
            print(f"    Fault type: {diagnosis_result['fault_type']}")
            print(f"    Location: {diagnosis_result['fault_location']}")
            print(f"    Confidence: {diagnosis_result['confidence']:.2%}")
            if "root_cause" in diagnosis_result:
                print(f"    Root cause: {diagnosis_result['root_cause']}")

            # Step 4: Decision Making
            print("\n[Step 4/4] Generating mitigation strategy with MAPPO...")
            decision_response = await client.post(
                f"{self.BASE_URLS['decision']}/api/v1/decide",
                json={
                    "event_id": event_id,
                    "diagnosis": diagnosis_result,
                    "constraints": {
                        "safety_priority": True,
                        "n_1_criterion": True,
                        "minimize_outage": True,
                    },
                },
            )
            assert decision_response.status_code == 200
            decision_result = decision_response.json()
            assert "strategy" in decision_result
            assert "actions" in decision_result
            print("  ✓ Decision strategy generated")
            print(f"    Strategy: {decision_result['strategy']}")
            print(f"    Actions: {len(decision_result['actions'])} steps")
            for i, action in enumerate(decision_result["actions"][:3], 1):
                print(f"      {i}. {action['type']}: {action['description']}")
            if "expected_outcome" in decision_result:
                print(f"    Expected outcome: {decision_result['expected_outcome']}")

            print("\n✅ Complete FCDS fault handling workflow test passed!")
            print("   Alarm Fusion → Situation → Diagnosis → Decision")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_cascading_fault_detection(self):
        """
        Test detection and handling of cascading faults.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Simulate cascading faults (initial fault triggers secondary faults)
            initial_fault = {
                "alarm_id": "ALM-CASCADE-001",
                "timestamp": datetime.now().isoformat(),
                "type": "breaker_trip",
                "device": "LINE-001",
                "severity": "critical",
            }

            # Send initial fault
            fusion_response = await client.post(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/fuse", json={"alarms": [initial_fault]}
            )
            assert fusion_response.status_code == 200
            event_id = fusion_response.json()["events"][0]["event_id"]
            print(f"✓ Initial fault detected: {event_id}")

            # Simulate propagation (send secondary alarms after delay)
            await asyncio.sleep(2)

            secondary_alarms = [
                {
                    "alarm_id": f"ALM-CASCADE-00{i}",
                    "timestamp": datetime.now().isoformat(),
                    "type": "overload",
                    "device": f"LINE-00{i}",
                    "severity": "high",
                }
                for i in range(2, 5)
            ]

            # Send secondary alarms
            for alarm in secondary_alarms:
                await client.post(
                    f"{self.BASE_URLS['alarm_fusion']}/api/v1/fuse",
                    json={"alarms": [alarm], "related_event_id": event_id},
                )

            # Check if cascading is detected
            cascade_check_response = await client.get(
                f"{self.BASE_URLS['situation']}/api/v1/events/{event_id}/cascade"
            )
            assert cascade_check_response.status_code == 200
            cascade_result = cascade_check_response.json()
            assert cascade_result["is_cascading"] is True
            assert len(cascade_result["secondary_faults"]) == 3
            print(
                f"✓ Cascading fault detected with {len(cascade_result['secondary_faults'])} secondary faults"
            )

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_parallel_fault_handling(self):
        """
        Test system can handle multiple concurrent fault events.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Create 3 independent fault scenarios
            fault_scenarios = [
                {
                    "alarms": [
                        {
                            "alarm_id": f"ALM-FAULT1-{i}",
                            "timestamp": datetime.now().isoformat(),
                            "type": "breaker_trip",
                            "device": f"LINE-FAULT1-{i}",
                            "severity": "critical",
                        }
                    ]
                }
                for i in range(3)
            ]

            # Process all faults concurrently
            print("\n[Parallel Fault Processing]")
            fusion_tasks = [
                client.post(f"{self.BASE_URLS['alarm_fusion']}/api/v1/fuse", json=scenario)
                for scenario in fault_scenarios
            ]

            fusion_responses = await asyncio.gather(*fusion_tasks)

            # Verify all succeeded
            event_ids = []
            for response in fusion_responses:
                assert response.status_code == 200
                event_id = response.json()["events"][0]["event_id"]
                event_ids.append(event_id)

            print(f"✓ Processed {len(event_ids)} concurrent faults")

            # Verify all events have unique IDs
            assert len(set(event_ids)) == 3
            print("✓ All fault events have unique IDs")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_decision_safety_constraints(self):
        """
        Test that decision making respects safety constraints.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Create a scenario that violates N-1 criterion
            unsafe_diagnosis = {
                "fault_type": "line_fault",
                "fault_location": "LINE-MAIN-001",
                "severity": "critical",
                "affected_devices": ["LINE-MAIN-001", "LINE-BACKUP-001"],  # Both main and backup
            }

            # Request decision with strict safety constraints
            decision_response = await client.post(
                f"{self.BASE_URLS['decision']}/api/v1/decide",
                json={
                    "event_id": "test-unsafe-001",
                    "diagnosis": unsafe_diagnosis,
                    "constraints": {
                        "safety_priority": True,
                        "n_1_criterion": True,  # Must maintain N-1 security
                        "allow_load_shedding": False,
                    },
                },
            )
            assert decision_response.status_code == 200
            decision_result = decision_response.json()

            # Verify decision respects N-1 constraint
            # Should suggest load transfer or generation adjustment, not outage
            assert any(
                action["type"]
                in ["load_transfer", "generation_adjustment", "topology_reconfiguration"]
                for action in decision_result["actions"]
            )
            print("✓ Decision respects N-1 safety constraint")

            # Verify no unsafe actions
            unsafe_actions = [
                action
                for action in decision_result["actions"]
                if action.get("risk_level") == "high"
            ]
            assert len(unsafe_actions) == 0
            print("✓ No high-risk actions in strategy")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_alarm_deduplication(self):
        """
        Test alarm fusion correctly deduplicates and groups similar alarms.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Send duplicate alarms with slight variations
            duplicate_alarms = [
                {
                    "alarm_id": f"ALM-DUP-{i:03d}",
                    "timestamp": datetime.now().isoformat(),
                    "type": "overcurrent",
                    "device": "LINE-001",
                    "severity": "high",
                    "message": "过流保护动作",
                }
                for i in range(10)
            ]

            fusion_response = await client.post(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/fuse", json={"alarms": duplicate_alarms}
            )
            assert fusion_response.status_code == 200
            fusion_result = fusion_response.json()

            # Should group duplicates into single event
            assert len(fusion_result["events"]) == 1
            event = fusion_result["events"][0]
            assert event["alarm_count"] == 10
            print("✓ Deduplicated 10 alarms into 1 event")
            print(f"  Event confidence: {event.get('confidence', 0):.2f}")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_diagnosis_historical_pattern_matching(self):
        """
        Test diagnosis service uses historical patterns for fault identification.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Diagnosis with historical pattern matching enabled
            diagnosis_response = await client.post(
                f"{self.BASE_URLS['diagnosis']}/api/v1/diagnose",
                json={
                    "event_id": "test-hist-001",
                    "situation": {"risk_level": "high", "affected_area": ["BUS-001", "LINE-001"]},
                    "historical_patterns": True,
                    "pattern_lookback_days": 365,
                },
            )
            assert diagnosis_response.status_code == 200
            diagnosis_result = diagnosis_response.json()

            if "similar_cases" in diagnosis_result:
                similar_cases = diagnosis_result["similar_cases"]
                print(f"✓ Found {len(similar_cases)} similar historical cases")
                for case in similar_cases[:3]:
                    print(
                        f"  - {case['date']}: {case['fault_type']} (similarity: {case['similarity']:.2%})"
                    )

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_decision_mappo_agent_coordination(self):
        """
        Test MAPPO multi-agent coordination in decision making.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Request decision with multiple agents
            decision_response = await client.post(
                f"{self.BASE_URLS['decision']}/api/v1/decide",
                json={
                    "event_id": "test-mappo-001",
                    "diagnosis": {
                        "fault_type": "complex_fault",
                        "affected_devices": ["DEV-001", "DEV-002", "DEV-003"],
                    },
                    "use_multi_agent": True,
                    "agent_config": {"num_agents": 3, "coordination_strategy": "cooperative"},
                },
            )
            assert decision_response.status_code == 200
            decision_result = decision_response.json()

            # Verify multi-agent actions
            if "agent_actions" in decision_result:
                agent_actions = decision_result["agent_actions"]
                assert len(agent_actions) == 3
                print(f"✓ MAPPO coordinated {len(agent_actions)} agents")
                for agent_id, actions in agent_actions.items():
                    print(f"  - Agent {agent_id}: {len(actions)} actions")

    @pytest.mark.asyncio
    async def test_service_health_checks(self):
        """Test all FCDS services health endpoints."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            for service_name, base_url in self.BASE_URLS.items():
                try:
                    response = await client.get(f"{base_url}/health/live")
                    if response.status_code == 200:
                        print(f"✓ {service_name:20s} - alive")
                    else:
                        print(f"✗ {service_name:20s} - unhealthy (status {response.status_code})")
                except Exception as e:
                    print(f"✗ {service_name:20s} - not running ({type(e).__name__})")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires FCDS services running")
    async def test_fault_event_lifecycle(self):
        """
        Test complete fault event lifecycle: detection → diagnosis → decision → resolution.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # 1. Create fault event
            fusion_response = await client.post(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/fuse",
                json={
                    "alarms": [
                        {
                            "alarm_id": "ALM-LIFECYCLE-001",
                            "timestamp": datetime.now().isoformat(),
                            "type": "breaker_trip",
                            "device": "LINE-LIFECYCLE-001",
                            "severity": "critical",
                        }
                    ]
                },
            )
            event_id = fusion_response.json()["events"][0]["event_id"]
            print(f"1. Created event: {event_id}")

            # 2. Get event status (should be "detected")
            status_response = await client.get(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/events/{event_id}"
            )
            assert status_response.json()["status"] == "detected"
            print("2. Status: detected")

            # 3. Diagnose (status → "diagnosed")
            await client.post(
                f"{self.BASE_URLS['diagnosis']}/api/v1/diagnose", json={"event_id": event_id}
            )
            status_response = await client.get(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/events/{event_id}"
            )
            assert status_response.json()["status"] == "diagnosed"
            print("3. Status: diagnosed")

            # 4. Decide (status → "decision_made")
            await client.post(
                f"{self.BASE_URLS['decision']}/api/v1/decide", json={"event_id": event_id}
            )
            status_response = await client.get(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/events/{event_id}"
            )
            assert status_response.json()["status"] == "decision_made"
            print("4. Status: decision_made")

            # 5. Mark as resolved
            resolve_response = await client.post(
                f"{self.BASE_URLS['alarm_fusion']}/api/v1/events/{event_id}/resolve"
            )
            assert resolve_response.status_code == 200
            print("5. Status: resolved")

            print("✓ Complete event lifecycle test passed")


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "-s"])
