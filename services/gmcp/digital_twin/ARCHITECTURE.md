# GMCP Digital Twin Service - Architecture Design

## 1. Service Overview

The GMCP Digital Twin service (gmcp-digital-twin) provides a 3D visualization and simulation platform for the electrical grid, enabling real-time state synchronization, what-if analysis, and scenario simulation.

### Key Capabilities

| Capability | Description | Performance Target |
|------------|-------------|-------------------|
| 3D Asset Management | CRUD for GLTF/GLB models, equipment mappings | <100ms CRUD operations |
| Real-time State Sync | WebSocket-based live equipment state updates | <50ms update latency |
| Simulation Engine | Scenario playback with power flow integration | 60 FPS simulation frames |
| Data Integration | Topology, knowledge graph, and risk-check integration | <200ms aggregation |

### Service Dependencies

```
                                    +-------------------+
                                    |   gmcp-topology   |
                                    |   (REST/gRPC)     |
                                    +--------+----------+
                                             |
                                             v
+-------------------+           +------------------------+           +-------------------+
|  gmcp-knowledge   |---------->|   gmcp-digital-twin    |<----------|  isdp-risk-check  |
|   (REST/gRPC)     |           |                        |           |   (REST/gRPC)     |
+-------------------+           +------------------------+           +-------------------+
                                             ^
                                             |
                               +-------------+-------------+
                               |                           |
                        +------+------+             +------+------+
                        |   Kafka     |             |  WebSocket  |
                        |  Consumers  |             |   Clients   |
                        +-------------+             +-------------+
```

---

## 2. Service Architecture Diagram

```
+=======================================================================================+
|                              GMCP Digital Twin Service                                 |
+=======================================================================================+
|                                                                                        |
|  +-----------------------------------------------------------------------------------+ |
|  |                              API Layer (FastAPI)                                  | |
|  +-----------------------------------------------------------------------------------+ |
|  |                                                                                   | |
|  |  +----------------+  +----------------+  +----------------+  +----------------+   | |
|  |  |   REST API     |  | WebSocket API  |  | gRPC Service   |  |  Health/Metrics|   | |
|  |  |   Router       |  |   Handler      |  |   (Optional)   |  |   Endpoints    |   | |
|  |  +-------+--------+  +-------+--------+  +-------+--------+  +-------+--------+   | |
|  |          |                   |                   |                   |            | |
|  +----------|-------------------|-------------------|-------------------|-----------+ |
|             |                   |                   |                   |             |
|  +----------|-------------------|-------------------|-------------------|-----------+ |
|  |          v                   v                   v                   v            | |
|  |                          Domain Layer                                             | |
|  +-----------------------------------------------------------------------------------+ |
|  |                                                                                   | |
|  |  +------------------+  +------------------+  +------------------+                 | |
|  |  | AssetManager     |  | SimulationEngine |  | StateManager     |                 | |
|  |  | - 3D models      |  | - Scenarios      |  | - Equipment state|                 | |
|  |  | - Mappings       |  | - Playback       |  | - Real-time sync |                 | |
|  |  | - Scenes         |  | - Events         |  | - State history  |                 | |
|  |  +--------+---------+  +--------+---------+  +--------+---------+                 | |
|  |           |                     |                     |                           | |
|  +-----------|---------------------|---------------------|---------------------------+ |
|              |                     |                     |                            |
|  +-----------v---------------------v---------------------v---------------------------+ |
|  |                          Integration Layer                                        | |
|  +-----------------------------------------------------------------------------------+ |
|  |                                                                                   | |
|  |  +------------------+  +------------------+  +------------------+                 | |
|  |  | TopologyClient   |  | KnowledgeClient  |  | RiskCheckClient  |                 | |
|  |  | (gmcp-topology)  |  | (gmcp-knowledge) |  | (isdp-risk-check)|                 | |
|  |  +--------+---------+  +--------+---------+  +--------+---------+                 | |
|  |           |                     |                     |                           | |
|  |  +--------v---------+  +--------v---------+                                       | |
|  |  | KafkaConsumer    |  | EventPublisher   |                                       | |
|  |  | (State Events)   |  | (State Changes)  |                                       | |
|  |  +------------------+  +------------------+                                       | |
|  |                                                                                   | |
|  +-----------------------------------------------------------------------------------+ |
|                                                                                        |
|  +-----------------------------------------------------------------------------------+ |
|  |                          Infrastructure Layer                                     | |
|  +-----------------------------------------------------------------------------------+ |
|  |                                                                                   | |
|  |  +------------+  +------------+  +------------+  +------------+                   | |
|  |  | PostgreSQL |  |   Redis    |  | File Store |  |   Kafka    |                   | |
|  |  | (Metadata) |  |  (Cache)   |  | (3D Assets)|  | (Events)   |                   | |
|  |  +------------+  +------------+  +------------+  +------------+                   | |
|  |                                                                                   | |
|  +-----------------------------------------------------------------------------------+ |
|                                                                                        |
+========================================================================================+
```

---

## 3. API Design (OpenAPI Specification Outline)

### 3.1 REST API Endpoints

