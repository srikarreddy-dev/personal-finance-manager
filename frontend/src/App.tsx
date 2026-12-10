import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  ArrowDownLeft, ArrowUpRight, Banknote, CalendarDays, ChartNoAxesCombined,
  CreditCard, Goal as GoalIcon, History, LayoutDashboard, LogOut, Pencil,
  Plus, ShieldCheck, Trash2, Wallet, X,
} from "lucide-react";
import {
  ApiError, downloadCSV, getToken, request as apiRequest, setToken, signIn, signUp,
  type Budget, type Goal, type GoalEntry, type MonthlyReport, type Summary, type Transaction,
} from "./api";

const money = (value: string | number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 })
    .format(Number(value || 0));
const monthNow = () => {
  const date = new Date();
  return date.getFullYear() + "-" + String(date.getMonth() + 1).padStart(2, "0");
};
const today = () => monthNow() + "-" + String(new Date().getDate()).padStart(2, "0");
type Page = "Overview" | "Transactions" | "Budgets" | "Savings goals" | "Reports";
type Dialog =
  | { kind: "transaction"; item?: Transaction }
  | { kind: "budget"; item?: Budget }
  | { kind: "goal"; item?: Goal }
  | { kind: "entry"; goal: Goal }
  | { kind: "password" }
  | null;

export default function App() {
  const [token, setTokenState] = useState(getToken());
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tab, setTab] = useState<"signin" | "signup">("signin");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function authenticate(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (tab === "signup") await signUp(email, password);
      else await signIn(email, password);
      setTokenState(getToken());
      setPassword("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  function logout() {
    setToken("");
    setTokenState("");
    setTab("signin");
    setEmail("");
    setPassword("");
    setError("");
    setBusy(false);
  }

  if (!token) {
    return (
      <main className="auth-shell">
        <section className="auth-card">
          <div className="brand-mark"><Wallet /></div>
          <p className="eyebrow">YOUR MONEY, WITH PURPOSE</p>
          <h1>Make room for <em>freedom.</em></h1>
          <p className="muted">A thoughtful place to understand your money, build better habits, and move toward what matters.</p>
          <div className="tabs">
            <button className={tab === "signin" ? "selected" : ""} onClick={() => setTab("signin")}>Sign in</button>
            <button className={tab === "signup" ? "selected" : ""} onClick={() => setTab("signup")}>Create account</button>
          </div>
          <form onSubmit={authenticate} className="stack">
            <label>Email address
              <input type="email" autoComplete="email" maxLength={320} required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" />
            </label>
            <label>Password
              <input type="password" autoComplete={tab === "signup" ? "new-password" : "current-password"} minLength={12} maxLength={128} required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="At least 12 characters" />
            </label>
            <button className="primary" disabled={busy}>{busy ? "Please wait…" : tab === "signup" ? "Create your account" : "Sign in securely"}</button>
          </form>
          {error && <p className="error" role="alert">{error}</p>}
          <p className="secure"><ShieldCheck size={15} /> Your financial data is private to your account.</p>
        </section>
      </main>
    );
  }

  return <Workspace key={token} token={token} initialEmail={email} onLogout={logout} />;
}

