import React, { useRef, useEffect, useState } from 'react';
import { SceneContext } from '../delegation/simulation/SceneContext';
import { SceneManager } from '../delegation/simulation/SceneManager';
import SimulationView from '../delegation/interface/SimulationView';
import InspectorPanel from '../delegation/interface/InspectorPanel';
import { KanbanPanel } from '../delegation/interface/KanbanPanel';
import { ActionLogPanel } from '../delegation/interface/ActionLogPanel';
import { useCoreStore } from '../delegation/integration/store/coreStore';
import DelegationBridge from './DelegationBridge';

const API_URL = (import.meta as any).env?.VITE_API_URL || 'http://localhost:8000';

export default function DelegationOffice() {
  const canvasRef = useRef<HTMLDivElement>(null);
  const managerRef = useRef<SceneManager | null>(null);
  const [sceneManager, setSceneManager] = useState<SceneManager | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const { isLogOpen, isKanbanOpen } = useCoreStore();
  const [kanbanHeight] = useState(220);

  useEffect(() => {
    // Delay one rAF so flexbox layout completes and the canvas div has non-zero dimensions
    const rafId = requestAnimationFrame(() => {
      if (canvasRef.current && !managerRef.current) {
        const manager = new SceneManager(canvasRef.current);
        managerRef.current = manager;
        setSceneManager(manager);
      }
    });
    return () => {
      cancelAnimationFrame(rafId);
      if (managerRef.current) {
        managerRef.current.dispose();
        managerRef.current = null;
      }
    };
  }, []);

  return (
    <SceneContext.Provider value={sceneManager}>
      <DelegationBridge apiUrl={API_URL} />
      <div style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden', background: '#fafafa' }}>
        {isLogOpen && !isFullscreen && <ActionLogPanel />}

        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0, overflow: 'hidden', height: '100%' }}>
          <SimulationView
            canvasRef={canvasRef as React.RefObject<HTMLDivElement>}
            isFullscreen={isFullscreen}
            setIsFullscreen={setIsFullscreen}
          />
          {isKanbanOpen && !isFullscreen && <KanbanPanel height={kanbanHeight} />}
        </div>

        {!isFullscreen && <InspectorPanel />}
      </div>
    </SceneContext.Provider>
  );
}