```yaml
openapi: 3.1.0
info:
  title: GMCP Digital Twin Service API
  version: 1.0.0
  description: 3D visualization and simulation platform for electrical grid

servers:
  - url: http://localhost:8010
    description: Development server

tags:
  - name: Health
    description: Service health and metrics
  - name: Assets
    description: 3D asset management
  - name: Scenes
    description: Scene configuration
  - name: State
    description: Equipment state management
  - name: Simulation
    description: Simulation engine

paths:
  # ==================== Health Endpoints ====================
  /health:
    get:
      tags: [Health]
      summary: Health check
      responses:
        200:
          description: Service healthy
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HealthResponse'

  /ready:
    get:
      tags: [Health]
      summary: Readiness check
      responses:
        200:
          description: Service ready
        503:
          description: Service not ready

  /metrics:
    get:
      tags: [Health]
      summary: Service metrics
      responses:
        200:
          description: Metrics data

  # ==================== Asset Management ====================
  /api/v1/assets:
    get:
      tags: [Assets]
      summary: List all 3D assets
      parameters:
        - name: asset_type
          in: query
          schema:
            type: string
            enum: [transformer, switch, busbar, line, substation]
        - name: limit
          in: query
          schema:
            type: integer
            default: 100
        - name: offset
          in: query
          schema:
            type: integer
            default: 0
      responses:
        200:
          description: List of assets
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AssetListResponse'

    post:
      tags: [Assets]
      summary: Upload a new 3D asset
      requestBody:
        content:
          multipart/form-data:
            schema:
              $ref: '#/components/schemas/AssetUploadRequest'
      responses:
        201:
          description: Asset created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Asset'
        400:
          description: Invalid asset format

  /api/v1/assets/{asset_id}:
    get:
      tags: [Assets]
      summary: Get asset by ID
      parameters:
        - name: asset_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        200:
          description: Asset details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Asset'
        404:
          description: Asset not found

    put:
      tags: [Assets]
      summary: Update asset metadata
      parameters:
        - name: asset_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AssetUpdateRequest'
      responses:
        200:
          description: Asset updated

    delete:
      tags: [Assets]
      summary: Delete an asset
      parameters:
        - name: asset_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        204:
          description: Asset deleted
        404:
          description: Asset not found

  /api/v1/assets/{asset_id}/download:
    get:
      tags: [Assets]
      summary: Download asset file (GLTF/GLB)
      parameters:
        - name: asset_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        200:
          description: Asset file
          content:
            model/gltf-binary:
              schema:
                type: string
                format: binary

  # ==================== Equipment Mappings ====================
  /api/v1/mappings:
    get:
      tags: [Assets]
      summary: List equipment-to-asset mappings
      parameters:
        - name: equipment_id
          in: query
          schema:
            type: string
        - name: asset_id
          in: query
          schema:
            type: string
            format: uuid
      responses:
        200:
          description: List of mappings
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MappingListResponse'

    post:
      tags: [Assets]
      summary: Create equipment-to-asset mapping
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/MappingCreateRequest'
      responses:
        201:
          description: Mapping created

  /api/v1/mappings/{mapping_id}:
    delete:
      tags: [Assets]
      summary: Delete a mapping
      parameters:
        - name: mapping_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        204:
          description: Mapping deleted

  # ==================== Scene Configuration ====================
  /api/v1/scenes:
    get:
      tags: [Scenes]
      summary: List scene configurations
      responses:
        200:
          description: List of scenes
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SceneListResponse'

    post:
      tags: [Scenes]
      summary: Create a new scene
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SceneCreateRequest'
      responses:
        201:
          description: Scene created

  /api/v1/scenes/{scene_id}:
    get:
      tags: [Scenes]
      summary: Get scene with full object hierarchy
      parameters:
        - name: scene_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
        - name: detail_level
          in: query
          schema:
            type: string
            enum: [overview, substation, equipment]
            default: substation
      responses:
        200:
          description: Scene data
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SceneData'

    put:
      tags: [Scenes]
      summary: Update scene configuration
      responses:
        200:
          description: Scene updated

    delete:
      tags: [Scenes]
      summary: Delete a scene
      responses:
        204:
          description: Scene deleted

  /api/v1/scenes/{scene_id}/snapshot:
    get:
      tags: [Scenes]
      summary: Get current state snapshot for scene
      responses:
        200:
          description: State snapshot
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StateSnapshot'

  # ==================== Equipment State ====================
  /api/v1/state/equipment/{equipment_id}:
    get:
      tags: [State]
      summary: Get current equipment state
      parameters:
        - name: equipment_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: Equipment state
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/EquipmentState'

  /api/v1/state/equipment/{equipment_id}/history:
    get:
      tags: [State]
      summary: Get equipment state history
      parameters:
        - name: equipment_id
          in: path
          required: true
          schema:
            type: string
        - name: start_time
          in: query
          schema:
            type: string
            format: date-time
        - name: end_time
          in: query
          schema:
            type: string
            format: date-time
        - name: limit
          in: query
          schema:
            type: integer
            default: 100
      responses:
        200:
          description: State history
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StateHistoryResponse'

  /api/v1/state/bulk:
    post:
      tags: [State]
      summary: Get state for multiple equipment
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                equipment_ids:
                  type: array
                  items:
                    type: string
      responses:
        200:
          description: Bulk state response
          content:
            application/json:
              schema:
                type: object
                additionalProperties:
                  $ref: '#/components/schemas/EquipmentState'

  # ==================== Simulation ====================
  /api/v1/simulations/scenarios:
    get:
      tags: [Simulation]
      summary: List available scenario templates
      responses:
        200:
          description: Scenario templates
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ScenarioListResponse'

    post:
      tags: [Simulation]
      summary: Create a new scenario
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ScenarioCreateRequest'
      responses:
        201:
          description: Scenario created

  /api/v1/simulations/scenarios/{scenario_id}:
    get:
      tags: [Simulation]
      summary: Get scenario details
      responses:
        200:
          description: Scenario details

    put:
      tags: [Simulation]
      summary: Update scenario
      responses:
        200:
          description: Scenario updated

    delete:
      tags: [Simulation]
      summary: Delete scenario
      responses:
        204:
          description: Scenario deleted

  /api/v1/simulations:
    get:
      tags: [Simulation]
      summary: List simulation runs
      parameters:
        - name: status
          in: query
          schema:
            type: string
            enum: [pending, running, paused, completed, failed]
      responses:
        200:
          description: Simulation list

    post:
      tags: [Simulation]
      summary: Start a new simulation
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SimulationStartRequest'
      responses:
        201:
          description: Simulation started
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SimulationResponse'

  /api/v1/simulations/{simulation_id}:
    get:
      tags: [Simulation]
      summary: Get simulation status and results
      parameters:
        - name: simulation_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        200:
          description: Simulation details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SimulationResponse'

  /api/v1/simulations/{simulation_id}/control:
    post:
      tags: [Simulation]
      summary: Control simulation playback
      parameters:
        - name: simulation_id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SimulationControlRequest'
      responses:
        200:
          description: Control applied

  /api/v1/simulations/{simulation_id}/inject:
    post:
      tags: [Simulation]
      summary: Inject event during simulation (what-if analysis)
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/EventInjectionRequest'
      responses:
        200:
          description: Event injected

  /api/v1/simulations/{simulation_id}/frames:
    get:
      tags: [Simulation]
      summary: Get simulation frames
      parameters:
        - name: start_frame
          in: query
          schema:
            type: integer
            default: 0
        - name: end_frame
          in: query
          schema:
            type: integer
      responses:
        200:
          description: Simulation frames
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SimulationFramesResponse'

  # ==================== Power Flow Integration ====================
  /api/v1/power-flow/analyze:
    post:
      tags: [Simulation]
      summary: Request power flow analysis for current state
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/PowerFlowRequest'
      responses:
        200:
          description: Power flow results
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PowerFlowResponse'

components:
  schemas:
    # ==================== Common Schemas ====================
    HealthResponse:
      type: object
      properties:
        status:
          type: string
          enum: [healthy, degraded, unhealthy]
        timestamp:
          type: string
          format: date-time
        version:
          type: string
        uptime_seconds:
          type: number
        dependencies:
          type: object
          additionalProperties:
            type: string
            enum: [connected, disconnected]

    ErrorResponse:
      type: object
      properties:
        error:
          type: string
        message:
          type: string
        detail:
          type: string
        timestamp:
          type: string
          format: date-time
        request_id:
          type: string
          format: uuid

    # ==================== Asset Schemas ====================
    Asset:
      type: object
      required: [id, name, asset_type, format]
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
        description:
          type: string
        asset_type:
          type: string
          enum: [transformer, switch, busbar, line, substation, generator, load, capacitor, reactor]
        format:
          type: string
          enum: [gltf, glb]
        file_size_bytes:
          type: integer
        file_path:
          type: string
        thumbnail_url:
          type: string
        metadata:
          type: object
          additionalProperties: true
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time

    AssetUploadRequest:
      type: object
      required: [name, asset_type, file]
      properties:
        name:
          type: string
        description:
          type: string
        asset_type:
          type: string
        file:
          type: string
          format: binary
        metadata:
          type: object

    AssetUpdateRequest:
      type: object
      properties:
        name:
          type: string
        description:
          type: string
        metadata:
          type: object

    AssetListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/Asset'
        total:
          type: integer
        limit:
          type: integer
        offset:
          type: integer

    # ==================== Mapping Schemas ====================
    EquipmentAssetMapping:
      type: object
      properties:
        id:
          type: string
          format: uuid
        equipment_id:
          type: string
          description: Equipment ID from topology service
        asset_id:
          type: string
          format: uuid
        transform:
          $ref: '#/components/schemas/Transform'
        state_mappings:
          type: array
          items:
            $ref: '#/components/schemas/StateMapping'

    StateMapping:
      type: object
      properties:
        source_property:
          type: string
          description: Property path from equipment state
        target_property:
          type: string
          description: Property on 3D model (color, visibility, animation)
        transform_function:
          type: string
          enum: [direct, threshold, range_map, lookup]
        transform_config:
          type: object

    MappingCreateRequest:
      type: object
      required: [equipment_id, asset_id]
      properties:
        equipment_id:
          type: string
        asset_id:
          type: string
          format: uuid
        transform:
          $ref: '#/components/schemas/Transform'
        state_mappings:
          type: array
          items:
            $ref: '#/components/schemas/StateMapping'

    MappingListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/EquipmentAssetMapping'
        total:
          type: integer

    # ==================== Scene Schemas ====================
    Transform:
      type: object
      properties:
        position:
          $ref: '#/components/schemas/Vector3'
        rotation:
          $ref: '#/components/schemas/Quaternion'
        scale:
          $ref: '#/components/schemas/Vector3'

    Vector3:
      type: object
      properties:
        x:
          type: number
        y:
          type: number
        z:
          type: number

    Quaternion:
      type: object
      properties:
        x:
          type: number
        y:
          type: number
        z:
          type: number
        w:
          type: number

    SceneConfig:
      type: object
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
        description:
          type: string
        region:
          type: string
        voltage_levels:
          type: array
          items:
            type: string
        camera:
          $ref: '#/components/schemas/CameraConfig'
        lighting:
          $ref: '#/components/schemas/LightingConfig'
        environment:
          $ref: '#/components/schemas/EnvironmentConfig'

    CameraConfig:
      type: object
      properties:
        position:
          $ref: '#/components/schemas/Vector3'
        target:
          $ref: '#/components/schemas/Vector3'
        fov:
          type: number
        near:
          type: number
        far:
          type: number

    LightingConfig:
      type: object
      properties:
        ambient_color:
          type: string
        ambient_intensity:
          type: number
        directional_lights:
          type: array
          items:
            type: object

    EnvironmentConfig:
      type: object
      properties:
        background_color:
          type: string
        skybox_url:
          type: string
        fog_enabled:
          type: boolean

    SceneData:
      type: object
      properties:
        scene:
          $ref: '#/components/schemas/SceneConfig'
        objects:
          type: array
          items:
            $ref: '#/components/schemas/SceneObject'
        topology_snapshot:
          type: object
          description: Topology graph data from gmcp-topology

    SceneObject:
      type: object
      properties:
        id:
          type: string
        object_type:
          type: string
        equipment_id:
          type: string
        asset_id:
          type: string
          format: uuid
        name:
          type: string
        transform:
          $ref: '#/components/schemas/Transform'
        current_state:
          $ref: '#/components/schemas/EquipmentState'
        children:
          type: array
          items:
            $ref: '#/components/schemas/SceneObject'

    SceneCreateRequest:
      type: object
      required: [name]
      properties:
        name:
          type: string
        description:
          type: string
        region:
          type: string
        voltage_levels:
          type: array
          items:
            type: string
        camera:
          $ref: '#/components/schemas/CameraConfig'

    SceneListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/SceneConfig'
        total:
          type: integer

    # ==================== State Schemas ====================
    EquipmentState:
      type: object
      properties:
        equipment_id:
          type: string
        equipment_type:
          type: string
        status:
          type: string
          enum: [normal, warning, alarm, fault, maintenance, unknown]
        measurements:
          type: object
          additionalProperties:
            type: number
        switch_position:
          type: string
          enum: [open, closed, unknown]
        alarms:
          type: array
          items:
            $ref: '#/components/schemas/AlarmInfo'
        updated_at:
          type: string
          format: date-time

    AlarmInfo:
      type: object
      properties:
        alarm_id:
          type: string
        alarm_type:
          type: string
        severity:
          type: string
          enum: [info, warning, critical]
        message:
          type: string
        timestamp:
          type: string
          format: date-time

    StateSnapshot:
      type: object
      properties:
        scene_id:
          type: string
          format: uuid
        timestamp:
          type: string
          format: date-time
        equipment_states:
          type: object
          additionalProperties:
            $ref: '#/components/schemas/EquipmentState'
        summary:
          type: object
          properties:
            total_equipment:
              type: integer
            normal_count:
              type: integer
            warning_count:
              type: integer
            alarm_count:
              type: integer
            fault_count:
              type: integer

    StateHistoryResponse:
      type: object
      properties:
        equipment_id:
          type: string
        history:
          type: array
          items:
            $ref: '#/components/schemas/EquipmentState'
        total:
          type: integer

    # ==================== Simulation Schemas ====================
    ScenarioTemplate:
      type: object
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
        description:
          type: string
        scenario_type:
          type: string
          enum: [fault, operation, load_change, contingency, custom]
        parameters:
          type: array
          items:
            $ref: '#/components/schemas/ScenarioParameter'
        default_duration_seconds:
          type: integer
        events:
          type: array
          items:
            $ref: '#/components/schemas/ScenarioEvent'

    ScenarioParameter:
      type: object
      properties:
        name:
          type: string
        type:
          type: string
          enum: [string, number, boolean, equipment_id, timestamp]
        required:
          type: boolean
        default_value: {}
        description:
          type: string

    ScenarioEvent:
      type: object
      properties:
        event_id:
          type: string
        timestamp_offset_ms:
          type: integer
          description: Milliseconds from simulation start
        event_type:
          type: string
          enum: [fault, switch_operation, load_change, generation_change, measurement_change]
        target_equipment:
          type: string
        parameters:
          type: object

    ScenarioCreateRequest:
      type: object
      required: [name, scenario_type]
      properties:
        name:
          type: string
        description:
          type: string
        scenario_type:
          type: string
        parameters:
          type: array
          items:
            $ref: '#/components/schemas/ScenarioParameter'
        events:
          type: array
          items:
            $ref: '#/components/schemas/ScenarioEvent'

    ScenarioListResponse:
      type: object
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/ScenarioTemplate'
        total:
          type: integer

    SimulationStartRequest:
      type: object
      required: [scenario_id]
      properties:
        scenario_id:
          type: string
          format: uuid
        scene_id:
          type: string
          format: uuid
        parameter_values:
          type: object
          additionalProperties: true
        duration_seconds:
          type: integer
          default: 300
        playback_speed:
          type: number
          default: 1.0
        include_power_flow:
          type: boolean
          default: true
          description: Integrate with isdp-risk-check for power flow

    SimulationResponse:
      type: object
      properties:
        simulation_id:
          type: string
          format: uuid
        scenario_id:
          type: string
          format: uuid
        status:
          type: string
          enum: [pending, running, paused, completed, failed]
        current_time_ms:
          type: integer
        total_duration_ms:
          type: integer
        playback_speed:
          type: number
        frame_count:
          type: integer
        started_at:
          type: string
          format: date-time
        completed_at:
          type: string
          format: date-time
        error_message:
          type: string

    SimulationControlRequest:
      type: object
      required: [action]
      properties:
        action:
          type: string
          enum: [play, pause, stop, seek, set_speed]
        seek_time_ms:
          type: integer
        playback_speed:
          type: number

    EventInjectionRequest:
      type: object
      required: [event_type, target_equipment]
      properties:
        event_type:
          type: string
          enum: [fault, switch_operation, load_change]
        target_equipment:
          type: string
        parameters:
          type: object

    SimulationFrame:
      type: object
      properties:
        frame_index:
          type: integer
        timestamp_ms:
          type: integer
        state_updates:
          type: array
          items:
            $ref: '#/components/schemas/StateUpdate'
        power_flow_result:
          type: object
          description: Power flow calculation result (if enabled)

    StateUpdate:
      type: object
      properties:
        equipment_id:
          type: string
        state_type:
          type: string
          enum: [status, measurement, alarm, switch_position]
        property_name:
          type: string
        old_value: {}
        new_value: {}
        timestamp_ms:
          type: integer

    SimulationFramesResponse:
      type: object
      properties:
        simulation_id:
          type: string
          format: uuid
        frames:
          type: array
          items:
            $ref: '#/components/schemas/SimulationFrame'
        start_frame:
          type: integer
        end_frame:
          type: integer
        total_frames:
          type: integer

    # ==================== Power Flow Schemas ====================
    PowerFlowRequest:
      type: object
      properties:
        scene_id:
          type: string
          format: uuid
        use_current_state:
          type: boolean
          default: true
        state_overrides:
          type: object
          description: Optional state overrides for what-if analysis

    PowerFlowResponse:
      type: object
      properties:
        request_id:
          type: string
          format: uuid
        converged:
          type: boolean
        bus_results:
          type: array
          items:
            type: object
        line_flows:
          type: array
          items:
            type: object
        violations:
          type: array
          items:
            type: object
        computation_time_ms:
          type: number
```

