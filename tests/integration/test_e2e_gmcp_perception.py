"""
End-to-end integration tests for GMCP perception workflow.

Tests the complete grid multi-modal cognition flow:
Data Ingestion → Vision/NLP/TimeSeries → Topology → Knowledge → Digital Twin
"""

import asyncio
from datetime import datetime
from typing import Any, Dict

import httpx
import pytest


class TestGMCPPerceptionWorkflow:
    """Test suite for GMCP end-to-end perception workflow."""

    BASE_URLS = {
        "data_ingestion": "http://localhost:9000",
        "time_series": "http://localhost:9001",
        "vision": "http://localhost:9002",
        "nlp": "http://localhost:9003",
        "topology": "http://localhost:9004",
        "consistency": "http://localhost:9005",
        "knowledge": "http://localhost:9006",
        "digital_twin": "http://localhost:9007",
    }

    @pytest.fixture
    def sample_scada_data(self) -> dict[str, Any]:
        """Sample SCADA data for ingestion."""
        return {
            "source": "SCADA_SYSTEM",
            "timestamp": datetime.now().isoformat(),
            "measurements": [
                {"device_id": "BUS-001", "type": "voltage", "value": 525.3, "unit": "kV"},
                {"device_id": "LINE-001", "type": "current", "value": 1250.5, "unit": "A"},
                {"device_id": "TRAN-001", "type": "power", "value": 450.2, "unit": "MW"},
                {"device_id": "BUS-002", "type": "voltage", "value": 518.7, "unit": "kV"},
            ],
        }

    @pytest.fixture
    def sample_image_data(self) -> dict[str, Any]:
        """Sample image data for vision analysis."""
        # Simulated base64 image (would be actual image in production)
        return {
            "source": "INSPECTION_CAMERA",
            "timestamp": datetime.now().isoformat(),
            "image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",  # 1x1 red pixel
            "location": {"substation": "某变电站", "bay": "500kV #1母线"},
            "camera_id": "CAM-001",
        }

    @pytest.fixture
    def sample_alarm_text(self) -> str:
        """Sample alarm text for NLP processing."""
        return "某变电站500kV #1断路器A相跳闸，保护动作，检测到过流。现场巡视发现绝缘子有明显闪络痕迹。"

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires all GMCP services running")
    async def test_complete_perception_workflow(
        self, sample_scada_data, sample_image_data, sample_alarm_text
    ):
        """
        Test complete GMCP perception workflow from raw data to digital twin.

        Flow:
        1. Data ingestion normalizes multi-source data
        2. Vision analyzes equipment images (YOLO + OCR)
        3. NLP extracts entities and intent from alarm text
        4. Time series predicts future states
        5. Topology builds network model
        6. Knowledge graph enriches with domain knowledge
        7. Consistency validates topology against reality
        8. Digital twin creates real-time simulation
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Step 1: Data Ingestion
            print("\n[Step 1/8] Ingesting SCADA data...")
            ingestion_response = await client.post(
                f"{self.BASE_URLS['data_ingestion']}/api/v1/ingest", json=sample_scada_data
            )
            assert ingestion_response.status_code == 200
            ingestion_result = ingestion_response.json()
            assert "batch_id" in ingestion_result
            batch_id = ingestion_result["batch_id"]
            print(f"  ✓ Ingested {len(sample_scada_data['measurements'])} measurements")
            print(f"    Batch ID: {batch_id}")

            # Step 2: Vision Analysis
            print("\n[Step 2/8] Analyzing equipment image with YOLO + OCR...")
            vision_response = await client.post(
                f"{self.BASE_URLS['vision']}/api/v1/recognize", json=sample_image_data
            )
            assert vision_response.status_code == 200
            vision_result = vision_response.json()
            assert "detections" in vision_result
            assert "text" in vision_result
            print(f"  ✓ Detected {len(vision_result['detections'])} equipment symbols")
            if vision_result["text"]:
                print(f"    OCR extracted: {vision_result['text'][:50]}...")

            # Step 3: NLP Entity Extraction
            print("\n[Step 3/8] Extracting entities from alarm text...")
            nlp_response = await client.post(
                f"{self.BASE_URLS['nlp']}/api/v1/process", json={"text": sample_alarm_text}
            )
            assert nlp_response.status_code == 200
            nlp_result = nlp_response.json()
            assert "entities" in nlp_result
            assert "intent" in nlp_result
            print(f"  ✓ Extracted {len(nlp_result['entities'])} entities")
            print(f"    Intent: {nlp_result['intent']}")
            for entity in nlp_result["entities"][:3]:
                print(f"    - {entity['type']}: {entity['text']}")

            # Step 4: Time Series Prediction
            print("\n[Step 4/8] Predicting future states with time series model...")
            # Extract historical data from ingested measurements
            time_series_data = {
                "device_id": "BUS-001",
                "metric": "voltage",
                "horizon": 12,  # 12 time steps ahead
                "batch_id": batch_id,
            }
            timeseries_response = await client.post(
                f"{self.BASE_URLS['time_series']}/api/v1/predict", json=time_series_data
            )
            assert timeseries_response.status_code == 200
            timeseries_result = timeseries_response.json()
            assert "predictions" in timeseries_result
            assert len(timeseries_result["predictions"]) == 12
            print(f"  ✓ Generated {len(timeseries_result['predictions'])} predictions")
            print(f"    Next value: {timeseries_result['predictions'][0]:.2f} kV")

            # Step 5: Topology Building
            print("\n[Step 5/8] Building network topology model...")
            topology_request = {
                "batch_id": batch_id,
                "vision_data": vision_result["detections"],
                "scada_data": sample_scada_data["measurements"],
            }
            topology_response = await client.post(
                f"{self.BASE_URLS['topology']}/api/v1/topologies", json=topology_request
            )
            assert topology_response.status_code == 201
            topology = topology_response.json()
            assert "topology_id" in topology
            assert "nodes" in topology
            assert "edges" in topology
            topology_id = topology["topology_id"]
            print(
                f"  ✓ Built topology with {len(topology['nodes'])} nodes, {len(topology['edges'])} edges"
            )
            print(f"    Topology ID: {topology_id}")

            # Step 6: Knowledge Graph Enrichment
            print("\n[Step 6/8] Enriching with knowledge graph...")
            knowledge_response = await client.post(
                f"{self.BASE_URLS['knowledge']}/api/v1/enrich",
                json={"topology_id": topology_id, "entities": nlp_result["entities"]},
            )
            assert knowledge_response.status_code == 200
            knowledge_result = knowledge_response.json()
            assert "enriched_nodes" in knowledge_result
            print(
                f"  ✓ Enriched {len(knowledge_result['enriched_nodes'])} nodes with domain knowledge"
            )

            # Step 7: Consistency Validation
            print("\n[Step 7/8] Validating topology consistency...")
            consistency_response = await client.post(
                f"{self.BASE_URLS['consistency']}/api/v1/validate",
                json={
                    "topology_id": topology_id,
                    "measurements": sample_scada_data["measurements"],
                },
            )
            assert consistency_response.status_code == 200
            consistency_result = consistency_response.json()
            assert "is_consistent" in consistency_result
            print(
                f"  ✓ Consistency check: {'PASS' if consistency_result['is_consistent'] else 'FAIL'}"
            )
            if (
                "inconsistencies" in consistency_result
                and len(consistency_result["inconsistencies"]) > 0
            ):
                print(f"    Found {len(consistency_result['inconsistencies'])} inconsistencies")

            # Step 8: Digital Twin Simulation
            print("\n[Step 8/8] Creating digital twin simulation...")
            digital_twin_response = await client.post(
                f"{self.BASE_URLS['digital_twin']}/api/v1/simulations",
                json={
                    "topology_id": topology_id,
                    "initial_state": sample_scada_data["measurements"],
                    "predictions": timeseries_result["predictions"],
                },
            )
            assert digital_twin_response.status_code == 201
            simulation = digital_twin_response.json()
            assert "simulation_id" in simulation
            assert "state" in simulation
            simulation_id = simulation["simulation_id"]
            print("  ✓ Digital twin simulation created")
            print(f"    Simulation ID: {simulation_id}")
            print(f"    Current state: {simulation['state']}")

            print("\n✅ Complete GMCP perception workflow test passed!")
            print(
                "   Data → Vision → NLP → TimeSeries → Topology → Knowledge → Consistency → Digital Twin"
            )

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires GMCP services running")
    async def test_multimodal_fusion(self, sample_scada_data, sample_image_data, sample_alarm_text):
        """
        Test multi-modal data fusion across vision, NLP, and time series.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Process all modalities in parallel
            print("\n[Parallel Processing] Running multi-modal analysis...")

            vision_task = client.post(
                f"{self.BASE_URLS['vision']}/api/v1/recognize", json=sample_image_data
            )
            nlp_task = client.post(
                f"{self.BASE_URLS['nlp']}/api/v1/process", json={"text": sample_alarm_text}
            )
            ingestion_task = client.post(
                f"{self.BASE_URLS['data_ingestion']}/api/v1/ingest", json=sample_scada_data
            )

            # Wait for all to complete
            vision_response, nlp_response, ingestion_response = await asyncio.gather(
                vision_task, nlp_task, ingestion_task
            )

            # Verify all succeeded
            assert vision_response.status_code == 200
            assert nlp_response.status_code == 200
            assert ingestion_response.status_code == 200

            print("  ✓ All modalities processed successfully")

            # Test fusion endpoint
            fusion_response = await client.post(
                f"{self.BASE_URLS['topology']}/api/v1/fusion",
                json={
                    "vision_result": vision_response.json(),
                    "nlp_result": nlp_response.json(),
                    "scada_batch_id": ingestion_response.json()["batch_id"],
                },
            )
            assert fusion_response.status_code == 200
            fusion_result = fusion_response.json()
            assert "fused_topology" in fusion_result
            print(
                f"  ✓ Multi-modal fusion complete: {len(fusion_result['fused_topology']['nodes'])} nodes"
            )

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires GMCP services running")
    async def test_real_time_data_streaming(self):
        """
        Test real-time data streaming through the perception pipeline.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Simulate streaming 10 data points
            print("\n[Streaming Test] Sending 10 data points...")

            for i in range(10):
                data = {
                    "source": "SCADA_STREAM",
                    "timestamp": datetime.now().isoformat(),
                    "measurements": [
                        {
                            "device_id": "BUS-001",
                            "type": "voltage",
                            "value": 520 + i * 0.5,
                            "unit": "kV",
                        }
                    ],
                }

                response = await client.post(
                    f"{self.BASE_URLS['data_ingestion']}/api/v1/ingest", json=data
                )
                assert response.status_code == 200

                # Small delay to simulate real-time stream
                await asyncio.sleep(0.1)

            print("  ✓ Successfully streamed 10 data points")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires GMCP services running")
    async def test_topology_graph_operations(self):
        """
        Test topology service graph operations (add, update, delete nodes/edges).
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Create a simple topology
            topology_response = await client.post(
                f"{self.BASE_URLS['topology']}/api/v1/topologies",
                json={
                    "nodes": [
                        {"id": "BUS-1", "type": "bus", "voltage_level": 500},
                        {"id": "BUS-2", "type": "bus", "voltage_level": 500},
                    ],
                    "edges": [{"id": "LINE-1", "type": "line", "from": "BUS-1", "to": "BUS-2"}],
                },
            )
            assert topology_response.status_code == 201
            topology = topology_response.json()
            topology_id = topology["topology_id"]
            print(f"✓ Created topology: {topology_id}")

            # Add node
            add_node_response = await client.post(
                f"{self.BASE_URLS['topology']}/api/v1/topologies/{topology_id}/nodes",
                json={"id": "BUS-3", "type": "bus", "voltage_level": 220},
            )
            assert add_node_response.status_code == 201
            print("✓ Added node BUS-3")

            # Add edge
            add_edge_response = await client.post(
                f"{self.BASE_URLS['topology']}/api/v1/topologies/{topology_id}/edges",
                json={"id": "LINE-2", "type": "line", "from": "BUS-2", "to": "BUS-3"},
            )
            assert add_edge_response.status_code == 201
            print("✓ Added edge LINE-2")

            # Get updated topology
            get_topology_response = await client.get(
                f"{self.BASE_URLS['topology']}/api/v1/topologies/{topology_id}"
            )
            assert get_topology_response.status_code == 200
            updated_topology = get_topology_response.json()
            assert len(updated_topology["nodes"]) == 3
            assert len(updated_topology["edges"]) == 2
            print("✓ Topology updated: 3 nodes, 2 edges")

    @pytest.mark.asyncio
    async def test_service_health_checks(self):
        """Test all GMCP services health endpoints."""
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
    @pytest.mark.skip(reason="Requires GMCP services running")
    async def test_knowledge_graph_query(self):
        """
        Test knowledge graph query capabilities.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Test Cypher query
            query = "MATCH (d:Device)-[:CONNECTS_TO]->(b:Bus) WHERE b.voltage_level >= 500 RETURN d, b LIMIT 10"

            response = await client.post(
                f"{self.BASE_URLS['knowledge']}/api/v1/query", json={"cypher": query}
            )
            assert response.status_code == 200
            result = response.json()
            assert "results" in result
            print(f"✓ Knowledge graph query returned {len(result['results'])} results")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Requires GMCP services running")
    async def test_digital_twin_websocket_updates(self):
        """
        Test digital twin real-time WebSocket updates.

        Note: This test requires WebSocket support, using HTTP polling as fallback.
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Create simulation
            simulation_response = await client.post(
                f"{self.BASE_URLS['digital_twin']}/api/v1/simulations",
                json={"topology_id": "test-topo-001", "initial_state": []},
            )
            assert simulation_response.status_code == 201
            simulation_id = simulation_response.json()["simulation_id"]
            print(f"✓ Created simulation: {simulation_id}")

            # Poll for updates (simulating WebSocket in HTTP)
            for _ in range(5):
                state_response = await client.get(
                    f"{self.BASE_URLS['digital_twin']}/api/v1/simulations/{simulation_id}/state"
                )
                assert state_response.status_code == 200
                await asyncio.sleep(0.5)

            print("✓ Polled 5 simulation state updates")


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "-s"])
