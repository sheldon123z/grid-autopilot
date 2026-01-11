// ============================================
// Topology Card - Equipment connections and power flow
// ============================================

import type { EquipmentState, PowerFlow, Connection } from "../../../types/digitalTwin";

// ============================================
// Connection Item Component
// ============================================

interface ConnectionItemProps {
  connection: Connection;
}

function ConnectionItem({ connection }: ConnectionItemProps) {
  return (
    <div className="connection-item">
      <div className="flex items-center gap-2">
        <span className={`w-2 h-2 rounded-full ${
          connection.status === "closed" ? "bg-grid-success" : "bg-grid-muted"
        }`} />
        <span className="text-grid-text text-sm">{connection.targetName}</span>
      </div>
      <span className="text-grid-muted text-xs">
        {connection.status === "closed" ? "闭合" : "断开"}
      </span>
    </div>
  );
}

// ============================================
// Power Flow Item Component
// ============================================

interface PowerFlowItemProps {
  flow: PowerFlow;
}

function PowerFlowItem({ flow }: PowerFlowItemProps) {
  const isPositive = flow.activePower >= 0;

  return (
    <div className="power-flow-item">
      <div className="flex items-center gap-2">
        <span className={`text-lg ${isPositive ? "text-grid-success" : "text-grid-warning"}`}>
          {isPositive ? "→" : "←"}
        </span>
        <span className="text-grid-text text-sm">{flow.targetName}</span>
      </div>
      <div className="text-right">
        <div className="text-grid-accent text-sm font-mono">
          {Math.abs(flow.activePower).toFixed(1)} MW
        </div>
        <div className="text-grid-muted text-xs">
          {Math.abs(flow.reactivePower).toFixed(1)} MVar
        </div>
      </div>
    </div>
  );
}

// ============================================
// Stats Summary Component
// ============================================

interface StatItemProps {
  icon: string;
  label: string;
  value: number | string;
  unit?: string;
}

function StatItem({ icon, label, value, unit }: StatItemProps) {
  return (
    <div className="stat-item">
      <span className="text-lg">{icon}</span>
      <div>
        <div className="text-grid-muted text-xs">{label}</div>
        <div className="text-grid-accent font-mono">
          {value}{unit && <span className="text-grid-muted text-xs ml-1">{unit}</span>}
        </div>
      </div>
    </div>
  );
}

// ============================================
// Main Topology Card Component
// ============================================

interface TopologyCardProps {
  equipment: EquipmentState;
}

export function TopologyCard({ equipment }: TopologyCardProps) {
  const { connections = [], powerFlows = [] } = equipment;

  const closedConnections = connections.filter(c => c.status === "closed").length;
  const totalPowerIn = powerFlows
    .filter(f => f.activePower > 0)
    .reduce((sum, f) => sum + f.activePower, 0);
  const totalPowerOut = Math.abs(
    powerFlows
      .filter(f => f.activePower < 0)
      .reduce((sum, f) => sum + f.activePower, 0)
  );

  return (
    <div className="equipment-card">
      <h4 className="card-title">
        <span className="card-title-icon">🔗</span>
        拓扑连接
      </h4>

      {/* Stats Summary */}
      <div className="stats-grid">
        <StatItem
          icon="📡"
          label="连接设备"
          value={`${closedConnections}/${connections.length}`}
          unit="台"
        />
        <StatItem
          icon="⚡"
          label="功率流"
          value={powerFlows.length}
          unit="条"
        />
        <StatItem
          icon="📥"
          label="输入功率"
          value={totalPowerIn.toFixed(1)}
          unit="MW"
        />
        <StatItem
          icon="📤"
          label="输出功率"
          value={totalPowerOut.toFixed(1)}
          unit="MW"
        />
      </div>

      {/* Connections List */}
      {connections.length > 0 && (
        <div className="mt-4">
          <div className="text-grid-muted text-xs mb-2">连接设备</div>
          <div className="space-y-1 max-h-24 overflow-y-auto scrollbar-thin">
            {connections.slice(0, 5).map((conn, idx) => (
              <ConnectionItem key={idx} connection={conn} />
            ))}
            {connections.length > 5 && (
              <div className="text-grid-muted text-xs text-center py-1">
                +{connections.length - 5} 更多连接
              </div>
            )}
          </div>
        </div>
      )}

      {/* Power Flows List */}
      {powerFlows.length > 0 && (
        <div className="mt-4">
          <div className="text-grid-muted text-xs mb-2">功率流向</div>
          <div className="space-y-2 max-h-24 overflow-y-auto scrollbar-thin">
            {powerFlows.slice(0, 4).map((flow, idx) => (
              <PowerFlowItem key={idx} flow={flow} />
            ))}
            {powerFlows.length > 4 && (
              <div className="text-grid-muted text-xs text-center py-1">
                +{powerFlows.length - 4} 更多功率流
              </div>
            )}
          </div>
        </div>
      )}

      {/* Empty State */}
      {connections.length === 0 && powerFlows.length === 0 && (
        <div className="text-grid-muted text-sm text-center py-6">
          暂无拓扑连接数据
        </div>
      )}
    </div>
  );
}

export default TopologyCard;