---

## 4. WebSocket Event Definitions

### 4.1 WebSocket Endpoints

| Endpoint | Purpose |
|----------|---------|
| `/ws/state/{scene_id}` | Real-time state updates for a scene |
| `/ws/simulation/{simulation_id}` | Simulation frame streaming |

### 4.2 Client-to-Server Messages

```typescript
// Subscribe to specific equipment states
interface SubscribeMessage {
  type: "subscribe";
  payload: {
    equipment_ids?: string[];      // Subscribe to specific equipment
    state_types?: StateType[];     // Filter by state types
    min_interval_ms?: number;      // Throttle updates (default: 100ms)
  };
}

// Unsubscribe from updates
interface UnsubscribeMessage {
  type: "unsubscribe";
  payload: {
    equipment_ids?: string[];
  };
}

// Request current state snapshot
interface SnapshotRequestMessage {
  type: "snapshot_request";
  payload: {
    include_history?: boolean;
    history_duration_ms?: number;
  };
}

// Simulation control (for simulation WebSocket)
interface SimulationControlMessage {
  type: "simulation_control";
  payload: {
    action: "play" | "pause" | "stop" | "seek" | "set_speed";
    seek_time_ms?: number;
    playback_speed?: number;
  };
}

// Ping for connection keepalive
interface PingMessage {
  type: "ping";
  payload: {
    timestamp: number;
  };
}
```

### 4.3 Server-to-Client Messages

```typescript
// Connection acknowledgment
interface ConnectedMessage {
  type: "connected";
  payload: {
    connection_id: string;
    scene_id: string;
    server_time: string;
    subscribed_equipment: string[];
  };
}

// State update event
interface StateUpdateMessage {
  type: "state_update";
  payload: {
    equipment_id: string;
    state_type: "status" | "measurement" | "alarm" | "switch_position";
    property_name?: string;
    old_value: any;
    new_value: any;
    timestamp: string;
    sequence_number: number;
  };
}

// Batch state updates (for efficiency)
interface BatchStateUpdateMessage {
  type: "batch_state_update";
  payload: {
    updates: StateUpdateMessage["payload"][];
    batch_timestamp: string;
  };
}

// State snapshot response
interface StateSnapshotMessage {
  type: "state_snapshot";
  payload: {
    scene_id: string;
    timestamp: string;
    equipment_states: Record<string, EquipmentState>;
    summary: {
      total_equipment: number;
      normal_count: number;
      warning_count: number;
      alarm_count: number;
      fault_count: number;
    };
  };
}

// Simulation frame (for simulation WebSocket)
interface SimulationFrameMessage {
  type: "simulation_frame";
  payload: {
    simulation_id: string;
    frame_index: number;
    timestamp_ms: number;
    state_updates: StateUpdate[];
    power_flow_result?: PowerFlowResult;
    is_keyframe: boolean;  // Full state vs delta
  };
}

// Simulation status change
interface SimulationStatusMessage {
  type: "simulation_status";
  payload: {
    simulation_id: string;
    status: "running" | "paused" | "completed" | "failed";
    current_time_ms: number;
    playback_speed: number;
    error_message?: string;
  };
}

// Error message
interface ErrorMessage {
  type: "error";
  payload: {
    error_code: string;
    message: string;
    details?: any;
  };
}

// Pong response
interface PongMessage {
  type: "pong";
  payload: {
    client_timestamp: number;
    server_timestamp: number;
    latency_ms: number;
  };
}

// Subscription confirmation
interface SubscriptionConfirmedMessage {
  type: "subscription_confirmed";
  payload: {
    subscribed_equipment: string[];
    active_filters: {
      state_types?: StateType[];
      min_interval_ms: number;
    };
  };
}
```

