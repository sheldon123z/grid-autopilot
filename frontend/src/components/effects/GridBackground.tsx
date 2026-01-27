/**
 * Grid Background Effects
 *
 * Reusable sci-fi background effects for the Grid AutoPilot design system.
 * Includes animated grid, energy particles, scan lines, and neural network patterns.
 */

import { memo, useMemo } from 'react';
import { motion } from 'framer-motion';

// ============================================
// Animated Grid Pattern
// ============================================

interface AnimatedGridProps {
  className?: string;
  opacity?: number;
  color?: string;
  animate?: boolean;
}

export const AnimatedGrid = memo(function AnimatedGrid({
  className = '',
  opacity = 0.03,
  color = 'rgba(0, 240, 255, VAR)',
  animate = true,
}: AnimatedGridProps) {
  const gridColor = color.replace('VAR', String(opacity));

  return (
    <div
      className={`absolute inset-0 pointer-events-none overflow-hidden ${className}`}
      aria-hidden="true"
    >
      {/* Primary Grid */}
      <div
        className={animate ? 'animate-grid-flow' : ''}
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `
            linear-gradient(${gridColor} 1px, transparent 1px),
            linear-gradient(90deg, ${gridColor} 1px, transparent 1px)
          `,
          backgroundSize: '60px 60px',
        }}
      />
      {/* Secondary Grid */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `
            linear-gradient(${gridColor.replace(String(opacity), String(opacity * 0.5))} 1px, transparent 1px),
            linear-gradient(90deg, ${gridColor.replace(String(opacity), String(opacity * 0.5))} 1px, transparent 1px)
          `,
          backgroundSize: '15px 15px',
        }}
      />
    </div>
  );
});

// ============================================
// Floating Energy Particles
// ============================================

interface EnergyParticle {
  id: number;
  x: number;
  y: number;
  size: number;
  duration: number;
  delay: number;
}

interface EnergyParticlesProps {
  count?: number;
  className?: string;
}

