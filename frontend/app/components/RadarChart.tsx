"use client";

import React, { useMemo } from 'react';

interface RadarProps {
    data: {
        string: number;
        phonetic: number;
        semantic: number;
        structural: number;
        crossLang: number;
    };
    size?: number;
    color?: string;
    fillColor?: string;
}

export default function RadarChart({ data, size = 120, color = 'var(--accent-primary)', fillColor = 'var(--accent-primary-glow)' }: RadarProps) {
    const center = size / 2;
    const radius = (size / 2) - 10;

    // Ordered axes mapping to the 5 dimensions
    const axes = [
        { label: 'Str', value: data.string },
        { label: 'Phn', value: data.phonetic },
        { label: 'Sem', value: data.semantic },
        { label: 'Stc', value: data.structural },
        { label: 'Lng', value: data.crossLang },
    ];

    const numAxes = axes.length;
    const angleStep = (Math.PI * 2) / numAxes;

    // Pre-calculate coordinate geometry mapping
    const calculatePoint = (value: number, index: number) => {
        // Start at top (-PI/2) and draw clockwise
        const angle = index * angleStep - Math.PI / 2;
        // value is 0-1, map to radius length
        const r = value * radius;
        return {
            x: center + r * Math.cos(angle),
            y: center + r * Math.sin(angle)
        };
    };

    const currentPolygon = axes.map((a, i) => {
        const pt = calculatePoint(a.value, i);
        return `${pt.x},${pt.y}`;
    }).join(' ');

    // Create the underlying web/mesh structure
    const gridRings = [0.25, 0.5, 0.75, 1.0];

    return (
        <div style={{ position: 'relative', width: size, height: size, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ overflow: 'visible' }}>
                <defs>
                    <filter id="glow">
                        <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
                        <feMerge>
                            <feMergeNode in="coloredBlur" />
                            <feMergeNode in="SourceGraphic" />
                        </feMerge>
                    </filter>
                </defs>

                {/* Draw the concentric background webs */}
                {gridRings.map((r, ringIdx) => {
                    const ringPoints = axes.map((_, i) => calculatePoint(r, i));
                    const ringPath = ringPoints.map(p => `${p.x},${p.y}`).join(' ');
                    return (
                        <polygon
                            key={`ring-${ringIdx}`}
                            points={ringPath}
                            fill="none"
                            stroke="var(--border-default)"
                            strokeWidth="1"
                            opacity={0.5}
                        />
                    );
                })}

                {/* Draw axes lines */}
                {axes.map((_, i) => {
                    const endPt = calculatePoint(1.0, i);
                    return (
                        <line
                            key={`axis-${i}`}
                            x1={center}
                            y1={center}
                            x2={endPt.x}
                            y2={endPt.y}
                            stroke="var(--border-default)"
                            strokeWidth="1"
                            opacity={0.8}
                        />
                    );
                })}

                {/* Draw labels at the end of each axis */}
                {axes.map((a, i) => {
                    // Push labels out slightly further than the maximum radius
                    const endPt = calculatePoint(1.2, i);
                    return (
                        <text
                            key={`label-${i}`}
                            x={endPt.x}
                            y={endPt.y}
                            fontSize="9"
                            fill="var(--text-muted)"
                            textAnchor="middle"
                            alignmentBaseline="middle"
                            style={{ fontWeight: 600, userSelect: 'none' }}
                        >
                            {a.label}
                        </text>
                    );
                })}

                {/* The active Animated Data Polygon Mesh */}
                <polygon
                    points={currentPolygon}
                    fill={fillColor}
                    stroke={color}
                    strokeWidth="2"
                    strokeLinejoin="round"
                    filter="url(#glow)"
                >
                    <animate
                        attributeName="points"
                        dur="0.8s"
                        calcMode="spline"
                        keySplines="0.25 1 0.25 1"
                        fill="freeze"
                    />
                </polygon>

                {/* Draw data points (dots) */}
                {axes.map((a, i) => {
                    const pt = calculatePoint(a.value, i);
                    return (
                        <circle
                            key={`dot-${i}`}
                            cx={pt.x}
                            cy={pt.y}
                            r="3"
                            fill="#ffffff"
                            stroke={color}
                            strokeWidth="1.5"
                        />
                    );
                })}
            </svg>
        </div>
    );
}