### 4.4 Event Flow Diagram

```
Client                                Server                              Kafka
  |                                     |                                   |
  |-- WebSocket Connect --------------->|                                   |
  |                                     |                                   |
  |<-- connected -----------------------|                                   |
  |                                     |                                   |
  |-- subscribe(equipment_ids) -------->|                                   |
  |                                     |                                   |
  |<-- subscription_confirmed ----------|                                   |
  |                                     |                                   |
  |                                     |<-- State Event (equipment_1) -----|
  |                                     |                                   |
  |<-- state_update(equipment_1) -------|                                   |
  |                                     |                                   |
  |                                     |<-- State Event (equipment_2) -----|
  |                                     |<-- State Event (equipment_3) -----|
  |                                     |                                   |
  |<-- batch_state_update --------------|  (batched for efficiency)         |
  |                                     |                                   |
  |-- ping ---------------------------->|                                   |
  |<-- pong ----------------------------|                                   |
  |                                     |                                   |
  |-- snapshot_request ---------------->|                                   |
  |<-- state_snapshot ------------------|                                   |
  |                                     |                                   |
  |-- unsubscribe --------------------->|                                   |
  |                                     |                                   |
```

---

## 5. Service-to-Service Communication Patterns

### 5.1 Communication Overview

| Source | Target | Protocol | Pattern | Purpose |
|--------|--------|----------|---------|---------|
| digital-twin | topology | REST/gRPC | Request-Response | Get topology graph |
| digital-twin | knowledge | REST/gRPC | Request-Response | Get equipment metadata |
| digital-twin | risk-check | REST | Request-Response | Power flow calculation |
| data-ingestion | digital-twin | Kafka | Pub-Sub | Real-time state events |
| digital-twin | WebSocket clients | WebSocket | Push | State updates |

### 5.2 Service Client Interfaces

```python
# services/gmcp/digital-twin/clients/topology_client.py

from abc import ABC, abstractmethod
from typing import Optional
from pydantic import BaseModel
import httpx


class TopologyNode(BaseModel):
    """Node from topology service."""
    id: str
    type: str
    name: str
    properties: dict


class TopologyEdge(BaseModel):
    """Edge from topology service."""
    source: str
    target: str
    type: str
    properties: dict


class TopologyGraph(BaseModel):
    """Topology graph response."""
    nodes: list[TopologyNode]
    edges: list[TopologyEdge]
    graph_embedding: list[float] | None = None


class TopologyClientInterface(ABC):
    """Interface for topology service client."""

    @abstractmethod
    async def get_topology(
        self,
        region: str | None = None,
        voltage_level: str | None = None,
    ) -> TopologyGraph:
        """Get topology graph."""
        pass

    @abstractmethod
    async def get_equipment(self, equipment_id: str) -> TopologyNode | None:
        """Get single equipment node."""
        pass

    @abstractmethod
    async def get_connected_equipment(
        self,
        equipment_id: str,
        max_depth: int = 1,
    ) -> list[TopologyNode]:
        """Get equipment connected to given node."""
        pass


class TopologyClient(TopologyClientInterface):
    """HTTP client for topology service."""

    def __init__(
        self,
        base_url: str = "http://gmcp-topology:8005",
        timeout: float = 10.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
            )
        return self._client

    async def get_topology(
        self,
        region: str | None = None,
        voltage_level: str | None = None,
    ) -> TopologyGraph:
        client = await self._get_client()
        params = {}
        if region:
            params["region"] = region
        if voltage_level:
            params["voltage_level"] = voltage_level

        response = await client.get("/api/v1/graph", params=params)
        response.raise_for_status()
        return TopologyGraph(**response.json())

    async def get_equipment(self, equipment_id: str) -> TopologyNode | None:
        client = await self._get_client()
        try:
            response = await client.get(f"/api/v1/nodes/{equipment_id}")
            response.raise_for_status()
            return TopologyNode(**response.json())
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            raise

    async def get_connected_equipment(
        self,
        equipment_id: str,
        max_depth: int = 1,
    ) -> list[TopologyNode]:
        client = await self._get_client()
        response = await client.get(
            f"/api/v1/nodes/{equipment_id}/connected",
            params={"max_depth": max_depth},
        )
        response.raise_for_status()
        data = response.json()
        return [TopologyNode(**n) for n in data.get("nodes", [])]

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None
```

```python
# services/gmcp/digital-twin/clients/risk_check_client.py

from pydantic import BaseModel
import httpx


class PowerFlowInput(BaseModel):
    """Input for power flow calculation."""
    network_id: str
    buses: list[dict] = []
    lines: list[dict] = []
    transformers: list[dict] = []
    generators: list[dict] = []
    loads: list[dict] = []


class PowerFlowResult(BaseModel):
    """Power flow calculation result."""
    converged: bool
    iterations: int
    computation_time_ms: float
    bus_results: list[dict]
    line_flows: list[dict]
    violations: list[dict]


class RiskCheckClient:
    """HTTP client for risk-check service."""

    def __init__(
        self,
        base_url: str = "http://isdp-risk-check:8012",
        timeout: float = 30.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
            )
        return self._client

    async def calculate_power_flow(
        self,
        input_data: PowerFlowInput,
    ) -> PowerFlowResult:
        """Calculate power flow for given network state."""
        client = await self._get_client()
        response = await client.post(
            "/v1/power-flow",
            json=input_data.model_dump(),
        )
        response.raise_for_status()
        return PowerFlowResult(**response.json())

    async def perform_contingency_analysis(
        self,
        input_data: PowerFlowInput,
        max_contingencies: int = 100,
    ) -> dict:
        """Perform N-1 contingency analysis."""
        client = await self._get_client()
        response = await client.post(
            "/v1/contingency",
            json={
                **input_data.model_dump(),
                "max_contingencies": max_contingencies,
            },
        )
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None
```

### 5.3 Kafka Consumer Pattern

```python
# services/gmcp/digital-twin/consumers/state_consumer.py

import asyncio
import json
import logging
from typing import Callable, Any
from aiokafka import AIOKafkaConsumer
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class StateEvent(BaseModel):
    """State change event from Kafka."""
    equipment_id: str
    state_type: str  # status, measurement, alarm, switch_position
    property_name: str | None = None
    old_value: Any
    new_value: Any
    timestamp_ms: int
    source: str


class StateConsumerConfig(BaseModel):
    """Kafka consumer configuration."""
    bootstrap_servers: str = "localhost:9092"
    group_id: str = "digital-twin-state-consumer"
    topics: list[str] = [
        "gmcp.state.equipment",
        "gmcp.state.measurements",
        "gmcp.alarms.active",
    ]
    auto_offset_reset: str = "latest"
    enable_auto_commit: bool = True
    max_poll_interval_ms: int = 300000


class StateConsumer:
    """Kafka consumer for equipment state events."""

    def __init__(
        self,
        config: StateConsumerConfig,
        on_state_update: Callable[[StateEvent], Any],
    ):
        self.config = config
        self.on_state_update = on_state_update
        self._consumer: AIOKafkaConsumer | None = None
        self._running = False
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start consuming messages."""
        self._consumer = AIOKafkaConsumer(
            *self.config.topics,
            bootstrap_servers=self.config.bootstrap_servers,
            group_id=self.config.group_id,
            auto_offset_reset=self.config.auto_offset_reset,
            enable_auto_commit=self.config.enable_auto_commit,
            max_poll_interval_ms=self.config.max_poll_interval_ms,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        )
        await self._consumer.start()
        self._running = True
        self._task = asyncio.create_task(self._consume_loop())
        logger.info(f"State consumer started for topics: {self.config.topics}")

    async def stop(self) -> None:
        """Stop consuming messages."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        if self._consumer:
            await self._consumer.stop()
        logger.info("State consumer stopped")

    async def _consume_loop(self) -> None:
        """Main consume loop."""
        try:
            async for message in self._consumer:
                if not self._running:
                    break
                try:
                    event = StateEvent(**message.value)
                    await self._handle_event(event)
                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Consumer loop error: {e}", exc_info=True)

    async def _handle_event(self, event: StateEvent) -> None:
        """Handle a state event."""
        try:
            if asyncio.iscoroutinefunction(self.on_state_update):
                await self.on_state_update(event)
            else:
                self.on_state_update(event)
        except Exception as e:
            logger.error(f"Error in state update handler: {e}", exc_info=True)
```