function Workspace({token, initialEmail, onLogout}: {token:string;initialEmail:string;onLogout:()=>void}) {
  const [email, setEmail] = useState(initialEmail);
  const [page, setPage] = useState<Page>("Overview");
  const [month, setMonth] = useState(monthNow());
  const [summary, setSummary] = useState<Summary | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [dialog, setDialog] = useState<Dialog>(null);
  const modalRef = useRef<HTMLFormElement>(null);
  const [formAmount, setFormAmount] = useState("");
  const [formKind, setFormKind] = useState<"income" | "expense">("expense");
  const [formCategory, setFormCategory] = useState("");
  const [formDescription, setFormDescription] = useState("");
  const [formDate, setFormDate] = useState(today());
  const [formName, setFormName] = useState("");
  const [formTargetDate, setFormTargetDate] = useState("");
  const [formYear, setFormYear] = useState(new Date().getFullYear());
  const [formMonth, setFormMonth] = useState(new Date().getMonth() + 1);
  const [entryType, setEntryType] = useState<"contribution" | "withdrawal">("contribution");
  const [formNote, setFormNote] = useState("");
  const [currentPassword,setCurrentPassword]=useState("");
  const [newPassword,setNewPassword]=useState("");
  const [confirmPassword,setConfirmPassword]=useState("");
  const [report,setReport]=useState<MonthlyReport|null>(null);
  const [reportError,setReportError]=useState("");
  const [expandedGoalId, setExpandedGoalId] = useState("");
  const [goalEntries, setGoalEntries] = useState<GoalEntry[]>([]);
  const [year, monthNumber] = month.split("-").map(Number);

  const [loadedMonth,setLoadedMonth] = useState("");
  const generation = useRef(0);
  const ledgerGeneration = useRef(0);
  const active = () => getToken() === token;
  async function request<T>(path:string, options:RequestInit={}):Promise<T> {
    if(!active())throw new Error("Session ended.");
    try {
      const result=await apiRequest<T>(path, options);
      if(!active())throw new Error("Session ended.");
      return result;
    } catch(error) {
      if(active() && error instanceof ApiError && error.status===401)onLogout();
      throw error;
    }
  }

  async function exportMyData() {
    if (busy || !window.confirm("Download a private JSON file containing your financial records? Store it securely.")) return;
    setBusy(true);
    setError("");
    try {
      const result = await request<unknown>("/account/export");
      if (!active()) return;
      const blob = new Blob([JSON.stringify(result, null, 2)], {type:"application/json"});
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "zero-to-freedom-export-" + today() + ".json";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (cause) {
      if(active())setError(cause instanceof Error ? cause.message : "Could not export your data.");
    } finally {
      setBusy(false);
    }
  }

  async function exportTransactions() {
    if (busy || !window.confirm("Download this month’s private transactions as CSV? Store the file securely.")) return;
    setBusy(true);
    setError("");
    try {
      const content = await downloadCSV(year, monthNumber);
      if (!active()) return;
      const url = URL.createObjectURL(new Blob([content],{type:"text/csv;charset=utf-8"}));
      const link = document.createElement("a");
      link.href=url;
      link.download="transactions-"+month+".csv";
      document.body.appendChild(link); link.click(); link.remove();
      window.setTimeout(()=>URL.revokeObjectURL(url),1000);
    } catch(cause) {
      if(active() && cause instanceof ApiError && cause.status===401)onLogout();
      else if(active())setError(cause instanceof Error?cause.message:"CSV export failed.");
    } finally {setBusy(false);}
  }

  function openPassword() {
    setCurrentPassword("");setNewPassword("");setConfirmPassword("");setError("");
    setDialog({kind:"password"});
  }

  async function load(signal?:AbortSignal) {
    const current=++generation.current;
    setLoadedMonth("");
    setError("");
    try {
      const [nextSummary,nextTransactions,allBudgets,allGoals]=await Promise.all([
        request<Summary>("/analytics/summary?year="+year+"&month="+monthNumber,{signal}),
        request<Transaction[]>("/transactions?year="+year+"&month="+monthNumber,{signal}),
        request<Budget[]>("/budgets",{signal}),
        request<Goal[]>("/goals",{signal}),
      ]);
      if(!active() || signal?.aborted || current!==generation.current)return;
      setSummary(nextSummary);
      setTransactions(nextTransactions);
      setBudgets(allBudgets.filter(item=>item.year===year&&item.month===monthNumber));
      setGoals(allGoals);
      setLoadedMonth(month);
    }catch(cause){
      if(active() && !signal?.aborted && current===generation.current)setError(cause instanceof Error?cause.message:"Could not load your financial data.");
    }
  }

  useEffect(()=>{
    const controller=new AbortController();
    void load(controller.signal);
    return ()=>{controller.abort();generation.current++;};
  },[token,month]);

  useEffect(()=>{
    const controller=new AbortController();
    request<{email:string}>("/auth/me",{signal:controller.signal})
      .then(user=>{if(active()&&!controller.signal.aborted)setEmail(user.email);})
      .catch(()=>{});
    return ()=>controller.abort();
  },[token]);

  useEffect(() => {
    if (!dialog) return;
    const previous = document.activeElement as HTMLElement | null;
    const modal = modalRef.current;
    const focusables = () => Array.from(modal?.querySelectorAll<HTMLElement>(
      'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex="0"]'
    ) ?? []);
    modal?.querySelector<HTMLElement>("input:not([disabled])")?.focus();
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !busy) {
        event.preventDefault();
        setDialog(null);
      }
      if (event.key !== "Tab") return;
      const elements = focusables();
      const first = elements[0], last = elements[elements.length - 1];
      if (!first) { event.preventDefault(); return; }
      if (event.shiftKey && (document.activeElement === first || !modal?.contains(document.activeElement))) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !modal?.contains(document.activeElement))) {
        event.preventDefault(); first.focus();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => { document.removeEventListener("keydown", onKeyDown); if(previous?.isConnected)previous.focus(); };
  }, [dialog, busy]);

  useEffect(()=>{
    if(page!=="Reports" || loadedMonth!==month)return;
    const controller=new AbortController();
    setReport(null);setReportError("");
    request<MonthlyReport>("/analytics/report?year="+year+"&month="+monthNumber,{signal:controller.signal})
      .then(value=>{if(active()&&!controller.signal.aborted)setReport(value);})
      .catch(cause=>{if(active()&&!controller.signal.aborted)setReportError(cause instanceof Error?cause.message:"Report unavailable.");});
    return ()=>controller.abort();
  },[page,month,loadedMonth,token]);

  useEffect(()=>{
    if(dialog?.kind!=="password"){
      setCurrentPassword("");setNewPassword("");setConfirmPassword("");
    }
  },[dialog]);

  function openTransaction(item?: Transaction) {
    setFormAmount(item?.amount ?? "");
    setFormKind(item?.kind ?? "expense");
    setFormCategory(item?.category ?? "");
    setFormDescription(item?.description ?? "");
    setFormDate(item?.occurred_at ?? (month===monthNow()?today():month+"-01"));
    setDialog({ kind: "transaction", item });
  }

  function openBudget(item?: Budget) {
    setFormCategory(item?.category ?? "");
    setFormAmount(item?.monthly_limit ?? "");
    setFormYear(item?.year ?? year);
    setFormMonth(item?.month ?? monthNumber);
    setDialog({ kind: "budget", item });
  }

  function openGoal(item?: Goal) {
    setFormName(item?.name ?? "");
    setFormAmount(item?.target_amount ?? "");
    setFormTargetDate(item?.target_date ?? "");
    setDialog({ kind: "goal", item });
  }

  function openEntry(goal: Goal, type: "contribution" | "withdrawal") {
    setFormAmount("");
    setFormDate(today());
    setFormNote("");
    setEntryType(type);
    setDialog({ kind: "entry", goal });
  }

  async function submitDialog(event: FormEvent) {
    event.preventDefault();
    if (!dialog || busy) return;
    setBusy(true);
    setError("");
    try {
      if(dialog.kind==="password"){
        if(newPassword!==confirmPassword)throw new Error("New passwords do not match.");
        await request("/auth/password",{method:"POST",body:JSON.stringify({
          current_password:currentPassword,new_password:newPassword
        })});
        setCurrentPassword("");setNewPassword("");setConfirmPassword("");
        onLogout();
        return;
      }
      if (dialog.kind === "transaction") {
        const payload = {
          amount: formAmount, kind: formKind, category: formCategory,
          description: formDescription || null, occurred_at: formDate,
        };
        if (dialog.item) {
          await request("/transactions/" + dialog.item.id, { method: "PUT", body: JSON.stringify(payload) });
        } else {
          await request("/transactions", { method: "POST", body: JSON.stringify(payload) });
        }
      } else if (dialog.kind === "budget") {
        const payload = {
          category: formCategory, monthly_limit: formAmount,
          year: formYear, month: formMonth,
        };
        if (dialog.item) {
          await request("/budgets/" + dialog.item.id, { method: "PUT", body: JSON.stringify(payload) });
        } else {
          await request("/budgets", { method: "POST", body: JSON.stringify(payload) });
        }
      } else if (dialog.kind === "goal") {
        const payload = {
          name: formName, target_amount: formAmount,
          target_date: formTargetDate || null,
        };
        if (dialog.item) {
          await request("/goals/" + dialog.item.id, { method: "PUT", body: JSON.stringify(payload) });
        } else {
          await request("/goals", { method: "POST", body: JSON.stringify(payload) });
        }
      } else {
        await request("/goals/" + dialog.goal.id + "/entries", {
          method: "POST",
          body: JSON.stringify({
            amount: formAmount, entry_type: entryType,
            note: formNote || null, occurred_at: formDate,
          }),
        });
      }
      setDialog(null);
      await load();
      if (dialog.kind === "entry" && expandedGoalId === dialog.goal.id) {
        const entries = await request<GoalEntry[]>("/goals/" + dialog.goal.id + "/entries");
        setGoalEntries(entries);
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save your changes.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(path: string, message: string) {
    if (busy || !window.confirm(message)) return;
    setBusy(true);
    setError("");
    try {
      await request(path, { method: "DELETE" });
      await load();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not delete this item.");
    } finally {
      setBusy(false);
    }
  }

  async function toggleGoalHistory(goal: Goal) {
    const current = ++ledgerGeneration.current;
    if (expandedGoalId === goal.id) {
      setExpandedGoalId("");
      setGoalEntries([]);
      return;
    }
    try {
      const entries = await request<GoalEntry[]>("/goals/" + goal.id + "/entries");
      if(current !== ledgerGeneration.current || !active()) return;
      setGoalEntries(entries);
      setExpandedGoalId(goal.id);
      setError("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load the savings ledger.");
    }
  }

  const navigation: Page[] = ["Overview", "Transactions", "Budgets", "Savings goals", "Reports"];
  const navigationIcons = [<LayoutDashboard />, <CreditCard />, <CalendarDays />, <GoalIcon />, <ChartNoAxesCombined />];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Wallet /></div>
          <div><strong>zero to freedom</strong><small>PERSONAL FINANCE</small></div>
        </div>
        <div className="nav-label">WORKSPACE</div>
        {navigation.map((item, index) => (
          <button key={item} aria-current={page === item ? "page" : undefined} className={"nav-item " + (page === item ? "active" : "")} onClick={() => setPage(item)}>
            {navigationIcons[index]}{item}
          </button>
        ))}
        <div className="sidebar-bottom">
          <div className="privacy"><ShieldCheck size={17} /><span><b>Private by design</b><small>Your data stays yours.</small></span></div>
          <button className="nav-item" onClick={onLogout}><LogOut />Sign out</button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><p className="eyebrow">YOUR FINANCIAL SPACE</p><h2>{page}</h2></div>
          <div className="top-actions">
            <input aria-label="Reporting month" type="month" value={month} onChange={(event) => { if(event.target.value) setMonth(event.target.value); }} disabled={busy} />
            <button className="mobile-logout icon-button" aria-label="Sign out" onClick={onLogout}><LogOut size={16}/></button>
            <button className="icon-button export-action" type="button" disabled={busy} onClick={()=>void exportMyData()}>Export my data</button>
            <button className="icon-button export-action" type="button" disabled={busy} onClick={openPassword}>Change password</button>
            <div className="avatar">{email.slice(0, 1).toUpperCase() || "Y"}</div>
          </div>
        </header>
        {error && <div className="notice" role="alert">{error}</div>}

        {loadedMonth !== month && <div className="panel" role="status">{error ? <button className="text-button" onClick={()=>void load()}>Retry loading financial data</button> : "Loading financial data…"}</div>}
        {loadedMonth === month && page === "Reports" && (
          <article className="panel">
            <div className="panel-heading"><div><p className="eyebrow">MONTHLY REVIEW</p><h3>Financial report</h3></div>
              <button className="primary" disabled={busy} onClick={()=>void exportTransactions()}>Export transactions CSV</button>
            </div>
            {reportError && <p className="error" role="alert">{reportError}</p>}
            {!report&&!reportError&&<p role="status">Loading report…</p>}
            {report&&report.year===year&&report.month===monthNumber&&<>
              <div className="report-grid">
                <div><small>Income</small><strong>{money(report.income)}</strong></div>
                <div><small>Expenses</small><strong>{money(report.expenses)}</strong></div>
                <div><small>Net cash flow</small><strong>{money(report.net_cash_flow)}</strong></div>
                <div><small>Budget total</small><strong>{money(report.budget_total)}</strong></div>
                <div><small>Unbudgeted spending</small><strong>{money(report.unbudgeted_expenses)}</strong></div>
              </div>
              <h4>Budget performance</h4>
              <div className="table-wrap"><table><thead><tr><th>Category</th><th>Limit</th><th>Spent</th><th>Remaining</th></tr></thead>
                <tbody>{report.budget_breakdown.map(row=><tr key={row.category}><td>{row.category}</td><td>{money(row.limit)}</td><td>{money(row.spent)}</td><td>{money(row.remaining)}</td></tr>)}</tbody>
              </table></div>
              {!report.budget_breakdown.length&&<p className="empty">No budgets recorded for this month.</p>}
              <p className="muted">Cash flow is income minus expenses, not a bank balance. Savings ledger activity is tracked separately.</p>
            </>}
          </article>
        )}

        {loadedMonth === month && page === "Overview" && (
          <>
            <div className="welcome">
              <div><p className="eyebrow">A LITTLE MORE CLARITY, EVERY DAY</p><h1>Your money has a <em>direction.</em></h1><p>Here's how things are looking this month.</p></div>
              <button className="primary" onClick={() => openTransaction()}><Plus size={17} /> Add transaction</button>
            </div>
            <section className="stats">
              <article className="stat"><span className="stat-icon green"><ArrowDownLeft /></span><p>Total income</p><h3>{money(summary?.income || 0)}</h3><small>Money coming in</small></article>
              <article className="stat"><span className="stat-icon rose"><ArrowUpRight /></span><p>Total expenses</p><h3>{money(summary?.expenses || 0)}</h3><small>Money going out</small></article>
              <article className="stat"><span className="stat-icon blue"><Banknote /></span><p>Net cash flow</p><h3>{money(summary?.net_cash_flow || 0)}</h3><small>Income minus expenses</small></article>
            </section>
            <section className="content-grid">
              <article className="panel">
                <div className="panel-heading"><div><p className="eyebrow">SPENDING BREAKDOWN</p><h3>Where it goes</h3></div><ChartNoAxesCombined /></div>
                {summary?.expense_by_category.length ? (
                  <div className="breakdown">
                    {summary.expense_by_category.map((item) => (
                      <div className="break-row" key={item.category}>
                        <div><b>{item.category}</b><strong>{money(item.amount)}</strong></div>
                        <div className="bar"><i style={{ width: Math.min(100, Number(item.amount) / Math.max(1, ...summary.expense_by_category.map((entry) => Number(entry.amount))) * 100) + "%" }} /></div>
                      </div>
                    ))}
                  </div>
                ) : <div className="empty">No expenses recorded for this month yet.</div>}
              </article>
              <article className="panel">
                <div className="panel-heading"><div><p className="eyebrow">YOUR SAVINGS</p><h3>Goals in motion</h3></div><GoalIcon /></div>
                {goals.length ? goals.slice(0, 3).map((goal) => (
                  <div className="goal-mini" key={goal.id}>
                    <div><b>{goal.name}</b><span>{money(goal.saved_amount)} of {money(goal.target_amount)}</span></div>
                    <div className="bar"><i style={{ width: Math.min(100, Number(goal.saved_amount) / Number(goal.target_amount) * 100) + "%" }} /></div>
                  </div>
                )) : <div className="empty">Your first savings goal starts with a small step.</div>}
              </article>
            </section>
            <article className="panel recent">
              <div className="panel-heading"><div><p className="eyebrow">RECENT ACTIVITY</p><h3>Latest transactions</h3></div><button className="text-button" onClick={() => setPage("Transactions")}>View all</button></div>
              <TransactionTable rows={transactions.slice(0, 5)} onEdit={openTransaction} onDelete={(item) => void remove("/transactions/" + item.id, "Delete this transaction?")} />
            </article>
          </>
        )}

        {loadedMonth === month && page === "Transactions" && (
          <article className="panel page-panel">
            <div className="panel-heading"><div><p className="eyebrow">YOUR ACTIVITY</p><h3>Transactions</h3></div><button className="primary" onClick={() => openTransaction()}><Plus size={16} /> Add new</button></div>
            {transactions.length >= 100 && <p className="muted">Showing the latest 100 transactions for this month. Totals include all transactions.</p>}
            <TransactionTable rows={transactions} onEdit={openTransaction} onDelete={(item) => void remove("/transactions/" + item.id, "Delete this transaction?")} />
          </article>
        )}

        {loadedMonth === month && page === "Budgets" && (
          <article className="panel page-panel">
            <div className="panel-heading"><div><p className="eyebrow">SPEND WITH INTENTION</p><h3>Monthly budgets</h3></div><button className="primary" onClick={() => openBudget()}><Plus size={16} /> Create budget</button></div>
            {budgets.map((budget) => {
              const spent = Number(summary?.expense_by_category.find((item) => item.category === budget.category)?.amount || 0);
              const progress = Math.min(100, spent / Number(budget.monthly_limit) * 100);
              return (
                <div className="budget-card" key={budget.id}>
                  <div className="budget-heading"><div><b>{budget.category}</b><small>{money(spent)} spent of {money(budget.monthly_limit)}</small></div><div className="row-actions">
                    <button className="icon-button" aria-label={"Edit " + budget.category + " budget"} onClick={() => openBudget(budget)}><Pencil size={15} /></button>
                    <button className="icon-button danger" aria-label={"Delete " + budget.category + " budget"} onClick={() => void remove("/budgets/" + budget.id, "Delete this budget?")}><Trash2 size={15} /></button>
                  </div></div>
                  <div className="bar"><i style={{ width: progress + "%", background: progress >= 100 ? "#c47769" : undefined }} /></div>
                  <small className="budget-foot">{money(Math.abs(Number(budget.monthly_limit) - spent))} {spent > Number(budget.monthly_limit) ? "over budget" : "remaining"}</small>
                </div>
              );
            })}
            {!budgets.length && <div className="empty">No budgets for this month yet. Create one to set a spending limit.</div>}
          </article>
        )}

        {loadedMonth === month && page === "Savings goals" && (
          <article className="panel page-panel">
            <div className="panel-heading"><div><p className="eyebrow">THE FUTURE YOU'RE BUILDING</p><h3>Savings goals</h3></div><button className="primary" onClick={() => openGoal()}><Plus size={16} /> Create goal</button></div>
            {goals.map((goal) => (
              <div className="goal-card" key={goal.id}>
                <div className="goal-heading">
                  <div><b>{goal.name}</b><span>{money(goal.saved_amount)} saved · target {money(goal.target_amount)}{goal.target_date ? " · by " + goal.target_date : ""}</span></div>
                  <div className="row-actions">
                    <button className="icon-button" aria-label={"Add contribution to " + goal.name} title="Add contribution" onClick={() => openEntry(goal, "contribution")}><ArrowDownLeft size={15} /></button>
                    <button className="icon-button" aria-label={"Record withdrawal from " + goal.name} title="Record withdrawal" onClick={() => openEntry(goal, "withdrawal")}><ArrowUpRight size={15} /></button>
                    <button className="icon-button" aria-label={"View ledger for " + goal.name} title="View ledger" onClick={() => void toggleGoalHistory(goal)}><History size={15} /></button>
                    <button className="icon-button" aria-label={"Edit " + goal.name} title="Edit goal" onClick={() => openGoal(goal)}><Pencil size={15} /></button>
                    <button className="icon-button danger" aria-label={"Delete " + goal.name} title="Delete goal" onClick={() => void remove("/goals/" + goal.id, "Delete this savings goal? Goals with ledger entries cannot be deleted.")}><Trash2 size={15} /></button>
                  </div>
                </div>
                <div className="bar"><i style={{ width: Math.min(100, Number(goal.saved_amount) / Number(goal.target_amount) * 100) + "%" }} /></div>
                {expandedGoalId === goal.id && (
                  <div className="ledger">
                    <strong>Activity ledger</strong>
                    {goalEntries.length ? goalEntries.map((entry) => (
                      <div className="ledger-row" key={entry.id}>
                        <span>{entry.entry_type === "contribution" ? "Contribution" : "Withdrawal"} · {entry.occurred_at}{entry.note ? " · " + entry.note : ""}</span>
                        <b className={entry.entry_type}>{entry.entry_type === "contribution" ? "+" : "−"}{money(entry.amount)}</b>
                      </div>
                    )) : <p className="empty">No ledger entries yet.</p>}
                  </div>
                )}
              </div>
            ))}
            {!goals.length && <div className="empty">No savings goals yet. Start with something meaningful.</div>}
          </article>
        )}

        {dialog && (
          <div className="modal-backdrop" onClick={() => {if(!busy)setDialog(null);}}>
            <form ref={modalRef} role="dialog" aria-modal="true" aria-labelledby="dialog-title" className="modal" onSubmit={submitDialog} onClick={(event) => event.stopPropagation()}>
              <div className="panel-heading">
                <h3 id="dialog-title">{dialog.kind === "password" ? "Change password" : dialog.kind === "transaction" ? (dialog.item ? "Edit transaction" : "New transaction") : dialog.kind === "budget" ? (dialog.item ? "Edit budget" : "New budget") : dialog.kind === "goal" ? (dialog.item ? "Edit savings goal" : "New savings goal") : "Record " + entryType}</h3>
                <button type="button" className="close" aria-label="Close dialog" disabled={busy} onClick={() => setDialog(null)}><X size={20} /></button>
              </div>
              {dialog.kind==="password"&&<>
              <p className="muted">Changing your password signs you out of all existing sessions.</p>
              <label>Current password<input type="password" autoComplete="current-password" required maxLength={128} value={currentPassword} onChange={e=>setCurrentPassword(e.target.value)}/></label>
              <label>New password<input type="password" autoComplete="new-password" required minLength={12} maxLength={128} value={newPassword} onChange={e=>setNewPassword(e.target.value)}/></label>
              <label>Confirm new password<input type="password" autoComplete="new-password" required minLength={12} maxLength={128} value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)}/></label>
            </>}
            {dialog.kind === "transaction" && (
                <>
                  <div className="toggle"><button type="button" className={formKind === "expense" ? "chosen" : ""} onClick={() => setFormKind("expense")}>Expense</button><button type="button" className={formKind === "income" ? "chosen" : ""} onClick={() => setFormKind("income")}>Income</button></div>
                  <label>Amount (₹)<input type="number" required min="0.01" step="0.01" value={formAmount} onChange={(event) => setFormAmount(event.target.value)} /></label>
                  <label>Category<input required maxLength={80} value={formCategory} onChange={(event) => setFormCategory(event.target.value)} placeholder="e.g. Food, Salary" /></label>
                  <label>Description (optional)<input maxLength={500} value={formDescription} onChange={(event) => setFormDescription(event.target.value)} /></label>
                  <label>Date<input type="date" required value={formDate} onChange={(event) => setFormDate(event.target.value)} /></label>
                </>
              )}
              {dialog.kind === "budget" && (
                <>
                  <label>Category<input required maxLength={80} value={formCategory} onChange={(event) => setFormCategory(event.target.value)} /></label>
                  <label>Monthly limit (₹)<input type="number" required min="0.01" step="0.01" value={formAmount} onChange={(event) => setFormAmount(event.target.value)} /></label>
                  <div className="form-period"><label>Year<input type="number" min="2000" max="2200" required value={formYear} onChange={(event) => setFormYear(Number(event.target.value))} /></label><label>Month<input type="number" min="1" max="12" required value={formMonth} onChange={(event) => setFormMonth(Number(event.target.value))} /></label></div>
                </>
              )}
              {dialog.kind === "goal" && (
                <>
                  <label>Goal name<input required maxLength={120} value={formName} onChange={(event) => setFormName(event.target.value)} /></label>
                  <label>Target amount (₹)<input type="number" required min="0.01" step="0.01" value={formAmount} onChange={(event) => setFormAmount(event.target.value)} /></label>
                  <label>Target date (optional)<input type="date" value={formTargetDate} onChange={(event) => setFormTargetDate(event.target.value)} /></label>
                </>
              )}
              {dialog.kind === "entry" && (
                <>
                  <p className="muted">Goal: <b>{dialog.goal.name}</b></p>
                  <div className="toggle"><button type="button" className={entryType === "contribution" ? "chosen" : ""} onClick={() => setEntryType("contribution")}>Contribution</button><button type="button" className={entryType === "withdrawal" ? "chosen" : ""} onClick={() => setEntryType("withdrawal")}>Withdrawal</button></div>
                  <label>Amount (₹)<input type="number" required min="0.01" step="0.01" value={formAmount} onChange={(event) => setFormAmount(event.target.value)} /></label>
                  <label>Date<input type="date" required value={formDate} onChange={(event) => setFormDate(event.target.value)} /></label>
                  <label>Note (optional)<input maxLength={300} value={formNote} onChange={(event) => setFormNote(event.target.value)} /></label>
                </>
              )}
              {error && <p className="error" role="alert">{error}</p>}
              <button className="primary" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button>
            </form>
          </div>
        )}
        <footer>Made for clarity, built for the long term <span>·</span> Your money stays yours</footer>
      </main>
    </div>
  );
}

function TransactionTable({
  rows, onEdit, onDelete,
}: {
  rows: Transaction[];
  onEdit: (item: Transaction) => void;
  onDelete: (item: Transaction) => void;
}) {
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>TRANSACTION</th><th>DATE</th><th>TYPE</th><th className="right">AMOUNT</th><th className="right">ACTIONS</th></tr></thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td><b>{row.category}</b><small>{row.description || "—"}</small></td>
              <td>{new Date(row.occurred_at + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}</td>
              <td><span className={"pill " + row.kind}>{row.kind}</span></td>
              <td className={"right amount " + row.kind}>{row.kind === "income" ? "+" : "−"}{money(row.amount)}</td>
              <td className="right"><div className="row-actions end">
                <button className="icon-button" aria-label={"Edit " + row.category} onClick={() => onEdit(row)}><Pencil size={14} /></button>
                <button className="icon-button danger" aria-label={"Delete " + row.category} onClick={() => onDelete(row)}><Trash2 size={14} /></button>
              </div></td>
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <div className="empty">Nothing here yet. Your activity will appear here.</div>}
    </div>
  );
}
