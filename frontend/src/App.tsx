import { useCallback, useEffect, useState } from 'react';
import { Bell, Check, ClipboardList, Download, FileSpreadsheet, History, LogOut, RefreshCw, Settings, Users } from 'lucide-react';
import { toast } from 'sonner';
import { api, PluginState, Run, probePlugin } from './api/PluginAPI';
import { login as baseLogin, logout as baseLogout } from './api/client';
import { getCustomFields } from './api/FieldManagementAPI';
import { CustomField } from './types/member';
import { MemberArchives } from './components/MemberArchives';
import { ExportRoster } from './components/ExportRoster';
import { TaskManagement } from './components/TaskManagement';
import { FieldManagement } from './components/FieldManagement';
import { GroupReminders } from './components/GroupReminders';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Tabs, TabsList, TabsTrigger, TabsContent } from './components/ui/tabs';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from './components/ui/dialog';
import { Toaster } from './components/ui/sonner';
import './plugin.css';

const tabs = [
  { id: 'members', label: '成员档案', icon: Users },
  { id: 'fields', label: '字段管理', icon: Settings },
  { id: 'export', label: '花名册导出', icon: FileSpreadsheet },
  { id: 'tasks', label: '任务管理', icon: ClipboardList },
  { id: 'reminders', label: '群提醒', icon: Bell },
  { id: 'logs', label: '发送记录', icon: History },
];
// 由 AstrBot 插件提供数据的页签，插件未部署或未登录时不展示
const pluginTabIds = ['tasks', 'reminders', 'logs'];
const statuses: Record<Run['status'], string> = { sent: '已发送', failed: '发送失败', unknown: '结果待确认', sending: '发送中', skipped: '已跳过' };
const noop = () => {};
const messageOf = (err: unknown, fallback: string) => (err instanceof Error ? err.message : fallback);