### 5.4 Circuit Breaker Pattern

```python
# services/gmcp/digital-twin/resilience/circuit_breaker.py

import asyncio
import time
from enum import Enum
from typing import TypeVar, Callable, Any
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)

T = TypeVar("T")


class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration."""
    failure_threshold: int = 5         # Failures before opening
    success_threshold: int = 3         # Successes before closing
    timeout_seconds: float = 30.0      # Time before half-open
    half_open_max_calls: int = 3       # Max calls in half-open state


@dataclass
class CircuitBreakerStats:
    """Circuit breaker statistics."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    rejected_calls: int = 0
    last_failure_time: float | None = None
    consecutive_failures: int = 0
    consecutive_successes: int = 0


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open."""
    pass


class CircuitBreaker:
    """Circuit breaker for external service calls."""

    def __init__(
        self,
        name: str,
        config: CircuitBreakerConfig | None = None,
        fallback: Callable[..., T] | None = None,
    ):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.fallback = fallback
        self._state = CircuitState.CLOSED
        self._stats = CircuitBreakerStats()
        self._lock = asyncio.Lock()
        self._half_open_calls = 0

    @property
    def state(self) -> CircuitState:
        return self._state

    @property
    def stats(self) -> CircuitBreakerStats:
        return self._stats

    async def call(
        self,
        func: Callable[..., T],
        *args,
        **kwargs,
    ) -> T:
        """Execute function with circuit breaker protection."""
        async with self._lock:
            self._check_state_transition()

            if self._state == CircuitState.OPEN:
                self._stats.rejected_calls += 1
                if self.fallback:
                    logger.warning(f"Circuit {self.name} is open, using fallback")
                    return await self._execute_fallback(*args, **kwargs)
                raise CircuitBreakerError(f"Circuit {self.name} is open")

            if self._state == CircuitState.HALF_OPEN:
                if self._half_open_calls >= self.config.half_open_max_calls:
                    self._stats.rejected_calls += 1
                    raise CircuitBreakerError(
                        f"Circuit {self.name} half-open limit reached"
                    )
                self._half_open_calls += 1

        try:
            self._stats.total_calls += 1
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure(e)
            raise

    async def _execute_fallback(self, *args, **kwargs) -> T:
        """Execute fallback function."""
        if asyncio.iscoroutinefunction(self.fallback):
            return await self.fallback(*args, **kwargs)
        return self.fallback(*args, **kwargs)

    def _check_state_transition(self) -> None:
        """Check if state should transition."""
        if self._state == CircuitState.OPEN:
            if self._stats.last_failure_time:
                elapsed = time.time() - self._stats.last_failure_time
                if elapsed >= self.config.timeout_seconds:
                    logger.info(f"Circuit {self.name} transitioning to half-open")
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_calls = 0

    async def _on_success(self) -> None:
        """Handle successful call."""
        async with self._lock:
            self._stats.successful_calls += 1
            self._stats.consecutive_failures = 0
            self._stats.consecutive_successes += 1

            if self._state == CircuitState.HALF_OPEN:
                if self._stats.consecutive_successes >= self.config.success_threshold:
                    logger.info(f"Circuit {self.name} closing after recovery")
                    self._state = CircuitState.CLOSED
                    self._stats.consecutive_successes = 0

    async def _on_failure(self, error: Exception) -> None:
        """Handle failed call."""
        async with self._lock:
            self._stats.failed_calls += 1
            self._stats.consecutive_failures += 1
            self._stats.consecutive_successes = 0
            self._stats.last_failure_time = time.time()

            if self._state == CircuitState.HALF_OPEN:
                logger.warning(f"Circuit {self.name} re-opening after failure")
                self._state = CircuitState.OPEN

            elif self._state == CircuitState.CLOSED:
                if self._stats.consecutive_failures >= self.config.failure_threshold:
                    logger.warning(
                        f"Circuit {self.name} opening after "
                        f"{self._stats.consecutive_failures} failures"
                    )
                    self._state = CircuitState.OPEN

    def reset(self) -> None:
        """Reset circuit breaker to closed state."""
        self._state = CircuitState.CLOSED
        self._stats = CircuitBreakerStats()
        self._half_open_calls = 0
```

---

## 6. Caching Strategy (Redis)

### 6.1 Cache Architecture

```
+------------------+     +------------------+     +------------------+
|   Application    |---->|      Redis       |---->|    Data Source   |
|                  |     |                  |     |                  |
|  Cache-Aside     |     |  - Asset Meta    |     |  - PostgreSQL    |
|  Read-Through    |     |  - State Cache   |     |  - File System   |
|  Write-Behind    |     |  - Scene Cache   |     |  - External APIs |
+------------------+     +------------------+     +------------------+
```

### 6.2 Cache Key Patterns

```python
# Cache key patterns and TTL configuration

CACHE_KEYS = {
    # Asset metadata (long TTL - rarely changes)
    "asset:meta:{asset_id}": {
        "ttl_seconds": 3600,  # 1 hour
        "description": "Asset metadata including name, type, file info",
    },

    # Equipment-to-asset mappings (medium TTL)
    "mapping:{equipment_id}": {
        "ttl_seconds": 1800,  # 30 minutes
        "description": "Equipment to 3D asset mapping",
    },

    # Scene configuration (medium TTL)
    "scene:config:{scene_id}": {
        "ttl_seconds": 1800,  # 30 minutes
        "description": "Scene configuration and camera settings",
    },

    # Scene objects list (short TTL - depends on topology)
    "scene:objects:{scene_id}": {
        "ttl_seconds": 300,  # 5 minutes
        "description": "Scene object hierarchy",
    },

    # Equipment state (very short TTL - real-time)
    "state:equipment:{equipment_id}": {
        "ttl_seconds": 60,  # 1 minute
        "description": "Current equipment state",
    },

    # Bulk state snapshot (short TTL)
    "state:snapshot:{scene_id}": {
        "ttl_seconds": 30,  # 30 seconds
        "description": "Full scene state snapshot",
    },

    # Simulation scenario (long TTL)
    "simulation:scenario:{scenario_id}": {
        "ttl_seconds": 3600,  # 1 hour
        "description": "Simulation scenario definition",
    },

    # Active simulation state (no TTL - explicit invalidation)
    "simulation:active:{simulation_id}": {
        "ttl_seconds": None,
        "description": "Running simulation state",
    },

    # Topology cache (medium TTL)
    "topology:graph:{region}:{voltage_level}": {
        "ttl_seconds": 600,  # 10 minutes
        "description": "Cached topology graph from gmcp-topology",
    },

    # Power flow result (short TTL)
    "powerflow:result:{request_hash}": {
        "ttl_seconds": 120,  # 2 minutes
        "description": "Cached power flow calculation result",
    },
}
```

### 6.3 Cache Service Implementation

