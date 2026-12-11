import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { Activity, ShieldCheck, CheckCircle2, AlertTriangle, RefreshCw, Cpu, Database, HardDrive, Zap } from 'lucide-react';

export const SystemHealthPage: React.FC = () => {
  const [health, setHealth] = useState<any>(null);
  const [integrations, setIntegrations] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [testingProvider, setTestingProvider] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<{ [key: string]: any }>({});

  const fetchData = async () => {
    try {
      const [hData, iData] = await Promise.all([
        api.getSystemHealth(),
        api.getIntegrations(),
      ]);
      setHealth(hData);
      setIntegrations(iData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleTestIntegration = async (providerId: string) => {
    setTestingProvider(providerId);
    try {
      const res = await api.testIntegration(providerId);
      setTestResults(prev => ({ ...prev, [providerId]: res }));
    } catch (e: any) {
      setTestResults(prev => ({ ...prev, [providerId]: { success: false, message: e.message } }));
    } finally {
      setTestingProvider(null);
    }
  };

  if (loading) {
    return <div className="py-12 text-center text-sm text-academic-graphite font-serif">Querying system telemetry...</div>;
  }

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Top Banner */}
      <div className="border-b border-academic-border pb-4 flex items-center justify-between">
        <div>
          <span className="text-[10px] font-mono uppercase tracking-widest text-academic-forest font-semibold">
            Infrastructure & Integration Governance
          </span>
          <h1 className="font-editorial text-2xl font-bold text-academic-ink mt-1">
            System Health & Service Providers
          </h1>
          <p className="text-xs text-academic-graphite mt-0.5 font-serif italic">
            Honest, verified telemetry of backend database connectivity, background queue state, and AI provider integrations.
          </p>
        </div>

        <button
          onClick={fetchData}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-academic-paper border border-academic-border rounded text-xs text-academic-ink hover:border-academic-forest transition-all"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh Telemetry
        </button>
      </div>

      {/* Actual System Metrics Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs font-mono">
        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm min-w-0">
          <div className="flex items-center justify-between text-academic-graphite mb-1">
            <span className="text-[10px] uppercase">API STATUS</span>
            <Activity className="w-3.5 h-3.5 text-academic-forest shrink-0" />
          </div>
          <p className="text-lg sm:text-xl font-bold text-academic-forest uppercase break-words">{health?.api_status}</p>
          <p className="text-[10px] text-academic-muted mt-1 font-sans">FastAPI v0.119 / Python 3.11</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm min-w-0">
          <div className="flex items-center justify-between text-academic-graphite mb-1">
            <span className="text-[10px] uppercase">DATABASE</span>
            <Database className="w-3.5 h-3.5 text-academic-forest shrink-0" />
          </div>
          <p className="text-lg sm:text-xl font-bold text-academic-forest break-words">
            {health?.database_connected ? 'CONNECTED' : 'OFFLINE'}
          </p>
          <p className="text-[10px] text-academic-muted mt-1 font-sans break-all">
            Mode: {health?.database_mode || 'Relational Engine'}
          </p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm min-w-0">
          <div className="flex items-center justify-between text-academic-graphite mb-1">
            <span className="text-[10px] uppercase">MEDIA STORAGE</span>
            <HardDrive className="w-3.5 h-3.5 text-academic-ink shrink-0" />
          </div>
          <p className="text-lg sm:text-xl font-bold text-academic-ink break-words">{health?.storage_consumed_mb || 0} MB</p>
          <p className="text-[10px] text-academic-muted mt-1 font-sans">Storage Directory Active</p>
        </div>

        <div className="p-4 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm min-w-0">
          <div className="flex items-center justify-between text-academic-graphite mb-1">
            <span className="text-[10px] uppercase">ACTIVE USERS</span>
            <Zap className="w-3.5 h-3.5 text-academic-orange shrink-0" />
          </div>
          <p className="text-lg sm:text-xl font-bold text-academic-ink">{health?.active_users || 0}</p>
          <p className="text-[10px] text-academic-muted mt-1 font-sans">Enrolled active accounts</p>
        </div>
      </div>

      {/* Central Integrations & Settings Panel */}
      <div className="space-y-4">
        <h3 className="font-editorial text-xl font-bold text-academic-ink">
          External & Open-Source AI Service Integrations
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {integrations.map((i) => {
            const testResult = testResults[i.id];

            return (
              <div
                key={i.id}
                className="p-5 bg-academic-paper border border-academic-border rounded-lg shadow-academic-sm flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[10px] font-mono uppercase px-2 py-0.5 bg-academic-ivory border border-academic-borderSubtle rounded font-semibold text-academic-forest">
                      {i.category}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase font-bold ${
                        i.status === 'connected'
                          ? 'bg-academic-sage text-academic-forest'
                          : (i.status === 'standby' ? 'bg-blue-100 text-blue-800' : 'bg-amber-100 text-amber-800')
                      }`}
                    >
                      {i.status}
                    </span>
                  </div>

                  <h4 className="font-editorial text-lg font-bold text-academic-ink">
                    {i.name}
                  </h4>
                  <p className="text-xs text-academic-graphite mt-1 leading-relaxed">
                    {i.description}
                  </p>

                  <div className="mt-3 p-2 bg-academic-ivory border border-academic-borderSubtle rounded text-[11px] font-mono text-academic-muted space-y-1">
                    <p>Model / Runtime: <strong className="text-academic-ink">{i.model}</strong></p>
                    <p className="text-academic-orange">{i.free_tier_warning}</p>
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-academic-borderSubtle flex items-center justify-between">
                  {testResult ? (
                    <span
                      className={`text-xs font-semibold ${
                        testResult.success ? 'text-academic-forest' : 'text-red-600'
                      }`}
                    >
                      {testResult.success ? '✓ Verified OK' : `✗ ${testResult.message}`}
                    </span>
                  ) : (
                    <span className="text-[10px] text-academic-muted font-mono">
                      Status: {i.is_configured ? 'Configured' : 'Credentials optional'}
                    </span>
                  )}

                  <button
                    onClick={() => handleTestIntegration(i.id)}
                    disabled={testingProvider === i.id}
                    className="px-3 py-1.5 bg-academic-ivory hover:bg-academic-paper border border-academic-border text-academic-ink text-xs font-semibold rounded transition-all shadow-academic-sm"
                  >
                    {testingProvider === i.id ? 'Testing...' : 'Test Connection'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