export const EnergyParticles = memo(function EnergyParticles({
  count = 20,
  className = '',
}: EnergyParticlesProps) {
  const particles = useMemo<EnergyParticle[]>(() => {
    return Array.from({ length: count }, (_, i) => ({
      id: i,
      x: Math.random() * 100,
      y: Math.random() * 100,
      size: 2 + Math.random() * 4,
      duration: 15 + Math.random() * 20,
      delay: Math.random() * 10,
    }));
  }, [count]);

  return (
    <div
      className={`absolute inset-0 pointer-events-none overflow-hidden ${className}`}
      aria-hidden="true"
    >
      {particles.map((particle) => (
        <motion.div
          key={particle.id}
          className="absolute rounded-full bg-grid-accent"
          style={{
            left: `${particle.x}%`,
            top: `${particle.y}%`,
            width: particle.size,
            height: particle.size,
            boxShadow: `0 0 ${particle.size * 3}px rgba(0, 240, 255, 0.6)`,
          }}
          animate={{
            y: [0, -100, 0],
            x: [0, Math.random() * 50 - 25, 0],
            opacity: [0.2, 0.8, 0.2],
            scale: [1, 1.5, 1],
          }}
          transition={{
            duration: particle.duration,
            delay: particle.delay,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />
      ))}
    </div>
  );
});

// ============================================
// Horizontal Scan Line
// ============================================

interface ScanLineProps {
  speed?: number;
  className?: string;
  color?: string;
}

export const ScanLine = memo(function ScanLine({
  speed = 8,
  className = '',
  color = 'rgba(0, 240, 255, 0.4)',
}: ScanLineProps) {
  return (
    <div
      className={`absolute inset-0 pointer-events-none overflow-hidden ${className}`}
      aria-hidden="true"
    >
      <motion.div
        className="absolute left-0 right-0 h-px"
        style={{
          background: `linear-gradient(90deg, transparent 0%, ${color} 25%, ${color} 75%, transparent 100%)`,
          boxShadow: `0 0 20px ${color}, 0 0 40px ${color}`,
        }}
        animate={{
          top: ['0%', '100%'],
        }}
        transition={{
          duration: speed,
          repeat: Infinity,
          ease: 'linear',
        }}
      />
    </div>
  );
});

// ============================================
// Electric Border Effect
// ============================================

interface ElectricBorderProps {
  children: React.ReactNode;
  className?: string;
  active?: boolean;
  color?: string;
}

export const ElectricBorder = memo(function ElectricBorder({
  children,
  className = '',
  active = true,
  color = 'rgba(0, 240, 255, 0.5)',
}: ElectricBorderProps) {
  return (
    <div className={`relative ${className}`}>
      {active && (
        <motion.div
          className="absolute -inset-px rounded-inherit pointer-events-none"
          style={{
            background: `linear-gradient(90deg, transparent, ${color}, transparent)`,
            backgroundSize: '200% 100%',
          }}
          animate={{
            backgroundPosition: ['200% 0', '-200% 0'],
          }}
          transition={{
            duration: 3,
            repeat: Infinity,
            ease: 'linear',
          }}
        />
      )}
      <div className="relative z-10">{children}</div>
    </div>
  );
});

// ============================================
// Neural Network Background
// ============================================

interface NeuralNode {
  id: number;
  x: number;
  y: number;
  connections: number[];
}

interface NeuralNetworkProps {
  nodeCount?: number;
  className?: string;
}

export const NeuralNetwork = memo(function NeuralNetwork({
  nodeCount = 12,
  className = '',
}: NeuralNetworkProps) {
  const nodes = useMemo<NeuralNode[]>(() => {
    const nodeList: NeuralNode[] = Array.from({ length: nodeCount }, (_, i) => ({
      id: i,
      x: 10 + Math.random() * 80,
      y: 10 + Math.random() * 80,
      connections: [],
    }));

    // Create connections (each node connects to 2-3 nearest nodes)
    nodeList.forEach((node, i) => {
      const distances = nodeList
        .map((other, j) => ({
          index: j,
          dist: Math.hypot(other.x - node.x, other.y - node.y),
        }))
        .filter((d) => d.index !== i)
        .sort((a, b) => a.dist - b.dist);

      node.connections = distances.slice(0, 2 + Math.floor(Math.random() * 2)).map((d) => d.index);
    });

    return nodeList;
  }, [nodeCount]);

  return (
    <svg
      className={`absolute inset-0 w-full h-full pointer-events-none ${className}`}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="neural-line-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="rgba(0, 240, 255, 0)" />
          <stop offset="50%" stopColor="rgba(0, 240, 255, 0.3)" />
          <stop offset="100%" stopColor="rgba(0, 240, 255, 0)" />
        </linearGradient>
        <filter id="neural-glow">
          <feGaussianBlur stdDeviation="2" result="coloredBlur" />
          <feMerge>
            <feMergeNode in="coloredBlur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      {/* Connection lines */}
      {nodes.map((node) =>
        node.connections.map((targetIndex) => {
          const target = nodes[targetIndex];
          return (
            <motion.line
              key={`${node.id}-${targetIndex}`}
              x1={`${node.x}%`}
              y1={`${node.y}%`}
              x2={`${target.x}%`}
              y2={`${target.y}%`}
              stroke="url(#neural-line-gradient)"
              strokeWidth="1"
              initial={{ pathLength: 0, opacity: 0 }}
              animate={{ pathLength: 1, opacity: 0.4 }}
              transition={{ duration: 2, delay: node.id * 0.1 }}
            />
          );
        })
      )}

      {/* Nodes */}
      {nodes.map((node, i) => (
        <motion.circle
          key={node.id}
          cx={`${node.x}%`}
          cy={`${node.y}%`}
          r="3"
          fill="rgba(0, 240, 255, 0.8)"
          filter="url(#neural-glow)"
          initial={{ scale: 0, opacity: 0 }}
          animate={{
            scale: [1, 1.3, 1],
            opacity: [0.5, 0.9, 0.5],
          }}
          transition={{
            scale: { duration: 3, repeat: Infinity, delay: i * 0.2 },
            opacity: { duration: 3, repeat: Infinity, delay: i * 0.2 },
          }}
        />
      ))}
    </svg>
  );
});

// ============================================
// Hexagon Grid Pattern
// ============================================

interface HexagonGridProps {
  className?: string;
  opacity?: number;
}

export const HexagonGrid = memo(function HexagonGrid({
  className = '',
  opacity = 0.04,
}: HexagonGridProps) {
  return (
    <div
      className={`absolute inset-0 pointer-events-none ${className}`}
      aria-hidden="true"
      style={{
        backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='52' viewBox='0 0 60 52' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M30 0l25.98 15v30L30 60 4.02 45V15L30 0z' fill='none' stroke='rgba(0, 240, 255, ${opacity})' stroke-width='0.5'/%3E%3C/svg%3E")`,
        backgroundSize: '60px 52px',
      }}
    />
  );
});

// ============================================
// Power Pulse Ring
// ============================================

interface PowerPulseProps {
  size?: number;
  className?: string;
  color?: string;
}

export const PowerPulse = memo(function PowerPulse({
  size = 200,
  className = '',
  color = 'rgba(0, 240, 255, 0.3)',
}: PowerPulseProps) {
  return (
    <div
      className={`absolute pointer-events-none ${className}`}
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          className="absolute inset-0 rounded-full"
          style={{
            border: `1px solid ${color}`,
          }}
          animate={{
            scale: [1, 2.5],
            opacity: [0.6, 0],
          }}
          transition={{
            duration: 3,
            repeat: Infinity,
            delay: i * 1,
            ease: 'easeOut',
          }}
        />
      ))}
      <div
        className="absolute inset-0 rounded-full"
        style={{
          background: `radial-gradient(circle, ${color} 0%, transparent 70%)`,
        }}
      />
    </div>
  );
});