```python
# services/gmcp/digital-twin/cache/redis_cache.py

import json
import hashlib
from typing import TypeVar, Generic, Callable, Any
from datetime import timedelta
from pydantic import BaseModel
import redis.asyncio as redis
import logging

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class CacheConfig(BaseModel):
    """Redis cache configuration."""
    redis_url: str = "redis://localhost:6379"
    key_prefix: str = "digital-twin"
    default_ttl_seconds: int = 300
    max_connections: int = 10
    socket_timeout: float = 5.0
    socket_connect_timeout: float = 5.0


class CacheService(Generic[T]):
    """Redis cache service with type support."""

    def __init__(self, config: CacheConfig):
        self.config = config
        self._pool: redis.ConnectionPool | None = None
        self._client: redis.Redis | None = None

    async def connect(self) -> None:
        """Initialize Redis connection pool."""
        self._pool = redis.ConnectionPool.from_url(
            self.config.redis_url,
            max_connections=self.config.max_connections,
            socket_timeout=self.config.socket_timeout,
            socket_connect_timeout=self.config.socket_connect_timeout,
        )
        self._client = redis.Redis(connection_pool=self._pool)
        # Test connection
        await self._client.ping()
        logger.info("Redis cache connected")

    async def disconnect(self) -> None:
        """Close Redis connections."""
        if self._client:
            await self._client.close()
        if self._pool:
            await self._pool.disconnect()
        logger.info("Redis cache disconnected")

    def _make_key(self, key: str) -> str:
        """Create prefixed cache key."""
        return f"{self.config.key_prefix}:{key}"

    async def get(
        self,
        key: str,
        model_class: type[T] | None = None,
    ) -> T | dict | None:
        """Get value from cache."""
        full_key = self._make_key(key)
        try:
            data = await self._client.get(full_key)
            if data is None:
                return None

            parsed = json.loads(data)
            if model_class:
                return model_class(**parsed)
            return parsed

        except Exception as e:
            logger.warning(f"Cache get error for {key}: {e}")
            return None

    async def set(
        self,
        key: str,
        value: BaseModel | dict,
        ttl_seconds: int | None = None,
    ) -> bool:
        """Set value in cache."""
        full_key = self._make_key(key)
        ttl = ttl_seconds or self.config.default_ttl_seconds

        try:
            if isinstance(value, BaseModel):
                data = value.model_dump_json()
            else:
                data = json.dumps(value)

            await self._client.setex(full_key, ttl, data)
            return True

        except Exception as e:
            logger.warning(f"Cache set error for {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        full_key = self._make_key(key)
        try:
            await self._client.delete(full_key)
            return True
        except Exception as e:
            logger.warning(f"Cache delete error for {key}: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        full_pattern = self._make_key(pattern)
        try:
            keys = []
            async for key in self._client.scan_iter(match=full_pattern):
                keys.append(key)

            if keys:
                await self._client.delete(*keys)
            return len(keys)

        except Exception as e:
            logger.warning(f"Cache delete pattern error for {pattern}: {e}")
            return 0

    async def get_or_set(
        self,
        key: str,
        factory: Callable[[], T],
        model_class: type[T],
        ttl_seconds: int | None = None,
    ) -> T:
        """Get from cache or compute and cache."""
        cached = await self.get(key, model_class)
        if cached is not None:
            return cached

        # Compute value
        value = await factory() if asyncio.iscoroutinefunction(factory) else factory()

        # Cache it
        await self.set(key, value, ttl_seconds)

        return value

    async def invalidate_equipment_state(self, equipment_id: str) -> None:
        """Invalidate all cache entries for an equipment."""
        patterns = [
            f"state:equipment:{equipment_id}",
            f"mapping:{equipment_id}",
        ]
        for pattern in patterns:
            await self.delete(pattern)

    async def invalidate_scene(self, scene_id: str) -> None:
        """Invalidate all cache entries for a scene."""
        patterns = [
            f"scene:config:{scene_id}",
            f"scene:objects:{scene_id}",
            f"state:snapshot:{scene_id}",
        ]
        for pattern in patterns:
            await self.delete(pattern)

    async def publish_state_update(
        self,
        channel: str,
        message: dict,
    ) -> None:
        """Publish state update via Redis Pub/Sub."""
        try:
            await self._client.publish(
                f"{self.config.key_prefix}:{channel}",
                json.dumps(message),
            )
        except Exception as e:
            logger.warning(f"Pub/Sub publish error: {e}")


# Cache-aside pattern decorator
def cached(
    key_template: str,
    ttl_seconds: int = 300,
    model_class: type[BaseModel] | None = None,
):
    """Decorator for cache-aside pattern."""
    def decorator(func: Callable) -> Callable:
        async def wrapper(self, *args, **kwargs):
            # Build cache key from template
            cache_key = key_template.format(*args, **kwargs)

            # Try cache first
            if hasattr(self, "cache"):
                cached_value = await self.cache.get(cache_key, model_class)
                if cached_value is not None:
                    return cached_value

            # Call function
            result = await func(self, *args, **kwargs)

            # Cache result
            if hasattr(self, "cache") and result is not None:
                await self.cache.set(cache_key, result, ttl_seconds)

            return result

        return wrapper
    return decorator
```

### 6.4 State Cache with Write-Behind Pattern

```python
# services/gmcp/digital-twin/cache/state_cache.py

import asyncio
from collections import defaultdict
from typing import Dict, List
from datetime import datetime
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)


class StateUpdate(BaseModel):
    """Pending state update."""
    equipment_id: str
    state_type: str
    value: dict
    timestamp: datetime


class StateCacheWithWriteBehind:
    """State cache with write-behind to database."""

    def __init__(
        self,
        cache_service: CacheService,
        db_writer: Callable,  # Async function to write to DB
        batch_size: int = 100,
        flush_interval_seconds: float = 1.0,
    ):
        self.cache = cache_service
        self.db_writer = db_writer
        self.batch_size = batch_size
        self.flush_interval = flush_interval_seconds

        self._pending_updates: List[StateUpdate] = []
        self._lock = asyncio.Lock()
        self._flush_task: asyncio.Task | None = None
        self._running = False

    async def start(self) -> None:
        """Start background flush task."""
        self._running = True
        self._flush_task = asyncio.create_task(self._flush_loop())
        logger.info("State cache write-behind started")

    async def stop(self) -> None:
        """Stop and flush remaining updates."""
        self._running = False
        if self._flush_task:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except asyncio.CancelledError:
                pass

        # Final flush
        await self._flush_pending()
        logger.info("State cache write-behind stopped")

    async def update_state(
        self,
        equipment_id: str,
        state_type: str,
        value: dict,
    ) -> None:
        """Update state in cache and queue for DB write."""
        # Update cache immediately
        cache_key = f"state:equipment:{equipment_id}"
        current = await self.cache.get(cache_key) or {}
        current[state_type] = value
        current["updated_at"] = datetime.now().isoformat()
        await self.cache.set(cache_key, current, ttl_seconds=60)

        # Queue for database write
        async with self._lock:
            self._pending_updates.append(StateUpdate(
                equipment_id=equipment_id,
                state_type=state_type,
                value=value,
                timestamp=datetime.now(),
            ))

            # Flush if batch size reached
            if len(self._pending_updates) >= self.batch_size:
                await self._flush_pending()

    async def _flush_loop(self) -> None:
        """Background flush loop."""
        while self._running:
            try:
                await asyncio.sleep(self.flush_interval)
                await self._flush_pending()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Flush loop error: {e}", exc_info=True)

    async def _flush_pending(self) -> None:
        """Flush pending updates to database."""
        async with self._lock:
            if not self._pending_updates:
                return

            updates = self._pending_updates
            self._pending_updates = []

        try:
            await self.db_writer(updates)
            logger.debug(f"Flushed {len(updates)} state updates to database")
        except Exception as e:
            logger.error(f"Failed to flush state updates: {e}")
            # Re-queue failed updates
            async with self._lock:
                self._pending_updates = updates + self._pending_updates
```

---

## 7. Error Handling and Resilience Patterns

### 7.1 Error Response Structure

```python
# services/gmcp/digital-twin/errors.py

from enum import Enum
from typing import Any
from pydantic import BaseModel
from fastapi import HTTPException, status
from datetime import datetime
import uuid


class ErrorCode(str, Enum):
    """Application error codes."""
    # Asset errors (1xxx)
    ASSET_NOT_FOUND = "ASSET_NOT_FOUND"
    ASSET_INVALID_FORMAT = "ASSET_INVALID_FORMAT"
    ASSET_UPLOAD_FAILED = "ASSET_UPLOAD_FAILED"

    # Scene errors (2xxx)
    SCENE_NOT_FOUND = "SCENE_NOT_FOUND"
    SCENE_INVALID_CONFIG = "SCENE_INVALID_CONFIG"

    # State errors (3xxx)
    EQUIPMENT_NOT_FOUND = "EQUIPMENT_NOT_FOUND"
    STATE_UPDATE_FAILED = "STATE_UPDATE_FAILED"

    # Simulation errors (4xxx)
    SCENARIO_NOT_FOUND = "SCENARIO_NOT_FOUND"
    SIMULATION_NOT_FOUND = "SIMULATION_NOT_FOUND"
    SIMULATION_ALREADY_RUNNING = "SIMULATION_ALREADY_RUNNING"
    SIMULATION_CONTROL_FAILED = "SIMULATION_CONTROL_FAILED"

    # Integration errors (5xxx)
    TOPOLOGY_SERVICE_ERROR = "TOPOLOGY_SERVICE_ERROR"
    KNOWLEDGE_SERVICE_ERROR = "KNOWLEDGE_SERVICE_ERROR"
    RISK_CHECK_SERVICE_ERROR = "RISK_CHECK_SERVICE_ERROR"
    KAFKA_CONNECTION_ERROR = "KAFKA_CONNECTION_ERROR"

    # Internal errors (9xxx)
    INTERNAL_ERROR = "INTERNAL_ERROR"
    DATABASE_ERROR = "DATABASE_ERROR"
    CACHE_ERROR = "CACHE_ERROR"


class ErrorResponse(BaseModel):
    """Standard error response."""
    error_code: ErrorCode
    message: str
    detail: str | None = None
    timestamp: datetime
    request_id: str
    path: str | None = None


class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        error_code: ErrorCode,
        message: str,
        detail: str | None = None,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ):
        self.error_code = error_code
        self.message = message
        self.detail = detail
        self.status_code = status_code
        super().__init__(message)


class AssetNotFoundException(AppException):
    def __init__(self, asset_id: str):
        super().__init__(
            error_code=ErrorCode.ASSET_NOT_FOUND,
            message=f"Asset not found: {asset_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class SceneNotFoundException(AppException):
    def __init__(self, scene_id: str):
        super().__init__(
            error_code=ErrorCode.SCENE_NOT_FOUND,
            message=f"Scene not found: {scene_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class SimulationNotFoundException(AppException):
    def __init__(self, simulation_id: str):
        super().__init__(
            error_code=ErrorCode.SIMULATION_NOT_FOUND,
            message=f"Simulation not found: {simulation_id}",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ExternalServiceException(AppException):
    def __init__(
        self,
        service_name: str,
        error_code: ErrorCode,
        detail: str | None = None,
    ):
        super().__init__(
            error_code=error_code,
            message=f"External service error: {service_name}",
            detail=detail,
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
```

