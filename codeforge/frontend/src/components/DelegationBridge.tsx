import { useEffect, useRef } from 'react';
import { useCoreStore } from '../delegation/integration/store/coreStore';

interface DelegationBridgeProps {
  apiUrl: string;
  events?: any[];
}

interface AgentState {
  state: string;
  progress: number;
  result: any;
}

interface Progress {
  oracle: AgentState;
  vulcan: AgentState;
  aegis: AgentState;
}

const AGENT_CONFIGS = [
  { key: 'oracle' as const, id: 1, emoji: '🏛', tasks: { scoring: 'Oracle: Scoring architectures', done: 'Oracle: Architecture selected' } },
  { key: 'vulcan' as const, id: 2, emoji: '⚒', tasks: { generating: 'Vulcan: Generating application code', testing: 'Vulcan: Running tests', done: 'Vulcan: Build complete' } },
  { key: 'aegis' as const, id: 3, emoji: '🛡', tasks: { scanning: 'Aegis: Security scan + latency gate', latency: 'Aegis: Measuring latency', done: 'Aegis: QA gate passed' } },
];

const IDLE_STATES = new Set(['idle', 'error', '']);
const DONE_STATES = new Set(['done', 'passed', 'blocked']);

export default function DelegationBridge({ apiUrl, events = [] }: DelegationBridgeProps) {
  const prevProgressRef = useRef<Progress | null>(null);
  const taskIdsRef = useRef<Record<string, string>>({});
  const prevEventCountRef = useRef(events.length);
  const store = useCoreStore();

  // Sync CRM events to action log
  useEffect(() => {
    const prev = prevEventCountRef.current;
    const current = events.length;
    if (current <= prev) return;
    prevEventCountRef.current = current;

    const newEvents = events.slice(0, current - prev);
    const ICONS: Record<string, string> = {
      created: '👤', analyzed: '🔍', outreach_sent: '📧', reply_received: '💬',
      reply_sent: '✉', won: '🏆', lost: '❌', architecture_sent: '📐',
      built: '🏗', delivered: '🚀',
    };
    newEvents.forEach(ev => {
      const icon = ICONS[ev.action] || '•';
      store.addLogEntry({
        agentIndex: 0,
        action: `${icon} ${ev.action} — ${ev.lead_id} (${ev.stage})`,
        taskId: undefined,
      });
    });
  }, [events.length]);

  // Sync agent-progress to coreStore tasks
  useEffect(() => {
    const poll = async () => {
      try {
        const res = await fetch(`${apiUrl}/api/agent-progress`);
        if (!res.ok) return;
        const progress: Progress = await res.json();
        const prev = prevProgressRef.current;
        prevProgressRef.current = progress;

        AGENT_CONFIGS.forEach(({ key, id, emoji, tasks }) => {
          const cur = progress[key];
          const old = prev?.[key];
          if (!cur || cur.state === old?.state) return;

          const wasIdle = !old || IDLE_STATES.has(old.state);
          const nowWorking = !IDLE_STATES.has(cur.state) && !DONE_STATES.has(cur.state);
          const nowDone = DONE_STATES.has(cur.state);
          const taskId = taskIdsRef.current[key];

          if (wasIdle && nowWorking) {
            const title = (tasks as any)[cur.state] || `${emoji} ${key}: ${cur.state}`;
            const task = store.addTask({
              title,
              description: `Progress: ${cur.progress}%`,
              assignedAgentId: id,
              status: 'in_progress',
              requiresUserApproval: false,
            });
            taskIdsRef.current[key] = task.id;
            store.addLogEntry({ agentIndex: id, action: `${emoji} ${title}` });
          } else if (taskId && nowWorking) {
            store.updateTaskStatus(taskId, 'in_progress');
          } else if (taskId && nowDone) {
            store.updateTaskStatus(taskId, 'done');
            const label = cur.state === 'blocked'
              ? `🛡 Aegis: GATE BLOCKED — check security issues`
              : cur.state === 'passed'
              ? `🛡 Aegis: GATE PASSED — 0 critical, p95 ${cur.result?.latency?.p95 ?? '?'}ms`
              : (tasks as any)['done'] || `${emoji} ${key}: complete`;
            store.addLogEntry({ agentIndex: id, action: label, taskId });
          } else if (!taskId && nowDone && wasIdle) {
            // Already done on first poll (fast agent)
            const task = store.addTask({
              title: (tasks as any)['done'] || `${emoji} ${key}: complete`,
              description: JSON.stringify(cur.result || {}).slice(0, 80),
              assignedAgentId: id,
              status: 'done',
              requiresUserApproval: false,
            });
            taskIdsRef.current[key] = task.id;
          }
        });
      } catch {
        // silent — backend may be starting
      }
    };

    poll();
    const interval = setInterval(poll, 2000);
    return () => clearInterval(interval);
  }, [apiUrl]);

  return null;
}