// ============================================
// Glitch Text Effect
// ============================================

interface GlitchTextProps {
  text: string;
  className?: string;
}

export const GlitchText = memo(function GlitchText({
  text,
  className = '',
}: GlitchTextProps) {
  return (
    <span className={`relative inline-block ${className}`}>
      <span className="relative z-10">{text}</span>
      <motion.span
        className="absolute inset-0 text-grid-accent opacity-70"
        style={{ clipPath: 'inset(10% 0 60% 0)' }}
        animate={{
          x: [0, -2, 2, 0],
          opacity: [0.7, 0.3, 0.7],
        }}
        transition={{
          duration: 0.5,
          repeat: Infinity,
          repeatType: 'reverse',
          ease: 'steps(3)',
        }}
      >
        {text}
      </motion.span>
      <motion.span
        className="absolute inset-0 text-grid-danger opacity-70"
        style={{ clipPath: 'inset(60% 0 10% 0)' }}
        animate={{
          x: [0, 2, -2, 0],
          opacity: [0.7, 0.3, 0.7],
        }}
        transition={{
          duration: 0.5,
          repeat: Infinity,
          repeatType: 'reverse',
          ease: 'steps(3)',
          delay: 0.1,
        }}
      >
        {text}
      </motion.span>
    </span>
  );
});

// ============================================
// Data Stream Effect
// ============================================

interface DataStreamProps {
  className?: string;
  count?: number;
}

export const DataStream = memo(function DataStream({
  className = '',
  count = 8,
}: DataStreamProps) {
  const streams = useMemo(() => {
    return Array.from({ length: count }, (_, i) => ({
      id: i,
      x: (i / count) * 100 + Math.random() * 10,
      duration: 2 + Math.random() * 3,
      delay: Math.random() * 2,
      chars: Array.from({ length: 6 }, () =>
        Math.random() > 0.5 ? '1' : '0'
      ).join(''),
    }));
  }, [count]);

  return (
    <div
      className={`absolute inset-0 pointer-events-none overflow-hidden font-mono text-xs ${className}`}
      aria-hidden="true"
    >
      {streams.map((stream) => (
        <motion.div
          key={stream.id}
          className="absolute text-grid-accent/30 whitespace-nowrap"
          style={{ left: `${stream.x}%` }}
          animate={{
            y: ['-20%', '120%'],
            opacity: [0, 0.5, 0],
          }}
          transition={{
            duration: stream.duration,
            delay: stream.delay,
            repeat: Infinity,
            ease: 'linear',
          }}
        >
          {stream.chars.split('').map((char, i) => (
            <div key={i} className="leading-tight">
              {char}
            </div>
          ))}
        </motion.div>
      ))}
    </div>
  );
});

// Export all effects
export default {
  AnimatedGrid,
  EnergyParticles,
  ScanLine,
  ElectricBorder,
  NeuralNetwork,
  HexagonGrid,
  PowerPulse,
  GlitchText,
  DataStream,
};