### 7.2 Exception Handlers

```python
# services/gmcp/digital-twin/middleware/error_handler.py

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from datetime import datetime
import uuid
import logging
import traceback

from errors import AppException, ErrorCode, ErrorResponse

logger = logging.getLogger(__name__)


def setup_exception_handlers(app: FastAPI) -> None:
    """Configure exception handlers for the application."""

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request,
        exc: AppException,
    ) -> JSONResponse:
        """Handle application exceptions."""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        error_response = ErrorResponse(
            error_code=exc.error_code,
            message=exc.message,
            detail=exc.detail,
            timestamp=datetime.now(),
            request_id=request_id,
            path=str(request.url.path),
        )

        logger.warning(
            f"App exception: {exc.error_code} - {exc.message}",
            extra={"request_id": request_id, "path": request.url.path},
        )

        return JSONResponse(
            status_code=exc.status_code,
            content=error_response.model_dump(mode="json"),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Handle request validation errors."""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        error_response = ErrorResponse(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="Request validation failed",
            detail=str(exc.errors()),
            timestamp=datetime.now(),
            request_id=request_id,
            path=str(request.url.path),
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=error_response.model_dump(mode="json"),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Handle unexpected exceptions."""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        logger.error(
            f"Unhandled exception: {exc}",
            extra={"request_id": request_id},
            exc_info=True,
        )

        # Don't expose internal error details in production
        error_response = ErrorResponse(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="An internal error occurred",
            detail=None,  # Set to str(exc) in debug mode
            timestamp=datetime.now(),
            request_id=request_id,
            path=str(request.url.path),
        )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_response.model_dump(mode="json"),
        )
```

### 7.3 Retry Pattern with Exponential Backoff

```python
# services/gmcp/digital-twin/resilience/retry.py

import asyncio
import random
from typing import TypeVar, Callable, Type
from functools import wraps
import logging

logger = logging.getLogger(__name__)

T = TypeVar("T")


class RetryConfig:
    """Retry configuration."""

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay_seconds: float = 1.0,
        max_delay_seconds: float = 30.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_exceptions: tuple[Type[Exception], ...] = (Exception,),
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay_seconds
        self.max_delay = max_delay_seconds
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions


def calculate_delay(
    attempt: int,
    config: RetryConfig,
) -> float:
    """Calculate delay with exponential backoff and optional jitter."""
    delay = min(
        config.base_delay * (config.exponential_base ** attempt),
        config.max_delay,
    )

    if config.jitter:
        # Add random jitter (0.5x to 1.5x)
        delay = delay * (0.5 + random.random())

    return delay


async def retry_async(
    func: Callable[..., T],
    config: RetryConfig | None = None,
    *args,
    **kwargs,
) -> T:
    """Execute async function with retry logic."""
    config = config or RetryConfig()
    last_exception: Exception | None = None

    for attempt in range(config.max_attempts):
        try:
            return await func(*args, **kwargs)
        except config.retryable_exceptions as e:
            last_exception = e
            if attempt < config.max_attempts - 1:
                delay = calculate_delay(attempt, config)
                logger.warning(
                    f"Attempt {attempt + 1}/{config.max_attempts} failed: {e}. "
                    f"Retrying in {delay:.2f}s"
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    f"All {config.max_attempts} attempts failed for {func.__name__}"
                )

    raise last_exception


def with_retry(config: RetryConfig | None = None):
    """Decorator for async functions with retry logic."""
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            return await retry_async(func, config, *args, **kwargs)
        return wrapper
    return decorator
```

### 7.4 Health Check Implementation

```python
# services/gmcp/digital-twin/health.py

from enum import Enum
from typing import Dict, Callable, Awaitable
from pydantic import BaseModel
from datetime import datetime
import asyncio
import logging

logger = logging.getLogger(__name__)


class DependencyStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class DependencyHealth(BaseModel):
    """Health status for a dependency."""
    name: str
    status: DependencyStatus
    latency_ms: float | None = None
    message: str | None = None
    last_check: datetime


class HealthStatus(BaseModel):
    """Overall health status."""
    status: DependencyStatus
    timestamp: datetime
    version: str
    uptime_seconds: float
    dependencies: Dict[str, DependencyHealth]


class HealthChecker:
    """Service health checker with dependency monitoring."""

    def __init__(
        self,
        version: str,
        start_time: datetime,
    ):
        self.version = version
        self.start_time = start_time
        self._checks: Dict[str, Callable[[], Awaitable[DependencyHealth]]] = {}

    def register_check(
        self,
        name: str,
        check_func: Callable[[], Awaitable[DependencyHealth]],
    ) -> None:
        """Register a health check for a dependency."""
        self._checks[name] = check_func

    async def check_health(self) -> HealthStatus:
        """Run all health checks and return overall status."""
        dependencies = {}
        overall_status = DependencyStatus.HEALTHY

        # Run all checks concurrently
        tasks = {
            name: asyncio.create_task(check())
            for name, check in self._checks.items()
        }

        for name, task in tasks.items():
            try:
                result = await asyncio.wait_for(task, timeout=5.0)
                dependencies[name] = result

                if result.status == DependencyStatus.UNHEALTHY:
                    overall_status = DependencyStatus.UNHEALTHY
                elif (
                    result.status == DependencyStatus.DEGRADED
                    and overall_status != DependencyStatus.UNHEALTHY
                ):
                    overall_status = DependencyStatus.DEGRADED

            except asyncio.TimeoutError:
                dependencies[name] = DependencyHealth(
                    name=name,
                    status=DependencyStatus.UNHEALTHY,
                    message="Health check timed out",
                    last_check=datetime.now(),
                )
                overall_status = DependencyStatus.UNHEALTHY

            except Exception as e:
                logger.error(f"Health check failed for {name}: {e}")
                dependencies[name] = DependencyHealth(
                    name=name,
                    status=DependencyStatus.UNKNOWN,
                    message=str(e),
                    last_check=datetime.now(),
                )

        uptime = (datetime.now() - self.start_time).total_seconds()

        return HealthStatus(
            status=overall_status,
            timestamp=datetime.now(),
            version=self.version,
            uptime_seconds=uptime,
            dependencies=dependencies,
        )


# Example health check functions
async def check_redis(redis_client) -> DependencyHealth:
    """Check Redis connectivity."""
    start = datetime.now()
    try:
        await redis_client.ping()
        latency = (datetime.now() - start).total_seconds() * 1000
        return DependencyHealth(
            name="redis",
            status=DependencyStatus.HEALTHY,
            latency_ms=latency,
            last_check=datetime.now(),
        )
    except Exception as e:
        return DependencyHealth(
            name="redis",
            status=DependencyStatus.UNHEALTHY,
            message=str(e),
            last_check=datetime.now(),
        )


async def check_postgres(db_pool) -> DependencyHealth:
    """Check PostgreSQL connectivity."""
    start = datetime.now()
    try:
        async with db_pool.acquire() as conn:
            await conn.execute("SELECT 1")
        latency = (datetime.now() - start).total_seconds() * 1000
        return DependencyHealth(
            name="postgresql",
            status=DependencyStatus.HEALTHY,
            latency_ms=latency,
            last_check=datetime.now(),
        )
    except Exception as e:
        return DependencyHealth(
            name="postgresql",
            status=DependencyStatus.UNHEALTHY,
            message=str(e),
            last_check=datetime.now(),
        )


async def check_topology_service(client) -> DependencyHealth:
    """Check topology service connectivity."""
    start = datetime.now()
    try:
        response = await client.get("/health")
        response.raise_for_status()
        latency = (datetime.now() - start).total_seconds() * 1000
        return DependencyHealth(
            name="gmcp-topology",
            status=DependencyStatus.HEALTHY,
            latency_ms=latency,
            last_check=datetime.now(),
        )
    except Exception as e:
        return DependencyHealth(
            name="gmcp-topology",
            status=DependencyStatus.DEGRADED,
            message=str(e),
            last_check=datetime.now(),
        )
```

---

## 8. Project Structure