export default function App() {
  const [state, setState] = useState<PluginState | null>(null);
  const [baseFields, setBaseFields] = useState<CustomField[]>([]);
  const [authenticated, setAuthenticated] = useState(false);
  const [pluginOnline, setPluginOnline] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [password, setPassword] = useState('');
  const [tab, setTab] = useState('members');
  const [memberVersion, setMemberVersion] = useState(0);
  const [resolving, setResolving] = useState<{ log: Run; action: 'sent' | 'skipped' } | null>(null);
  const [dirty, setDirty] = useState(false);
  const pluginReady = !!state;
  const visibleTabs = pluginReady ? tabs : tabs.filter(item => !pluginTabIds.includes(item.id));
  const refresh = useCallback(async () => {
    try {
      const data = await api<PluginState>('/state');
      setState(data);
      setError('');
    } catch (err) {
      if ((err as { status?: number })?.status !== 401) throw err;
      setState(null);
      setError('AstrBot 插件未登录，插件功能已隐藏；退出后重新登录可恢复');
    }
  }, []);
  const refreshBaseFields = useCallback(async () => {
    const response = await getCustomFields();
    setBaseFields(response.data.customFields);
  }, []);
  const refreshAll = useCallback(async () => {
    await refreshBaseFields();
    if (pluginReady) await refresh().catch(() => {});
  }, [refreshBaseFields, refresh, pluginReady]);
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const online = await probePlugin();
      if (cancelled) return;
      setPluginOnline(online);
      try {
        await refreshBaseFields();
        if (!cancelled) setAuthenticated(true);
      } catch (err) {
        if ((err as { status?: number })?.status !== 401) setError(messageOf(err, '基础后端不可用'));
      }
      if (!online || cancelled) return;
      try {
        await refresh();
      } catch (err) {
        if ((err as { status?: number })?.status !== 401) setError(messageOf(err, 'AstrBot 插件不可用'));
      }
    })().finally(() => { if (!cancelled) setLoading(false); });
    const expired = () => { setAuthenticated(false); setState(null); };
    window.addEventListener('fmm-session-expired', expired);
    return () => { cancelled = true; window.removeEventListener('fmm-session-expired', expired); };
  }, [refresh, refreshBaseFields]);
  useEffect(() => {
    if (!authenticated || !pluginReady) return;
    const id = setInterval(() => refresh().catch(err => setError(messageOf(err, '刷新失败'))), 15000);
    return () => clearInterval(id);
  }, [authenticated, pluginReady, refresh]);
  useEffect(() => {
    if (!pluginReady && pluginTabIds.includes(tab)) setTab('members');
  }, [pluginReady, tab]);
  useEffect(() => {
    const prevent = (event: BeforeUnloadEvent) => {
      if (dirty) { event.preventDefault(); event.returnValue = ''; }
    };
    window.addEventListener('beforeunload', prevent);
    return () => window.removeEventListener('beforeunload', prevent);
  }, [dirty]);
  const work = async (action: () => Promise<void>) => {
    setBusy(true);
    try { await action(); }
    catch (err) { toast.error(messageOf(err, '操作失败')); }
    finally { setBusy(false); }
  };
  const changeTab = (id: string) => {
    if (dirty && !window.confirm('档案字段有未保存的更改，确定放弃？')) return;
    setDirty(false);
    setTab(id);
  };
  if (loading) return <div className="plugin-loading">加载中...</div>;
  if (!authenticated) return <div className="plugin-login">
    <form onSubmit={event => {
      event.preventDefault();
      work(async () => {
        await baseLogin(password);
        if (pluginOnline) {
          // 插件密码不一致时只提示，基础模块照常可用
          try { await api('/login', 'POST', { password }); }
          catch (err) { toast.error(`AstrBot 插件登录失败：${messageOf(err, '未知错误')}`); }
        }
        setPassword('');
        setAuthenticated(true);
        setTab('members');
        await refreshBaseFields();
        if (pluginOnline) await refresh().catch(() => {});
      });
    }}>
      <Users className="h-8 w-8" />
      <h1>成员档案管理系统</h1>
      <p className="text-sm text-muted-foreground">管理员登录</p>
      <Label htmlFor="admin-password">管理密码</Label>
      <Input id="admin-password" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />
      {error && <p role="alert" className="inline-error">{error}</p>}
      <Button disabled={busy}>{busy ? '登录中' : '登录'}</Button>
    </form><Toaster richColors />
  </div>;
  return <div className="original-app">
    <header className="original-header">
      <div className="original-container header-inner">
        <div className="original-brand"><Users className="h-7 w-7" /><h1>成员档案管理系统</h1></div>
        <div className="header-tools">
          {pluginReady && <Button asChild variant="ghost" size="icon" title="备份数据库"><a href="/api/v1/fmm/backup" aria-label="备份数据库"><Download /></a></Button>}
          <Button variant="ghost" size="icon" title="刷新" aria-label="刷新" disabled={busy} onClick={() => work(async () => { await refreshAll(); setMemberVersion(v => v + 1); })}><RefreshCw /></Button>
          <Button variant="ghost" size="icon" title="退出登录" aria-label="退出登录" onClick={() => work(async () => {
            if (dirty && !window.confirm('档案字段有未保存的更改，确定退出？')) return;
            if (pluginReady) await api('/logout', 'POST', {}).catch(() => {});
            await baseLogout().catch(() => {}); setDirty(false); setAuthenticated(false); setState(null); setBaseFields([]); setError('');
          })}><LogOut /></Button>
        </div>
      </div>
    </header>
    <main className="original-container original-main">
      {error && <div className="fmm-alert" role="alert">{error}</div>}
      <Tabs value={tab} onValueChange={changeTab}>
        <div className="original-tabs-scroll"><TabsList className="original-tabs" aria-label="主导航">
          {visibleTabs.map(item => <TabsTrigger key={item.id} value={item.id}><item.icon />{item.label}
            {item.id === 'logs' && state && state.logs.some(log => ['unknown', 'failed'].includes(log.status)) && <span className="nav-dot" />}
          </TabsTrigger>)}
        </TabsList></div>
        <TabsContent value="members"><MemberArchives key={memberVersion} members={[]} customFields={baseFields} history={[]}
          onAddMember={noop} onBatchAddMembers={noop} onUpdateMember={noop} onMembersChanged={refreshAll} canSyncGroup={pluginReady} /></TabsContent>
        <TabsContent value="fields"><FieldManagement onUpdateFields={setBaseFields} onHasChangesChange={setDirty} /></TabsContent>
        <TabsContent value="export"><ExportRoster members={[]} customFields={baseFields} /></TabsContent>
        {state && <>
          <TabsContent value="tasks"><TaskManagement members={state.members} /></TabsContent>
          <TabsContent value="reminders"><GroupReminders state={state} refresh={refresh} /></TabsContent>
          <TabsContent value="logs">
            <div className="fmm-section-heading"><div><h2>发送记录</h2><span className="muted">最近 200 条 · 北京时间</span></div></div>
            <div className="table-scroll"><table className="fmm-table log-table"><thead><tr><th>时间 / 排班</th><th>群号 / 提醒人员</th><th>状态</th><th>详情</th></tr></thead><tbody>
              {state.logs.map(log => <tr key={log.id}>
                <td>{new Date(log.created_at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' })}<small>{log.snapshot.rule.name} {log.kind === 'test' ? '· 测试' : ''}</small></td>
                <td>{log.snapshot.rule.group_id}<small>{log.snapshot.members.map(m => m.data.name).join('、')}</small></td>
                <td><span className={`status ${log.status === 'sent' ? 'success' : ['failed', 'unknown'].includes(log.status) ? 'warning' : 'neutral'}`}>{statuses[log.status]}</span></td>
                <td>{log.error && <p className="log-error">{log.error}</p>}{log.message_id && <small>消息 {log.message_id}</small>}
                  {['failed', 'unknown'].includes(log.status) && <div className="action-row">
                    <Button size="sm" variant="outline" disabled={busy} onClick={() => setResolving({ log, action: 'sent' })}><Check />确认已发送</Button>
                    <Button size="sm" variant="outline" disabled={busy} onClick={() => setResolving({ log, action: 'skipped' })}>跳过本次</Button>
                  </div>}
                </td>
              </tr>)}
            </tbody></table>{!state.logs.length && <div className="fmm-empty"><History /><h3>暂无发送记录</h3></div>}</div>
          </TabsContent>
        </>}
      </Tabs>
    </main>
    <Dialog open={!!resolving} onOpenChange={open => { if (!open && !busy) setResolving(null); }}><DialogContent><DialogHeader>
      <DialogTitle>处理发送记录</DialogTitle><DialogDescription>{resolving?.action === 'sent' ? '请先核对 QQ 群消息。确认已发送会推进正式排班的轮换位置。' : '本次不再发送，正式排班保留原轮换位置。'}</DialogDescription>
    </DialogHeader><DialogFooter><Button variant="outline" disabled={busy} onClick={() => setResolving(null)}>取消</Button><Button disabled={busy} onClick={() => work(async () => {
      if (!resolving) return;
      await api(`/runs/${resolving.log.id}/resolve`, 'POST', { action: resolving.action });
      setResolving(null); await refresh(); toast.success('操作已完成');
    })}>{busy ? '处理中' : '确认'}</Button></DialogFooter></DialogContent></Dialog>
    <Toaster richColors />
  </div>;
}