```
services/gmcp/digital-twin/
|-- main.py                         # FastAPI application entry point
|-- config.py                       # Service configuration (Pydantic Settings)
|-- requirements.txt                # Python dependencies
|-- Dockerfile                      # Container image definition
|
|-- api/
|   |-- __init__.py
|   |-- v1/
|   |   |-- __init__.py
|   |   |-- router.py               # Main API router
|   |   |-- assets.py               # Asset management endpoints
|   |   |-- mappings.py             # Equipment mapping endpoints
|   |   |-- scenes.py               # Scene management endpoints
|   |   |-- state.py                # State query endpoints
|   |   |-- simulations.py          # Simulation endpoints
|   |   |-- power_flow.py           # Power flow integration endpoints
|   |
|   |-- websocket/
|       |-- __init__.py
|       |-- state_handler.py        # State WebSocket handler
|       |-- simulation_handler.py   # Simulation WebSocket handler
|       |-- connection_manager.py   # WebSocket connection management
|
|-- domain/
|   |-- __init__.py
|   |-- asset_manager.py            # 3D asset business logic
|   |-- scene_manager.py            # Scene configuration logic
|   |-- state_manager.py            # Equipment state management
|   |-- simulation_engine.py        # Simulation execution engine
|
|-- models/
|   |-- __init__.py
|   |-- asset.py                    # Asset domain models
|   |-- scene.py                    # Scene domain models
|   |-- state.py                    # State domain models
|   |-- simulation.py               # Simulation domain models
|   |-- requests.py                 # API request models
|   |-- responses.py                # API response models
|
|-- clients/
|   |-- __init__.py
|   |-- topology_client.py          # gmcp-topology service client
|   |-- knowledge_client.py         # gmcp-knowledge service client
|   |-- risk_check_client.py        # isdp-risk-check service client
|
|-- consumers/
|   |-- __init__.py
|   |-- state_consumer.py           # Kafka consumer for state events
|   |-- topology_consumer.py        # Kafka consumer for topology updates
|
|-- cache/
|   |-- __init__.py
|   |-- redis_cache.py              # Redis cache service
|   |-- state_cache.py              # State caching with write-behind
|
|-- resilience/
|   |-- __init__.py
|   |-- circuit_breaker.py          # Circuit breaker implementation
|   |-- retry.py                    # Retry with exponential backoff
|   |-- rate_limiter.py             # Rate limiting
|
|-- middleware/
|   |-- __init__.py
|   |-- request_id.py               # Request ID middleware
|   |-- logging.py                  # Request logging middleware
|   |-- error_handler.py            # Exception handlers
|
|-- db/
|   |-- __init__.py
|   |-- connection.py               # Database connection pool
|   |-- repositories/
|       |-- __init__.py
|       |-- asset_repository.py     # Asset CRUD operations
|       |-- scene_repository.py     # Scene CRUD operations
|       |-- mapping_repository.py   # Mapping CRUD operations
|       |-- simulation_repository.py # Simulation CRUD operations
|
|-- storage/
|   |-- __init__.py
|   |-- file_storage.py             # 3D asset file storage
|
|-- health.py                       # Health check logic
|-- errors.py                       # Error definitions
|-- logging_config.py               # Logging configuration
|
|-- tests/
    |-- __init__.py
    |-- conftest.py                 # Pytest fixtures
    |-- unit/
    |   |-- test_asset_manager.py
    |   |-- test_simulation_engine.py
    |-- integration/
    |   |-- test_api_assets.py
    |   |-- test_websocket.py
    |-- e2e/
        |-- test_simulation_flow.py
```

---

## 9. Configuration

```python
# services/gmcp/digital-twin/config.py

from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    postgres_dsn: str = Field(
        default="postgresql+asyncpg://localhost:5432/digital_twin",
        description="PostgreSQL connection string",
    )
    pool_size: int = Field(default=10, description="Connection pool size")
    pool_overflow: int = Field(default=5, description="Max overflow connections")

    class Config:
        env_prefix = "DIGITAL_TWIN_DB_"


class RedisConfig(BaseSettings):
    """Redis configuration."""
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )
    key_prefix: str = Field(default="digital-twin", description="Cache key prefix")
    default_ttl_seconds: int = Field(default=300, description="Default TTL")

    class Config:
        env_prefix = "DIGITAL_TWIN_REDIS_"


class KafkaConfig(BaseSettings):
    """Kafka configuration."""
    bootstrap_servers: str = Field(
        default="localhost:9092",
        description="Kafka bootstrap servers",
    )
    group_id: str = Field(
        default="digital-twin-consumer",
        description="Consumer group ID",
    )
    state_topics: list[str] = Field(
        default=[
            "gmcp.state.equipment",
            "gmcp.state.measurements",
            "gmcp.alarms.active",
        ],
        description="State event topics",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_KAFKA_"


class ExternalServicesConfig(BaseSettings):
    """External service URLs."""
    topology_url: str = Field(
        default="http://gmcp-topology:8005",
        description="Topology service URL",
    )
    knowledge_url: str = Field(
        default="http://gmcp-knowledge:8007",
        description="Knowledge service URL",
    )
    risk_check_url: str = Field(
        default="http://isdp-risk-check:8012",
        description="Risk-check service URL",
    )
    request_timeout_seconds: float = Field(
        default=10.0,
        description="External service request timeout",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_EXT_"


class StorageConfig(BaseSettings):
    """File storage configuration."""
    asset_storage_path: str = Field(
        default="/data/assets",
        description="Path for 3D asset storage",
    )
    max_asset_size_mb: int = Field(
        default=100,
        description="Maximum asset file size in MB",
    )
    allowed_formats: list[str] = Field(
        default=["gltf", "glb"],
        description="Allowed 3D model formats",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_STORAGE_"


class SimulationConfig(BaseSettings):
    """Simulation engine configuration."""
    max_concurrent_simulations: int = Field(
        default=5,
        description="Maximum concurrent simulations",
    )
    default_frame_rate: int = Field(
        default=60,
        description="Default simulation frame rate",
    )
    max_simulation_duration_seconds: int = Field(
        default=3600,
        description="Maximum simulation duration",
    )
    enable_power_flow_integration: bool = Field(
        default=True,
        description="Enable power flow calculation during simulation",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_SIM_"


class ServiceConfig(BaseSettings):
    """Main service configuration."""
    service_name: str = Field(default="gmcp-digital-twin", description="Service name")
    service_version: str = Field(default="1.0.0", description="Service version")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8010, description="Service port")
    workers: int = Field(default=4, description="Number of workers")
    log_level: str = Field(default="INFO", description="Log level")
    debug: bool = Field(default=False, description="Debug mode")

    # Sub-configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
    kafka: KafkaConfig = Field(default_factory=KafkaConfig)
    external_services: ExternalServicesConfig = Field(
        default_factory=ExternalServicesConfig
    )
    storage: StorageConfig = Field(default_factory=StorageConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)

    class Config:
        env_prefix = "DIGITAL_TWIN_"
        env_nested_delimiter = "__"

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v.upper()


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()
```

---

## 10. Key Trade-offs and Design Decisions

### 10.1 Architectural Decisions Record (ADR)

| Decision | Options Considered | Choice | Rationale |
|----------|-------------------|--------|-----------|
| State sync protocol | HTTP polling, SSE, WebSocket | WebSocket | Bidirectional, low latency, supports subscriptions |
| Cache strategy | Pure cache-aside, read-through, write-behind | Hybrid (cache-aside for reads, write-behind for state) | Balance consistency with performance |
| Power flow integration | Sync call, async queue | Sync with circuit breaker | Simulation requires immediate results, circuit breaker prevents cascade failures |
| Asset storage | Object storage (S3), local filesystem | Local filesystem with abstraction | Simpler for initial deployment, abstraction allows future S3 migration |
| Simulation execution | In-process, separate workers | In-process with asyncio | Sufficient for expected load, simpler deployment |

### 10.2 Performance Considerations

1. **WebSocket Connection Pooling**: Use connection manager to efficiently handle multiple clients per scene
2. **State Batching**: Batch state updates to reduce WebSocket message frequency
3. **Lazy Loading**: Load 3D assets on-demand with caching
4. **Power Flow Caching**: Cache power flow results by state hash to avoid redundant calculations
5. **Connection Pooling**: Use connection pools for all external services (PostgreSQL, Redis, HTTP clients)

### 10.3 Scalability Path

1. **Horizontal Scaling**: Stateless service design allows horizontal scaling behind load balancer
2. **Redis Cluster**: Migrate to Redis Cluster for cache scalability
3. **Kafka Partitioning**: Partition by equipment ID for parallel state processing
4. **Read Replicas**: Add PostgreSQL read replicas for query scaling
5. **CDN**: Serve 3D assets via CDN for reduced latency

---

## 11. Next Steps

1. **Implementation Priority**:
   - Phase 1: Core API (Assets, Scenes, State) + PostgreSQL + Redis
   - Phase 2: WebSocket real-time sync + Kafka integration
   - Phase 3: Simulation engine + Power flow integration
   - Phase 4: Performance optimization + Monitoring

2. **Database Schema Design**: Coordinate with database-architect for PostgreSQL schema

3. **Observability Setup**: Configure OpenTelemetry, Prometheus metrics, and structured logging

4. **API Documentation**: Generate OpenAPI spec and publish to developer portal
